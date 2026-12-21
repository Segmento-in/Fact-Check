"""Measured publisher boundary regressions through the existing HTTP API."""
from pathlib import Path

import httpx
import pytest

from app.content_extraction import ContentExtractionService
from test_content_extraction import fetcher, post_link, settings
from test_evidence_capture import capture_http, capture
from test_evidence_fallback import fallback_http
from test_claim_storage import get

HT_URL = "https://www.hindustantimes.com/india-news/at-least-8-killed-7-injured-as-dumper-overturns-on-bus-after-head-on-collision-in-mp-rescue-ops-on-101796023554148.html"
HT_HTML = (Path(__file__).parent / "fixtures/ht_article_boundaries.html").read_bytes()


@pytest.mark.asyncio
async def test_capture_excludes_author_biography_but_keeps_reported_article(capture_http):
    capture_http["html"] = HT_HTML

    response = await capture({"url": HT_URL})

    assert response.status_code == 200
    text = response.json()["text"]
    assert "I have spent over a decade chronicling" not in text
    assert "near Kachnar turn on National Highway-39" in text
    assert "Manoj Soni" in text
    assert "Extremely pained" in text


@pytest.mark.asyncio
async def test_content_extraction_keeps_the_article_without_the_author_component():
    config = settings()
    service = ContentExtractionService(config, fetcher(lambda _: httpx.Response(
        200, headers={"content-type": "text/html"}, content=HT_HTML), config))
    response = await post_link(service, {"url": HT_URL})
    assert response.status_code == 200
    text = response.json()["text"]
    assert "I have spent over a decade chronicling" not in text
    assert "near Kachnar turn on National Highway-39" in text
    assert "Manoj Soni" in text


@pytest.mark.asyncio
async def test_reported_first_person_account_is_not_confused_with_author_widget(capture_http):
    from test_evidence_capture import BASE_HTML
    reported = ('<section class="aboutAuthorSlider" aria-label="Witness account">'
                '<p class="aboutAuthorSliderBio">Mira said, "I have spent a decade inspecting bridges. '
                'I did not approve the 2026 repairs costing 1200 rupees."</p></section>')
    capture_http["html"] = BASE_HTML.replace(b"</article>", reported.encode() + b"</article>")
    response = await capture({"url": HT_URL})
    assert response.status_code == 200
    assert 'I did not approve the 2026 repairs costing 1200 rupees.' in response.json()["text"]


@pytest.mark.asyncio
async def test_author_widget_alone_is_not_a_successful_article_capture(capture_http):
    capture_http["html"] = (b'<html><body><section class="aboutAuthorSlider" aria-label="About the Author"><p>'
                            + b'The reporter covers regional news, policy and community issues. ' * 20
                            + b'</p></section></body></html>')
    response = await capture({"url": HT_URL})
    assert response.status_code == 422
    assert response.json()["text"] == ""
    assert response.json()["fetched_at"] is None


@pytest.mark.asyncio
async def test_capture_excludes_related_link_promotion_without_losing_surrounding_reporting(capture_http):
    capture_http["html"] = HT_HTML

    response = await capture({"url": HT_URL})

    assert response.status_code == 200
    text = response.json()["text"]
    assert "13 killed as" not in text
    assert "Also read:" not in text
    assert "near Kachnar turn on National Highway-39" in text
    assert "Gautam Travels" in text
    assert "District collector Satish Kumar S" in text


@pytest.mark.asyncio
@pytest.mark.parametrize("paragraph", [
    '<p class="content">Also read: <a href="https://example.com/study">Mira did not approve the 2026 repairs costing 1200 rupees.</a></p>',
    '<p class="content">The witness said, "Also read: <a class="backlink" data-vars-link-type="Manual" href="https://example.com/study">Mira did not approve the 2026 repairs costing 1200 rupees.</a>"</p>',
    '<p class="content">Also read: <a class="backlink" data-vars-link-type="Manual" href="https://example.com/study">Mira did not approve the 2026 repairs costing 1200 rupees.</a> The council retained this statement in its report.</p>',
    '<p class="content">Also read: <a class="backlink" data-vars-link-type="Manual" href="https://example.com/study">Mira did not approve the 2026 repairs costing 1200 rupees.</a><strong>The council retained this statement in its report.</strong></p>',
])
async def test_ordinary_links_and_reported_mentions_are_preserved(capture_http, paragraph):
    from test_evidence_capture import BASE_HTML
    capture_http["html"] = BASE_HTML.replace(b"</article>", paragraph.encode() + b"</article>")
    response = await capture({"url": HT_URL})
    assert response.status_code == 200
    assert "Mira did not approve the 2026 repairs costing 1200 rupees." in response.json()["text"]


@pytest.mark.asyncio
async def test_cleaned_page_passages_still_point_to_exact_text_and_preserve_saved_claim(fallback_http):
    from test_evidence_fallback import create_v3_claim, default_google_reply, post_check, rss_xml

    claim_text = "The accident took place near Kachnar turn on National Highway-39, under the jurisdiction of Nagod police station."
    cid, claim = await create_v3_claim(
        fallback_http,
        claim_text,
        queries=["Kachnar turn National Highway-39", "Nagod police station accident", "National Highway-39 accident"],
    )
    fallback_http["html"] = HT_HTML.replace(b"</head>", b'<meta property="article:published_time" content="2026-11-30T13:11:33+05:30"></head>')
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml([("HT report", HT_URL, None)]))
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )
    response = await post_check({"content_id": cid, "claim_id": claim["id"]})
    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "checked"
    proof = data["proofs"][0]
    assert proof["url"] == HT_URL
    assert proof["published_date"] == "2026-11-30"
    assert "near Kachnar turn on National Highway-39" in proof["quote"]
    assert "I have spent over a decade chronicling" not in proof["quote"]
    assert "13 killed as" not in proof["quote"]
    assert (await get(cid)).json()["claims"] == [claim]
