"""HTTP-level tests for separate Groq keys between Claim Extraction and Evidence steps."""
import httpx
import pytest

from test_claim_extraction import groq, post_text
from test_evidence_capture import PAGE_URL
from test_evidence_classification import judge_http, saved_claim, evidence
from test_evidence_passages import retrieval_http
from test_evidence_query_planner import planner, saved_text
from test_evidence_search import search

MAIN_KEY = "fake-main-groq-key"
EVIDENCE_KEY = "fake-evidence-groq-key"


@pytest.fixture
def groq_keys_http(judge_http, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", MAIN_KEY)
    monkeypatch.setenv("GROQ_EVIDENCE_API_KEY", "")
    judge_http["plan"] = {"queries": [{"anchors": ["Delhi", "India"]}]}
    judge_http["claims"] = []
    database = judge_http["database"]
    original_handle = database.handle

    async def capture_claims(request):
        if request.url.host == "api.groq.com":
            judge_http["claims"].append(request)
        return await original_handle(request)

    database.handle = capture_claims
    return judge_http


@pytest.mark.asyncio
async def test_evidence_key_set_is_used_by_planner_and_judge_not_main_key(groq_keys_http, monkeypatch):
    monkeypatch.setenv("GROQ_EVIDENCE_API_KEY", EVIDENCE_KEY)
    ids, _ = await saved_claim(groq_keys_http)

    plan_res = await search({**ids, "provider": "newsapi", "query_strategy": "llm"})
    judge_res = await evidence("classify", {**ids, "url": PAGE_URL})

    assert plan_res.status_code == 200
    assert judge_res.status_code == 200
    assert len(groq_keys_http["plans"]) == 1
    assert len(groq_keys_http["judges"]) == 1
    assert groq_keys_http["plans"][0].headers["Authorization"] == f"Bearer {EVIDENCE_KEY}"
    assert groq_keys_http["judges"][0].headers["Authorization"] == f"Bearer {EVIDENCE_KEY}"
    assert MAIN_KEY not in groq_keys_http["plans"][0].headers["Authorization"]
    assert MAIN_KEY not in groq_keys_http["judges"][0].headers["Authorization"]


@pytest.mark.asyncio
async def test_evidence_key_set_keeps_main_key_for_claim_extraction(groq_keys_http, monkeypatch):
    monkeypatch.setenv("GROQ_EVIDENCE_API_KEY", EVIDENCE_KEY)

    await saved_claim(groq_keys_http)

    assert len(groq_keys_http["claims"]) == 1
    auth = groq_keys_http["claims"][0].headers["Authorization"]
    assert auth == f"Bearer {MAIN_KEY}"
    assert EVIDENCE_KEY not in auth


@pytest.mark.asyncio
async def test_evidence_key_unset_falls_back_to_main_key_for_planner_and_judge(groq_keys_http, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GROQ_EVIDENCE_API_KEY", raising=False)
    ids, _ = await saved_claim(groq_keys_http)

    plan_res = await search({**ids, "provider": "newsapi", "query_strategy": "llm"})
    judge_res = await evidence("classify", {**ids, "url": PAGE_URL})

    assert plan_res.status_code == 200
    assert judge_res.status_code == 200
    assert groq_keys_http["plans"][0].headers["Authorization"] == f"Bearer {MAIN_KEY}"
    assert groq_keys_http["judges"][0].headers["Authorization"] == f"Bearer {MAIN_KEY}"


@pytest.mark.asyncio
@pytest.mark.parametrize("blank_value", ["", "   ", "\t\n"])
async def test_evidence_key_blank_or_whitespace_falls_back_to_main_key(groq_keys_http, monkeypatch, blank_value):
    monkeypatch.setenv("GROQ_EVIDENCE_API_KEY", blank_value)
    ids, _ = await saved_claim(groq_keys_http)

    plan_res = await search({**ids, "provider": "newsapi", "query_strategy": "llm"})
    judge_res = await evidence("classify", {**ids, "url": PAGE_URL})

    assert plan_res.status_code == 200
    assert judge_res.status_code == 200
    assert groq_keys_http["plans"][0].headers["Authorization"] == f"Bearer {MAIN_KEY}"
    assert groq_keys_http["judges"][0].headers["Authorization"] == f"Bearer {MAIN_KEY}"


@pytest.mark.asyncio
async def test_both_keys_unset_return_not_configured_503(groq_keys_http, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    ids, _ = await saved_claim(groq_keys_http)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_EVIDENCE_API_KEY", raising=False)

    plan_res = await search({**ids, "provider": "newsapi", "query_strategy": "llm"})
    judge_res = await evidence("classify", {**ids, "url": PAGE_URL})

    assert plan_res.status_code == 503
    assert plan_res.json()["reason"] == "planner_not_configured"
    assert judge_res.status_code == 503
    assert judge_res.json()["reason"] == "judge_not_configured"
    assert groq_keys_http["plans"] == []
    assert groq_keys_http.get("judges", []) == []


@pytest.mark.asyncio
async def test_neither_key_leaks_in_judge_or_not_configured_failure_paths(groq_keys_http, monkeypatch, caplog):
    monkeypatch.setenv("GROQ_EVIDENCE_API_KEY", EVIDENCE_KEY)
    ids, _ = await saved_claim(groq_keys_http)

    groq_keys_http["judge_reply"] = lambda request: httpx.Response(401, text="upstream denied")
    judge_denied = await evidence("classify", {**ids, "url": PAGE_URL})
    assert judge_denied.status_code == 503
    assert judge_denied.json()["reason"] == "judge_denied"
    assert MAIN_KEY not in judge_denied.text + caplog.text
    assert EVIDENCE_KEY not in judge_denied.text + caplog.text

    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("GROQ_EVIDENCE_API_KEY", "")
    plan_missing = await search({**ids, "provider": "newsapi", "query_strategy": "llm"})
    judge_missing = await evidence("classify", {**ids, "url": PAGE_URL})
    assert plan_missing.status_code == 503
    assert judge_missing.status_code == 503
    assert MAIN_KEY not in plan_missing.text + judge_missing.text + caplog.text
    assert EVIDENCE_KEY not in plan_missing.text + judge_missing.text + caplog.text


@pytest.mark.asyncio
async def test_neither_key_leaks_in_planner_failure_path(planner, monkeypatch, caplog):
    monkeypatch.setenv("GROQ_API_KEY", MAIN_KEY)
    monkeypatch.setenv("GROQ_EVIDENCE_API_KEY", EVIDENCE_KEY)

    request = await saved_text(planner, "NIST released 3 standards in 2024.")
    planner["reply"] = lambda req: httpx.Response(401, text="planner denied")
    plan_denied = await search({**request, "query_strategy": "llm"})
    assert plan_denied.status_code == 503
    assert plan_denied.json()["reason"] == "planner_denied"
    assert MAIN_KEY not in plan_denied.text + caplog.text
    assert EVIDENCE_KEY not in plan_denied.text + caplog.text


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
