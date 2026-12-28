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
    from app.preferred_sources import public_https_url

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
        ("Wrapper non-preferred hint", "https://news.google.com/rss/articles/WRAP_1?oc=5", "https://regional-paper.example"),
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
async def test_s5_plain_queries_second_runs_only_when_first_zero_and_never_uses_site_scope(fallback_http):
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


@pytest.mark.asyncio
async def test_step2_shared_cap_of_5_concurrent_captures_with_old_capture_service(monkeypatch):
    import asyncio
    from app.evidence_capture import get_capture_service, get_fallback_capture_service

    for name, value in {
        "CLAIM_STORAGE_ENABLED": "true",
        "EVIDENCE_SEARCH_ENABLED": "true",
        "EVIDENCE_JUDGE_ENABLED": "true",
        "EVIDENCE_CAPTURE_ENABLED": "true",
        "ARTICLES_MAX_CONCURRENT_EXTRACTIONS": "5",
        "GROQ_API_KEY": "offline-groq-claim-key",
        "GROQ_EVIDENCE_API_KEY": "offline-groq-judge-key",
        "GROQ_CLAIM_MODEL": "openai/gpt-oss-120b",
        "TAVILY_API_KEY": "",
        "APPWRITE_ENDPOINT": "https://test.cloud.appwrite.io/v1",
        "APPWRITE_PROJECT_ID": "offline-project",
        "APPWRITE_DATABASE_ID": "offline-db",
        "APPWRITE_API_KEY": "offline-storage-key",
    }.items():
        monkeypatch.setenv(name, value)

    get_capture_service.cache_clear()
    get_fallback_capture_service.cache_clear()
    main.app.dependency_overrides.pop(get_capture_service, None)
    main.app.dependency_overrides.pop(get_fallback_capture_service, None)

    database = AppwriteHTTP()
    active_captures = 0
    max_active_captures = 0
    capture_hosts: list[str] = []
    entered_4 = asyncio.Event()
    entered_5 = asyncio.Event()
    release = asyncio.Event()

    def dns(host, port, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (PUBLIC_IP, port))]

    async def handle(request):
        nonlocal active_captures, max_active_captures
        if request.url.host == "news.google.com":
            if request.url.path == "/rss/search":
                return httpx.Response(
                    200,
                    content=rss_xml([("Fallback page", "https://civic-journal.example/blocked-6th", None)]),
                )
            return default_google_reply(request)
        if request.url.host == PUBLIC_IP:
            active_captures += 1
            max_active_captures = max(max_active_captures, active_captures)
            capture_hosts.append(request.headers["host"])
            if active_captures == 4:
                entered_4.set()
            if active_captures == 5:
                entered_5.set()
            try:
                await release.wait()
            finally:
                active_captures -= 1
            return httpx.Response(200, headers={"content-type": "text/html"}, content=BASE_HTML)
        return await database.handle(request)

    monkeypatch.setattr(socket, "getaddrinfo", dns)
    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", transport.handle_async_request)
    real_client = httpx.AsyncClient

    def client(*args, **kwargs):
        kwargs.setdefault("transport", transport)
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)

    async def post_capture(url):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=main.app, client=("127.0.0.1", 1234)),
            base_url="http://localhost",
        ) as c:
            return await c.post("/api/evidence/capture", json={"url": url})

    try:
        database.proposal = {"items": [{
            "kind": "claim",
            "source_sentence": "Delhi opened 20 labs on 2026-05-01.",
            "claim_text": "Delhi opened 20 labs on 2026-05-01.",
            "sensitive_domain": None,
            "search_queries": ["Delhi 20 labs May 2026", "Delhi labs 2026", "Delhi labs check"],
        }]}
        created = await post("Delhi opened 20 labs on 2026-05-01.", str(uuid4()))
        assert created.status_code == 200
        cid = created.json()["content_id"]
        claim_id = created.json()["claims"][0]["id"]

        # Part 1: Hold 5 captures on /api/evidence/capture; 6th via /api/evidence/check fallback gets busy (never enters HTTP).
        held_5 = [asyncio.create_task(post_capture(f"https://apnews.com/article/hold-{i}")) for i in range(5)]
        await asyncio.wait_for(entered_5.wait(), 30.0)
        res_6th = await post_check({"content_id": cid, "claim_id": claim_id})
        assert res_6th.status_code == 503
        assert res_6th.json()["reason"] == "provider_not_configured"
        assert max_active_captures == 5, (
            f"hosts={capture_hosts} same={get_capture_service()._slots is get_fallback_capture_service()._slots} "
            f"val={get_capture_service()._slots._value}"
        )
        assert "civic-journal.example" not in capture_hosts
        release.set()
        held_replies = await asyncio.wait_for(asyncio.gather(*held_5), 30.0)
        assert all(r.status_code == 200 for r in held_replies)
        await asyncio.sleep(0)

        # Part 2: Hold 4 on /capture, let fallback /check take the 5th slot, then 6th on /capture gets busy.
        entered_4.clear()
        entered_5.clear()
        release.clear()
        capture_hosts.clear()
        held_4 = [asyncio.create_task(post_capture(f"https://apnews.com/article/hold-{i}")) for i in range(4)]
        await asyncio.wait_for(entered_4.wait(), 30.0)
        fb_task = asyncio.create_task(post_check({"content_id": cid, "claim_id": claim_id}))
        await asyncio.wait_for(entered_5.wait(), 30.0)
        assert "civic-journal.example" in capture_hosts
        cap_6th = await post_capture("https://apnews.com/article/busy-6th")
        assert cap_6th.status_code == 503
        assert cap_6th.json()["reason"] == "busy"
        assert max_active_captures == 5, f"part2 hosts={capture_hosts}"
        release.set()
        await asyncio.wait_for(asyncio.gather(*held_4, fb_task), 30.0)
    finally:
        release.set()
        get_capture_service.cache_clear()
        get_fallback_capture_service.cache_clear()


@pytest.mark.asyncio
async def test_step3_a_fallback_blocks_https_to_http_downgrade_and_continues(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml([
            ("Downgrade", "https://downgrade.example/go", None),
            ("Good next", "https://good-next.example/story", None),
        ]))
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )

    def page_reply(req):
        if req.headers["host"] == "downgrade.example":
            return httpx.Response(302, headers={"location": "http://downgrade.example/plain"})
        return httpx.Response(200, headers={"content-type": "text/html"}, content=fallback_http["html"])

    fallback_http["page_handler"] = page_reply
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "checked"
    assert [p["host"] for p in data["proofs"]] == ["good-next.example"]


@pytest.mark.asyncio
async def test_step3_b_fallback_blocks_6_redirects_and_continues(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml([
            ("Too many hops", "https://hops.example/0", None),
            ("Good next", "https://good-next.example/story", None),
        ]))
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )

    def page_reply(req):
        if req.headers["host"] == "hops.example":
            step = int(req.url.path.lstrip("/"))
            return httpx.Response(302, headers={"location": f"https://hops.example/{step + 1}"})
        return httpx.Response(200, headers={"content-type": "text/html"}, content=fallback_http["html"])

    fallback_http["page_handler"] = page_reply
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "checked"
    assert [p["host"] for p in data["proofs"]] == ["good-next.example"]
    assert sum(1 for r in fallback_http["pages"] if r.headers["host"] == "hops.example") == 6


@pytest.mark.asyncio
async def test_step3_c_fallback_rejects_gzip_content_encoding_and_continues(fallback_http):
    import gzip

    content_id, claim = await create_v3_claim(fallback_http)
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml([
            ("Gzipped", "https://gzipped.example/page", None),
            ("Good next", "https://good-next.example/story", None),
        ]))
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )

    def page_reply(req):
        if req.headers["host"] == "gzipped.example":
            return httpx.Response(
                200,
                headers={"content-type": "text/html", "content-encoding": "gzip"},
                content=gzip.compress(fallback_http["html"]),
            )
        return httpx.Response(200, headers={"content-type": "text/html"}, content=fallback_http["html"])

    fallback_http["page_handler"] = page_reply
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "checked"
    assert [p["host"] for p in data["proofs"]] == ["good-next.example"]


@pytest.mark.asyncio
async def test_step3_d_fallback_skips_page_exceeding_10s_timeout_and_continues(fallback_http):
    import asyncio
    from app.evidence_capture import get_fallback_capture_service, validate_fallback_capture_url

    # Inject a short per-page timeout (0.05s) on SafeFetcher/ContentExtractionService while keeping
    # FALLBACK_TIMEOUT_SECONDS at 15.0s so candidate 1 times out and candidate 2 succeeds.
    config = Settings(_env_file=None, ARTICLE_FETCH_TIMEOUT_SECONDS=0.05)
    short_page_service = ContentExtractionService(
        config,
        SafeFetcher(config, client_factory=lambda **kw: httpx.AsyncClient(**kw), url_validator=validate_fallback_capture_url),
        include_metadata=True,
    )
    main.app.dependency_overrides[get_fallback_capture_service] = lambda: short_page_service

    content_id, claim = await create_v3_claim(fallback_http)
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml([
            ("Slow page", "https://slow-page.example/story", None),
            ("Good next", "https://good-next.example/story", None),
        ]))
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )

    async def page_reply(req):
        if req.headers["host"] == "slow-page.example":
            await asyncio.sleep(0.2)
        return httpx.Response(200, headers={"content-type": "text/html"}, content=fallback_http["html"])

    fallback_http["page_handler"] = page_reply
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "checked"
    assert data["search_notes"]["fallback_issue"] is None
    assert [p["host"] for p in data["proofs"]] == ["good-next.example"]


@pytest.mark.asyncio
async def test_step3_e_wrapper_resolving_to_unsafe_google_or_social_never_captured(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    # Part 1: 4 bad wrappers (creds, http, localhost, news.google.com) + 1 good = 5 wrappers (fits MAX_GOOGLE_LINKS=5).
    items_bad4 = [
        (f"Wrap {i}", f"https://news.google.com/rss/articles/W_{i}", f"https://pub{i}.example")
        for i in range(5)
    ]
    resolved_bad4 = [
        "https://user:pass@bad.example/a",
        "http://bad.example/a",
        "https://localhost/x",
        "https://news.google.com/topics/ABC",
        "https://good-next.example/story",
    ]
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml(items_bad4))
        if req.url.path == "/rss/search"
        else default_google_reply(req, resolved_bad4)
        if req.method == "POST"
        else default_google_reply(req)
    )
    res1 = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res1.status_code == 200
    d1 = res1.json()
    assert d1["outcome"] == "checked"
    assert [p["host"] for p in d1["proofs"]] == ["good-next.example"]
    assert fallback_http["dns"] == ["good-next.example"]
    assert len(fallback_http["pages"]) == 1

    # Part 2: wrapper resolving to social host is never captured + counted in social_skipped; next wrapper succeeds.
    fallback_http["dns"].clear()
    fallback_http["pages"].clear()
    items_social = [
        ("Social wrap", "https://news.google.com/rss/articles/WS_0", "https://pub0.example"),
        ("Good wrap", "https://news.google.com/rss/articles/WS_1", "https://pub1.example"),
    ]
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml(items_social))
        if req.url.path == "/rss/search"
        else default_google_reply(req, ["https://x.com/user/status/1", "https://good-next.example/story"])
        if req.method == "POST"
        else default_google_reply(req)
    )
    res2 = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res2.status_code == 200
    d2 = res2.json()
    assert d2["outcome"] == "checked"
    assert d2["search_notes"]["social_skipped"] == 1
    assert [p["host"] for p in d2["proofs"]] == ["good-next.example"]
    assert fallback_http["dns"] == ["good-next.example"]
    assert len(fallback_http["pages"]) == 1


@pytest.mark.asyncio
async def test_step3_f_fallback_blocks_second_hop_redirect_to_private_address_and_continues(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    fallback_http["dns_map"]["rebind2.example"] = ["10.0.0.5"]
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml([
            ("Two-hop private literal", "https://hop1a.example/start", None),
            ("Two-hop private DNS", "https://hop1b.example/start", None),
            ("Good next", "https://good-next.example/story", None),
        ]))
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )

    def page_reply(req):
        host = req.headers["host"]
        if host == "hop1a.example":
            return httpx.Response(302, headers={"location": "https://hop2a.example/mid"})
        if host == "hop2a.example":
            return httpx.Response(302, headers={"location": "https://10.0.0.5/secret"})
        if host == "hop1b.example":
            return httpx.Response(302, headers={"location": "https://hop2b.example/mid"})
        if host == "hop2b.example":
            return httpx.Response(302, headers={"location": "https://rebind2.example/secret"})
        return httpx.Response(200, headers={"content-type": "text/html"}, content=fallback_http["html"])

    fallback_http["page_handler"] = page_reply
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "checked"
    assert [p["host"] for p in data["proofs"]] == ["good-next.example"]
    assert "10.0.0.5" not in fallback_http["dns"]
    assert not any(r.headers["host"] == "rebind2.example" for r in fallback_http["pages"])


@pytest.mark.asyncio
async def test_step4_c29_queries_run_counts_tavily_plus_google_searches(fallback_http, monkeypatch):
    content_id, claim = await create_v3_claim(fallback_http)

    # 1. Fallback-only (blank Tavily key), 1 Google search -> queries_run=1, queries_failed=0
    monkeypatch.setenv("TAVILY_API_KEY", "")
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml([("Civic", "https://civic-journal.example/reports/delhi-labs", None)]))
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )
    r1 = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert r1.status_code == 200
    assert r1.json()["search_notes"]["queries_run"] == 1
    assert r1.json()["search_notes"]["queries_failed"] == 0

    # 2. Fallback-only (blank Tavily key), 2 Google searches -> queries_run=2, queries_failed=0
    rss_count = 0

    def two_search_google(req):
        nonlocal rss_count
        if req.url.path == "/rss/search":
            rss_count += 1
            if rss_count == 1:
                return httpx.Response(200, content=rss_xml([]))
            return httpx.Response(200, content=rss_xml([("Civic", "https://civic-journal.example/reports/delhi-labs", None)]))
        return default_google_reply(req)

    fallback_http["google_reply"] = two_search_google
    r2 = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert r2.status_code == 200
    assert r2.json()["search_notes"]["queries_run"] == 2
    assert r2.json()["search_notes"]["queries_failed"] == 0

    # 3. Tavily 3 queries (1 fails -> queries_failed=1) + 1 Google search -> queries_run=4, queries_failed=1
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-offline-secret-key")
    fallback_http["tavily_reply"] = lambda req: (
        httpx.Response(500) if json.loads(req.content)["query"] == claim["search_queries"][1] else tavily_ok([])
    )
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(200, content=rss_xml([("Civic", "https://civic-journal.example/reports/delhi-labs", None)]))
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )
    r3 = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert r3.status_code == 200
    assert r3.json()["search_notes"]["queries_run"] == 4
    assert r3.json()["search_notes"]["queries_failed"] == 1

    # 4. EVIDENCE_CAPTURE_ENABLED off after 3 Tavily queries -> queries_run=3
    monkeypatch.setenv("EVIDENCE_CAPTURE_ENABLED", "false")
    fallback_http["tavily_reply"] = lambda _req: tavily_ok([])
    r4 = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert r4.status_code == 200
    assert r4.json()["search_notes"]["queries_run"] == 3


@pytest.mark.asyncio
async def test_fallback_excludes_origin_after_redirect(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    origin = "https://origin-final.example/original-story"
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(
            200,
            content=rss_xml([
                ("Redirects to origin", "https://mirror.example/go", None),
                ("Ind 1", "https://ind1.example/story", None),
                ("Ind 2", "https://ind2.example/story", None),
                ("Ind 3", "https://ind3.example/story", None),
            ]),
        )
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )

    def page_reply(req):
        host = req.headers["host"]
        if host == "mirror.example":
            return httpx.Response(302, headers={"location": origin})
        body = BASE_HTML.replace(
            b"</article>",
            f"<p>Delhi opened 20 labs on 2026-05-01 verified uniquely by {host}.</p></article>".encode(),
        )
        return httpx.Response(200, headers={"content-type": "text/html"}, content=body)

    fallback_http["page_handler"] = page_reply
    res = await post_check({"content_id": content_id, "claim_id": claim["id"], "origin_url": origin})
    assert res.status_code == 200
    data = res.json()
    assert data["search_notes"]["origin_excluded"] == 1
    assert [p["host"] for p in data["proofs"]] == ["ind1.example", "ind2.example", "ind3.example"]


@pytest.mark.asyncio
async def test_fallback_excludes_origin_via_canonical_link(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    origin = "https://origin-canon.example/original-story"
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(
            200,
            content=rss_xml([
                ("Canonical is origin", "https://reprint.example/story", None),
                ("Independent", "https://civic-journal.example/reports/delhi-labs", None),
            ]),
        )
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )

    def page_reply(req):
        content = fallback_http["html"]
        if req.headers["host"] == "reprint.example":
            content = content.replace(b"</head>", f'<link rel="canonical" href="{origin}"></head>'.encode())
        return httpx.Response(200, headers={"content-type": "text/html"}, content=content)

    fallback_http["page_handler"] = page_reply
    res = await post_check({"content_id": content_id, "claim_id": claim["id"], "origin_url": origin})
    assert res.status_code == 200
    data = res.json()
    assert data["search_notes"]["origin_excluded"] == 1
    assert [p["host"] for p in data["proofs"]] == ["civic-journal.example"]


@pytest.mark.asyncio
async def test_fallback_excludes_identical_saved_content(fallback_http):
    sentence = "Delhi opened 20 labs on 2026-05-01 for public health."
    identical_html = (
        b"<html><head><title>Same</title></head><body><article>"
        b"<p>Without requiring synchronous block propagation. </p>" * 25
        + b"<p>" + sentence.encode() + b"</p></article></body></html>"
    )
    fallback_http["page_handler"] = lambda _req: httpx.Response(
        200, headers={"content-type": "text/html"}, content=identical_html
    )
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(
            200,
            content=rss_xml([("Same article copy", "https://same-source.example/article", None)]),
        )
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )
    from app.extraction.article_text import ArticleTextExtractor
    extracted = (await ArticleTextExtractor().extract_html(identical_html, "https://same-source.example/article")).text
    fallback_http["database"].proposal = {"items": [{
        "kind": "claim",
        "source_sentence": sentence,
        "claim_text": sentence,
        "sensitive_domain": None,
        "search_queries": ["Delhi 20 labs May 2026", "Delhi labs public health", "Delhi labs opened"],
    }]}
    stored_same = await post(extracted, str(uuid4()))
    assert stored_same.status_code == 200
    same_cid = stored_same.json()["content_id"]
    same_claim_id = stored_same.json()["claims"][0]["id"]

    res_same = await post_check({"content_id": same_cid, "claim_id": same_claim_id})
    assert res_same.status_code == 200
    assert res_same.json()["outcome"] == "no_usable_evidence"
    assert res_same.json()["search_notes"]["origin_excluded"] == 1


@pytest.mark.asyncio
async def test_fallback_busy_capture_skips_candidate_and_continues(fallback_http, monkeypatch):
    from app.content_extraction import result as extract_result
    from app.evidence_capture import get_fallback_capture_service

    content_id, claim = await create_v3_claim(fallback_http)
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(
            200,
            content=rss_xml([
                ("Busy first", "https://busy-first.example/story", None),
                ("Good second", "https://good-second.example/story", None),
            ]),
        )
        if req.url.path == "/rss/search"
        else default_google_reply(req)
    )
    service = main.app.dependency_overrides[get_fallback_capture_service]()
    orig_extract = service.extract

    async def busy_first(url: str):
        if url == "https://busy-first.example/story":
            return extract_result("busy")
        return await orig_extract(url)

    monkeypatch.setattr(service, "extract", busy_first)
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "checked"
    assert data["search_notes"]["fallback_issue"] is None
    assert [p["host"] for p in data["proofs"]] == ["good-second.example"]


@pytest.mark.asyncio
async def test_search_providers_never_receive_groq_keys(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(
            200,
            content=rss_xml([
                ("Civic wrap", "https://news.google.com/rss/articles/GW_0", "https://civic-journal.example"),
            ]),
        )
        if req.url.path == "/rss/search"
        else default_google_reply(req, ["https://civic-journal.example/reports/delhi-labs"])
    )
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    assert len(fallback_http["tavily_calls"]) == 3
    assert len(fallback_http["google_calls"]) == 3
    for req in fallback_http["tavily_calls"] + fallback_http["google_calls"]:
        wire = f"{req.url} {dict(req.headers)} {req.content.decode('utf-8', errors='replace')}"
        assert "offline-groq-claim-key" not in wire
        assert "offline-groq-judge-key" not in wire


@pytest.mark.asyncio
async def test_google_fallback_title_lone_surrogate_replaced_and_keeps_control_char(fallback_http, monkeypatch):
    import app.evidence_check as ec

    content_id, claim = await create_v3_claim(fallback_http)

    async def fake_google_candidates(_client, _query, _config, query_index=0):
        return {
            "https://civic-journal.example/reports/delhi-labs": {
                "url": "https://civic-journal.example/reports/delhi-labs",
                "title": "Fallback\ud800Ctrl\x07Title",
                "source_domain": "civic-journal.example",
                "query_indexes": [query_index],
                "discovery_url": None,
            }
        }, {"social_skipped": 0, "discovery_pages_examined": 0}

    monkeypatch.setattr(ec, "google_candidates", fake_google_candidates)
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "checked"
    assert data["proofs"][0]["title"] == "Fallback\ufffdCtrl\x07Title"


@pytest.mark.asyncio
async def test_google_fallback_passage_with_tavily_marker_stays_one_passage(fallback_http):
    content_id, claim = await create_v3_claim(fallback_http)
    expected = "Delhi officials opened new public labs in all wards. [...] Officials confirmed 20 labs opened on 2026-05-01."
    fallback_http["html"] = BASE_HTML.replace(b"</article>", f"<p>{expected}</p></article>".encode())
    fallback_http["google_reply"] = lambda req: (
        httpx.Response(
            200,
            content=rss_xml([
                ("Civic report", "https://news.google.com/rss/articles/GW_MARKER", "https://civic-journal.example"),
            ]),
        )
        if req.url.path == "/rss/search"
        else default_google_reply(req, ["https://civic-journal.example/reports/marker"])
    )
    res = await post_check({"content_id": content_id, "claim_id": claim["id"]})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "checked"
    assert data["search_notes"]["passages_judged"] == 1
    assert len(fallback_http["judge_calls"]) == 1
    judge_passages = json.loads(json.loads(fallback_http["judge_calls"][0].content)["messages"][-1]["content"])["passages"]
    assert [p["text"] for p in judge_passages] == [expected]
    assert [p["quote"] for p in data["proofs"]] == [expected]


@pytest.mark.asyncio
async def test_text_check_t2_typed_fallback_drops_non_english_and_keeps_matching_saved_text(fallback_http, monkeypatch):
    import app.evidence_check as ec

    # >= 100 words so Trafilatura keeps the page text; identical to saved typed text.
    saved_text = " ".join(
        f"Delhi opened twenty new public science laboratories across ward {i} on May 1, 2026."
        for i in range(1, 10)
    )
    assert len(saved_text) <= 2000

    fallback_http["database"].proposal = {"items": [{
        "kind": "claim",
        "source_sentence": "Delhi opened twenty new public science laboratories across ward 1 on May 1, 2026.",
        "claim_text": "Delhi opened 20 public science laboratories on May 1, 2026.",
        "sensitive_domain": None,
        "search_queries": ["Delhi 20 public science labs"],
    }]}
    created = await post(saved_text, str(uuid4()), input_kind="typed")
    assert created.status_code == 200
    cid = created.json()["content_id"]
    claim_id = created.json()["claims"][0]["id"]

    async def fake_google_candidates(_client, _query, _config, query_index=0):
        if query_index > 0:
            return {}, {"social_skipped": 0, "discovery_pages_examined": 0}
        return {
            "https://hindi.example/reports/1": {
                "url": "https://hindi.example/reports/1",
                "title": "Hindi Report",
                "source_domain": "hindi.example",
                "query_indexes": [0],
                "discovery_url": None,
            },
            "https://civic-journal.example/reports/2": {
                "url": "https://civic-journal.example/reports/2",
                "title": "English Report",
                "source_domain": "civic-journal.example",
                "query_indexes": [0],
                "discovery_url": None,
            },
        }, {"social_skipped": 0, "discovery_pages_examined": 0}

    monkeypatch.setattr(ec, "google_candidates", fake_google_candidates)
    hindi_body = "News: " + " ".join(
        "दिल्ली में मई में बीस नई सार्वजनिक विज्ञान प्रयोगशालाएं खोली गईं।" for _ in range(25)
    )
    hindi_html = BASE_HTML.replace(
        b"</article>",
        f"<p>{hindi_body}</p></article>".encode("utf-8"),
    )
    english_html = BASE_HTML.replace(
        b"</article>",
        f"<p>{saved_text}</p></article>".encode("utf-8"),
    )
    page_counter = {"n": 0}

    def page_handler(_request):
        page_counter["n"] += 1
        body = hindi_html if page_counter["n"] == 1 else english_html
        return httpx.Response(200, headers={"content-type": "text/html"}, content=body)

    fallback_http["page_handler"] = page_handler
    res = await post_check({"content_id": cid, "claim_id": claim_id})
    assert res.status_code == 200
    data = res.json()
    assert data["outcome"] == "checked"
    assert data["search_notes"]["origin_excluded"] == 0
    assert len(data["proofs"]) >= 1
    assert {p["host"] for p in data["proofs"]} == {"civic-journal.example"}
    assert any("Delhi opened twenty new public science laboratories" in p["quote"] for p in data["proofs"])



