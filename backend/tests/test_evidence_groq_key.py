"""HTTP-level tests for separate Groq keys between Claim Extraction and Evidence steps."""
import json

import httpx
import pytest

from test_claim_extraction import groq, post_text
from test_evidence_check import check_http, create_v3_claim, post_check, tavily_ok

MAIN_KEY = "fake-main-groq-key"
EVIDENCE_KEY = "fake-evidence-groq-key"


@pytest.fixture
def groq_keys_http(check_http, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", MAIN_KEY)
    monkeypatch.setenv("GROQ_EVIDENCE_API_KEY", "")
    check_http["claims"] = []
    database = check_http["database"]
    original_handle = database.handle

    async def capture_claims(request):
        if request.url.host == "api.groq.com":
            check_http["claims"].append(request)
        return await original_handle(request)

    database.handle = capture_claims
    return check_http


def _with_one_passage(state, claim):
    p1 = "Delhi opened 20 new public laboratories across the capital on 2026-05-01 according to officials."
    state["tavily_reply"] = lambda req: tavily_ok(
        [{"url": "https://apnews.com/1", "title": "T1", "content": p1, "score": 0.9}]
        if json.loads(req.content)["query"] == claim["search_queries"][0] else []
    )
    state["judge_reply"] = lambda _req: httpx.Response(200, json={
        "choices": [{"finish_reason": "stop", "message": {"content": json.dumps({
            "classifications": [{"tag": "E1", "stance": "supports", "quote": p1}]
        })}}]
    })


@pytest.mark.asyncio
async def test_evidence_key_set_is_used_by_judge_not_main_key(groq_keys_http, monkeypatch):
    monkeypatch.setenv("GROQ_EVIDENCE_API_KEY", EVIDENCE_KEY)
    cid, claim = await create_v3_claim(groq_keys_http)
    _with_one_passage(groq_keys_http, claim)

    judge_res = await post_check({"content_id": cid, "claim_id": claim["id"]})

    assert judge_res.status_code == 200
    assert len(groq_keys_http["judge_calls"]) == 1
    assert groq_keys_http["judge_calls"][0].headers["Authorization"] == f"Bearer {EVIDENCE_KEY}"
    assert MAIN_KEY not in groq_keys_http["judge_calls"][0].headers["Authorization"]


@pytest.mark.asyncio
async def test_evidence_key_set_keeps_main_key_for_claim_extraction(groq_keys_http, monkeypatch):
    monkeypatch.setenv("GROQ_EVIDENCE_API_KEY", EVIDENCE_KEY)

    await create_v3_claim(groq_keys_http)

    assert len(groq_keys_http["claims"]) == 1
    auth = groq_keys_http["claims"][0].headers["Authorization"]
    assert auth == f"Bearer {MAIN_KEY}"
    assert EVIDENCE_KEY not in auth


@pytest.mark.asyncio
async def test_evidence_key_unset_falls_back_to_main_key_for_judge(groq_keys_http, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GROQ_EVIDENCE_API_KEY", raising=False)
    cid, claim = await create_v3_claim(groq_keys_http)
    _with_one_passage(groq_keys_http, claim)

    judge_res = await post_check({"content_id": cid, "claim_id": claim["id"]})

    assert judge_res.status_code == 200
    assert groq_keys_http["judge_calls"][0].headers["Authorization"] == f"Bearer {MAIN_KEY}"


@pytest.mark.asyncio
@pytest.mark.parametrize("blank_value", ["", "   ", "\t\n"])
async def test_evidence_key_blank_or_whitespace_falls_back_to_main_key(groq_keys_http, monkeypatch, blank_value):
    monkeypatch.setenv("GROQ_EVIDENCE_API_KEY", blank_value)
    cid, claim = await create_v3_claim(groq_keys_http)
    _with_one_passage(groq_keys_http, claim)

    judge_res = await post_check({"content_id": cid, "claim_id": claim["id"]})

    assert judge_res.status_code == 200
    assert groq_keys_http["judge_calls"][0].headers["Authorization"] == f"Bearer {MAIN_KEY}"


@pytest.mark.asyncio
async def test_both_keys_unset_return_not_configured_503(groq_keys_http, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    cid, claim = await create_v3_claim(groq_keys_http)
    _with_one_passage(groq_keys_http, claim)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_EVIDENCE_API_KEY", raising=False)

    judge_res = await post_check({"content_id": cid, "claim_id": claim["id"]})

    assert judge_res.status_code == 503
    assert judge_res.json()["reason"] == "judge_not_configured"
    assert groq_keys_http["judge_calls"] == []


@pytest.mark.asyncio
async def test_neither_key_leaks_in_judge_or_not_configured_failure_paths(groq_keys_http, monkeypatch, caplog):
    monkeypatch.setenv("GROQ_EVIDENCE_API_KEY", EVIDENCE_KEY)
    cid, claim = await create_v3_claim(groq_keys_http)
    _with_one_passage(groq_keys_http, claim)

    groq_keys_http["judge_reply"] = lambda _req: httpx.Response(401, text="upstream denied")
    judge_denied = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert judge_denied.status_code == 503
    assert judge_denied.json()["reason"] == "judge_denied"
    assert MAIN_KEY not in judge_denied.text + caplog.text
    assert EVIDENCE_KEY not in judge_denied.text + caplog.text

    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("GROQ_EVIDENCE_API_KEY", "")
    judge_missing = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert judge_missing.status_code == 503
    assert judge_missing.json()["reason"] == "judge_not_configured"
    assert MAIN_KEY not in judge_missing.text + caplog.text
    assert EVIDENCE_KEY not in judge_missing.text + caplog.text


@pytest.mark.asyncio
async def test_neither_key_leaks_in_claim_failure_path(groq, monkeypatch, caplog):
    monkeypatch.setenv("GROQ_API_KEY", MAIN_KEY)
    monkeypatch.setenv("GROQ_EVIDENCE_API_KEY", EVIDENCE_KEY)

    replies, _ = groq
    replies.append(httpx.Response(401, text="claim denied"))
    claim_denied = await post_text("Delhi is the capital of India.")
    assert claim_denied.status_code == 503
    assert MAIN_KEY not in claim_denied.text + caplog.text
    assert EVIDENCE_KEY not in claim_denied.text + caplog.text
