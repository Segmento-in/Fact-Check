"""Reuters fetch-block skip in Google fallback discovery through POST /api/evidence/check."""
import httpx
import pytest

from test_evidence_fallback import create_v3_claim, default_google_reply, fallback_http, post_check


def rss_with_items(items: list[tuple[str, str, str]]) -> bytes:
    body = "".join(
        f'<item><title>{title}</title><link>{link}</link>'
        f'<source url="{source_url}">Source</source></item>'
        for title, link, source_url in items
    )
    return f"<rss><channel>{body}</channel></rss>".encode()


@pytest.mark.asyncio
async def test_fallback_only_reuters_retains_zero_and_skips_wrappers(fallback_http):
    cid, claim = await create_v3_claim(fallback_http)
    xml = rss_with_items([
        ("Reuters 0", "https://news.google.com/rss/articles/R_0", "https://www.reuters.com"),
        ("Reuters 1", "https://news.google.com/rss/articles/R_1", "https://reuters.com"),
    ])
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=xml) if req.url.path == "/rss/search" else default_google_reply(req)
    )
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert response.status_code == 200
    assert response.json()["outcome"] == "no_usable_evidence"
    assert fallback_http["pages"] == []
    assert all(req.url.path == "/rss/search" for req in fallback_http["google_calls"])


@pytest.mark.asyncio
async def test_fallback_drops_direct_non_wrapper_reuters_link_and_keeps_bbc(fallback_http):
    cid, claim = await create_v3_claim(fallback_http)
    xml = rss_with_items([
        ("Direct Reuters", "https://www.reuters.com/world/direct-story", "https://www.reuters.com"),
        ("Direct BBC", "https://www.bbc.com/news/articles/direct-bbc", "https://www.bbc.com"),
    ])
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=xml) if req.url.path == "/rss/search" else default_google_reply(req)
    )
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "checked"
    assert [p["url"] for p in data["proofs"]] == ["https://www.bbc.com/news/articles/direct-bbc"]
