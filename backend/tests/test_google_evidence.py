"""Experimental Google discovery through public HTTP; external fixtures only."""
import httpx
import pytest
import json
import asyncio
from urllib.parse import parse_qs

from test_evidence_query_planner import planner
from test_evidence_query_quality import plan_for
from test_evidence_search import saved_text, search
from test_evidence_passages import retrieval_http, saved_claim, evidence
from test_claim_storage import get, post, seed_v2_claim
from uuid import uuid4


RSS_XML = b'''<rss><channel><item><title>Fixture publisher report</title>
<link>https://news.google.com/rss/articles/ARTICLE_A?oc=5</link>
<source url="https://www.hindustantimes.com">HT</source></item></channel></rss>'''
PUBLISHER_URL = "https://www.hindustantimes.com/india-news/fixture"


def google_reply(request):
    assert not {"authorization", "x-api-key", "x-appwrite-key"}.intersection(request.headers)
    if request.url.path == "/rss/search":
        return httpx.Response(200, content=RSS_XML)
    if request.url.path.startswith("/rss/articles/"):
        token = request.url.path.rsplit("/", 1)[1]
        return httpx.Response(200, text=f'<html><c-wiz><div data-n-a-id="{token}" data-n-a-sg="FixtureSig" data-n-a-ts="1700000000"></div></c-wiz></html>')
    assert request.method == "POST" and request.url.path == "/_/DotsSplashUi/data/batchexecute"
    envelopes = json.loads(parse_qs(request.content.decode())["f.req"][0])[0]
    rows = [["wrb.fr", "Fbv4je", json.dumps(["garturlres", PUBLISHER_URL]), None, None, None, envelope[3]]
            for envelope in reversed(envelopes)]
    return httpx.Response(200, text=")]}'\n\n" + json.dumps(rows))


def resolution_reply(request, urls):
    envelopes = json.loads(parse_qs(request.content.decode())["f.req"][0])[0]
    rows = [["wrb.fr", "Fbv4je", json.dumps(["garturlres", urls[int(envelope[3])]]), None, None, None, envelope[3]]
            for envelope in reversed(envelopes)]
    return httpx.Response(200, text=")]}'\n\n" + json.dumps(rows))


def rss_items(count):
    return ('<rss><channel>' + ''.join(f'<item><title>Report {i}</title>'
        f'<link>https://news.google.com/rss/articles/ARTICLE_{i}</link>'
        '<source url="https://www.hindustantimes.com">HT</source></item>' for i in range(count)) + '</channel></rss>').encode()


@pytest.fixture
def google(planner, monkeypatch):
    for key, value in {"GOOGLE_NEWS_LANGUAGE": "en-US", "GOOGLE_NEWS_COUNTRY": "US", "GOOGLE_NEWS_EDITION": "US:en"}.items():
        monkeypatch.setenv(key, value)
    planner["google_reply"] = google_reply
    return planner


@pytest.mark.asyncio
async def test_google_news_can_find_an_approved_publisher_page_for_a_saved_claim(google):
    planner = google
    text = "Riverford bridge opened in 2024."
    request = await saved_text(planner, text)
    planner["plan"] = plan_for(text, [["Riverford", "bridge"]])
    response = await search({**request, "provider": "google_news", "query_strategy": "llm"})
    assert response.status_code == 200
    data = response.json()
    assert data["provider"] == "google_news" and data["outcome"] == "candidates_found"
    assert data["queries"] == ['"Riverford" "bridge"']
    assert data["candidates"][0]["url"] == "https://www.hindustantimes.com/india-news/fixture"
    assert data["claim"]["claim_text"] == text
    assert data["candidates"][0]["discovery_url"].startswith("https://news.google.com/rss/articles/ARTICLE_A?")
    assert len(planner["plans"]) == 1 and len(planner["google_calls"]) == 3
    assert planner["google_calls"][0].url.params["q"] == '"Riverford" "bridge"'
    assert not planner["newsdata_calls"] and not planner["searches"]


@pytest.mark.asyncio
async def test_resolution_matches_request_ids_when_rows_are_reordered(google):
    request = await saved_text(google, "Riverford bridge opened.")
    def reply(req):
        if req.url.path == "/rss/search":
            return httpx.Response(200, content=rss_items(2))
        if req.method == "POST":
            return resolution_reply(req, [PUBLISHER_URL, "https://apnews.com/article/second"])
        return google_reply(req)
    google["google_reply"] = reply
    response = await search({**request, "provider": "google_news"})
    assert response.status_code == 200
    candidates = response.json()["candidates"]
    assert [(item["title"], item["url"]) for item in candidates] == [
        ("Report 0", PUBLISHER_URL), ("Report 1", "https://apnews.com/article/second")]
    assert "/ARTICLE_0?" in candidates[0]["discovery_url"] and "/ARTICLE_1?" in candidates[1]["discovery_url"]
    assert len(google["google_calls"]) == 4 and not google["plans"]


@pytest.mark.asyncio
async def test_google_budget_caps_feed_items_page_reads_and_batch_calls(google):
    request = await saved_text(google, "Riverford bridge opened.")
    google["google_reply"] = lambda req: httpx.Response(200, content=rss_items(50)) if req.url.path == "/rss/search" else google_reply(req)
    response = await search({**request, "provider": "google_news"})
    assert response.status_code == 200
    data = response.json()
    assert len(google["google_calls"]) == 7
    assert [req.method for req in google["google_calls"]] == ["GET"] * 6 + ["POST"]
    assert data["diagnostics"] == [{"query_index": 0, "provider_matches": 50, "discovery_pages_examined": 5,
        "urls_examined": 40, "filtered_urls": 35, "duplicate_urls": 4, "retained_urls": 1}]
    assert len(data["candidates"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("url", [
    "https://news.google.com.evil.example/rss/articles/A", "http://news.google.com/rss/articles/A",
    "https://user@news.google.com/rss/articles/A", "https://news.google.com:8443/rss/articles/A",
    "https://news.google.com/rss/articles/../private", "https://www.hindustantimes.com/",
])
async def test_unsafe_or_homepage_rss_links_are_not_requested_or_used_as_articles(google, url):
    request = await saved_text(google, "Riverford bridge opened.")
    xml = f'<rss><channel><item><title>Untrusted link</title><link>{url}</link><source url="https://www.hindustantimes.com">HT</source></item></channel></rss>'
    google["google_reply"] = lambda _: httpx.Response(200, text=xml)
    response = await search({**request, "provider": "google_news"})
    assert response.status_code == 200 and response.json()["outcome"] == "no_candidates"
    assert len(google["google_calls"]) == 2
    assert all(req.url.path == "/rss/search" for req in google["google_calls"])


@pytest.mark.asyncio
@pytest.mark.parametrize("url", ["https://127.0.0.1/article", "http://hindustantimes.com/article",
    "https://apnews.com.evil.example/article", "https://user:pass@apnews.com/article"])
async def test_resolved_urls_still_require_the_existing_source_fence(google, url):
    request = await saved_text(google, "Riverford bridge opened.")
    google["google_reply"] = lambda req: resolution_reply(req, [url]) if req.method == "POST" else google_reply(req)
    response = await search({**request, "provider": "google_news"})
    assert response.status_code == 200 and response.json()["outcome"] == "no_candidates"
    assert response.json()["diagnostics"][0]["filtered_urls"] == 1
    assert all(req.url.host == "news.google.com" for req in google["google_calls"])


@pytest.mark.asyncio
@pytest.mark.parametrize("mode,stage,upstream,reason", [
    ("rate", "feed", 429, "provider_rate_limited"),
    ("redirect", "link_page", 302, "provider_unavailable"),
    ("challenge", "link_page", 200, "provider_challenged"),
    ("bad_xml", "feed", 200, "provider_invalid_response"),
    ("dtd", "feed", 200, "provider_invalid_response"),
    ("rpc_server", "resolution", 503, "provider_unavailable"),
])
async def test_google_failures_stop_without_retry_fallback_or_fake_empty_result(google, mode, stage, upstream, reason):
    request = await saved_text(google, "Riverford bridge opened.")
    def reply(req):
        if mode == "rate":
            return httpx.Response(429, content=b"private provider detail")
        if mode == "bad_xml":
            return httpx.Response(200, content=b"not XML")
        if mode == "dtd":
            return httpx.Response(200, content=b'<!DOCTYPE rss [<!ENTITY x SYSTEM "file:///nonexistent-fixture">]><rss><channel/></rss>')
        if mode == "redirect" and req.url.path.startswith("/rss/articles/"):
            return httpx.Response(302, headers={"Location": "http://127.0.0.1/private"})
        if mode == "challenge" and req.url.path.startswith("/rss/articles/"):
            return httpx.Response(200, text='<div class="other g-recaptcha marker"></div>')
        if mode == "rpc_server" and req.method == "POST":
            return httpx.Response(503, content=b"private upstream error")
        return google_reply(req)
    google["google_reply"] = reply
    response = await search({**request, "provider": "google_news"})
    data = response.json()
    assert data["status"] == "could_not_finish" and data["outcome"] is None and data["reason"] == reason
    assert data["provider_issue"]["stage"] == stage and data["provider_issue"]["http_status"] == upstream
    assert data["candidates"] == data["queries"] == data["diagnostics"] == []
    assert len(google["google_calls"]) == {"feed": 1, "link_page": 2, "resolution": 3}[stage]
    assert not google["newsdata_calls"] and not google["searches"]
    assert "private" not in response.text and "FixtureSig" not in response.text


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["missing", "duplicate", "unknown", "wrong_payload"])
async def test_rpc_does_not_guess_url_mapping_from_missing_or_invalid_ids(google, mode):
    request = await saved_text(google, "Riverford bridge opened.")
    row = ["wrb.fr", "Fbv4je", json.dumps(["garturlres", PUBLISHER_URL]), None, None, None, "0"]
    rows = [] if mode == "missing" else [row, row] if mode == "duplicate" else [row]
    if mode == "unknown":
        row[-1] = "unexpected"
    if mode == "wrong_payload":
        row[2] = json.dumps(["not-a-resolution", PUBLISHER_URL])
    google["google_reply"] = lambda req: httpx.Response(200, text=")]}'\n\n" + json.dumps(rows)) if req.method == "POST" else google_reply(req)
    response = await search({**request, "provider": "google_news"})
    assert response.status_code == 502 and response.json()["reason"] == "provider_invalid_response"
    assert response.json()["provider_issue"]["stage"] == "resolution"


@pytest.mark.asyncio
@pytest.mark.parametrize("stage,size", [("feed", 524289), ("link_page", 1048577), ("resolution", 524289)])
async def test_each_google_response_has_an_explicit_byte_ceiling(google, stage, size):
    request = await saved_text(google, "Riverford bridge opened.")
    def reply(req):
        current = "resolution" if req.method == "POST" else "feed" if req.url.path == "/rss/search" else "link_page"
        return httpx.Response(200, content=b"x" * size) if current == stage else google_reply(req)
    google["google_reply"] = reply
    response = await search({**request, "provider": "google_news"})
    assert response.status_code == 502 and response.json()["provider_issue"]["stage"] == stage


@pytest.mark.asyncio
async def test_global_discovery_deadline_reports_unknown_subrequest_and_releases_capacity(google, monkeypatch):
    request = await saved_text(google, "Riverford bridge opened.")
    monkeypatch.setenv("EVIDENCE_SEARCH_TIMEOUT_SECONDS", "0.02")
    event = asyncio.Event()
    google["google_wait"] = event.wait
    response = await search({**request, "provider": "google_news"})
    assert response.status_code == 504
    assert response.json()["provider_issue"] == {"provider": "google_news", "stage": "discovery",
        "request_index": None, "http_status": None, "failure_kind": "timeout"}
    google["google_wait"] = None
    assert (await search({**request, "provider": "google_news"})).status_code == 200


@pytest.mark.asyncio
async def test_google_warning_acknowledgement_keeps_saved_records_and_exact_retry_unchanged(google):
    text = "Riverford bridge opened."
    saved = seed_v2_claim(google["database"], text, claims=[{
        "claim_text": text, "original_sentence": text, "place_in_content": 0,
        "previous_sentence": "", "start": 0, "end": len(text),
        "sentence_start": 0, "sentence_end": len(text), "sensitive_domain": "safety",
        "needs_review": True, "review_reasons": ["context_restored", "unclassified_text"],
        "proposal_spans": [{"quote": "bridge", "start": 10, "end": 16, "kind": "claim", "sensitive_domain": "safety"}],
    }])
    claim = saved["claims"][0]
    assert claim["needs_review"]
    request = {"content_id": saved["content_id"], "claim_id": claim["id"], "provider": "google_news"}
    assert (await search(request)).status_code == 409 and not google["google_calls"]
    response = await search({**request, "acknowledge_review_warnings": True})
    assert response.status_code == 200 and response.json()["claim"] == claim
    assert (await get(saved["content_id"])).json()["claims"] == saved["claims"]
    assert (await post(text, saved["key"])).json()["claims"] == saved["claims"]


@pytest.mark.asyncio
async def test_retrieve_composes_google_resolution_origin_exclusion_and_exact_passages(retrieval_http):
    ids, claim = await saved_claim(retrieval_http)
    origin = "https://timesofindia.indiatimes.com/city/original"
    def reply(req):
        if req.url.path == "/rss/search":
            return httpx.Response(200, content=rss_items(2))
        if req.method == "POST":
            return resolution_reply(req, [origin, PUBLISHER_URL])
        return google_reply(req)
    retrieval_http["google_reply"] = reply
    retrieval_http["plan"] = plan_for(claim["claim_text"], [["Delhi", "India"]])
    response = await evidence("retrieve", {**ids, "provider": "google_news", "query_strategy": "llm", "origin_url": origin})
    data = response.json()
    assert response.status_code == 200 and data["outcome"] == "passages_found"
    assert data["claim"] == claim and data["attempted_pages"] == len(data["pages"]) == 1
    assert data["excluded_pages"][0]["url"] == origin
    assert data["pages"][0]["final_url"] == PUBLISHER_URL
    assert 1 <= len(data["passages"]) <= 3
    for passage in data["passages"]:
        page = data["pages"][passage["page_index"]]
        assert page["text"][passage["start"]:passage["end"]] == passage["text"]
    assert len(retrieval_http["google_calls"]) == 4 and len(retrieval_http["pages"]) == 1
    assert not retrieval_http["newsdata_calls"] and not retrieval_http["searches"]
    assert len(retrieval_http["plans"]) == 1
