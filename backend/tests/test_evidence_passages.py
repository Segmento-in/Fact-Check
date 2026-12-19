"""Grounded passage behavior through HTTP; external network boundaries only."""
from uuid import uuid4
import socket
import json

import httpx
import pytest

import app.main as main
from app.config import Settings
from app.content_extraction import ContentExtractionService
from app.evidence_capture import get_capture_service, validate_capture_url
from app.extraction.safe_fetcher import SafeFetcher
from test_claim_storage import AppwriteHTTP, post, get, seed_v2_claim
from test_evidence_query_planner import choice_fixture
from test_evidence_capture import BASE_HTML, PAGE_URL


@pytest.fixture
def retrieval_http(monkeypatch):
    for name, value in {
        "CLAIM_STORAGE_ENABLED": "true", "EVIDENCE_SEARCH_ENABLED": "true", "EVIDENCE_CAPTURE_ENABLED": "true",
        "GROQ_API_KEY": "offline-groq-key", "NEWSAPI_API_KEY": "offline-search-key", "NEWSDATA_API_KEY": "offline-newsdata-key",
        "APPWRITE_ENDPOINT": "https://test.cloud.appwrite.io/v1", "APPWRITE_PROJECT_ID": "offline-project",
        "APPWRITE_DATABASE_ID": "offline-db", "APPWRITE_API_KEY": "offline-storage-key",
    }.items():
        monkeypatch.setenv(name, value)
    state = {"database": AppwriteHTTP(), "pages": [], "searches": [], "handler": None,
             "newsdata_calls": [], "newsdata_reply": None, "google_calls": [], "google_reply": None,
             "plans": [], "plan": None, "search_wait": None, "read_wait": None, "search_reply": None,
             "html": BASE_HTML.replace(b"</article>", b"<p>Delhi is in India. Its administration runs local services.</p></article>"),
             "urls": [PAGE_URL]}

    def dns(host, port, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port))]

    async def handle(request):
        if request.url.host == "api.groq.com" and "passages" in json.loads(json.loads(request.content)["messages"][-1]["content"]):
            state.setdefault("judges", []).append(request)
            reply = state["judge_reply"](request)
            if hasattr(reply, "__await__"):
                return await reply
            return reply
        if request.url.host == "news.google.com":
            state["google_calls"].append(request)
            result = state["google_reply"](request)
            if isinstance(result, Exception):
                raise result
            return result
        if request.url.host == "api.groq.com" and "claim_text" in json.loads(request.content)["messages"][-1]["content"]:
            state["plans"].append(request)
            return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(choice_fixture(request, state["plan"]))}}]})
        if request.url.host == "newsapi.org":
            state["searches"].append(request)
            if state["search_wait"]:
                await state["search_wait"]()
            if state["search_reply"]:
                return state["search_reply"]
            return httpx.Response(200, json={"status": "ok", "totalResults": len(state["urls"]),
                "articles": [{"url": url, "title": "Offline publisher page"} for url in state["urls"]]})
        if request.url.host == "newsdata.io":
            state["newsdata_calls"].append(request)
            assert request.url.path == "/api/2/news"
            return state["newsdata_reply"](request)
        if request.url.host == "93.184.216.34":
            state["pages"].append(request)
            if state["handler"]:
                return await state["handler"](request)
            return httpx.Response(200, headers={"content-type": "text/html"}, content=state["html"])
        if state["read_wait"] and request.method == "GET":
            await state["read_wait"]()
        return await state["database"].handle(request)

    monkeypatch.setattr(socket, "getaddrinfo", dns)
    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", transport.handle_async_request)
    real_client = httpx.AsyncClient

    def client(*args, **kwargs):
        kwargs.setdefault("transport", transport)
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)
    config = Settings(_env_file=None)
    service = ContentExtractionService(config, SafeFetcher(config, client_factory=client, url_validator=validate_capture_url), include_metadata=True)
    main.app.dependency_overrides[get_capture_service] = lambda: service
    try:
        yield state
    finally:
        main.app.dependency_overrides.pop(get_capture_service, None)


async def saved_claim(state, text="Delhi is in India."):
    state["database"].proposal = {"items": [
        {"kind": "claim", "source_sentence": text, "claim_text": text,
         "sensitive_domain": None, "search_queries": [text[:200]]}]}
    response = await post(text, str(uuid4()))
    assert response.status_code == 200
    data = response.json()
    return {"content_id": data["content_id"], "claim_id": data["claims"][0]["id"]}, data["claims"][0]


async def evidence(endpoint, body, *, peer="127.0.0.1"):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app, client=(peer, 1234)), base_url="http://localhost") as client:
        return await client.post("/api/evidence/" + endpoint, json=body)


@pytest.mark.asyncio
async def test_passages_return_exact_source_text_offsets_and_unchanged_saved_claim(retrieval_http):
    ids, claim = await saved_claim(retrieval_http)
    response = await evidence("passages", {**ids, "url": PAGE_URL})
    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "passages_found"
    assert data["claim"] == claim
    assert data["origin_status"] == "unknown"
    assert 1 <= len(data["passages"]) <= 3
    for passage in data["passages"]:
        page = data["pages"][passage["page_index"]]
        assert page["text"][passage["start"]:passage["end"]] == passage["text"]
        assert "Delhi is in India." in passage["text"]
        assert passage["final_url"] == page["final_url"] == PAGE_URL
        assert passage["fetched_at"] == page["fetched_at"]
        assert passage["page_date"] is None
    assert data["copy_groups"][0]["independence"] == "not_established"
    assert not {"verdict", "stance", "confidence", "report_id"} & data.keys()
    assert len(retrieval_http["pages"]) == 1
    assert retrieval_http["searches"] == []
    assert (await get(ids["content_id"])).json()["claims"] == [claim]
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.asyncio
async def test_warning_acknowledgement_is_required_and_never_changes_saved_records(retrieval_http):
    seeded = seed_v2_claim(retrieval_http["database"], "It has 20 labs.")
    claim = seeded["claims"][0]
    ids = {"content_id": seeded["content_id"], "claim_id": claim["id"]}
    assert claim["needs_review"]
    response = await evidence("passages", {**ids, "url": PAGE_URL})
    assert response.status_code == 409
    assert response.json()["claim"] == claim
    assert retrieval_http["pages"] == []
    response = await evidence("passages", {**ids, "url": PAGE_URL, "acknowledge_review_warnings": True})
    assert response.status_code == 200
    assert response.json()["review_warnings_acknowledged"] is True
    assert (await get(ids["content_id"])).json()["claims"] == [claim]
    assert (await evidence("passages", {**ids, "url": PAGE_URL})).status_code == 409


@pytest.mark.asyncio
async def test_unrelated_page_is_not_fabricated_into_a_passage(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["html"] = BASE_HTML
    response = await evidence("passages", {**ids, "url": PAGE_URL})
    assert response.status_code == 200
    assert response.json()["outcome"] == "no_usable_passages"
    assert response.json()["passages"] == []
    assert len(response.json()["pages"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["requested", "redirect", "canonical"])
async def test_known_origin_is_excluded_without_claiming_other_sources_independent(retrieval_http, mode):
    ids, _ = await saved_claim(retrieval_http)
    origin = PAGE_URL if mode == "requested" else "https://www.reuters.com/world/original"
    if mode == "redirect":
        async def redirect(request):
            if request.headers["host"] == "apnews.com":
                return httpx.Response(302, headers={"location": origin})
            return httpx.Response(200, headers={"content-type": "text/html"}, content=retrieval_http["html"])
        retrieval_http["handler"] = redirect
    elif mode == "canonical":
        retrieval_http["html"] = retrieval_http["html"].replace(b"</head>", ('<link rel="canonical" href="' + origin + '"></head>').encode())
    response = await evidence("passages", {**ids, "url": PAGE_URL, "origin_url": origin + "#section"})
    assert response.status_code == 200
    data = response.json()
    assert data["origin_status"] == "known"
    assert data["passages"] == data["pages"] == []
    assert len(data["excluded_pages"]) == 1
    assert len(retrieval_http["pages"]) == (0 if mode == "requested" else 2 if mode == "redirect" else 1)


@pytest.mark.asyncio
async def test_identical_saved_content_cannot_be_used_as_its_own_corroboration(retrieval_http):
    first_ids, _ = await saved_claim(retrieval_http)
    captured = (await evidence("passages", {**first_ids, "url": PAGE_URL})).json()["pages"][0]["text"]
    from app.claim_extraction import sentences
    retrieval_http["database"].proposal = {"items": [
        {"kind": "claim", "source_sentence": s["text"], "claim_text": s["text"],
         "sensitive_domain": None, "search_queries": [s["text"][:200]]} for s in sentences(captured)]}
    stored = (await post(captured, str(uuid4()))).json()
    response = await evidence("passages", {"content_id": stored["content_id"], "claim_id": stored["claims"][0]["id"], "url": PAGE_URL})
    assert response.status_code == 200
    assert response.json()["pages"] == response.json()["passages"] == []
    assert response.json()["excluded_pages"][0]["reason"] == "original_content"


@pytest.mark.asyncio
async def test_selection_limit_is_explicit_without_truncating_page(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["html"] = BASE_HTML.replace(b"</article>", b"<p>" + b"Delhi India reported a measurement. " * 405 + b"</p></article>")
    response = await evidence("passages", {**ids, "url": PAGE_URL})
    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "partial"
    assert data["passages"] == []
    assert data["problems"][0]["reason"] == "selection_limit"
    assert data["pages"][0]["text"].count("reported a measurement.") == 405


@pytest.mark.asyncio
async def test_passages_are_bounded_non_overlapping_and_keep_negation_numbers_dates(retrieval_http):
    ids, _ = await saved_claim(retrieval_http, "Delhi did not open 20 labs on 30 November 2026.")
    quotes = [f"Delhi did not open {n} labs on 30 November 2026." for n in [20, 21, 22, 23]]
    retrieval_http["html"] = BASE_HTML.replace(b"</article>", ("<p>" + " ".join(quotes) + "</p></article>").encode())
    response = await evidence("passages", {**ids, "url": PAGE_URL})
    data = response.json()
    assert response.status_code == 200
    assert len(data["passages"]) == 3
    for index, passage in enumerate(data["passages"]):
        assert passage["text"] in quotes
        assert passage["tag"] == f"[E{index + 1}]"
        assert len(passage["text"]) <= 1200
        assert all(passage["end"] <= other["start"] or passage["start"] >= other["end"] for other in data["passages"] if other != passage)


@pytest.mark.asyncio
@pytest.mark.parametrize("extra", [{"claim_text": "Changed text"}, {"text": "Caller supplied evidence"},
                                   {"acknowledge_review_warnings": "true"}, {"url": "https://evil.example/article"}])
async def test_passages_reject_overrides_and_unsafe_input_before_external_work(retrieval_http, extra):
    response = await evidence("passages", {"content_id": "0" * 32, "claim_id": "1" * 32, "url": PAGE_URL, **extra})
    assert response.status_code == 422
    assert retrieval_http["pages"] == retrieval_http["searches"] == []


@pytest.mark.asyncio
async def test_membership_and_missing_claims_fail_before_capture(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    response = await evidence("passages", {**ids, "claim_id": "0" * 32, "url": PAGE_URL})
    assert response.status_code == 404
    assert response.json()["reason"] == "claim_not_found"
    assert retrieval_http["pages"] == []


@pytest.mark.asyncio
async def test_remote_passage_request_fails_before_capture(retrieval_http):
    response = await evidence("passages", {"url": PAGE_URL}, peer="203.0.113.1")
    assert response.status_code == 403
    assert retrieval_http["pages"] == []


@pytest.mark.asyncio
async def test_capture_timeout_is_technical_failure_without_fabricated_passages(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)

    async def timed_out(request):
        raise httpx.ReadTimeout("private timeout detail")

    retrieval_http["handler"] = timed_out
    response = await evidence("passages", {**ids, "url": PAGE_URL})
    assert response.status_code == 504
    assert response.json()["status"] == "could_not_finish"
    assert response.json()["outcome"] is None
    assert response.json()["reason"] == "timeout"
    assert response.json()["passages"] == response.json()["pages"] == []
    assert "private timeout detail" not in response.text
