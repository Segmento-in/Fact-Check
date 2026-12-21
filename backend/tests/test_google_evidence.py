"""Google News fallback tests through POST /api/evidence/check; external HTTP mocked only."""
import json
from urllib.parse import parse_qs

import httpx
import pytest

from test_evidence_fallback import BASE_HTML, create_v3_claim, fallback_http, post_check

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


@pytest.mark.asyncio
async def test_fallback_resolution_matches_request_ids_when_rows_are_reordered(fallback_http):
    cid, claim = await create_v3_claim(fallback_http)

    def reply(req):
        if req.url.path == "/rss/search":
            return httpx.Response(200, content=rss_items(2))
        if req.method == "POST":
            return resolution_reply(req, [PUBLISHER_URL, "https://apnews.com/article/second"])
        return google_reply(req)

    def page_reply(req):
        host = req.headers["host"]
        body = BASE_HTML.replace(
            b"</article>",
            f"<p>Delhi opened 20 labs on 2026-05-01 reported uniquely by {host}.</p></article>".encode(),
        )
        return httpx.Response(200, headers={"content-type": "text/html"}, content=body)

    fallback_http["google_reply"] = reply
    fallback_http["page_handler"] = page_reply
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "checked"
    urls = [p["url"] for p in data["proofs"]]
    assert set(urls) == {PUBLISHER_URL, "https://apnews.com/article/second"}


@pytest.mark.asyncio
async def test_fallback_google_budget_caps_40_items_and_5_wrappers(fallback_http):
    cid, claim = await create_v3_claim(fallback_http)
    fallback_http["google_reply"] = (
        lambda req: httpx.Response(200, content=rss_items(50)) if req.url.path == "/rss/search" else google_reply(req)
    )
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert response.status_code == 200
    assert len(fallback_http["google_calls"]) == 7
    assert [req.method for req in fallback_http["google_calls"]] == ["GET"] * 6 + ["POST"]


@pytest.mark.asyncio
@pytest.mark.parametrize("url", [
    "http://news.google.com/rss/articles/A",
    "https://user@news.google.com/rss/articles/A",
    "https://news.google.com:8443/rss/articles/A",
    "https://news.google.com/rss/articles/../private",
    "https://www.hindustantimes.com/",
])
async def test_fallback_unsafe_or_homepage_rss_links_never_requested(fallback_http, url):
    cid, claim = await create_v3_claim(fallback_http)
    xml = (
        f'<rss><channel><item><title>Untrusted link</title><link>{url}</link>'
        '<source url="https://www.hindustantimes.com">HT</source></item></channel></rss>'
    )
    fallback_http["google_reply"] = lambda _: httpx.Response(200, text=xml)
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert response.status_code == 200
    assert response.json()["outcome"] == "no_usable_evidence"
    assert len(fallback_http["google_calls"]) == 2
    assert all(req.url.path == "/rss/search" for req in fallback_http["google_calls"])


@pytest.mark.asyncio
@pytest.mark.parametrize("mode,stage,upstream,expected_issue", [
    ("rate", "feed", 429, "failed"),
    ("redirect", "link_page", 302, "failed"),
    ("challenge", "link_page", 200, "provider_challenged"),
    ("bad_xml", "feed", 200, "failed"),
    ("dtd", "feed", 200, "failed"),
    ("rpc_server", "resolution", 503, "failed"),
])
async def test_fallback_google_failures_stop_without_retry_and_do_not_fail_check(
    fallback_http, mode, stage, upstream, expected_issue
):
    cid, claim = await create_v3_claim(fallback_http)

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

    fallback_http["google_reply"] = reply
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    data = response.json()
    assert response.status_code == 200
    assert data["outcome"] == "no_usable_evidence"
    assert data["search_notes"]["fallback_used"] is True
    assert data["search_notes"]["fallback_issue"] == expected_issue
    assert len(fallback_http["google_calls"]) == {"feed": 1, "link_page": 2, "resolution": 3}[stage]
    assert "private" not in response.text and "FixtureSig" not in response.text


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["missing", "duplicate", "unknown", "wrong_payload"])
async def test_fallback_rpc_rejects_missing_or_invalid_ids(fallback_http, mode):
    cid, claim = await create_v3_claim(fallback_http)
    row = ["wrb.fr", "Fbv4je", json.dumps(["garturlres", PUBLISHER_URL]), None, None, None, "0"]
    rows = [] if mode == "missing" else [row, row] if mode == "duplicate" else [row]
    if mode == "unknown":
        row[-1] = "unexpected"
    if mode == "wrong_payload":
        row[2] = json.dumps(["not-a-resolution", PUBLISHER_URL])
    fallback_http["google_reply"] = (
        lambda req: httpx.Response(200, text=")]}'\n\n" + json.dumps(rows)) if req.method == "POST" else google_reply(req)
    )
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert response.status_code == 200
    assert response.json()["search_notes"]["fallback_issue"] == "failed"
    assert fallback_http["pages"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("stage,size", [("feed", 524289), ("link_page", 1048577), ("resolution", 524289)])
async def test_fallback_google_byte_ceilings(fallback_http, stage, size):
    cid, claim = await create_v3_claim(fallback_http)

    def reply(req):
        current = "resolution" if req.method == "POST" else "feed" if req.url.path == "/rss/search" else "link_page"
        return httpx.Response(200, content=b"x" * size) if current == stage else google_reply(req)

    fallback_http["google_reply"] = reply
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert response.status_code == 200
    assert response.json()["search_notes"]["fallback_issue"] == "failed"
    assert fallback_http["pages"] == []


@pytest.mark.asyncio
async def test_fallback_google_40_item_cap_ignores_41st_item(fallback_http):
    cid, claim = await create_v3_claim(fallback_http)
    first_40_reuters = "".join(
        f'<item><title>Reuters {i}</title><link>https://www.reuters.com/story-{i}</link>'
        '<source url="https://www.reuters.com">Reuters</source></item>'
        for i in range(40)
    )
    item_41 = (
        '<item><title>Good 41st</title><link>https://good-41st.example/story</link></item>'
    )
    xml = f"<rss><channel>{first_40_reuters}{item_41}</channel></rss>".encode()
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=xml) if req.url.path == "/rss/search" else google_reply(req)
    )
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert response.status_code == 200
    assert response.json()["outcome"] == "no_usable_evidence"
    assert fallback_http["pages"] == []


@pytest.mark.asyncio
async def test_google_lookalike_domain_treated_as_public_page_never_resolved(fallback_http):
    cid, claim = await create_v3_claim(fallback_http)
    lookalike_url = "https://news.google.com.evil.example/rss/articles/A"
    xml = (
        f'<rss><channel><item><title>Lookalike Public</title><link>{lookalike_url}</link>'
        '<source url="https://www.hindustantimes.com">HT</source></item></channel></rss>'
    )
    fallback_http["google_reply"] = lambda _: httpx.Response(200, text=xml)
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "checked"
    assert data["proofs"][0]["url"] == lookalike_url
    assert data["proofs"][0]["host"] == "news.google.com.evil.example"
    assert data["proofs"][0]["preferred"] is False
    assert all(req.url.path == "/rss/search" for req in fallback_http["google_calls"])
    assert [req.headers["host"] for req in fallback_http["pages"]] == ["news.google.com.evil.example"]
