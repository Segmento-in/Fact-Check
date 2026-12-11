"""Evidence discovery through the public API; external HTTP boundaries only."""
import httpx
import pytest

from test_evidence_query_planner import planner
from test_evidence_query_quality import WEDDING_CLAIM, plan_for
from test_evidence_search import saved_text, search


@pytest.mark.asyncio
async def test_observed_generic_context_is_rejected_even_with_specific_names(planner):
    request = await saved_text(planner, WEDDING_CLAIM)
    planner["plan"] = plan_for(WEDDING_CLAIM, [
        ["Shamsher’s sons", "arranged around", "Babbar’s daughters", "Mehtab and Faiz"],
        ["Shamsher’s sons", "arranged around"],
    ])
    response = await search({**request, "query_strategy": "llm"})
    assert response.status_code == 502 and response.json()["reason"] == "planner_weak_query"
    assert response.json()["claim"]["claim_text"] == WEDDING_CLAIM
    assert planner["searches"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("url,domain", [
    ("https://timesofindia.indiatimes.com/city/meerut/fixture/articleshow/136278678.cms", "timesofindia.indiatimes.com"),
    ("https://www.hindustantimes.com/trending/fixture-101796021981629.html", "hindustantimes.com"),
])
async def test_user_approved_regional_publishers_are_eligible_candidate_pages(planner, url, domain):
    request = await saved_text(planner, WEDDING_CLAIM)
    planner["search_reply"] = lambda _: httpx.Response(200, json={"status": "ok", "totalResults": 1,
        "articles": [{"url": url, "title": "Offline publisher fixture"}]})
    response = await search(request)
    assert response.status_code == 200 and response.json()["outcome"] == "candidates_found"
    assert response.json()["candidates"] == [{"url": url, "source_domain": domain,
        "title": "Offline publisher fixture", "query_indexes": [0, 1]}]
    assert domain in planner["searches"][0].url.params["domains"].split(",")
    assert not {"evidence", "verdict", "confidence"}.intersection(response.json())


@pytest.mark.asyncio
async def test_newsdata_searches_with_existing_key_and_keeps_only_approved_original_urls(planner):
    request = await saved_text(planner, WEDDING_CLAIM)
    planner["plan"] = plan_for(WEDDING_CLAIM, [["Mehtab", "weddings", "Faiz"], ["Mehtab", "weddings"]])
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "newsdata" and body["outcome"] == "candidates_found"
    assert body["queries"] == ['"Mehtab" AND "weddings"']
    assert body["candidates"] == [{"url": "https://timesofindia.indiatimes.com/city/meerut/fixture",
        "title": "Offline regional page", "source_domain": "timesofindia.indiatimes.com", "query_indexes": [0]}]
    assert body["diagnostics"] == [
        {"query_index": 0, "provider_matches": 2, "discovery_pages_examined": 0, "urls_examined": 2,
         "filtered_urls": 1, "duplicate_urls": 0, "retained_urls": 1,
         "source_domains": ["apnews.com", "reuters.com", "fec.gov", "nist.gov", "arxiv.org"]},
        {"query_index": 0, "provider_matches": 2, "discovery_pages_examined": 0, "urls_examined": 2,
         "filtered_urls": 1, "duplicate_urls": 1, "retained_urls": 0,
         "source_domains": ["github.com", "arstechnica.com", "factcheck.org", "timesofindia.indiatimes.com", "hindustantimes.com"]},
    ]
    assert len(planner["plans"]) == 1 and len(planner["newsdata_calls"]) == 2
    assert planner["searches"] == []
    assert [call.url.params["q"] for call in planner["newsdata_calls"]] == body["queries"] * 2
    assert all(call.url.params["size"] == "10" and "page" not in call.url.params
        and "country" not in call.url.params and "source_url" in call.url.params for call in planner["newsdata_calls"])


@pytest.mark.asyncio
@pytest.mark.parametrize("strategy", ["deterministic", "llm"])
async def test_newsdata_overlong_query_is_rejected_intact_before_search(planner, strategy):
    text = "A" * 55 + " " + "B" * 55 + "."
    request = await saved_text(planner, text)
    planner["plan"] = plan_for(text, [["A" * 55, "B" * 55]])
    response = await search({**request, "provider": "newsdata", "query_strategy": strategy})
    assert response.status_code == 422 and response.json()["reason"] == "query_too_long"
    assert planner["newsdata_calls"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("provider,delay", [("newsapi", "24"), ("newsdata", "12")])
async def test_success_explains_free_plan_freshness_without_claiming_evidence_is_absent(planner, provider, delay):
    request = await saved_text(planner, "NIST released 3 standards in 2024.")
    response = await search({**request, "provider": provider, "query_strategy": "llm"})
    assert response.status_code == 200
    note = response.json()["coverage_note"]
    assert delay in note and "free" in note.casefold()
    assert "not proof" in note.casefold()


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [
    {"status": "success", "total_results": True, "results": []},
    {"status": "success", "total_results": 0, "results": [{"url": "https://apnews.com/page", "title": "Fixture"}]},
    {"status": "success", "total_results": 0},
    {"status": "success", "totalResults": 0, "results": []},
    {"status": "success", "total_results": 1, "results": [None]},
    {"status": "success", "total_results": 11, "results": [{"url": "https://apnews.com/page", "title": "Fixture"}] * 11},
])
async def test_malformed_newsdata_v2_reply_is_not_a_successful_empty_result(planner, payload):
    request = await saved_text(planner, "NIST released 3 standards in 2024.")
    planner["newsdata_reply"] = lambda _: httpx.Response(200, json=payload)
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    assert response.status_code == 502 and response.json()["reason"] == "provider_invalid_response"
    assert response.json()["status"] == "could_not_finish" and response.json()["candidates"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("case,code,reason", [
    ("rate", 503, "provider_rate_limited"), ("denied", 503, "provider_denied"),
    ("timeout", 504, "provider_timeout"), ("connect", 503, "provider_unavailable"),
    ("redirect", 503, "provider_unavailable"), ("error_body", 503, "provider_rate_limited"),
    ("too_large", 502, "provider_invalid_response"),
])
async def test_newsdata_failures_do_not_leak_query_authentication_or_private_body(planner, case, code, reason, caplog):
    request = await saved_text(planner, "NIST released 3 standards in 2024.")
    replies = {
        "rate": httpx.Response(429, json={"message": "private upstream detail"}),
        "denied": httpx.Response(401, json={"message": "private upstream detail"}),
        "timeout": httpx.ReadTimeout("private upstream detail"),
        "connect": httpx.ConnectError("private upstream detail"),
        "redirect": httpx.Response(302, headers={"Location": "https://outside.example/steal-key"}),
        "error_body": httpx.Response(200, json={"status": "error", "code": "RateLimitExceeded", "message": "private upstream detail"}),
        "too_large": httpx.Response(200, content=b" " * 524289),
    }
    planner["newsdata_reply"] = lambda _: replies[case]
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    assert response.status_code == code and response.json()["reason"] == reason
    assert response.json()["candidates"] == [] and response.json()["outcome"] is None
    assert len(planner["newsdata_calls"]) == 1
    assert "offline-newsdata-key" not in response.text + caplog.text
    assert "private upstream detail" not in response.text + caplog.text


@pytest.mark.asyncio
async def test_newsdata_second_source_batch_failure_discards_partial_candidates(planner):
    request = await saved_text(planner, WEDDING_CLAIM)
    planner["plan"] = plan_for(WEDDING_CLAIM, [["Mehtab", "weddings", "Faiz"], ["Mehtab", "weddings"]])

    def reply(_):
        if len(planner["newsdata_calls"]) == 1:
            return httpx.Response(200, json={"status": "success", "total_results": 1,
                "results": [{"url": "https://www.hindustantimes.com/trending/fixture", "title": "Fixture"}]})
        return httpx.Response(503)

    planner["newsdata_reply"] = reply
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    assert response.status_code == 503 and response.json()["reason"] == "provider_unavailable"
    assert response.json()["candidates"] == [] and response.json()["diagnostics"] == []


@pytest.mark.asyncio
async def test_missing_newsdata_key_stops_before_planning_or_search(planner, monkeypatch):
    request = await saved_text(planner, WEDDING_CLAIM)
    monkeypatch.setenv("NEWSDATA_API_KEY", "")
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    assert response.status_code == 503 and response.json()["reason"] == "provider_not_configured"
    assert planner["plans"] == [] and planner["newsdata_calls"] == []


@pytest.mark.asyncio
async def test_empty_newsdata_is_honest_and_does_not_fall_back_to_another_provider(planner):
    request = await saved_text(planner, "NIST released 3 standards in 2024.")
    planner["newsdata_reply"] = lambda _: httpx.Response(200, json={"status": "success", "total_results": 0, "results": []})
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    assert response.status_code == 200 and response.json()["outcome"] == "no_candidates"
    assert response.json()["diagnostics"][0]["provider_matches"] == 0
    assert response.json()["candidates"] == [] and planner["searches"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("url", ["https://timesofindia.indiatimes.com.evil.example/page",
    "https://economictimes.indiatimes.com/page", "https://indiatimes.com/page",
    "https://hindustantimes.com.evil.example/page", "http://hindustantimes.com/page"])
async def test_regional_approval_does_not_approve_parent_sibling_lookalike_or_plain_http(planner, url):
    request = await saved_text(planner, "NIST released 3 standards in 2024.")
    planner["newsdata_reply"] = lambda _: httpx.Response(200, json={"status": "success", "total_results": 1,
        "results": [{"url": url, "title": "Rejected fixture"}]})
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    assert response.status_code == 200 and response.json()["candidates"] == []
    assert response.json()["diagnostics"][0]["filtered_urls"] == 1
