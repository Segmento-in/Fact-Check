"""Public HTTP tests for the T4 Google News fallback on POST /api/evidence/check; fake HTTP only."""
import json
from pathlib import Path
import socket
from urllib.parse import parse_qs
from uuid import uuid4
from xml.sax.saxutils import escape

import httpx
import pytest

import app.main as main
from app.config import Settings
from app.content_extraction import ContentExtractionService
from app.extraction.safe_fetcher import SafeFetcher
from test_claim_storage import AppwriteHTTP, post

BASE_HTML = (Path(__file__).parent / "fixtures" / "sample_article.html").read_bytes()
PUBLIC_IP = "93.184.216.34"


def tavily_ok(results=None):
    return httpx.Response(200, json={"query": "q", "results": results if results is not None else []})


def judge_ok(classifications):
    return httpx.Response(200, json={
        "choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"classifications": classifications})}}]
    })


def rss_xml(items: list[tuple[str, str, str | None]]) -> bytes:
    parts = []
    for title, link, source_url in items:
        source_tag = f'<source url="{escape(source_url)}">Pub</source>' if source_url is not None else ""
        parts.append(f"<item><title>{escape(title)}</title><link>{escape(link)}</link>{source_tag}</item>")
    return f"<rss><channel>{''.join(parts)}</channel></rss>".encode("utf-8")


def default_google_reply(request, resolved_urls: list[str] | None = None):
    if request.url.path == "/rss/search":
        return httpx.Response(200, content=rss_xml([]))
    if request.url.path.startswith("/rss/articles/"):
        token = request.url.path.rsplit("/", 1)[1]
        return httpx.Response(
            200,
            text=f'<html><c-wiz><div data-n-a-id="{token}" data-n-a-sg="Sig_{token}" data-n-a-ts="1700000000"></div></c-wiz></html>',
        )
    assert request.method == "POST" and request.url.path == "/_/DotsSplashUi/data/batchexecute"
    envelopes = json.loads(parse_qs(request.content.decode())["f.req"][0])[0]
    urls = resolved_urls or ["https://civic-journal.example/reports/delhi-labs"] * len(envelopes)
    rows = [
        ["wrb.fr", "Fbv4je", json.dumps(["garturlres", urls[int(env[3])]]), None, None, None, env[3]]
        for env in reversed(envelopes)
    ]
    return httpx.Response(200, text=")]}'\n\n" + json.dumps(rows))


@pytest.fixture
def fallback_http(monkeypatch):
    for name, value in {
        "CLAIM_STORAGE_ENABLED": "true",
        "EVIDENCE_SEARCH_ENABLED": "true",
        "EVIDENCE_JUDGE_ENABLED": "true",
        "EVIDENCE_CAPTURE_ENABLED": "true",
        "GROQ_API_KEY": "offline-groq-claim-key",
        "GROQ_EVIDENCE_API_KEY": "offline-groq-judge-key",
        "GROQ_CLAIM_MODEL": "openai/gpt-oss-120b",
        "TAVILY_API_KEY": "tvly-offline-secret-key",
        "APPWRITE_ENDPOINT": "https://test.cloud.appwrite.io/v1",
        "APPWRITE_PROJECT_ID": "offline-project",
        "APPWRITE_DATABASE_ID": "offline-db",
        "APPWRITE_API_KEY": "offline-storage-key",
    }.items():
        monkeypatch.setenv(name, value)

    database = AppwriteHTTP()
    state = {
        "database": database,
        "tavily_calls": [],
        "tavily_reply": None,
        "google_calls": [],
        "google_reply": None,
        "judge_calls": [],
        "judge_reply": None,
        "pages": [],
        "page_handler": None,
        "html": BASE_HTML.replace(
            b"</article>",
            b"<p>Delhi opened 20 labs on 2026-05-01 in all districts.</p></article>",
        ),
        "dns": [],
        "dns_map": {},
    }

    def dns(host, port, *args, **kwargs):
        state["dns"].append(host)
        ips = state["dns_map"].get(host, [PUBLIC_IP])
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port)) for ip in ips]

    async def handle(request):
        if request.url.host == "api.tavily.com":
            state["tavily_calls"].append(request)
            if state["tavily_reply"] is not None:
                res = state["tavily_reply"](request)
                if hasattr(res, "__await__"):
                    return await res
                if isinstance(res, Exception):
                    raise res
                return res
            return tavily_ok([])
        if request.url.host == "news.google.com":
            state["google_calls"].append(request)
            if state["google_reply"] is not None:
                res = state["google_reply"](request)
                if hasattr(res, "__await__"):
                    return await res
                if isinstance(res, Exception):
                    raise res
                return res
            return default_google_reply(request)
        if request.url.host == "api.groq.com":
            body = json.loads(request.content)
            user_msg = json.loads(body["messages"][-1]["content"])
            if "passages" in user_msg:
                state["judge_calls"].append(request)
                if state["judge_reply"] is not None:
                    res = state["judge_reply"](request)
                    if hasattr(res, "__await__"):
                        return await res
                    if isinstance(res, Exception):
                        raise res
                    return res
                return judge_ok([
                    {"tag": p["tag"], "stance": "supports", "quote": p["text"]}
                    for p in user_msg["passages"]
                ])
            return await database.handle(request)
        if request.url.host in {PUBLIC_IP, "127.0.0.1", "10.0.0.5", "::1"} or str(request.url.host).startswith("169.254."):
            state["pages"].append(request)
            if state["page_handler"] is not None:
                res = state["page_handler"](request)
                if hasattr(res, "__await__"):
                    return await res
                if isinstance(res, Exception):
                    raise res
                return res
            return httpx.Response(200, headers={"content-type": "text/html"}, content=state["html"])
        return await database.handle(request)

    monkeypatch.setattr(socket, "getaddrinfo", dns)
    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", transport.handle_async_request)
    real_client = httpx.AsyncClient

    def client(*args, **kwargs):
        kwargs.setdefault("transport", transport)
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)

    from app.evidence_capture import get_fallback_capture_service, validate_fallback_capture_url

    config = Settings(_env_file=None)
    service = ContentExtractionService(
        config,
        SafeFetcher(config, client_factory=client, url_validator=validate_fallback_capture_url),
        include_metadata=True,
    )
    main.app.dependency_overrides[get_fallback_capture_service] = lambda: service
    try:
        yield state
    finally:
        main.app.dependency_overrides.pop(get_fallback_capture_service, None)


async def create_v3_claim(state, text="Delhi opened 20 labs on 2026-05-01.", *, queries=None):
    state["database"].proposal = {"items": [{
        "kind": "claim",
        "source_sentence": text,
        "claim_text": text,
        "sensitive_domain": None,
        "search_queries": queries or [
            "Delhi 20 labs May 2026",
            "Delhi laboratories opening 2026",
            "Delhi labs opening fact check",
        ],
    }]}
    res = await post(text, str(uuid4()))
    assert res.status_code == 200
    data = res.json()
    return data["content_id"], data["claims"][0]


async def post_check(body, *, host="localhost", peer="127.0.0.1"):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=main.app, client=(peer, 1234)),
        base_url=f"http://{host}",
    ) as client:
        return await client.post("/api/evidence/check", json=body)


def test_s1_public_https_url_accepts_and_rejects_invalid_and_local_urls():
    from app.trusted_sources import public_https_url

    assert public_https_url("https://independent.example/news/delhi-labs?id=1#top") == "https://independent.example/news/delhi-labs?id=1"
    assert public_https_url("https://Sub.Example.org:443/a") == "https://sub.example.org/a"

    too_long = "https://example.com/" + ("a" * 1981)
    assert len(too_long) == 2001
    for bad in [
        "http://example.com/article",
        "https://user:pass@example.com/article",
        "https://user@example.com/article",
        "https://example.com:8443/article",
        "https://example.com",
        "https://example.com/",
        too_long,
        "https://example.com/with space",
        "https://example.com/with\ttab",
        "https://example.com/ctrl\x00",
        "https://example.com/ctrl\x07",
        "https://example.com/ctrl\x7f",
        "https://localhost/a",
        "https://127.0.0.1/a",
        "https://10.0.0.5/a",
        "https://[::1]/a",
    ]:
        assert public_https_url(bad) is None, f"Expected reject for {bad!r}"


@pytest.mark.asyncio
async def test_s1_local_and_private_candidates_never_open_socket_or_dns(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    bad_items = [
        ("HTTP", "http://example.com/a", None),
        ("Creds", "https://user:pass@example.com/a", None),
        ("Port", "https://example.com:8443/a", None),
        ("Root", "https://example.com/", None),
        ("Localhost", "https://localhost/a", None),
        ("Loopback4", "https://127.0.0.1/a", None),
        ("Private10", "https://10.0.0.5/a", None),
        ("Loopback6", "https://[::1]/a", None),
    ]
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml(bad_items))
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    assert res.json()["outcome"] == "no_usable_evidence"
    assert fallback_http["dns"] == []
    assert fallback_http["pages"] == []


@pytest.mark.asyncio
async def test_am10_wrapper_checked_first_and_non_wrapper_google_rejected(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    items = [
        ("Non-wrapper Google topic", "https://news.google.com/topics/CAAq123", None),
        ("Wrapper non-trusted hint", "https://news.google.com/rss/articles/WRAP_1?oc=5", "https://regional-paper.example"),
    ]

    def reply(req):
        if req.url.path == "/rss/search":
            return httpx.Response(200, content=rss_xml(items))
        if req.method == "POST":
            return default_google_reply(req, ["https://regional-paper.example/story-1"])
        return default_google_reply(req)

    fallback_http["google_reply"] = reply
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "checked"
    assert len(data["proofs"]) == 1
    proof = data["proofs"][0]
    assert proof["url"] == "https://regional-paper.example/story-1"
    assert proof["host"] == "regional-paper.example"
    assert proof["provider"] == "google_news"
    assert proof["preferred"] is False
    # RSS + 1 link_page + 1 batchexecute (topic link never treated as direct candidate or resolved)
    assert len(fallback_http["google_calls"]) == 3
    assert len(fallback_http["pages"]) == 1


@pytest.mark.asyncio
async def test_s2_reuters_skipped_before_5_link_slots(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    items = [
        *((f"Reuters {i}", f"https://news.google.com/rss/articles/R_{i}", "https://www.reuters.com") for i in range(4)),
        *((f"Local {i}", f"https://news.google.com/rss/articles/L_{i}", f"https://local{i}.example") for i in range(5)),
    ]
    resolved_tokens = []
    target_urls = [f"https://local{i}.example/story-{i}" for i in range(5)]

    def reply(req):
        if req.url.path == "/rss/search":
            return httpx.Response(200, content=rss_xml(items))
        if req.url.path.startswith("/rss/articles/"):
            resolved_tokens.append(req.url.path.rsplit("/", 1)[1])
            return default_google_reply(req)
        if req.method == "POST":
            return default_google_reply(req, target_urls)
        return default_google_reply(req)

    def page_reply(req):
        host = req.headers["host"]
        body = BASE_HTML.replace(
            b"</article>",
            f"<p>Delhi opened 20 labs on 2026-05-01 according to {host} field reporting.</p></article>".encode(),
        )
        return httpx.Response(200, headers={"content-type": "text/html"}, content=body)

    fallback_http["google_reply"] = reply
    fallback_http["page_handler"] = page_reply
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    assert resolved_tokens == ["L_0", "L_1", "L_2", "L_3", "L_4"]
    assert len(fallback_http["pages"]) == 3
    assert [p["host"] for p in res.json()["proofs"]] == ["local0.example", "local1.example", "local2.example"]


@pytest.mark.asyncio
async def test_s4_non_preferred_public_https_host_captured_with_metadata(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    fallback_http["html"] = (
        BASE_HTML
        .replace(b"</head>", b'<meta property="article:published_time" content="2026-12-10T09:00:00Z"></head>')
        .replace(b"</article>", b"<p>Delhi opened 20 labs on 2026-05-01 in all districts.</p></article>")
    )
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(
            200,
            content=rss_xml([("Civic Journal Report", "https://civic-journal.example/reports/delhi-labs", None)]),
        )
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "checked"
    assert data["search_notes"]["fallback_used"] is True
    assert data["search_notes"]["fallback_issue"] is None
    proof = data["proofs"][0]
    assert proof["url"] == "https://civic-journal.example/reports/delhi-labs"
    assert proof["host"] == "civic-journal.example"
    assert proof["site_name"] == "civic-journal.example"
    assert proof["title"] == "Civic Journal Report"
    assert proof["published_date"] == "2026-12-10"
    assert proof["provider"] == "google_news"
    assert proof["preferred"] is False


@pytest.mark.asyncio
async def test_s5_plain_queries_second_runs_only_when_first_zero_and_ignores_site_scope(fallback_http, monkeypatch):
    monkeypatch.setenv("GOOGLE_NEWS_SITE_SCOPE", "true")
    content_id, claim = await create_v3_claim(fallback_http)
    rss_queries = []

    def reply_second(req):
        if req.url.path == "/rss/search":
            rss_queries.append(req.url.params["q"])
            if len(rss_queries) == 1:
                return httpx.Response(200, content=rss_xml([]))
            return httpx.Response(
                200,
                content=rss_xml([("Report", "https://civic-journal.example/reports/delhi-labs", None)]),
            )
        return default_google_reply(req)

    fallback_http["google_reply"] = reply_second
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    assert rss_queries == [claim["search_queries"][0], claim["search_queries"][1]]
    assert all("site:" not in q and '"' not in q for q in rss_queries)

    # When first query retains >= 1 candidate, second query must NOT run
    rss_queries.clear()
    fallback_http["google_reply"] = lambda req: (
        (rss_queries.append(req.url.params["q"]) or httpx.Response(
            200, content=rss_xml([("Report", "https://civic-journal.example/reports/delhi-labs", None)])
        ))
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )
    res2 = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res2.status_code == 200
    assert rss_queries == [claim["search_queries"][0]]


@pytest.mark.asyncio
async def test_s3_fallback_blocks_redirect_to_private_address(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    fallback_http["dns_map"]["rebind.example"] = ["10.0.0.5"]
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(
            200,
            content=rss_xml([
                ("Redirect literal", "https://public-a.example/go", None),
                ("Redirect DNS private", "https://public-b.example/go", None),
            ]),
        )
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )

    def page_reply(req):
        if req.headers["host"] == "public-a.example":
            return httpx.Response(302, headers={"location": "https://10.0.0.5/internal"})
        if req.headers["host"] == "public-b.example":
            return httpx.Response(302, headers={"location": "https://rebind.example/internal"})
        raise AssertionError(f"Unexpected host reached HTTP: {req.headers['host']}")

    fallback_http["page_handler"] = page_reply
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    assert res.json()["outcome"] == "no_usable_evidence"
    assert res.json()["proofs"] == []
    assert "10.0.0.5" not in fallback_http["dns"]
    assert all(req.headers["host"] in {"public-a.example", "public-b.example"} for req in fallback_http["pages"])


@pytest.mark.asyncio
async def test_s3_fallback_rejects_non_html_and_oversized_download(fallback_http, monkeypatch):
    import app.evidence_capture as ec_cap

    config = Settings(_env_file=None, ARTICLE_MAX_DOWNLOAD_BYTES=200)
    from app.evidence_capture import validate_fallback_capture_url

    def fake_client(**kwargs):
        return httpx.AsyncClient(**kwargs)

    small_cap_service = ContentExtractionService(
        config,
        SafeFetcher(config, client_factory=fake_client, url_validator=validate_fallback_capture_url),
        include_metadata=True,
    )
    main.app.dependency_overrides[ec_cap.get_fallback_capture_service] = lambda: small_cap_service

    content_id, claim = await create_v3_claim(fallback_http)
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(
            200,
            content=rss_xml([
                ("PDF page", "https://docs.example/report.pdf", None),
                ("Huge page", "https://huge.example/giant.html", None),
            ]),
        )
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )

    def page_reply(req):
        if req.headers["host"] == "docs.example":
            return httpx.Response(200, headers={"content-type": "application/pdf"}, content=b"%PDF-1.7")
        return httpx.Response(200, headers={"content-type": "text/html"}, content=b"<html><body>" + b"x" * 500 + b"</body></html>")

    fallback_http["page_handler"] = page_reply
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    assert res.json()["outcome"] == "no_usable_evidence"
    assert res.json()["proofs"] == []


@pytest.mark.asyncio
async def test_s6_fallback_15s_timeout_discards_partial_work_and_sets_timeout(fallback_http, monkeypatch):
    import asyncio
    import app.evidence_check as ec

    monkeypatch.setattr(ec, "FALLBACK_TIMEOUT_SECONDS", 0.05)
    content_id, claim = await create_v3_claim(fallback_http)
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(
            200,
            content=rss_xml([
                ("Fast page", "https://fast.example/story", None),
                ("Slow page", "https://slow.example/story", None),
            ]),
        )
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )

    async def page_reply(req):
        if req.headers["host"] == "slow.example":
            await asyncio.sleep(0.2)
        return httpx.Response(200, headers={"content-type": "text/html"}, content=fallback_http["html"])

    fallback_http["page_handler"] = page_reply
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "no_usable_evidence"
    assert data["proofs"] == []
    assert data["search_notes"]["fallback_used"] is True
    assert data["search_notes"]["fallback_issue"] == "timeout"
    assert fallback_http["judge_calls"] == []


@pytest.mark.asyncio
async def test_fallback_skips_social_hosts_after_resolution_and_counts_them(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    items = [
        ("Wrapper X", "https://news.google.com/rss/articles/WRAP_X", "https://x.com"),
        ("Direct YouTube", "https://www.youtube.com/watch?v=123", None),
        ("Good paper", "https://civic-journal.example/reports/delhi-labs", None),
    ]

    def reply(req):
        if req.url.path == "/rss/search":
            return httpx.Response(200, content=rss_xml(items))
        if req.method == "POST":
            return default_google_reply(req, ["https://x.com/news/status/1"])
        return default_google_reply(req)

    fallback_http["google_reply"] = reply
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "checked"
    assert data["search_notes"]["social_skipped"] == 2
    assert [p["host"] for p in data["proofs"]] == ["civic-journal.example"]
    assert len(fallback_http["pages"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("tavily_reply,expected_issue", [
    (httpx.Response(401, json={}), "provider_denied"),
    (httpx.Response(429, json={}), "provider_rate_limited"),
    (httpx.Response(503, text="err"), "provider_unavailable"),
    (httpx.ReadTimeout("slow"), "provider_timeout"),
    (httpx.Response(200, content=b"bad"), "provider_invalid_response"),
])
async def test_e7_tavily_error_with_working_fallback_returns_200_checked(fallback_http, tavily_reply, expected_issue):
    content_id, claim = await create_v3_claim(fallback_http)
    fallback_http["tavily_reply"] = lambda _req: tavily_reply
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml([("Civic Report", "https://civic-journal.example/reports/delhi-labs", None)]))
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "checked"
    assert data["search_notes"]["fallback_used"] is True
    assert data["search_notes"]["fallback_issue"] is None
    assert data["search_notes"]["tavily_issue"] == expected_issue
    assert data["proofs"][0]["provider"] == "google_news"


@pytest.mark.asyncio
async def test_e8_blank_tavily_key_uses_fallback_or_returns_503_when_empty(fallback_http, monkeypatch):
    content_id, claim = await create_v3_claim(fallback_http)
    monkeypatch.setenv("TAVILY_API_KEY", "")

    # Blank key + fallback returns passage -> 200 checked
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml([("Civic Report", "https://civic-journal.example/reports/delhi-labs", None)]))
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )
    res_ok = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res_ok.status_code == 200
    assert res_ok.json()["outcome"] == "checked"
    assert res_ok.json()["search_notes"]["fallback_used"] is True
    assert res_ok.json()["search_notes"]["tavily_issue"] == "provider_not_configured"
    assert fallback_http["tavily_calls"] == []

    # Blank key + fallback empty -> 503 provider_not_configured
    fallback_http["google_reply"] = None
    res_empty = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res_empty.status_code == 503
    assert res_empty.json()["reason"] == "provider_not_configured"

    # Tavily 429 + fallback empty -> 503 provider_rate_limited
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-offline-secret-key")
    fallback_http["tavily_reply"] = lambda _req: httpx.Response(429, json={})
    res_429 = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res_429.status_code == 503
    assert res_429.json()["reason"] == "provider_rate_limited"


@pytest.mark.asyncio
async def test_e10_real_runs_fallback_below_3_passages_and_skips_at_3_or_more(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    two_tavily = [
        {"url": "https://apnews.com/1", "title": "T1", "score": 0.9,
         "content": "Delhi opened 20 labs on 2026-05-01 according to health ministry records."},
        {"url": "https://bbc.com/2", "title": "T2", "score": 0.8,
         "content": "Delhi opened 20 labs on 2026-05-01 in a citywide science initiative."},
    ]
    fallback_http["tavily_reply"] = lambda req: tavily_ok(
        two_tavily if json.loads(req.content)["query"] == claim["search_queries"][0] else []
    )
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml([("Civic Report", "https://civic-journal.example/reports/delhi-labs", None)]))
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )
    res_below = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res_below.status_code == 200
    d_below = res_below.json()
    assert d_below["search_notes"]["fallback_used"] is True
    assert d_below["search_notes"]["fallback_issue"] is None
    assert len(fallback_http["google_calls"]) == 1
    assert [p["host"] for p in d_below["proofs"]] == ["apnews.com", "bbc.com", "civic-journal.example"]

    # 3 or more Tavily passages -> NO Google request
    fallback_http["google_calls"].clear()
    three_tavily = two_tavily + [
        {"url": "https://thehindu.com/3", "title": "T3", "score": 0.7,
         "content": "Delhi opened 20 labs on 2026-05-01 with state laboratory funding."},
    ]
    fallback_http["tavily_reply"] = lambda req: tavily_ok(
        three_tavily if json.loads(req.content)["query"] == claim["search_queries"][0] else []
    )
    res_three = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res_three.status_code == 200
    assert res_three.json()["search_notes"]["fallback_used"] is False
    assert res_three.json()["search_notes"]["fallback_issue"] is None
    assert fallback_http["google_calls"] == []


@pytest.mark.asyncio
async def test_e11_empty_tavily_and_empty_fallback_returns_no_usable_evidence(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "no_usable_evidence"
    assert data["verdict"] == "not_enough_evidence"
    assert data["confidence"] == "not_very_sure"
    assert data["search_notes"]["fallback_used"] is True
    assert data["search_notes"]["fallback_issue"] is None
    assert fallback_http["judge_calls"] == []


@pytest.mark.asyncio
async def test_capture_disabled_sets_fallback_issue_and_makes_no_google_call(fallback_http, monkeypatch):
    monkeypatch.setenv("EVIDENCE_CAPTURE_ENABLED", "false")
    content_id, claim = await create_v3_claim(fallback_http)
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "no_usable_evidence"
    assert data["search_notes"]["fallback_used"] is False
    assert data["search_notes"]["fallback_issue"] == "capture_disabled"
    assert fallback_http["google_calls"] == []


@pytest.mark.asyncio
async def test_google_challenge_sets_provider_challenged_and_keeps_tavily_passages(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    one_tavily = [
        {"url": "https://apnews.com/1", "title": "T1", "score": 0.9,
         "content": "Delhi opened 20 labs on 2026-05-01 according to health ministry records."},
    ]
    fallback_http["tavily_reply"] = lambda req: tavily_ok(
        one_tavily if json.loads(req.content)["query"] == claim["search_queries"][0] else []
    )
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(
            200,
            content=rss_xml([("Challenged", "https://news.google.com/rss/articles/CHAL_1", "https://civic-journal.example")]),
        )
        if req.url.path == "/rss/search"
        else httpx.Response(200, text='<div class="g-recaptcha"></div>')
    )
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "checked"
    assert data["search_notes"]["fallback_used"] is True
    assert data["search_notes"]["fallback_issue"] == "provider_challenged"
    assert [p["host"] for p in data["proofs"]] == ["apnews.com"]


@pytest.mark.asyncio
async def test_fallback_caps_5_attempts_and_3_readable_pages(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    items = [(f"Story {i}", f"https://site{i}.example/story-{i}", None) for i in range(6)]
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml(items))
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )

    def page_reply(req):
        host = req.headers["host"]
        # First 3 fail capture (403); next 2 succeed; 6th must never be attempted because cap is 5 attempts.
        if host in {"site0.example", "site1.example", "site2.example"}:
            return httpx.Response(403, content=b"forbidden")
        body = BASE_HTML.replace(
            b"</article>",
            f"<p>Delhi opened 20 labs on 2026-05-01 confirmed by {host} staff.</p></article>".encode(),
        )
        return httpx.Response(200, headers={"content-type": "text/html"}, content=body)

    fallback_http["page_handler"] = page_reply
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    assert len(fallback_http["pages"]) == 5
    assert [p["host"] for p in res.json()["proofs"]] == ["site3.example", "site4.example"]


@pytest.mark.asyncio
async def test_google_other_failure_sets_failed_and_never_fails_check(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    fallback_http["google_reply"] = lambda _req: httpx.Response(503, text="google down")
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "no_usable_evidence"
    assert data["search_notes"]["fallback_used"] is True
    assert data["search_notes"]["fallback_issue"] == "failed"


@pytest.mark.asyncio
async def test_v1_v2_claim_without_search_queries_uses_fallback_query(fallback_http):
    from test_claim_storage import seed_v2_claim

    text = "It opened 20 labs on Tuesday."
    seeded = seed_v2_claim(fallback_http["database"], text)
    rss_queries = []

    def reply(req):
        if req.url.path == "/rss/search":
            rss_queries.append(req.url.params["q"])
            return httpx.Response(200, content=rss_xml([]))
        return default_google_reply(req)

    fallback_http["google_reply"] = reply
    res = await post_check({"content_id": seeded["content_id"], "claim_id": seeded["claims"][0]["id"]})
    assert res.status_code == 200
    assert rss_queries == [text]


@pytest.mark.asyncio
async def test_fallback_origin_exclusion_and_clean_s_pipeline(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    origin = "https://origin.example/story?id=1"
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(
            200,
            content=rss_xml([
                ("Origin match", "https://origin.example/story?id=1&utm_source=gn", None),
                ("Good fallback", "https://civic-journal.example/reports/delhi-labs", None),
            ]),
        )
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )
    res = await post_check({"content_id": content_id, "claim_id": claim["id"], "origin_url": origin})
    assert res.status_code == 200
    data = res.json()
    assert data["search_notes"]["origin_excluded"] == 1
    assert [p["host"] for p in data["proofs"]] == ["civic-journal.example"]
    assert len(fallback_http["pages"]) == 1

