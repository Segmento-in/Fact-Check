"""Source-derived widget DOM plus independent reported-poll preservation."""
from pathlib import Path

import httpx
import pytest

from app.content_extraction import ContentExtractionService
from test_content_extraction import fetcher, post_link, settings


@pytest.mark.asyncio
async def test_interactive_poll_widget_is_not_article_text():
    raw = (Path(__file__).parent / "fixtures/toi_article_poll_boundary.html").read_bytes()
    config = settings()
    service = ContentExtractionService(config, fetcher(lambda _: httpx.Response(
        200, headers={"content-type": "text/html"}, content=raw), config))

    response = await post_link(service, {"url": "https://timesofindia.indiatimes.com/article/fixture.cms"})

    assert response.status_code == 200
    text = response.json()["text"]
    assert "At least 26 passengers were killed and 12 injured" in text
    assert "Fifteen bodies were brought to Ramgarh for post-mortem." in text
    assert "users shared opinion today" not in text
    assert "users already voted today" not in text
    assert "How do you feel about the response" not in text


@pytest.mark.asyncio
async def test_reported_poll_numbers_remain_article_text():
    raw = (Path(__file__).parent / "fixtures/article_with_poll_widget.html").read_bytes()
    config = settings()
    service = ContentExtractionService(config, fetcher(lambda _: httpx.Response(
        200, headers={"content-type": "text/html"}, content=raw), config))

    response = await post_link(service, {"url": "https://example.com/reported-survey"})

    assert response.status_code == 200
    text = response.json()["text"]
    assert "63 percent of respondents supported" in text
    assert "27 percent opposed" in text
    assert "1200 adults across eight districts" in text
