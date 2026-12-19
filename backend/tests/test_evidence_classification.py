"""Stage 4 pilot through HTTP; external service fixtures only."""
import json
import asyncio

import httpx
import pytest

from test_evidence_passages import retrieval_http, saved_claim, evidence
from test_evidence_capture import PAGE_URL
from test_claim_storage import get, seed_v2_claim


def reply(items):
    return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {
        "content": json.dumps({"classifications": items})}}]})


@pytest.fixture
def judge_http(retrieval_http, monkeypatch):
    monkeypatch.setenv("EVIDENCE_JUDGE_ENABLED", "true")
    retrieval_http["judge_reply"] = lambda request: httpx.Response(200, json={
        "choices": [{"finish_reason": "stop", "message": {"content": json.dumps({
            "classifications": [{"tag": "[E1]", "stance": "supports", "quote": "Delhi is in India."}]
        })}}]
    })
    return retrieval_http


@pytest.mark.asyncio
async def test_one_saved_claim_receives_grounded_stance_without_search_or_record_changes(judge_http):
    ids, claim = await saved_claim(judge_http)
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "classified"
    assert data["claim"] == claim
    result = data["classifications"][0]
    assert result["tag"] == "[E1]" and result["stance"] == "supports"
    assert result["quote"] == "Delhi is in India."
    passage = data["passages"][0]
    page = data["pages"][passage["page_index"]]
    assert page["text"][result["quote_start"]:result["quote_end"]] == result["quote"]
    assert result["quote_start"] >= passage["start"]
    assert result["quote_end"] <= passage["end"]
    assert (await get(ids["content_id"])).json()["claims"] == [claim]
    assert len(judge_http["judges"]) == 1 and len(judge_http["pages"]) == 1
    assert judge_http["searches"] == judge_http["plans"] == []
    assert not {"verdict", "confidence", "report_id"} & data.keys()
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.asyncio
async def test_supporting_output_cannot_ignore_a_conflicting_claim_number(judge_http):
    ids, claim = await saved_claim(judge_http, "Delhi has 20 labs.")
    judge_http["html"] = judge_http["html"].replace(b"Delhi is in India.", b"Delhi has 21 labs.")
    judge_http["judge_reply"] = lambda request: reply([
        {"tag": "[E1]", "stance": "supports", "quote": "Delhi has 21 labs."}])
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 502
    assert response.json()["reason"] == "judge_invalid_response"
    assert response.json()["classifications"] == []
    assert (await get(ids["content_id"])).json()["claims"] == [claim]
    assert len(judge_http["judges"]) == 1


@pytest.mark.asyncio
async def test_flagged_claim_is_blocked_before_capture_or_judge(judge_http):
    seeded = seed_v2_claim(judge_http["database"], "It has 20 labs.")
    claim = seeded["claims"][0]
    ids = {"content_id": seeded["content_id"], "claim_id": claim["id"]}
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 409
    assert response.json()["claim"] == claim
    assert judge_http["pages"] == judge_http.get("judges", []) == []
    assert (await get(ids["content_id"])).json()["claims"] == [claim]


@pytest.mark.asyncio
@pytest.mark.parametrize("extra", [{"acknowledge_review_warnings": True}, {"passages": []},
    {"claim_text": "forged"}, {"provider": "google_news"}, {"content_id": "bad"},
    {"url": "https://apnews.com.evil.test/article"}, {"url": "http://apnews.com/article"}])
async def test_caller_cannot_supply_or_override_provenance(judge_http, extra):
    ids, _ = await saved_claim(judge_http)
    response = await evidence("classify", {**ids, "url": PAGE_URL, **extra})
    assert response.status_code == 422
    assert response.json()["classifications"] == []
    assert judge_http["pages"] == judge_http.get("judges", []) == []


@pytest.mark.asyncio
@pytest.mark.parametrize("items", [[],
    [{"tag": "[E2]", "stance": "supports", "quote": "Delhi is in India."}],
    [{"tag": "[E1]", "stance": "refutes", "quote": "Delhi is in India."}],
    [{"tag": "[E1]", "stance": "neutral", "quote": "Delhi is in India."}],
    [{"tag": "[E1]", "stance": "supports", "quote": "Delhi is elsewhere."}],
    [{"tag": "[E1]", "stance": "supports", "quote": "Delhi is in India"}],
    [{"tag": "[E1]", "stance": "supports", "quote": ""}],
    [{"tag": "[E1]", "stance": "supports", "quote": "Delhi is in India.", "url": PAGE_URL}],
    [{"tag": "[E1]", "stance": "supports", "quote": "Delhi is in India."}] * 2,
    [{"tag": "[E1]", "stance": "supports", "quote": "Delhi is in India."},
     {"tag": "[E9]", "stance": "opposes", "quote": "invented"}]])
async def test_invalid_judge_output_fails_whole_call_without_says_nothing_fallback(judge_http, items):
    ids, _ = await saved_claim(judge_http)
    judge_http["judge_reply"] = lambda request: reply(items)
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 502
    assert response.json()["reason"] == "judge_invalid_response"
    assert response.json()["classifications"] == []
    assert len(judge_http["judges"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("stance,claim_text,quote", [
    ("opposes", "Delhi has 20 labs.", "Delhi has 21 labs."),
    ("supports_only_part", "Delhi has 20 labs and 4 schools.", "Delhi has 20 labs."),
    ("says_nothing", "Delhi has 20 labs.", "Delhi labs host public tours."),
    ("supports", "Delhi hosts 20 cafés.", "Delhi hosts 20 cafés.")])
async def test_four_pilot_stances_and_unicode_quotes_are_grounded(judge_http, stance, claim_text, quote):
    ids, claim = await saved_claim(judge_http, claim_text)
    assert not claim.get("needs_review")
    judge_http["html"] = judge_http["html"].replace(b"Delhi is in India.", quote.encode()).replace(b"<article>", "<article><p>🧪 Café opening notes.</p>".encode())
    judge_http["judge_reply"] = lambda request: reply([{"tag": "[E1]", "stance": stance, "quote": quote}])
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 200
    data = response.json()
    item = data["classifications"][0]
    assert item["stance"] == stance
    assert data["pages"][0]["text"][item["quote_start"]:item["quote_end"]] == quote
    if stance == "says_nothing":
        assert "details_present_for_says_nothing" in item["detail_warnings"]


@pytest.mark.asyncio
async def test_no_selected_passages_skips_judge_even_without_model_configuration(judge_http, monkeypatch):
    ids, _ = await saved_claim(judge_http)
    monkeypatch.setenv("GROQ_API_KEY", "")
    judge_http["html"] = judge_http["html"].replace(b"Delhi is in India.", b"Oranges grow in warm places.")
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 200
    assert response.json()["outcome"] == "no_usable_passages"
    assert response.json()["classifications"] == []
    assert judge_http.get("judges", []) == []


@pytest.mark.asyncio
@pytest.mark.parametrize("status,reason", [(429, "judge_rate_limited"), (401, "judge_denied"),
    (403, "judge_denied"), (500, "judge_unavailable"), (302, "judge_unavailable")])
async def test_provider_failure_is_technical_and_never_retried(judge_http, status, reason, caplog):
    ids, _ = await saved_claim(judge_http)
    judge_http["judge_reply"] = lambda request: httpx.Response(status, text="PRIVATE_UPSTREAM_SENTINEL")
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 503
    assert response.json()["reason"] == reason
    assert response.json()["classifications"] == []
    assert len(judge_http["judges"]) == 1
    assert "PRIVATE_UPSTREAM_SENTINEL" not in response.text + caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["malformed", "duplicate_json", "refused", "truncated", "tool", "oversize", "compressed", "bad_message"])
async def test_unusable_wire_reply_never_becomes_a_stance(judge_http, mode):
    ids, _ = await saved_claim(judge_http)
    content = json.dumps({"classifications": [{"tag": "[E1]", "stance": "supports", "quote": "Delhi is in India."}]})
    message = {"content": content}
    choice = {"finish_reason": "stop", "message": message}
    if mode == "malformed": message["content"] = "invalid"
    if mode == "duplicate_json": message["content"] = '{"classifications":[],"classifications":[]}'
    if mode == "refused": message["refusal"] = "no"
    if mode == "truncated": choice["finish_reason"] = "length"
    if mode == "tool": message["tool_calls"] = [{"function": "ignore_source"}]
    if mode == "bad_message": choice["message"] = None
    response_data = httpx.Response(200, json={"choices": [choice]})
    if mode == "oversize": response_data = httpx.Response(200, content=b"x" * 65_537)
    if mode == "compressed": response_data = httpx.Response(200, headers={"content-encoding": "br"}, content=b"")
    judge_http["judge_reply"] = lambda request: response_data
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 502
    assert response.json()["classifications"] == []
    assert len(judge_http["judges"]) == 1


@pytest.mark.asyncio
async def test_total_deadline_retains_actual_capture_but_accepts_no_labels(judge_http, monkeypatch):
    ids, _ = await saved_claim(judge_http)
    monkeypatch.setenv("EVIDENCE_RETRIEVAL_TIMEOUT_SECONDS", "0.3")
    async def slow(request):
        await asyncio.sleep(1)
        return reply([])
    judge_http["judge_reply"] = slow
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 504
    assert response.json()["reason"] == "classification_timeout"
    assert response.json()["classifications"] == []
    assert len(response.json()["pages"]) == 1


@pytest.mark.asyncio
async def test_local_gate_and_default_disabled_gate_make_no_acquisition(judge_http, monkeypatch):
    ids, _ = await saved_claim(judge_http)
    assert (await evidence("classify", {**ids, "url": PAGE_URL}, peer="203.0.113.2")).status_code == 403
    monkeypatch.setenv("EVIDENCE_JUDGE_ENABLED", "false")
    assert (await evidence("classify", {**ids, "url": PAGE_URL})).status_code == 503
    assert judge_http["pages"] == judge_http.get("judges", []) == []


@pytest.mark.asyncio
async def test_known_original_is_not_judged(judge_http):
    ids, _ = await saved_claim(judge_http)
    response = await evidence("classify", {**ids, "url": PAGE_URL, "origin_url": PAGE_URL})
    assert response.status_code == 200
    assert response.json()["outcome"] == "no_usable_passages"
    assert response.json()["origin_status"] == "known"
    assert judge_http["pages"] == judge_http.get("judges", []) == []


@pytest.mark.asyncio
@pytest.mark.parametrize("claim_text,quote", [
    ("Alice opened Delhi labs.", "Bob opened Delhi labs."),
    ("Delhi opened 20 labs in 2025.", "Delhi opened 20 labs in 2026."),
    ("Delhi labs do not offer tours.", "Delhi labs offer tours."),
    ("If Delhi opens labs, Mumbai provides grants.", "Delhi opens labs, Mumbai provides grants."),
    ("Alice said Delhi has 20 labs.", "Delhi has 20 labs."),
    ("Delhi is in India.", "Delhi may be in India."),
    ("Delhi is in India.", "Alice claimed Delhi is in India.")])
async def test_support_must_not_change_names_dates_negation_conditions_or_attribution(judge_http, claim_text, quote):
    ids, claim = await saved_claim(judge_http, claim_text)
    assert not claim.get("needs_review")
    judge_http["html"] = judge_http["html"].replace(b"Delhi is in India.", quote.encode())
    judge_http["judge_reply"] = lambda request: reply([{"tag": "[E1]", "stance": "supports", "quote": quote}])
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 502
    assert response.json()["reason"] == "judge_invalid_response"
    assert response.json()["classifications"] == []


@pytest.mark.asyncio
async def test_all_selected_passages_must_be_classified_once(judge_http):
    ids, _ = await saved_claim(judge_http)
    judge_http["html"] = judge_http["html"].replace(b"Its administration runs local services.",
        b"Schools open for lessons. Delhi is not a state in India.")
    judge_http["judge_reply"] = lambda request: reply([
        {"tag": "[E1]", "stance": "supports", "quote": "Delhi is in India."},
        {"tag": "[E2]", "stance": "says_nothing", "quote": "Delhi is not a state in India."}])
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 200
    data = response.json()
    assert [p["tag"] for p in data["passages"]] == ["[E1]", "[E2]"]
    assert {p["tag"] for p in data["classifications"]} == {"[E1]", "[E2]"}
    assert data["copy_groups"][0]["independence"] == "not_established"


@pytest.mark.asyncio
async def test_judge_deadline_is_distinct_from_total_deadline(judge_http, monkeypatch):
    ids, _ = await saved_claim(judge_http)
    monkeypatch.setenv("EVIDENCE_JUDGE_TIMEOUT_SECONDS", "0.03")
    async def slow(request):
        await asyncio.sleep(0.2)
        return reply([])
    judge_http["judge_reply"] = slow
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 504
    assert response.json()["reason"] == "judge_timeout"
    assert response.json()["classifications"] == []
    assert len(judge_http["judges"]) == 1


@pytest.mark.asyncio
async def test_shared_capacity_rejects_extra_work_and_recovers(judge_http):
    ids, _ = await saved_claim(judge_http)
    entered, release = asyncio.Event(), asyncio.Event()
    async def hold(request):
        if len(judge_http["judges"]) == 3:
            entered.set()
        await release.wait()
        return reply([{"tag": "[E1]", "stance": "supports", "quote": "Delhi is in India."}])
    judge_http["judge_reply"] = hold
    tasks = [asyncio.create_task(evidence("classify", {**ids, "url": PAGE_URL})) for _ in range(3)]
    try:
        await asyncio.wait_for(entered.wait(), 3)
        extra = await evidence("classify", {**ids, "url": PAGE_URL})
        assert extra.status_code == 503 and extra.json()["reason"] == "busy"
    finally:
        release.set()
        completed = await asyncio.gather(*tasks)
    assert all(r.status_code == 200 for r in completed)
    assert (await evidence("classify", {**ids, "url": PAGE_URL})).status_code == 200


@pytest.mark.asyncio
async def test_missing_judge_configuration_does_not_call_model(judge_http, monkeypatch):
    ids, _ = await saved_claim(judge_http)
    monkeypatch.setenv("GROQ_API_KEY", "")
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 503
    assert response.json()["reason"] == "judge_not_configured"
    assert judge_http.get("judges", []) == []


@pytest.mark.asyncio
async def test_oversized_claim_context_is_rejected_without_truncation_or_model_call(judge_http):
    text = "Delhi " + "laboratory " * 650 + "is in India."
    seeded = seed_v2_claim(judge_http["database"], text, claims=[{
        "claim_text": text, "original_sentence": text, "place_in_content": 0,
        "previous_sentence": "", "start": 0, "end": len(text),
        "sentence_start": 0, "sentence_end": len(text), "sensitive_domain": None,
        "needs_review": False, "review_reasons": [],
        "proposal_spans": [{"quote": text, "start": 0, "end": len(text),
                            "kind": "claim", "sensitive_domain": None}],
    }])
    ids = {"content_id": seeded["content_id"], "claim_id": seeded["claims"][0]["id"]}
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 422
    assert response.json()["reason"] == "judge_input_too_large"
    assert response.json()["claim"]["claim_text"] == text
    assert judge_http.get("judges", []) == []


@pytest.mark.asyncio
async def test_capture_failure_does_not_become_successful_empty_classification(judge_http):
    ids, _ = await saved_claim(judge_http)
    judge_http["handler"] = lambda request: asyncio.sleep(0, result=httpx.Response(403, text="blocked"))
    response = await evidence("classify", {**ids, "url": PAGE_URL})
    assert response.status_code == 502
    assert response.json()["outcome"] is None
    assert response.json()["classifications"] == []
    assert judge_http.get("judges", []) == []


@pytest.mark.asyncio
async def test_model_budget_and_untrusted_data_are_explicit(judge_http):
    ids, _ = await saved_claim(judge_http)
    await evidence("classify", {**ids, "url": PAGE_URL})
    payload = json.loads(judge_http["judges"][0].content)
    assert payload["max_completion_tokens"] == 2048
    assert payload["temperature"] == 0
    assert [m["role"] for m in payload["messages"]] == ["system", "user"]
    data = json.loads(payload["messages"][1]["content"])
    assert data["claim_text"] == "Delhi is in India."
    assert data["passages"][0]["tag"] == "[E1]"
    assert judge_http["judges"][0].url == "https://api.groq.com/openai/v1/chat/completions"


@pytest.mark.asyncio
@pytest.mark.parametrize("model,expected_effort", [
    ("openai/gpt-oss-120b", "low"),
    ("llama-3.3-70b-versatile", None),
])
async def test_judge_payload_sets_reasoning_effort_low_only_for_gpt_oss_models(
    judge_http, monkeypatch, model, expected_effort
):
    monkeypatch.setenv("GROQ_JUDGE_MODEL", model)
    ids, _ = await saved_claim(judge_http)

    response = await evidence("classify", {**ids, "url": PAGE_URL})

    assert response.status_code == 200
    payload = json.loads(judge_http["judges"][0].content)
    expected_keys = {"model", "temperature", "max_completion_tokens", "response_format", "messages"}
    if expected_effort is not None:
        expected_keys.add("reasoning_effort")
        assert payload["reasoning_effort"] == expected_effort
    assert set(payload) == expected_keys
    assert payload["model"] == model
    assert payload["max_completion_tokens"] == 2048


@pytest.mark.asyncio
async def test_t1_old_evidence_endpoints_work_via_http_on_v3_claim(judge_http):
    ids, claim = await saved_claim(judge_http, "Delhi is in India.")
    assert "needs_review" not in claim
    assert claim["previous_sentence"] is None

    search_res = await evidence("search", {**ids, "provider": "newsapi"})
    assert search_res.status_code == 200
    assert not search_res.json().get("review_warnings_acknowledged", False)

    passages_res = await evidence("passages", {**ids, "url": PAGE_URL})
    assert passages_res.status_code == 200
    assert passages_res.json()["review_warnings_acknowledged"] is False

    retrieve_res = await evidence("retrieve", {**ids, "provider": "newsapi"})
    assert retrieve_res.status_code == 200
    assert retrieve_res.json()["review_warnings_acknowledged"] is False

    classify_res = await evidence("classify", {**ids, "url": PAGE_URL})
    assert classify_res.status_code == 200
    assert classify_res.json()["outcome"] == "classified"
