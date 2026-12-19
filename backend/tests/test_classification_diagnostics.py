"""Safe rejection facts through HTTP; no live provider requests."""
import asyncio
import json

import httpx
import pytest

from test_evidence_classification import judge_http, reply
from test_evidence_passages import retrieval_http, saved_claim, evidence
from test_evidence_capture import PAGE_URL
from test_claim_storage import get, seed_v2_claim


@pytest.mark.asyncio
async def test_rejected_quote_identifies_fixed_rule_and_real_tag_without_echoing_draft(judge_http, caplog):
    ids, claim = await saved_claim(judge_http)
    judge_http["judge_reply"] = lambda request: reply([
        {"tag": "[E1]", "stance": "supports", "quote": "PRIVATE_DRAFT_SENTINEL"}])
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 502
    data = response.json()
    assert data["reason"] == "judge_invalid_response"
    assert data["judge_issue"] == {"rule": "quote_not_found", "tag": "[E1]"}
    assert data["classifications"] == []
    assert "PRIVATE_DRAFT_SENTINEL" not in response.text + caplog.text
    assert (await get(ids["content_id"])).json()["claims"] == [claim]
    assert len(judge_http["judges"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("mode,rule", [
    ("body_json", "invalid_json"), ("envelope_duplicate", "invalid_json"),
    ("empty_choices", "invalid_envelope"), ("bad_message", "invalid_envelope"),
    ("non_string_content", "invalid_envelope"), ("role", "invalid_envelope"),
    ("truncated", "reply_truncated"), ("incomplete", "incomplete_reply"), ("refused", "refused_reply"),
    ("tool", "unexpected_tool_call"), ("function", "unexpected_tool_call"),
    ("inner_json", "invalid_json"), ("inner_duplicate", "invalid_json"),
    ("schema", "invalid_schema"), ("encoding", "unsupported_encoding"),
    ("oversize", "reply_too_large"), ("streamed_oversize", "reply_too_large"), ("status", "unexpected_status")])
async def test_wire_rejections_have_fixed_rules_without_private_payloads(judge_http, mode, rule, caplog):
    ids, _ = await saved_claim(judge_http)
    message = {"role": "assistant", "content": json.dumps({"classifications": [
        {"tag": "[E1]", "stance": "supports", "quote": "Delhi is in India."}]})}
    choice = {"finish_reason": "stop", "message": message}
    if mode == "bad_message": choice["message"] = None
    if mode == "non_string_content": message["content"] = {"PRIVATE_SENTINEL": True}
    if mode == "role": message["role"] = "user"
    if mode == "truncated": choice["finish_reason"] = "length"
    if mode == "incomplete": choice["finish_reason"] = "PRIVATE_SENTINEL"
    if mode == "refused": message["refusal"] = "PRIVATE_SENTINEL"
    if mode == "tool": message["tool_calls"] = [{"id": "PRIVATE_SENTINEL"}]
    if mode == "function": message["function_call"] = {"name": "PRIVATE_SENTINEL"}
    if mode == "inner_json": message["content"] = "PRIVATE_SENTINEL"
    if mode == "inner_duplicate": message["content"] = '{"classifications":[],"classifications":[]}'
    if mode == "schema": message["content"] = '{"classifications":[],"PRIVATE_SENTINEL":true}'
    envelope = {"choices": [] if mode == "empty_choices" else [choice]}
    response = httpx.Response(200, json=envelope)
    if mode == "body_json": response = httpx.Response(200, text="PRIVATE_SENTINEL")
    if mode == "envelope_duplicate": response = httpx.Response(200, text='{"choices":[],"choices":[]}')
    if mode == "encoding": response = httpx.Response(200, headers={"content-encoding": "br"}, content=b"")
    if mode == "oversize": response = httpx.Response(200, content=b"PRIVATE_SENTINEL" * 5000)
    if mode == "streamed_oversize":
        class OversizedStream(httpx.AsyncByteStream):
            async def __aiter__(self):
                yield b"x" * 60_000
                yield b"PRIVATE_SENTINEL" * 1000
        response = httpx.Response(200, stream=OversizedStream())
    if mode == "status": response = httpx.Response(201, json=envelope)
    judge_http["judge_reply"] = lambda request: response
    result = await evidence("classify", {**ids, "url": PAGE_URL})
    assert result.status_code == 502
    assert result.json()["reason"] == "judge_invalid_response"
    assert result.json()["judge_issue"] == {"rule": rule, "tag": None}
    assert result.json()["classifications"] == []
    assert "PRIVATE_SENTINEL" not in result.text + caplog.text
    assert len(judge_http["judges"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("items", [
    [{"tag": "[E9]", "stance": "supports", "quote": "Delhi is in India."}],
    [{"tag": "[E1]", "stance": "supports", "quote": "Delhi is in India."}] * 2])
async def test_unknown_or_duplicate_tags_are_not_echoed_as_real_tags(judge_http, items):
    ids, _ = await saved_claim(judge_http)
    judge_http["judge_reply"] = lambda request: reply(items)
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 502
    assert response.json()["judge_issue"] == {"rule": "tag_coverage", "tag": None}
    assert "[E9]" not in response.text


@pytest.mark.asyncio
@pytest.mark.parametrize("quote,source,rule", [
    ("Delhi is in India", "Delhi is in India.", "quote_boundary"),
    ("Delhi is in India", "Delhi is in India; Delhi is in India.", "quote_ambiguous")])
async def test_exact_quote_location_rejections_identify_the_real_passage(judge_http, quote, source, rule):
    ids, _ = await saved_claim(judge_http)
    judge_http["html"] = judge_http["html"].replace(b"Delhi is in India.", source.encode())
    judge_http["judge_reply"] = lambda request: reply([{"tag": "[E1]", "stance": "supports", "quote": quote}])
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 502
    assert response.json()["judge_issue"] == {"rule": rule, "tag": "[E1]"}


@pytest.mark.asyncio
@pytest.mark.parametrize("claim,quote,rule", [
    ("Delhi has 20 labs.", "Delhi has 21 labs.", "support_numbers_mismatch"),
    ("Alice opened Delhi labs.", "Bob opened Delhi labs.", "support_names_mismatch"),
    ("Delhi labs do not offer tours.", "Delhi labs offer tours.", "support_qualifiers_mismatch"),
    ("Delhi is in India.", "Delhi may be in India.", "support_qualifiers_mismatch"),
    ("Alice\u2019s library is in Delhi.", "Alice's library is in Delhi.", "support_names_mismatch")])
async def test_existing_detail_rejections_are_observable_without_loosening_fence(judge_http, claim, quote, rule):
    ids, saved = await saved_claim(judge_http, claim)
    assert not saved.get("needs_review")
    judge_http["html"] = judge_http["html"].replace(b"Delhi is in India.", quote.encode())
    judge_http["judge_reply"] = lambda request: reply([{"tag": "[E1]", "stance": "supports", "quote": quote}])
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 502
    assert response.json()["judge_issue"] == {"rule": rule, "tag": "[E1]"}
    assert (await get(ids["content_id"])).json()["claims"] == [saved]


@pytest.mark.asyncio
async def test_omitted_qualifying_context_identifies_existing_fence_rule(judge_http):
    ids, _ = await saved_claim(judge_http, "Delhi has 20 labs.")
    judge_http["html"] = judge_http["html"].replace(b"Delhi is in India.", b"Delhi has 20 sites. Only labs offer tours.")
    judge_http["judge_reply"] = lambda request: reply([
        {"tag": "[E1]", "stance": "supports_only_part", "quote": "Delhi has 20 sites."}])
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 502
    assert response.json()["judge_issue"] == {"rule": "context_qualifier_omitted", "tag": "[E1]"}


@pytest.mark.asyncio
async def test_later_invalid_entry_discards_all_labels_and_identifies_its_tag(judge_http):
    ids, _ = await saved_claim(judge_http)
    judge_http["html"] = judge_http["html"].replace(b"Its administration runs local services.",
        b"Schools open for lessons. Delhi is not a state in India.")
    judge_http["judge_reply"] = lambda request: reply([
        {"tag": "[E1]", "stance": "supports", "quote": "Delhi is in India."},
        {"tag": "[E2]", "stance": "says_nothing", "quote": "PRIVATE_SENTINEL"}])
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 502
    assert response.json()["judge_issue"] == {"rule": "quote_not_found", "tag": "[E2]"}
    assert response.json()["classifications"] == []
    assert "PRIVATE_SENTINEL" not in response.text


@pytest.mark.asyncio
@pytest.mark.parametrize("mode,status", [("success", 200), ("empty", 200), ("provider", 503),
    ("warning", 409), ("disabled", 503), ("capture", 502)])
async def test_other_outcomes_do_not_claim_a_judge_validation_issue(judge_http, monkeypatch, mode, status):
    if mode == "warning":
        seeded = seed_v2_claim(judge_http["database"], "It has 20 labs.")
        ids = {"content_id": seeded["content_id"], "claim_id": seeded["claims"][0]["id"]}
    else:
        ids, _ = await saved_claim(judge_http, "Delhi is in India.")
    if mode == "empty":
        judge_http["html"] = judge_http["html"].replace(b"Delhi is in India.", b"Oranges grow in warm places.")
    if mode == "provider": judge_http["judge_reply"] = lambda request: httpx.Response(429, text="private")
    if mode == "disabled": monkeypatch.setenv("EVIDENCE_JUDGE_ENABLED", "false")
    if mode == "capture": judge_http["handler"] = lambda request: asyncio.sleep(0, result=httpx.Response(403))
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == status
    assert "judge_issue" not in response.json()


@pytest.mark.asyncio
async def test_unexpected_client_value_failure_has_only_generic_safe_diagnostic(judge_http, caplog):
    ids, _ = await saved_claim(judge_http)
    def broken(request):
        raise ValueError("PRIVATE_CLIENT_SENTINEL")
    judge_http["judge_reply"] = broken
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 502
    assert response.json()["judge_issue"] == {"rule": "invalid_response", "tag": None}
    assert "PRIVATE_CLIENT_SENTINEL" not in response.text + caplog.text
