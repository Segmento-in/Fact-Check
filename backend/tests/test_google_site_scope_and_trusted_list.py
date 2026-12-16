"""Google News site scope, unquoted fallback, 5-link cap, and expanded trusted list."""
import json
from urllib.parse import parse_qs

import httpx
import pytest

from app.trusted_sources import TRUSTED_SOURCES
from test_evidence_passages import evidence, retrieval_http, saved_claim
from test_evidence_query_planner import planner
from test_evidence_query_quality import WEDDING_CLAIM, plan_for
from test_evidence_search import saved_text, search
from test_google_evidence import PUBLISHER_URL, google, google_reply, resolution_reply, rss_items


ORIGINAL_TEN_DOMAINS = [
    "apnews.com", "reuters.com", "fec.gov", "nist.gov", "arxiv.org",
    "github.com", "arstechnica.com", "factcheck.org",
    "timesofindia.indiatimes.com", "hindustantimes.com",
]


@pytest.mark.asyncio
async def test_google_site_scope_off_keeps_exact_legacy_query(google, monkeypatch):
    monkeypatch.setenv("GOOGLE_NEWS_SITE_SCOPE", "false")
    text = "Riverford bridge opened in 2024."
    request = await saved_text(google, text)
    google["plan"] = plan_for(text, [["Riverford", "bridge"]])

    response = await search({**request, "provider": "google_news", "query_strategy": "llm"})

    assert response.status_code == 200
    assert response.json()["queries"] == ['"Riverford" "bridge"']
    assert google["google_calls"][0].url.params["q"] == '"Riverford" "bridge"'


@pytest.mark.asyncio
async def test_google_site_scope_on_appends_clause_from_trusted_sources(google, monkeypatch):
    monkeypatch.setenv("GOOGLE_NEWS_SITE_SCOPE", "true")
    text = "Riverford bridge opened in 2024."
    request = await saved_text(google, text)
    google["plan"] = plan_for(text, [["Riverford", "bridge"]])

    response = await search({**request, "provider": "google_news", "query_strategy": "llm"})

    assert response.status_code == 200
    expected_clause = "(" + " OR ".join(f"site:{source.domain}" for source in TRUSTED_SOURCES) + ")"
    expected_q = f'"Riverford" "bridge" {expected_clause}'
    assert response.json()["queries"] == [expected_q]
    assert google["google_calls"][0].url.params["q"] == expected_q
    assert len(google["plans"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("site_scope", [False, True])
async def test_google_fallback_fires_only_when_first_query_keeps_zero_candidates(google, monkeypatch, site_scope):
    monkeypatch.setenv("GOOGLE_NEWS_SITE_SCOPE", "true" if site_scope else "false")
    text = "Riverford bridge opened in 2024."
    request = await saved_text(google, text)
    google["plan"] = plan_for(text, [["Riverford", "bridge"]])
    rss_queries = []

    def reply(req):
        if req.url.path == "/rss/search":
            rss_queries.append(req.url.params["q"])
            if len(rss_queries) == 1:
                return httpx.Response(200, text="<rss><channel></channel></rss>")
            return httpx.Response(200, content=rss_items(1))
        return google_reply(req)

    google["google_reply"] = reply

    response = await search({**request, "provider": "google_news", "query_strategy": "llm"})

    assert response.status_code == 200
    data = response.json()
    expected_clause = " (" + " OR ".join(f"site:{source.domain}" for source in TRUSTED_SOURCES) + ")" if site_scope else ""
    assert data["queries"] == [f'"Riverford" "bridge"{expected_clause}', f"Riverford bridge{expected_clause}"]
    assert rss_queries == data["queries"]
    assert '"' not in data["queries"][1]
    assert [d["query_index"] for d in data["diagnostics"]] == [0, 1]
    assert data["candidates"][0]["query_indexes"] == [1]
    assert len(google["plans"]) == 1


@pytest.mark.asyncio
async def test_google_fallback_does_not_fire_when_first_query_keeps_candidate(google, monkeypatch):
    monkeypatch.setenv("GOOGLE_NEWS_SITE_SCOPE", "true")
    text = "Riverford bridge opened in 2024."
    request = await saved_text(google, text)
    google["plan"] = plan_for(text, [["Riverford", "bridge"]])

    response = await search({**request, "provider": "google_news", "query_strategy": "llm"})

    assert response.status_code == 200
    data = response.json()
    assert len(data["queries"]) == 1
    assert len(data["diagnostics"]) == 1
    assert sum(1 for req in google["google_calls"] if req.url.path == "/rss/search") == 1


@pytest.mark.asyncio
async def test_retrieve_google_fallback_uses_at_most_two_search_calls(retrieval_http, monkeypatch):
    monkeypatch.setenv("GOOGLE_NEWS_SITE_SCOPE", "true")
    ids, claim = await saved_claim(retrieval_http)
    retrieval_http["plan"] = plan_for(claim["claim_text"], [["Delhi", "India"]])
    rss_calls = 0

    def reply(req):
        nonlocal rss_calls
        if req.url.path == "/rss/search":
            rss_calls += 1
            if rss_calls == 1:
                return httpx.Response(200, text="<rss><channel></channel></rss>")
            return httpx.Response(200, content=rss_items(1))
        return google_reply(req)

    retrieval_http["google_reply"] = reply
    response = await evidence("retrieve", {**ids, "provider": "google_news", "query_strategy": "llm"})

    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "passages_found"
    assert rss_calls == 2
    assert len(data["discovery"]["queries"]) == 2
    assert [d["query_index"] for d in data["discovery"]["diagnostics"]] == [0, 1]
    assert data["passages"]
    assert len(retrieval_http["plans"]) == 1


@pytest.mark.asyncio
async def test_google_resolves_five_of_seven_trusted_wrapper_links(google):
    request = await saved_text(google, "Riverford bridge opened.")
    urls = [f"https://www.hindustantimes.com/india-news/story-{i}" for i in range(5)]

    def reply(req):
        if req.url.path == "/rss/search":
            return httpx.Response(200, content=rss_items(7))
        if req.method == "POST":
            envelopes = json.loads(parse_qs(req.content.decode())["f.req"][0])[0]
            assert len(envelopes) == 5
            return resolution_reply(req, urls)
        return google_reply(req)

    google["google_reply"] = reply
    response = await search({**request, "provider": "google_news"})

    assert response.status_code == 200
    data = response.json()
    assert data["diagnostics"][0]["discovery_pages_examined"] == 5
    assert len(data["candidates"]) == 5
    assert [req.method for req in google["google_calls"]] == ["GET"] * 6 + ["POST"]


@pytest.mark.asyncio
async def test_fifth_failing_google_link_page_reports_valid_provider_issue(google):
    request = await saved_text(google, "Riverford bridge opened.")
    link_calls = 0

    def reply(req):
        nonlocal link_calls
        if req.url.path == "/rss/search":
            return httpx.Response(200, content=rss_items(5))
        if req.url.path.startswith("/rss/articles/"):
            link_calls += 1
            if link_calls == 5:
                return httpx.Response(503, content=b"private upstream error")
        return google_reply(req)

    google["google_reply"] = reply
    response = await search({**request, "provider": "google_news"})

    assert response.status_code == 503
    data = response.json()
    assert data["reason"] == "provider_unavailable"
    assert data["provider_issue"] == {
        "provider": "google_news",
        "stage": "link_page",
        "request_index": 5,
        "http_status": 503,
        "failure_kind": "http_error",
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("url,domain", [
    ("https://www.bbc.com/news/articles/sample-1", "bbc.com"),
    ("https://www.bbc.co.uk/news/uk-12345", "bbc.co.uk"),
    ("https://www.thehindu.com/news/national/sample.ece", "thehindu.com"),
])
async def test_bbc_and_the_hindu_urls_are_accepted_as_candidates(google, url, domain):
    request = await saved_text(google, "Riverford bridge opened.")
    xml = (
        '<rss><channel><item><title>Trusted story</title>'
        '<link>https://news.google.com/rss/articles/ARTICLE_NEW</link>'
        f'<source url="https://{domain}">Pub</source></item></channel></rss>'
    )
    google["google_reply"] = lambda req: (
        httpx.Response(200, text=xml) if req.url.path == "/rss/search"
        else resolution_reply(req, [url]) if req.method == "POST"
        else google_reply(req)
    )

    response = await search({**request, "provider": "google_news"})

    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "candidates_found"
    assert data["candidates"][0]["url"] == url
    assert data["candidates"][0]["source_domain"] == domain


@pytest.mark.asyncio
@pytest.mark.parametrize("url", [
    "https://bbc.com.evil.com/news/sample",
    "https://thehindu.com.evil.com/news/sample",
    "https://outside.example/news/sample",
    "http://www.bbc.com/news/sample",
])
async def test_lookalike_and_untrusted_urls_are_filtered_even_with_site_scope_on(google, monkeypatch, url):
    monkeypatch.setenv("GOOGLE_NEWS_SITE_SCOPE", "true")
    request = await saved_text(google, "Riverford bridge opened.")
    xml = (
        '<rss><channel><item><title>Untrusted story</title>'
        f'<link>{url}</link>'
        '<source url="https://outside.example">Outside</source></item></channel></rss>'
    )
    google["google_reply"] = lambda _: httpx.Response(200, text=xml)

    response = await search({**request, "provider": "google_news"})

    assert response.status_code == 200
    assert response.json()["outcome"] == "no_candidates"
    assert response.json()["candidates"] == []


@pytest.mark.asyncio
async def test_newsapi_and_newsdata_requests_remain_identical_to_original_ten_domains(planner):
    assert len(TRUSTED_SOURCES) > 10
    request = await saved_text(planner, WEDDING_CLAIM)
    planner["plan"] = plan_for(WEDDING_CLAIM, [["Mehtab", "weddings", "Faiz"], ["Mehtab", "weddings"]])

    newsapi_res = await search({**request, "provider": "newsapi", "query_strategy": "llm"})
    newsdata_res = await search({**request, "provider": "newsdata", "query_strategy": "llm"})

    assert newsapi_res.status_code == 200
    assert planner["searches"][0].url.params["domains"] == ",".join(ORIGINAL_TEN_DOMAINS)
    assert newsdata_res.status_code == 200
    assert [call.url.params["source_url"].split(",") for call in planner["newsdata_calls"]] == [
        ORIGINAL_TEN_DOMAINS[:5],
        ORIGINAL_TEN_DOMAINS[5:],
    ]

