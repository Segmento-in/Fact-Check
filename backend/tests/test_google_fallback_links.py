"""Google News fallback wrapper caps, error reporting, and preferred publisher URLs."""
import json
from urllib.parse import parse_qs

import httpx
import pytest

from test_evidence_fallback import create_v3_claim, default_google_reply, fallback_http, post_check
from test_google_evidence import google_reply, resolution_reply, rss_items


@pytest.mark.asyncio
async def test_fallback_uses_at_most_two_rss_search_calls_with_three_queries(fallback_http):
    cid, claim = await create_v3_claim(fallback_http)
    rss_calls = 0

    def reply(req):
        nonlocal rss_calls
        if req.url.path == "/rss/search":
            rss_calls += 1
            return httpx.Response(200, text="<rss><channel></channel></rss>")
        return default_google_reply(req)

    fallback_http["google_reply"] = reply
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert response.status_code == 200
    assert rss_calls == 2
    assert response.json()["search_notes"]["queries_run"] == 5


@pytest.mark.asyncio
async def test_fallback_resolves_five_of_seven_wrapper_links(fallback_http):
    cid, claim = await create_v3_claim(fallback_http)
    urls = [f"https://www.hindustantimes.com/india-news/story-{i}" for i in range(5)]

    def reply(req):
        if req.url.path == "/rss/search":
            return httpx.Response(200, content=rss_items(7))
        if req.method == "POST":
            envelopes = json.loads(parse_qs(req.content.decode())["f.req"][0])[0]
            assert len(envelopes) == 5
            return resolution_reply(req, urls)
        return google_reply(req)

    fallback_http["google_reply"] = reply
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert response.status_code == 200
    assert response.json()["outcome"] == "checked"
    assert [req.method for req in fallback_http["google_calls"]] == ["GET"] * 6 + ["POST"]


@pytest.mark.asyncio
async def test_fallback_fifth_failing_link_page_sets_fallback_issue_failed(fallback_http):
    cid, claim = await create_v3_claim(fallback_http)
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

    fallback_http["google_reply"] = reply
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert response.status_code == 200
    assert response.json()["outcome"] == "no_usable_evidence"
    assert response.json()["search_notes"]["fallback_issue"] == "failed"


@pytest.mark.asyncio
@pytest.mark.parametrize("url,host,site_name", [
    ("https://www.bbc.com/news/articles/sample-1", "bbc.com", "BBC"),
    ("https://www.bbc.co.uk/news/uk-12345", "bbc.co.uk", "BBC UK"),
    ("https://www.thehindu.com/news/national/sample.ece", "thehindu.com", "The Hindu"),
])
async def test_fallback_captures_bbc_and_the_hindu_resolved_urls(fallback_http, url, host, site_name):
    cid, claim = await create_v3_claim(fallback_http)
    xml = (
        '<rss><channel><item><title>Preferred story</title>'
        '<link>https://news.google.com/rss/articles/ARTICLE_NEW</link>'
        f'<source url="https://{host}">Pub</source></item></channel></rss>'
    )
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, text=xml) if req.url.path == "/rss/search"
        else resolution_reply(req, [url]) if req.method == "POST"
        else google_reply(req)
    )
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert response.status_code == 200
    proof = response.json()["proofs"][0]
    assert proof["url"] == url
    assert proof["host"] == host
    assert proof["site_name"] == site_name
    assert proof["preferred"] is True

