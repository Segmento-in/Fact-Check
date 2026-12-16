"""Reuters fetch-block skip in Google discovery through public HTTP boundaries."""
import json
from urllib.parse import parse_qs

import httpx
import pytest

from app.trusted_sources import candidate_url, is_trusted_domain
from test_evidence_passages import evidence, retrieval_http, saved_claim
from test_evidence_query_planner import planner
from test_evidence_search import saved_text, search
from test_google_evidence import google, google_reply, resolution_reply


def rss_with_items(items: list[tuple[str, str, str]]) -> bytes:
    body = "".join(
        f'<item><title>{title}</title><link>{link}</link>'
        f'<source url="{source_url}">Source</source></item>'
        for title, link, source_url in items
    )
    return f"<rss><channel>{body}</channel></rss>".encode()


@pytest.mark.asyncio
async def test_google_skips_reuters_before_link_slots_so_bbc_items_are_not_starved(google):
    request = await saved_text(google, "Riverford bridge opened.")
    items = [
        *(
            (f"Reuters {i}", f"https://news.google.com/rss/articles/REUTERS_{i}", "https://www.reuters.com")
            for i in range(4)
        ),
        *(
            (f"BBC {i}", f"https://news.google.com/rss/articles/BBC_{i}", "https://www.bbc.com")
            for i in range(3)
        ),
    ]
    bbc_urls = [f"https://www.bbc.com/news/articles/bbc-{i}" for i in range(3)]
    resolved_tokens = []

    def reply(req):
        if req.url.path == "/rss/search":
            return httpx.Response(200, content=rss_with_items(items))
        if req.url.path.startswith("/rss/articles/"):
            resolved_tokens.append(req.url.path.rsplit("/", 1)[1])
            return google_reply(req)
        if req.method == "POST":
            envelopes = json.loads(parse_qs(req.content.decode())["f.req"][0])[0]
            assert len(envelopes) == 3
            return resolution_reply(req, bbc_urls)
        return google_reply(req)

    google["google_reply"] = reply
    response = await search({**request, "provider": "google_news"})

    assert response.status_code == 200
    data = response.json()
    assert [c["url"] for c in data["candidates"]] == bbc_urls
    assert resolved_tokens == ["BBC_0", "BBC_1", "BBC_2"]
    assert data["diagnostics"] == [{
        "query_index": 0, "provider_matches": 7, "discovery_pages_examined": 3,
        "urls_examined": 7, "filtered_urls": 4, "duplicate_urls": 0, "retained_urls": 3,
    }]


@pytest.mark.asyncio
async def test_google_only_reuters_retains_zero_and_retrieve_returns_no_usable_passages(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    xml = rss_with_items([
        ("Reuters 0", "https://news.google.com/rss/articles/R_0", "https://www.reuters.com"),
        ("Reuters 1", "https://news.google.com/rss/articles/R_1", "https://reuters.com"),
    ])
    retrieval_http["google_reply"] = lambda req: (
        httpx.Response(200, content=xml) if req.url.path == "/rss/search" else google_reply(req)
    )

    response = await evidence("retrieve", {**ids, "provider": "google_news"})

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["outcome"] == "no_usable_passages"
    assert data["discovery"]["candidates"] == []
    assert data["discovery"]["diagnostics"][0]["retained_urls"] == 0
    assert data["discovery"]["diagnostics"][0]["filtered_urls"] == 2
    assert retrieval_http["pages"] == []
    assert all(req.url.path == "/rss/search" for req in retrieval_http["google_calls"])


@pytest.mark.asyncio
async def test_reuters_lookalike_is_rejected_as_untrusted_not_fetch_blocked(google):
    import app.trusted_sources as ts

    assert hasattr(ts, "FETCH_BLOCKED_DOMAINS")
    assert "reuters.com" in ts.FETCH_BLOCKED_DOMAINS
    assert is_trusted_domain("reuters.com") is True
    assert is_trusted_domain("reuters.com.evil.com") is False
    assert candidate_url("https://reuters.com.evil.com/world/story") is None
    assert ts.is_fetch_blocked_host("reuters.com.evil.com") is False
    assert ts.is_fetch_blocked_host("www.reuters.com") is True

    request = await saved_text(google, "Riverford bridge opened.")
    xml = rss_with_items([
        ("Evil lookalike", "https://reuters.com.evil.com/world/story", "https://reuters.com.evil.com"),
    ])
    google["google_reply"] = lambda _: httpx.Response(200, content=xml)
    response = await search({**request, "provider": "google_news"})
    assert response.status_code == 200
    assert response.json()["outcome"] == "no_candidates"


@pytest.mark.asyncio
async def test_google_drops_direct_non_wrapper_reuters_link_and_keeps_bbc(google):
    request = await saved_text(google, "Riverford bridge opened.")
    xml = rss_with_items([
        ("Direct Reuters", "https://www.reuters.com/world/direct-story", "https://www.reuters.com"),
        ("Direct BBC", "https://www.bbc.com/news/articles/direct-bbc", "https://www.bbc.com"),
    ])
    google["google_reply"] = lambda _: httpx.Response(200, content=xml)

    response = await search({**request, "provider": "google_news"})

    assert response.status_code == 200
    data = response.json()
    assert [c["url"] for c in data["candidates"]] == ["https://www.bbc.com/news/articles/direct-bbc"]
    assert data["diagnostics"][0]["filtered_urls"] == 1
    assert data["diagnostics"][0]["retained_urls"] == 1

