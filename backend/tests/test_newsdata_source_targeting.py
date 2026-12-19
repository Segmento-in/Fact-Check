"""Source-targeted discovery via public HTTP; external services mocked only."""
import httpx
import pytest
from uuid import uuid4

from test_claim_storage import get, post, seed_v2_claim
from test_evidence_query_planner import planner
from test_evidence_query_quality import plan_for
from test_evidence_search import saved_text, search
from test_evidence_passages import retrieval_http, saved_claim, evidence


GROUPS = [
    ["apnews.com", "reuters.com", "fec.gov", "nist.gov", "arxiv.org"],
    ["github.com", "arstechnica.com", "factcheck.org", "timesofindia.indiatimes.com", "hindustantimes.com"],
]


@pytest.mark.asyncio
async def test_newsdata_targets_all_approved_sources_without_spending_more_requests(planner):
    text = "Riverford opened a bridge in 2024."
    request = await saved_text(planner, text)
    planner["plan"] = plan_for(text, [["Riverford", "bridge", "2024"], ["Riverford", "bridge"]])

    def reply(request):
        targeted = "hindustantimes.com" in request.url.params.get("source_url", "").split(",")
        url = "https://www.hindustantimes.com/india-news/bridge" if targeted else "https://outside.example/bridge"
        return httpx.Response(200, json={"status": "success", "total_results": 1,
            "results": [{"url": url, "title": "Riverford bridge report"}]})

    planner["newsdata_reply"] = reply
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "candidates_found"
    assert data["candidates"] == [{"url": "https://www.hindustantimes.com/india-news/bridge",
        "title": "Riverford bridge report", "source_domain": "hindustantimes.com", "query_indexes": [0]}]
    assert data["queries"] == ['"Riverford" AND "bridge"']
    assert [call.url.params["source_url"].split(",") for call in planner["newsdata_calls"]] == GROUPS
    assert [call.url.params["q"] for call in planner["newsdata_calls"]] == ['"Riverford" AND "bridge"'] * 2
    assert [item["source_domains"] for item in data["diagnostics"]] == GROUPS
    assert [item["query_index"] for item in data["diagnostics"]] == [0, 0]
    assert len(planner["plans"]) == 1 and len(planner["newsdata_calls"]) == 2
    assert data["claim"]["claim_text"] == text


@pytest.mark.asyncio
@pytest.mark.parametrize("strategy,expected", [
    ("llm", '"Riverford" AND "bridge"'),
    ("deterministic", '"Riverford" AND "bridge" AND "opened"'),
])
async def test_one_query_and_deterministic_plans_cover_both_groups_without_fallback(planner, strategy, expected):
    text = "Riverford bridge opened."
    request = await saved_text(planner, text)
    planner["plan"] = plan_for(text, [["Riverford", "bridge"]])
    response = await search({**request, "provider": "newsdata", "query_strategy": strategy})
    assert response.status_code == 200
    assert response.json()["queries"] == [expected]
    assert [call.url.params["q"] for call in planner["newsdata_calls"]] == [expected, expected]
    assert [call.url.params["source_url"].split(",") for call in planner["newsdata_calls"]] == GROUPS
    assert all(call.url.params["size"] == "10" and "page" not in call.url.params for call in planner["newsdata_calls"])
    assert len(planner["plans"]) == (1 if strategy == "llm" else 0)
    assert not planner["searches"] and not planner["wiki_calls"]


@pytest.mark.asyncio
async def test_provider_source_filter_never_replaces_local_url_title_checks_and_dedup(planner):
    text = "Riverford bridge opened."
    request = await saved_text(planner, text)
    planner["plan"] = plan_for(text, [["Riverford", "bridge"]])
    planner["newsdata_reply"] = lambda _: httpx.Response(200, json={"status": "success", "total_results": 8,
        "results": [
            {"url": "https://apnews.com/article/bridge", "title": "One"},
            {"url": "https://www.hindustantimes.com/india-news/bridge", "title": "Two"},
            {"url": "https://apnews.com/article/bridge#copy", "title": "Duplicate"},
            {"url": "https://apnews.com.evil.example/article/bridge", "title": "Lookalike"},
            {"url": "http://hindustantimes.com/india-news/bridge", "title": "HTTP"},
            {"url": "https://economictimes.indiatimes.com/bridge", "title": "Sibling"},
            {"url": "https://reuters.com/world/bridge", "title": None},
            {"url": "https://nist.gov/news-events/bridge", "title": " "},
        ]})
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    data = response.json()
    assert response.status_code == 200
    assert [item["url"] for item in data["candidates"]] == [
        "https://apnews.com/article/bridge", "https://www.hindustantimes.com/india-news/bridge"]
    assert all(item["query_indexes"] == [0] for item in data["candidates"])
    assert [(d["urls_examined"], d["filtered_urls"], d["duplicate_urls"], d["retained_urls"])
            for d in data["diagnostics"]] == [(8, 5, 1, 2), (8, 5, 3, 0)]


@pytest.mark.asyncio
async def test_saved_warning_gate_and_exact_retry_remain_unchanged_with_source_batches(planner):
    text = "Riverford bridge opened."
    saved = seed_v2_claim(planner["database"], text, claims=[{
        "claim_text": text, "original_sentence": text, "place_in_content": 0,
        "previous_sentence": "", "start": 0, "end": len(text),
        "sentence_start": 0, "sentence_end": len(text), "sensitive_domain": "safety",
        "needs_review": True, "review_reasons": ["context_restored", "unclassified_text"],
        "proposal_spans": [{"quote": "bridge", "start": 10, "end": 16, "kind": "claim", "sensitive_domain": "safety"}],
    }])
    claim = saved["claims"][0]
    assert claim["needs_review"] is True
    planner["plan"] = plan_for(text, [["Riverford", "bridge"]])
    request = {"content_id": saved["content_id"], "claim_id": claim["id"], "provider": "newsdata", "query_strategy": "llm"}
    blocked = await search(request)
    assert blocked.status_code == 409 and not planner["plans"] and not planner["newsdata_calls"]
    response = await search({**request, "acknowledge_review_warnings": True})
    assert response.status_code == 200 and response.json()["claim"] == claim
    assert response.json()["review_warnings_acknowledged"] is True
    assert [d["source_domains"] for d in response.json()["diagnostics"]] == GROUPS
    retrieved = await get(saved["content_id"])
    replay = await post(text, saved["key"])
    assert retrieved.status_code == replay.status_code == 200
    assert retrieved.json()["claims"] == saved["claims"] and replay.json()["claims"] == saved["claims"]
    assert len(planner["plans"]) == 1 and len(planner["newsdata_calls"]) == 2


@pytest.mark.asyncio
async def test_caller_cannot_add_a_source_domain_to_the_policy(planner):
    request = await saved_text(planner, "Riverford bridge opened.")
    response = await search({**request, "provider": "newsdata", "source_domains": ["outside.example"]})
    assert response.status_code == 422
    assert not planner["plans"] and not planner["newsdata_calls"]


@pytest.mark.asyncio
async def test_retrieval_carries_source_scope_through_origin_exclusion_and_exact_passages(retrieval_http):
    ids, claim = await saved_claim(retrieval_http)
    origin = "https://apnews.com/article/original"
    publisher = "https://www.hindustantimes.com/india-news/fixture"

    def reply(request):
        url = publisher if "hindustantimes.com" in request.url.params["source_url"].split(",") else origin
        return httpx.Response(200, json={"status": "success", "total_results": 1,
            "results": [{"url": url, "title": "Offline source report"}]})

    retrieval_http["newsdata_reply"] = reply
    response = await evidence("retrieve", {**ids, "provider": "newsdata", "origin_url": origin})
    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "passages_found" and data["claim"] == claim
    assert [d["source_domains"] for d in data["discovery"]["diagnostics"]] == GROUPS
    assert data["discovery"]["queries"] == ['"Delhi" AND "India"']
    assert [p["url"] for p in data["excluded_pages"]] == [origin]
    assert data["attempted_pages"] == len(data["pages"]) == len(retrieval_http["pages"]) == 1
    assert data["pages"][0]["final_url"] == publisher
    assert 1 <= len(data["passages"]) <= 3
    for passage in data["passages"]:
        page = data["pages"][passage["page_index"]]
        assert page["text"][passage["start"]:passage["end"]] == passage["text"]
    assert not retrieval_http["searches"] and not retrieval_http["plans"]
    assert len(retrieval_http["newsdata_calls"]) == 2
    assert (await get(ids["content_id"])).json()["claims"] == [claim]
