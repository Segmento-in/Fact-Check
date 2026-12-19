"""Search through the public HTTP API; replace external HTTP only."""
import asyncio
import gzip
import json
from uuid import uuid4

import httpx
import pytest

import app.main as main
from test_claim_storage import AppwriteHTTP, post, seed_v2_claim


@pytest.fixture
def discovery(monkeypatch):
    for name, value in {
        "CLAIM_STORAGE_ENABLED": "true", "EVIDENCE_SEARCH_ENABLED": "true",
        "GROQ_API_KEY": "offline-groq-key", "NEWSAPI_API_KEY": "offline-search-key",
        "APPWRITE_ENDPOINT": "https://test.cloud.appwrite.io/v1",
        "APPWRITE_PROJECT_ID": "offline-project", "APPWRITE_DATABASE_ID": "offline-db",
        "APPWRITE_API_KEY": "offline-storage-key",
    }.items():
        monkeypatch.setenv(name, value)
    database = AppwriteHTTP()
    calls = []
    state = {"database": database, "calls": calls, "reply": None, "wait": None}

    async def handle(request):
        if request.url.host != "newsapi.org":
            return await database.handle(request)
        calls.append(request)
        assert request.method == "GET" and request.url.path == "/v2/everything"
        assert request.headers["X-Api-Key"] == "offline-search-key"
        assert "apiKey" not in request.url.params
        if state["wait"]:
            await state["wait"]()
        if state["reply"]:
            result = state["reply"](request)
            if isinstance(result, Exception):
                raise result
            return result
        return httpx.Response(200, json={"status": "ok", "totalResults": 1, "articles": [
            {"title": "Fixture page", "url": "https://apnews.com/article/fixture-page"},
        ]})

    transport = httpx.MockTransport(handle)
    real_client = httpx.AsyncClient

    def client(*args, **kwargs):
        kwargs.setdefault("transport", transport)
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)
    return state


async def saved():
    response = await post("Delhi is in India. It has 20 labs. I like tea.", str(uuid4()))
    assert response.status_code == 200
    body = response.json()
    return {"content_id": body["content_id"], "claim_id": body["claims"][0]["id"], "provider": "newsapi"}


async def search(body, *, host="localhost", peer="127.0.0.1"):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app, client=(peer, 1234)),
                                 base_url=f"http://{host}") as client:
        return await client.post("/api/evidence/search", json=body)


@pytest.mark.asyncio
async def test_saved_claim_search_returns_candidate_page_without_fetching_it(discovery):
    request = await saved()
    response = await search(request)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok" and data["outcome"] == "candidates_found"
    assert data["content_id"] == request["content_id"]
    assert data["claim"]["id"] == request["claim_id"]
    assert data["claim"]["claim_text"] == "Delhi is in India."
    assert data["candidates"][0]["url"] == "https://apnews.com/article/fixture-page"
    assert len(discovery["calls"]) == 2
    assert all(call.url.params["domains"] == "apnews.com,reuters.com,fec.gov,nist.gov,arxiv.org,github.com,arstechnica.com,factcheck.org,timesofindia.indiatimes.com,hindustantimes.com"
               for call in discovery["calls"])
    assert not {"evidence", "verdict", "confidence", "report_id"}.intersection(data)
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.asyncio
async def test_discovery_rejects_lookalikes_unsafe_and_wrapper_urls_and_merges_duplicates(discovery):
    request = await saved()
    urls = [
        "https://APNEWS.com:443/article/allowed#one", "https://apnews.com/article/allowed#two",
        "https://www.reuters.com/world/fixture",
        "https://apnews.com.evil.example/article/one", "https://evil-apnews.com/article/one",
        "https://news.google.com/rss/articles/wrapper", "http://apnews.com/article/plaintext",
        "https://user:password@apnews.com/article/one", "https://apnews.com:8443/article/one",
        "https://apnews.com\\@evil.example/one", "https://apnews.com\t.evil.example/one",
        "https://127.0.0.1/page", "file:///private", "https://apnews.com/",
    ]
    discovery["reply"] = lambda _: httpx.Response(200, json={"status": "ok", "totalResults": len(urls),
        "articles": [{"url": url, "title": "Fixture"} for url in urls]})
    response = await search(request)
    assert response.status_code == 200
    assert response.json()["candidates"] == [
        {"url": "https://apnews.com/article/allowed", "title": "Fixture", "source_domain": "apnews.com", "query_indexes": [0, 1]},
        {"url": "https://www.reuters.com/world/fixture", "title": "Fixture", "source_domain": "reuters.com", "query_indexes": [0, 1]},
    ]


@pytest.mark.asyncio
async def test_provider_error_body_is_could_not_finish_not_successful_empty_search(discovery):
    request = await saved()
    discovery["reply"] = lambda _: httpx.Response(200, json={
        "status": "error", "code": "rateLimited", "message": "private provider detail", "articles": [],
    })
    response = await search(request)
    assert response.status_code == 503
    assert response.json()["status"] == "could_not_finish"
    assert response.json()["reason"] == "provider_rate_limited"
    assert response.json()["outcome"] is None and response.json()["candidates"] == []
    assert "private provider detail" not in response.text


@pytest.mark.asyncio
async def test_ambiguous_claim_stays_flagged_and_does_not_spend_search_quota(discovery):
    text = "Delhi is in India. It has 20 labs."
    data = seed_v2_claim(discovery["database"], text, claims=[{
        "claim_text": "It has 20 labs.", "original_sentence": "It has 20 labs.",
        "place_in_content": 1, "previous_sentence": "Delhi is in India.",
        "start": 19, "end": 34, "sentence_start": 19, "sentence_end": 34,
        "sensitive_domain": None, "needs_review": True,
        "review_reasons": ["unresolved_reference"],
        "proposal_spans": [{"quote": "It has 20 labs.", "start": 19, "end": 34,
                            "kind": "claim", "sensitive_domain": None}],
    }])
    claim = data["claims"][0]
    response = await search({"content_id": data["content_id"], "claim_id": claim["id"], "provider": "newsapi"})
    assert response.status_code == 409
    assert response.json()["reason"] == "claim_needs_review"
    assert response.json()["claim"] == claim
    assert response.json()["claim"]["previous_sentence"] == "Delhi is in India."
    assert discovery["calls"] == []


@pytest.mark.asyncio
async def test_excess_search_is_busy_without_queueing_or_spending_provider_quota(discovery):
    request = await saved()
    entered, release = asyncio.Event(), asyncio.Event()

    async def wait():
        if len(discovery["calls"]) >= 3:
            entered.set()
        await release.wait()

    discovery["wait"] = wait
    running = [asyncio.create_task(search(request)) for _ in range(3)]
    try:
        await asyncio.wait_for(entered.wait(), 1)
        try:
            extra = await asyncio.wait_for(search(request), 0.1)
        except TimeoutError:
            pytest.fail("Extra search waited instead of returning busy")
        assert extra.status_code == 503 and extra.json()["reason"] == "busy"
        assert len(discovery["calls"]) == 3
    finally:
        release.set()
        replies = await asyncio.gather(*running)
    assert all(reply.status_code == 200 for reply in replies)
    assert (await search(request)).status_code == 200


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [
    {"articles": []},
    {"status": "ok", "totalResults": True, "articles": []},
    {"status": "ok", "totalResults": 0, "articles": [{"title": "Fixture", "url": "https://apnews.com/article/one"}]},
    {"status": "ok", "totalResults": 1, "articles": ["not an article"]},
    {"status": "ok", "totalResults": 1, "articles": [{"url": "https://apnews.com/article/one", "title": 42}]},
    [],
])
async def test_malformed_search_reply_is_failure_not_empty_or_fabricated_candidates(discovery, payload):
    request = await saved()
    discovery["reply"] = lambda _: httpx.Response(200, json=payload)
    response = await search(request)
    assert response.status_code == 502
    assert response.json()["status"] == "could_not_finish"
    assert response.json()["reason"] == "provider_invalid_response"
    assert response.json()["candidates"] == []


@pytest.mark.asyncio
async def test_remote_request_is_rejected_before_parsing_its_body(discovery):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app, client=("203.0.113.1", 1234)),
                                 base_url="http://localhost") as client:
        response = await client.post("/api/evidence/search", content=b"not JSON", headers={"Content-Type": "application/json"})
    assert response.status_code == 403 and response.json()["reason"] == "local_only"
    assert discovery["calls"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["gzip", "too_large", "timeout", "rate_limit", "denied"])
async def test_search_provider_bounds_and_failures_are_explicit(discovery, kind):
    request = await saved()
    responses = {
        "gzip": (httpx.Response(200, content=gzip.compress(b'{"status":"ok","totalResults":0,"articles":[]}'),
                                headers={"Content-Encoding": "gzip"}), 502, "provider_invalid_response"),
        "too_large": (httpx.Response(200, content=b" " * 524289), 502, "provider_invalid_response"),
        "timeout": (httpx.ReadTimeout("private upstream detail"), 504, "provider_timeout"),
        "rate_limit": (httpx.Response(429, json={"message": "private upstream detail"}), 503, "provider_rate_limited"),
        "denied": (httpx.Response(401, json={"message": "private upstream detail"}), 503, "provider_denied"),
    }
    reply, code, reason = responses[kind]
    discovery["reply"] = lambda _: reply
    response = await search(request)
    assert response.status_code == code
    assert response.json()["status"] == "could_not_finish" and response.json()["reason"] == reason
    assert response.json()["candidates"] == []
    assert "private upstream detail" not in response.text


async def saved_text(discovery, text):
    discovery["database"].proposal = {"items": [
        {"kind": "claim", "source_sentence": text, "claim_text": text,
         "sensitive_domain": None, "search_queries": [text[:200]]},
    ]}
    response = await post(text, str(uuid4()))
    assert response.status_code == 200
    data = response.json()
    return {"content_id": data["content_id"], "claim_id": data["claims"][0]["id"], "provider": "newsapi"}


@pytest.mark.asyncio
async def test_queries_keep_names_numbers_dates_and_negation_as_literal_data(discovery):
    text = "NASA did not report -3.5% growth on 2024-03-01."
    request = await saved_text(discovery, text)
    response = await search(request)
    assert response.status_code == 200
    assert response.json()["claim"]["claim_text"] == text
    assert response.json()["queries"] == [
        '"NASA did not report -3.5% growth on 2024-03-01"',
        '"NASA" AND "did" AND "not" AND "report" AND "-3.5%" AND "growth" AND "2024-03-01"',
    ]
    assert [call.url.params["q"] for call in discovery["calls"]] == response.json()["queries"]


@pytest.mark.asyncio
async def test_long_claim_is_not_truncated_or_sent_beyond_provider_query_limit(discovery):
    request = await saved_text(discovery, " ".join(["testing"] * 90) + ".")
    response = await search(request)
    assert response.status_code == 422
    assert response.json()["reason"] == "query_too_long"
    assert discovery["calls"] == []


@pytest.mark.asyncio
async def test_unicode_numeric_minus_is_preserved_in_search_queries(discovery):
    request = await saved_text(discovery, "NASA did not report \u22123.5% growth on 2024-03-01.")
    response = await search(request)
    assert response.status_code == 200
    assert response.json()["queries"] == [
        '"NASA did not report \u22123.5% growth on 2024-03-01"',
        '"NASA" AND "did" AND "not" AND "report" AND "\u22123.5%" AND "growth" AND "2024-03-01"',
    ]


@pytest.mark.asyncio
async def test_invalid_request_does_not_echo_supplied_text_or_override_saved_claim(discovery):
    request = await saved()
    response = await search({**request, "text": "private supplied text", "needs_review": False})
    assert response.status_code == 422
    assert response.json()["reason"] == "invalid_request"
    assert "private supplied text" not in response.text
    assert response.headers["cache-control"] == "no-store"
    assert discovery["calls"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("articles", [[], [{"url": "https://outside.example/page", "title": "Not allowed"}]])
async def test_successful_no_candidates_is_not_no_proof_or_a_verdict(discovery, articles):
    request = await saved()
    discovery["reply"] = lambda _: httpx.Response(200, json={"status": "ok", "totalResults": len(articles), "articles": articles})
    response = await search(request)
    assert response.status_code == 200
    assert response.json()["status"] == "ok" and response.json()["outcome"] == "no_candidates"
    assert response.json()["reason"] is None and response.json()["candidates"] == []
    assert "verdict" not in response.json()


@pytest.mark.asyncio
@pytest.mark.parametrize("case,code,reason", [
    ("missing_content", 404, "content_not_found"), ("wrong_claim", 404, "claim_not_found"),
    ("corrupt_grounding", 502, "storage_invalid_response"), ("storage_down", 503, "storage_unavailable"),
])
async def test_search_uses_only_claims_belonging_to_valid_saved_content(discovery, case, code, reason):
    request = await saved()
    if case == "missing_content":
        request["content_id"] = uuid4().hex
    elif case == "wrong_claim":
        other = await saved()
        request["claim_id"] = other["claim_id"]
    elif case == "corrupt_grounding":
        def corrupt(table, row):
            if table == "fact_checker_claims":
                record = json.loads(row["record_json"])
                record["original_sentence"] = "Invented details."
                row["record_json"] = json.dumps(record)
            return row
        discovery["database"].corrupt = corrupt
    else:
        discovery["database"].override = lambda _: httpx.Response(503, json={"message": "private detail"})
    response = await search(request)
    assert response.status_code == code and response.json()["reason"] == reason
    assert response.json()["candidates"] == [] and discovery["calls"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("host,peer", [("localhost", "203.0.113.1"), ("public.example", "127.0.0.1")])
async def test_remote_access_cannot_search_private_saved_claims(discovery, host, peer):
    request = await saved()
    response = await search(request, host=host, peer=peer)
    assert response.status_code == 403 and response.json()["reason"] == "local_only"
    assert discovery["calls"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("setting,value,reason", [
    ("EVIDENCE_SEARCH_ENABLED", "false", "search_disabled"),
    ("CLAIM_STORAGE_ENABLED", "false", "search_disabled"),
    ("NEWSAPI_API_KEY", "", "provider_not_configured"),
])
async def test_disabled_or_unconfigured_search_spends_no_provider_quota(discovery, monkeypatch, setting, value, reason):
    request = await saved()
    monkeypatch.setenv(setting, value)
    response = await search(request)
    assert response.status_code == 503 and response.json()["reason"] == reason
    assert discovery["calls"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("change", [{"content_id": "../private"}, {"claim_id": 1},
                                   {"provider": "unsupported"}, {"url": "https://outside.example/page"}])
async def test_invalid_search_input_is_rejected_without_external_search(discovery, change):
    response = await search({**await saved(), **change})
    assert response.status_code == 422 and response.json()["reason"] == "invalid_request"
    assert discovery["calls"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("reply", [
    httpx.Response(302, headers={"Location": "https://outside.example/steal-key"}),
    httpx.ConnectError("private error detail"),
])
async def test_search_redirects_or_connection_failures_are_not_followed_or_hidden(discovery, reply):
    discovery["reply"] = lambda _: reply
    response = await search(await saved())
    assert response.status_code == 503 and response.json()["reason"] == "provider_unavailable"
    assert len(discovery["calls"]) == 1
    assert "private error detail" not in response.text


@pytest.mark.asyncio
async def test_second_query_failure_does_not_publish_partial_search_as_complete(discovery):
    def reply(_):
        if len(discovery["calls"]) == 1:
            return httpx.Response(200, json={"status": "ok", "totalResults": 1, "articles": [
                {"url": "https://apnews.com/article/fixture", "title": "Fixture"},
            ]})
        return httpx.Response(503)
    discovery["reply"] = reply
    response = await search(await saved())
    assert response.status_code == 503 and response.json()["status"] == "could_not_finish"
    assert response.json()["outcome"] is None and response.json()["candidates"] == []


@pytest.mark.asyncio
async def test_total_search_deadline_and_cancellation_release_capacity(discovery, monkeypatch):
    request = await saved()
    entered = asyncio.Event()
    async def wait():
        entered.set()
        await asyncio.Event().wait()
    discovery["wait"] = wait
    monkeypatch.setenv("EVIDENCE_SEARCH_TIMEOUT_SECONDS", "0.02")
    response = await search(request)
    assert entered.is_set() and response.status_code == 504
    assert response.json()["reason"] == "provider_timeout"
    monkeypatch.setenv("EVIDENCE_SEARCH_TIMEOUT_SECONDS", "15")
    pending = asyncio.create_task(search(request))
    entered.clear()
    await asyncio.wait_for(entered.wait(), 1)
    pending.cancel()
    with pytest.raises(asyncio.CancelledError):
        await pending
    discovery["wait"] = None
    assert (await search(request)).status_code == 200


class Stream(httpx.AsyncByteStream):
    def __init__(self, chunks):
        self.chunks, self.reads, self.closed = chunks, 0, False

    async def __aiter__(self):
        for block in self.chunks:
            self.reads += 1
            yield block

    async def aclose(self):
        self.closed = True


@pytest.mark.asyncio
async def test_streamed_provider_reply_is_cut_off_before_unbounded_download(discovery):
    stream = Stream([b" " * 262144, b" " * 262144, b"!", b"must not be consumed"])
    discovery["reply"] = lambda _: httpx.Response(200, stream=stream)
    response = await search(await saved())
    assert response.status_code == 502 and response.json()["reason"] == "provider_invalid_response"
    assert stream.reads == 3 and stream.closed


@pytest.mark.asyncio
async def test_invalid_unicode_provider_title_is_a_controlled_failure(discovery):
    payload = {"status": "ok", "totalResults": 1, "articles": [
        {"url": "https://apnews.com/article/fixture", "title": "bad\ud800title"},
    ]}
    discovery["reply"] = lambda _: httpx.Response(200, content=json.dumps(payload).encode("ascii"))
    response = await search(await saved())
    assert response.status_code == 502 and response.json()["reason"] == "provider_invalid_response"


@pytest.mark.asyncio
@pytest.mark.parametrize("url", ["https://.apnews.com/article/fixture", "https://bad..apnews.com/page",
                                 "https://bad_name.apnews.com/page", "https://bad\x7f.apnews.com/page"])
async def test_malformed_trusted_subdomains_are_not_candidate_pages(discovery, url):
    discovery["reply"] = lambda _: httpx.Response(200, json={"status": "ok", "totalResults": 1,
        "articles": [{"url": url, "title": "Fixture"}]})
    response = await search(await saved())
    assert response.status_code == 200 and response.json()["outcome"] == "no_candidates"
    assert response.json()["candidates"] == []
