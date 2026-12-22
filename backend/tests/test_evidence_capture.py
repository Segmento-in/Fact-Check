"""Capture public HTTP behavior; only network/DNS boundaries are replaced."""
from datetime import datetime, timezone
from pathlib import Path
import socket
import json
import asyncio
import threading

import httpx
import pytest
import trafilatura  # Load the installed parser before the short worker-capacity clock.

import app.main as main
from app.config import Settings
from app.content_extraction import ContentExtractionService
from app.evidence_capture import get_capture_service, validate_capture_url
from app.extraction.safe_fetcher import SafeFetcher

BASE_HTML = (Path(__file__).parent / "fixtures/sample_article.html").read_bytes()
PAGE_URL = "https://apnews.com/article/fixture"


@pytest.fixture
def capture_http(monkeypatch, request):
    monkeypatch.setenv("EVIDENCE_CAPTURE_ENABLED", "true")
    state = {"html": BASE_HTML, "calls": [], "dns": [], "handler": None, "addresses": ["93.184.216.34"]}

    def dns(host, port, *args, **kwargs):
        state["dns"].append(host)
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port)) for ip in state["addresses"]]

    async def handle(request):
        state["calls"].append(request)
        assert request.url.host == "93.184.216.34"
        if state["handler"]:
            return await state["handler"](request)
        return httpx.Response(200, headers={"content-type": "text/html"}, content=state["html"])

    monkeypatch.setattr(socket, "getaddrinfo", dns)
    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", transport.handle_async_request)
    config = Settings(_env_file=None, **getattr(request, "param", {}))
    service = ContentExtractionService(config, SafeFetcher(config, url_validator=validate_capture_url), include_metadata=True)
    main.app.dependency_overrides[get_capture_service] = lambda: service
    try:
        yield state
    finally:
        main.app.dependency_overrides.pop(get_capture_service, None)


async def capture(body, *, host="localhost", peer="127.0.0.1"):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app, client=(peer, 1234)),
                                 base_url="http://" + host) as client:
        return await client.post("/api/evidence/capture", json=body)


@pytest.mark.asyncio
async def test_capture_returns_real_text_and_explicit_publication_provenance(capture_http):
    capture_http["html"] = BASE_HTML.replace(b"</head>", (
        b'<meta property="article:published_time" content="2026-11-30T13:08:00+05:30">'
        b'<meta property="article:modified_time" content="2026-12-01T16:00:00Z">'
        b'<link rel="canonical" href="/article/canonical"></head>'))
    started = datetime.now(timezone.utc)

    response = await capture({"url": PAGE_URL})

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "without requiring synchronous block propagation" in data["text"]
    assert data["requested_url"] == data["final_url"] == PAGE_URL
    assert data["page_date"] == "2026-11-30"
    assert data["canonical_url"] == "https://apnews.com/article/canonical"
    assert started <= datetime.fromisoformat(data["fetched_at"].replace("Z", "+00:00")) <= datetime.now(timezone.utc)
    assert response.headers["cache-control"] == "no-store"
    assert len(capture_http["calls"]) == 1
    request = capture_http["calls"][0]
    assert request.headers["host"] == "apnews.com"
    assert request.extensions["sni_hostname"] == "apnews.com"
    assert not {"verdict", "confidence", "report_id", "claim_id"} & data.keys()


@pytest.mark.asyncio
@pytest.mark.parametrize("url", [
    "https://evil.example/article", "https://apnews.com.evil.example/article",
    "https://indiatimes.com/article", "https://127.0.0.1/article",
    "http://apnews.com/article", "https://apnews.com/",
])
async def test_ineligible_destination_is_blocked_before_dns(capture_http, url):
    response = await capture({"url": url})
    assert response.status_code == 400
    assert response.json()["reason"] == "blocked_url"
    assert capture_http["dns"] == capture_http["calls"] == []


@pytest.mark.asyncio
async def test_non_preferred_redirect_is_blocked_before_its_dns_lookup(capture_http):
    async def redirect(request):
        return httpx.Response(302, headers={"location": "https://evil.example/article"})
    capture_http["handler"] = redirect
    response = await capture({"url": PAGE_URL})
    assert response.status_code == 400
    assert capture_http["dns"] == ["apnews.com"]
    assert len(capture_http["calls"]) == 1


@pytest.mark.asyncio
async def test_approved_redirect_keeps_requested_and_final_urls(capture_http):
    async def redirect(request):
        if request.headers["host"] == "apnews.com":
            return httpx.Response(302, headers={"location": "https://www.reuters.com/world/fixture"})
        assert request.extensions["sni_hostname"] == "www.reuters.com"
        return httpx.Response(200, headers={"content-type": "text/html"}, content=BASE_HTML)
    capture_http["handler"] = redirect
    response = await capture({"url": PAGE_URL})
    assert response.status_code == 200
    assert response.json()["requested_url"] == PAGE_URL
    assert response.json()["final_url"] == "https://www.reuters.com/world/fixture"
    assert capture_http["dns"] == ["apnews.com", "www.reuters.com"]


@pytest.mark.asyncio
async def test_mixed_public_private_dns_is_blocked_before_http(capture_http):
    capture_http["addresses"] = ["93.184.216.34", "127.0.0.1"]
    response = await capture({"url": PAGE_URL})
    assert response.status_code == 400
    assert capture_http["calls"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("metadata,expected", [
    (b'<meta property="article:modified_time" content="2026-12-01T00:00:00Z">', None),
    (b'<meta property="article:published_time" content="2026-02-30">', None),
    (b'<meta property="article:published_time" content="2026-11-30"><meta itemprop="datePublished" content="2026-12-01">', None),
    (b'<meta itemprop="datePublished" content="2026-11-30">', "2026-11-30"),
    (b'', None),
])
async def test_missing_invalid_or_conflicting_publication_dates_stay_explicit(capture_http, metadata, expected):
    capture_http["html"] = BASE_HTML.replace(b"</head>", metadata + b"</head>")
    response = await capture({"url": PAGE_URL})
    assert response.status_code == 200
    assert response.json()["page_date"] == expected


@pytest.mark.asyncio
async def test_current_page_jsonld_publication_is_used_without_modified_date(capture_http):
    data = {"@type": "NewsArticle", "mainEntityOfPage": {"@id": PAGE_URL},
            "datePublished": "2026-11-30T13:08:00+05:30", "dateModified": "2026-12-01T14:34:00+05:30"}
    capture_http["html"] = BASE_HTML.replace(b"</head>", b'<script type="application/ld+json">' + json.dumps(data).encode() + b'</script></head>')
    response = await capture({"url": PAGE_URL})
    assert response.status_code == 200
    assert response.json()["page_date"] == "2026-11-30"


@pytest.mark.asyncio
async def test_related_article_jsonld_does_not_supply_this_pages_date(capture_http):
    data = {"@type": "NewsArticle", "url": "https://apnews.com/article/another", "datePublished": "2026-11-30"}
    capture_http["html"] = BASE_HTML.replace(b"</head>", b'<script type="application/ld+json">' + json.dumps(data).encode() + b'</script></head>')
    response = await capture({"url": PAGE_URL})
    assert response.status_code == 200
    assert response.json()["page_date"] is None


@pytest.mark.asyncio
async def test_private_query_values_and_invalid_body_are_not_logged(capture_http, caplog):
    caplog.set_level("INFO")
    response = await capture({"url": PAGE_URL + "?token=private-capture-value"})
    assert response.status_code == 200
    assert "private-capture-value" not in caplog.text
    invalid = await capture({"url": "https://user:private-capture-value@apnews.com/article"})
    assert invalid.status_code == 422
    assert "private-capture-value" not in invalid.text + caplog.text


@pytest.mark.asyncio
async def test_non_preferred_canonical_is_metadata_only_and_not_followed(capture_http):
    capture_http["html"] = BASE_HTML.replace(b"</head>", b'<link rel="canonical" href="https://evil.example/article"></head>')
    response = await capture({"url": PAGE_URL})
    assert response.status_code == 200
    assert response.json()["canonical_url"] is None
    assert len(capture_http["calls"]) == 1


@pytest.mark.asyncio
async def test_remote_capture_is_rejected_without_network(capture_http):
    response = await capture({"url": PAGE_URL}, peer="203.0.113.8")
    assert response.status_code == 403
    assert capture_http["dns"] == capture_http["calls"] == []


@pytest.mark.asyncio
async def test_capture_requires_explicit_opt_in(capture_http, monkeypatch):
    monkeypatch.setenv("EVIDENCE_CAPTURE_ENABLED", "false")
    response = await capture({"url": PAGE_URL})
    assert response.status_code == 503
    assert response.json()["reason"] == "capture_disabled"
    assert capture_http["calls"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("reply,reason,status", [
    (httpx.Response(403), "fetch_failed", 502),
    (httpx.Response(200, headers={"content-type": "application/json"}, content=b'{}'), "not_html", 415),
    (httpx.Response(200, headers={"content-type": "text/html", "content-length": "2000001"}), "too_large", 413),
])
async def test_capture_failures_do_not_create_page_text(capture_http, reply, reason, status):
    async def fail(request):
        return reply
    capture_http["handler"] = fail
    response = await capture({"url": PAGE_URL})
    assert response.status_code == status
    assert response.json()["reason"] == reason
    assert response.json()["text"] == ""
    assert response.json()["fetched_at"] is None


@pytest.mark.asyncio
@pytest.mark.parametrize("capture_http", [{"ARTICLE_FETCH_TIMEOUT_SECONDS": 1.0,
                                          "ARTICLES_MAX_CONCURRENT_EXTRACTIONS": 1}], indirect=True)
async def test_timed_out_capture_dns_keeps_worker_until_real_work_finishes(capture_http, monkeypatch):
    finish, started = threading.Event(), threading.Event()

    def blocked_dns(host, port, *args, **kwargs):
        started.set()
        finish.wait(timeout=5)
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port))]

    monkeypatch.setattr(socket, "getaddrinfo", blocked_dns)
    try:
        response = await capture({"url": PAGE_URL})
        assert started.is_set()
        assert response.status_code == 504
        assert (await capture({"url": PAGE_URL})).status_code == 503
        assert capture_http["calls"] == []
    finally:
        finish.set()
    for attempt in range(50):
        recovered = await capture({"url": PAGE_URL})
        if recovered.status_code != 503:
            break
        await asyncio.sleep(0.01)
    assert recovered.status_code == 200


@pytest.mark.asyncio
async def test_malformed_metadata_markup_does_not_discard_valid_page_text(capture_http):
    capture_http["html"] = BASE_HTML.replace(b"</head>", b'<![bogus]></head>')
    response = await capture({"url": PAGE_URL})
    assert response.status_code == 200
    assert "without requiring synchronous block propagation" in response.json()["text"]
    assert response.json()["page_date"] is None


@pytest.mark.parametrize("url,expected", [
    ("https://apnews.com/article/one", ("https://apnews.com/article/one", "apnews.com")),
    ("https://www.reuters.com/world/fixture", ("https://www.reuters.com/world/fixture", "reuters.com")),
    ("https://timesofindia.indiatimes.com/city/meerut/a", ("https://timesofindia.indiatimes.com/city/meerut/a", "timesofindia.indiatimes.com")),
    ("https://www.bbc.co.uk/news/uk-12345", ("https://www.bbc.co.uk/news/uk-12345", "bbc.co.uk")),
    ("https://apnews.com.evil.example/article/one", None),
    ("https://evil-apnews.com/article/one", None),
    ("http://apnews.com/article/plaintext", None),
    ("https://user:password@apnews.com/article/one", None),
    ("https://user@apnews.com/article/one", None),
    ("https://indiatimes.com/page", None),
    ("https://economictimes.indiatimes.com/page", None),
    ("https://.apnews.com/article/fixture", None),
    ("https://bad..apnews.com/page", None),
    ("https://bad_name.apnews.com/page", None),
    ("https://bad\x7f.apnews.com/page", None),
    ("https://apnews.com:8443/article/one", None),
    ("https://apnews.com\\@evil.example/one", None),
    ("https://apnews.com\t.evil.example/one", None),
    ("https://apnews.com/", None),
    ("https://127.0.0.1/page", None),
    ("https://outside.example/page", None),
])
def test_candidate_url_accepts_preferred_and_rejects_lookalike_http_creds_regional_and_bad_labels(url, expected):
    from app.preferred_sources import candidate_url

    assert candidate_url(url) == expected
