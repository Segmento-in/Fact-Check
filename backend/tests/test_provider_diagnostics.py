"""Safe provider failure facts through public HTTP, never raw upstream details."""
import httpx
import pytest

from test_evidence_query_planner import planner
from test_evidence_query_quality import plan_for
from test_evidence_search import saved_text, search
from test_evidence_passages import retrieval_http, saved_claim, evidence
from test_claim_storage import get


@pytest.mark.asyncio
async def test_newsdata_rejection_reports_upstream_status_and_failed_scope_without_private_body(planner, caplog):
    request = await saved_text(planner, "Riverford bridge opened.")
    planner["plan"] = plan_for("Riverford bridge opened.", [["Riverford", "bridge"]])
    planner["newsdata_reply"] = lambda _: httpx.Response(400, json={
        "status": "error", "message": "private upstream detail offline-newsdata-key", "code": "arbitrary-private-code"})
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    assert response.status_code == 503
    data = response.json()
    assert data["reason"] == "provider_unavailable"
    assert data.get("provider_issue") == {
        "provider": "newsdata", "request_index": 0, "http_status": 400, "failure_kind": "http_error",
        "source_domains": ["apnews.com", "reuters.com", "fec.gov", "nist.gov", "arxiv.org"],
    }
    assert data["queries"] == data["candidates"] == data["diagnostics"] == []
    assert len(planner["plans"]) == len(planner["newsdata_calls"]) == 1
    assert not planner["searches"]
    for private in ("private upstream detail", "offline-newsdata-key", "arbitrary-private-code"):
        assert private not in response.text + caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize("case,status,reason,upstream,kind", [
    ("rate", 503, "provider_rate_limited", 429, "http_error"),
    ("denied", 503, "provider_denied", 403, "http_error"),
    ("server", 503, "provider_unavailable", 503, "http_error"),
    ("redirect", 503, "provider_unavailable", 302, "http_error"),
    ("timeout", 504, "provider_timeout", None, "timeout"),
    ("connect", 503, "provider_unavailable", None, "transport_error"),
    ("error_body", 503, "provider_unavailable", 200, "error_response"),
    ("invalid_json", 502, "provider_invalid_response", None, "invalid_response"),
    ("invalid_schema", 502, "provider_invalid_response", 200, "invalid_response"),
])
async def test_provider_diagnostic_distinguishes_observed_failure_facts_without_retry(planner, case, status, reason, upstream, kind):
    request = await saved_text(planner, "Riverford bridge opened.")
    planner["plan"] = plan_for("Riverford bridge opened.", [["Riverford", "bridge"]])
    replies = {
        "rate": httpx.Response(429), "denied": httpx.Response(403), "server": httpx.Response(503),
        "redirect": httpx.Response(302, headers={"Location": "https://outside.example/private"}),
        "timeout": httpx.ReadTimeout("private timeout"), "connect": httpx.ConnectError("private connection"),
        "error_body": httpx.Response(200, json={"status": "error", "message": "private response"}),
        "invalid_json": httpx.Response(200, content=b"not json"),
        "invalid_schema": httpx.Response(200, json={"status": "success", "total_results": False, "results": []}),
    }
    planner["newsdata_reply"] = lambda _: replies[case]
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    data = response.json()
    assert response.status_code == status and data["reason"] == reason
    assert data["provider_issue"]["http_status"] == upstream
    assert data["provider_issue"]["failure_kind"] == kind
    assert data["provider_issue"]["request_index"] == 0
    assert len(planner["newsdata_calls"]) == len(planner["plans"]) == 1
    assert "private" not in response.text


@pytest.mark.asyncio
async def test_second_batch_failure_reports_second_scope_without_partial_discovery(planner):
    request = await saved_text(planner, "Riverford bridge opened.")
    planner["plan"] = plan_for("Riverford bridge opened.", [["Riverford", "bridge"]])

    def reply(_):
        if len(planner["newsdata_calls"]) == 1:
            return httpx.Response(200, json={"status": "success", "total_results": 1, "results": [
                {"url": "https://apnews.com/article/fixture", "title": "Fixture"}]})
        return httpx.Response(422, content=b"private rejected filter")

    planner["newsdata_reply"] = reply
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    data = response.json()
    assert response.status_code == 503 and data["reason"] == "provider_unavailable"
    assert data["provider_issue"]["request_index"] == 1 and data["provider_issue"]["http_status"] == 422
    assert data["provider_issue"]["source_domains"] == ["github.com", "arstechnica.com", "factcheck.org", "timesofindia.indiatimes.com", "hindustantimes.com"]
    assert data["outcome"] is None and data["candidates"] == data["diagnostics"] == []
    assert len(planner["newsdata_calls"]) == 2


@pytest.mark.asyncio
async def test_retrieval_retains_provider_failure_detail_and_unchanged_saved_claim(retrieval_http):
    ids, claim = await saved_claim(retrieval_http)
    retrieval_http["newsdata_reply"] = lambda _: httpx.Response(400, content=b"private provider detail")
    response = await evidence("retrieve", {**ids, "provider": "newsdata"})
    data = response.json()
    assert response.status_code == 503 and data["reason"] == "provider_unavailable"
    assert data["claim"] == claim and data["attempted_pages"] == 0
    assert data["discovery"]["provider_issue"]["http_status"] == 400
    assert data["discovery"]["provider_issue"]["request_index"] == 0
    assert not retrieval_http["pages"] and not retrieval_http["plans"]
    assert len(retrieval_http["newsdata_calls"]) == 1
    assert (await get(ids["content_id"])).json()["claims"] == [claim]


@pytest.mark.asyncio
async def test_groq_rate_limit_is_not_reported_as_a_newsdata_failure(planner):
    request = await saved_text(planner, "Riverford bridge opened.")
    planner["reply"] = lambda _: httpx.Response(429, content=b"private Groq detail")
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    assert response.status_code == 503 and response.json()["reason"] == "planner_rate_limited"
    assert "provider_issue" not in response.json()
    assert not planner["newsdata_calls"] and len(planner["plans"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("provider", ["newsdata", "newsapi"])
async def test_success_does_not_report_a_provider_issue(planner, provider):
    request = await saved_text(planner, "Riverford bridge opened.")
    planner["plan"] = plan_for("Riverford bridge opened.", [["Riverford", "bridge"]])
    response = await search({**request, "provider": provider, "query_strategy": "llm"})
    assert response.status_code == 200 and "provider_issue" not in response.json()
