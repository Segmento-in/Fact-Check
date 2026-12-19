"""Public API behavior; replace external Appwrite/Groq/Wikipedia HTTP only."""
import asyncio
import gzip
import json

import httpx
import pytest

from test_claim_storage import AppwriteHTTP, seed_v2_claim
from test_evidence_search import Stream, saved_text, search


@pytest.fixture
def wikipedia(monkeypatch):
    for name, value in {
        "CLAIM_STORAGE_ENABLED": "true", "EVIDENCE_SEARCH_ENABLED": "true",
        "GROQ_API_KEY": "offline-groq-key", "NEWSAPI_API_KEY": "",
        "APPWRITE_ENDPOINT": "https://test.cloud.appwrite.io/v1",
        "APPWRITE_PROJECT_ID": "offline-project", "APPWRITE_DATABASE_ID": "offline-db",
        "APPWRITE_API_KEY": "offline-storage-key",
    }.items():
        monkeypatch.setenv(name, value)
    database = AppwriteHTTP()
    state = {"database": database, "calls": [], "override": None, "wait": None,
        "search": {"query": {"searchinfo": {"totalhits": 1}, "search": [
            {"pageid": 10, "ns": 0, "title": "Fixture topic"},
        ]}},
        "pages": {"batchcomplete": "", "query": {"pages": {"10": {
            "pageid": 10, "ns": 0, "title": "Fixture topic",
            "fullurl": "https://en.wikipedia.org/wiki/Fixture_topic",
            "extlinks": [{"*": "https://www.nist.gov/news-events/news/fixture"}],
        }}}},
    }

    async def handle(request):
        if request.url.host != "en.wikipedia.org":
            return await database.handle(request)
        state["calls"].append(request)
        assert request.method == "GET" and request.url.path == "/w/api.php"
        assert not {"authorization", "x-api-key", "x-appwrite-key"}.intersection(request.headers)
        if state["wait"]:
            await state["wait"](request)
        if state["override"]:
            reply = state["override"](request)
            if isinstance(reply, Exception):
                raise reply
            if reply is not None:
                return reply
        if request.url.params.get("list") == "search":
            return httpx.Response(200, json=state["search"])
        assert request.url.params.get("prop") == "extlinks|info"
        return httpx.Response(200, json=state["pages"])

    transport = httpx.MockTransport(handle)
    real_client = httpx.AsyncClient
    def client(*args, **kwargs):
        kwargs.setdefault("transport", transport)
        return real_client(*args, **kwargs)
    monkeypatch.setattr(httpx, "AsyncClient", client)
    return state


async def saved(wikipedia, text="NIST released 3 standards in 2024."):
    return {**await saved_text(wikipedia, text), "provider": "wikipedia"}


@pytest.mark.asyncio
async def test_wikipedia_discovers_original_trusted_page_and_records_where_link_was_found(wikipedia):
    request = await saved(wikipedia)
    response = await search(request)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok" and data["outcome"] == "candidates_found"
    assert data["provider"] == "wikipedia"
    assert data["claim"]["id"] == request["claim_id"]
    assert data["candidates"] == [{
        "url": "https://www.nist.gov/news-events/news/fixture", "title": None,
        "source_domain": "nist.gov", "query_indexes": [0, 1],
        "discovery_pages": [{"page_id": 10, "title": "Fixture topic",
                             "url": "https://en.wikipedia.org/wiki/Fixture_topic"}],
    }]
    assert len(wikipedia["calls"]) == 4
    assert response.headers["cache-control"] == "no-store"
    assert not {"evidence", "verdict", "confidence", "report_id"}.intersection(data)


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [
    {"query": {"search": []}},
    {"query": {"searchinfo": {"totalhits": True}, "search": []}},
    {"query": {"searchinfo": {"totalhits": 0}, "search": [{"pageid": 10, "ns": 0, "title": "Fixture topic"}]}},
    {"query": {"searchinfo": {"totalhits": 1}, "search": [{"pageid": True, "ns": 0, "title": "Fixture topic"}]}},
    {"query": {"searchinfo": {"totalhits": 1}, "search": [{"pageid": 10, "ns": 1, "title": "Fixture topic"}]}},
    {"query": {"searchinfo": {"totalhits": 2}, "search": [{"pageid": 10, "ns": 0, "title": "Fixture topic"}] * 2}},
])
async def test_malformed_wikipedia_search_stops_before_link_lookup(wikipedia, payload):
    wikipedia["search"] = payload
    response = await search(await saved(wikipedia))
    assert response.status_code == 502 and response.json()["reason"] == "provider_invalid_response"
    assert response.json()["candidates"] == []


@pytest.mark.asyncio
async def test_genuine_no_wikipedia_matches_skips_link_lookups_and_is_not_a_verdict(wikipedia):
    wikipedia["search"] = {"query": {"searchinfo": {"totalhits": 0}, "search": []}}
    response = await search(await saved(wikipedia))
    assert response.status_code == 200 and response.json()["outcome"] == "no_candidates"
    assert response.json()["reason"] is None and response.json()["candidates"] == []
    assert len(wikipedia["calls"]) == 2
    assert all(call.url.params.get("list") == "search" for call in wikipedia["calls"])


@pytest.mark.asyncio
async def test_wikipedia_and_outside_links_never_become_trusted_candidates(wikipedia):
    wikipedia["pages"]["query"]["pages"]["10"]["extlinks"] = [{"*": url} for url in [
        "https://en.wikipedia.org/wiki/Another_topic", "https://outside.example/article",
        "https://nist.gov.evil.example/article", "https://user@nist.gov/article",
        "http://nist.gov/article", "https://nist.gov:8443/article", "https://nist.gov/",
    ]]
    response = await search(await saved(wikipedia))
    assert response.status_code == 200 and response.json()["outcome"] == "no_candidates"
    assert response.json()["candidates"] == []


@pytest.mark.asyncio
async def test_duplicate_original_url_keeps_both_discovery_pages_without_claiming_independence(wikipedia):
    wikipedia["search"]["query"]["searchinfo"]["totalhits"] = 2
    wikipedia["search"]["query"]["search"].append({"pageid": 20, "ns": 0, "title": "Second fixture topic"})
    wikipedia["pages"]["query"]["pages"]["20"] = {"pageid": 20, "ns": 0, "title": "Second fixture topic",
        "fullurl": "https://en.wikipedia.org/wiki/Second_fixture_topic",
        "extlinks": [{"*": "https://www.nist.gov/news-events/news/fixture#section"}]}
    response = await search(await saved(wikipedia))
    assert response.status_code == 200
    candidates = response.json()["candidates"]
    assert len(candidates) == 1 and candidates[0]["title"] is None
    assert candidates[0]["query_indexes"] == [0, 1]
    assert [page["page_id"] for page in candidates[0]["discovery_pages"]] == [10, 20]
    assert "independent_source_count" not in response.json()


@pytest.mark.asyncio
async def test_wikipedia_queries_keep_original_details_and_literal_operator_text(wikipedia):
    text = "NIST did not report \u22123.5% growth on 2024-03-01."
    response = await search(await saved(wikipedia, text))
    assert response.status_code == 200 and response.json()["claim"]["claim_text"] == text
    assert response.json()["queries"] == [
        '"NIST did not report \u22123.5% growth on 2024-03-01"',
        '"NIST" "did" "not" "report" "\u22123.5%" "growth" "2024-03-01"',
    ]
    searches = [call for call in wikipedia["calls"] if call.url.params.get("list") == "search"]
    assert [call.url.params["srsearch"] for call in searches] == response.json()["queries"]


@pytest.mark.asyncio
async def test_failed_second_query_discards_partial_wikipedia_candidates(wikipedia):
    wikipedia["override"] = lambda _: httpx.Response(503) if len(wikipedia["calls"]) == 3 else None
    response = await search(await saved(wikipedia))
    assert response.status_code == 503 and response.json()["status"] == "could_not_finish"
    assert response.json()["outcome"] is None and response.json()["candidates"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("reply,code,reason", [
    (httpx.Response(429), 503, "provider_rate_limited"),
    (httpx.Response(403), 503, "provider_denied"),
    (httpx.ReadTimeout("private detail"), 504, "provider_timeout"),
    (httpx.ConnectError("private detail"), 503, "provider_unavailable"),
    (httpx.Response(302, headers={"Location": "https://outside.example/"}), 503, "provider_unavailable"),
    (httpx.Response(200, content=b"not JSON"), 502, "provider_invalid_response"),
    (httpx.Response(200, content=b" " * 524289), 502, "provider_invalid_response"),
    (httpx.Response(200, content=gzip.compress(b'{}'), headers={"Content-Encoding": "gzip"}), 502, "provider_invalid_response"),
])
async def test_wikipedia_transport_failures_and_limits_are_explicit(wikipedia, reply, code, reason):
    wikipedia["override"] = lambda _: reply
    response = await search(await saved(wikipedia))
    assert response.status_code == code and response.json()["reason"] == reason
    assert response.json()["candidates"] == [] and "private detail" not in response.text
    assert len(wikipedia["calls"]) == 1


@pytest.mark.asyncio
async def test_wikipedia_stream_download_is_bounded_and_closed(wikipedia):
    stream = Stream([b" " * 262144, b" " * 262144, b"!", b"must not be read"])
    wikipedia["override"] = lambda _: httpx.Response(200, stream=stream)
    response = await search(await saved(wikipedia))
    assert response.status_code == 502 and response.json()["reason"] == "provider_invalid_response"
    assert stream.reads == 3 and stream.closed


@pytest.mark.asyncio
async def test_ambiguous_claim_cannot_use_wikipedia_to_bypass_review(wikipedia):
    seeded = seed_v2_claim(wikipedia["database"], "It grew in 2024.")
    response = await search({"content_id": seeded["content_id"], "claim_id": seeded["claims"][0]["id"], "provider": "wikipedia"})
    assert response.status_code == 409 and response.json()["reason"] == "claim_needs_review"
    assert response.json()["claim"]["needs_review"] is True
    assert wikipedia["calls"] == []


@pytest.mark.asyncio
async def test_wikipedia_does_not_receive_other_provider_keys_or_follow_continuation(wikipedia, monkeypatch):
    monkeypatch.setenv("NEWSAPI_API_KEY", "offline-key-must-not-reach-wikipedia")
    wikipedia["search"]["continue"] = {"sroffset": 3, "continue": "-||"}
    wikipedia["pages"]["continue"] = {"elcontinue": "untrusted-token", "continue": "||"}
    response = await search(await saved(wikipedia))
    assert response.status_code == 200 and len(wikipedia["calls"]) == 4
    for call in wikipedia["calls"]:
        assert call.url.host == "en.wikipedia.org" and call.url.path == "/w/api.php"
        assert "github.com/Segmento-in/Fact-Check" in call.headers["User-Agent"]
        assert call.headers["Accept-Encoding"] == "identity"
        assert "offline-key-must-not-reach-wikipedia" not in str(call.headers)
        assert not {"continue", "elcontinue", "sroffset"}.intersection(call.url.params)
        assert call.url.params["maxlag"] == "5"
        if "list" in call.url.params:
            assert call.url.params["srlimit"] == "3" and call.url.params["srnamespace"] == "0"
        else:
            assert call.url.params["ellimit"] == "100" and call.url.params["elprotocol"] == "https"


@pytest.mark.asyncio
async def test_wikipedia_candidate_output_is_capped_without_truncating_claim(wikipedia):
    wikipedia["pages"]["query"]["pages"]["10"]["extlinks"] = [{"*": f"https://nist.gov/page/{i}"} for i in range(70)]
    response = await search(await saved(wikipedia))
    assert response.status_code == 200
    assert len(response.json()["candidates"]) == 40
    assert response.json()["candidates"][0]["url"] == "https://nist.gov/page/0"
    assert response.json()["candidates"][-1]["url"] == "https://nist.gov/page/39"
    assert response.json()["claim"]["claim_text"] == "NIST released 3 standards in 2024."


@pytest.mark.asyncio
async def test_wikipedia_deadline_and_request_cancellation_release_provider_capacity(wikipedia, monkeypatch):
    request = await saved(wikipedia)
    entered = asyncio.Event()
    async def wait(_):
        entered.set()
        await asyncio.Event().wait()
    wikipedia["wait"] = wait
    monkeypatch.setenv("EVIDENCE_SEARCH_TIMEOUT_SECONDS", "0.02")
    response = await search(request)
    assert response.status_code == 504 and entered.is_set()
    monkeypatch.setenv("EVIDENCE_SEARCH_TIMEOUT_SECONDS", "15")
    entered.clear()
    pending = asyncio.create_task(search(request))
    await asyncio.wait_for(entered.wait(), 1)
    pending.cancel()
    with pytest.raises(asyncio.CancelledError):
        await pending
    wikipedia["wait"] = None
    assert (await search(request)).status_code == 200


@pytest.mark.asyncio
async def test_control_characters_in_discovery_titles_are_not_accepted_as_page_metadata(wikipedia):
    wikipedia["search"]["query"]["search"][0]["title"] = "Fixture\nTopic"
    page = wikipedia["pages"]["query"]["pages"]["10"]
    page["title"] = "Fixture\nTopic"
    page["fullurl"] = "https://en.wikipedia.org/wiki/Fixture%0ATopic"
    response = await search(await saved(wikipedia))
    assert response.status_code == 502 and response.json()["reason"] == "provider_invalid_response"


@pytest.mark.asyncio
async def test_claim_search_syntax_is_quoted_as_data_not_an_extra_api_parameter(wikipedia):
    response = await search(await saved(wikipedia, "NIST supports OR and prefix:Example syntax."))
    assert response.status_code == 200
    assert response.json()["queries"] == [
        '"NIST supports OR and prefix:Example syntax"',
        '"NIST" "supports" "prefix:Example" "syntax"',
    ]
    assert all("prefix" not in call.url.params for call in wikipedia["calls"])


@pytest.mark.asyncio
@pytest.mark.parametrize("payload,reason", [
    ({"error": {"code": "maxlag", "info": "private upstream detail"}}, "provider_busy"),
    ({"error": {"code": "ratelimited", "info": "private upstream detail"}}, "provider_rate_limited"),
    ({"error": {"code": "readapidenied", "info": "private upstream detail"}}, "provider_denied"),
])
async def test_wikipedia_api_errors_are_explicit_service_failures(wikipedia, payload, reason):
    wikipedia["search"] = payload
    response = await search(await saved(wikipedia))
    assert response.status_code == 503 and response.json()["reason"] == reason
    assert response.json()["status"] == "could_not_finish" and response.json()["candidates"] == []
    assert "private upstream detail" not in response.text
    assert len(wikipedia["calls"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("field,value", [
    ("pageid", 11), ("ns", 1), ("title", "Different topic"),
    ("fullurl", "https://outside.example/wiki/Fixture_topic"),
    ("fullurl", "https://user@en.wikipedia.org/wiki/Fixture_topic"),
    ("fullurl", "https://en.wikipedia.org:8443/wiki/Fixture_topic"),
    ("fullurl", "https://en.wikipedia.org/w/index.php?action=edit"),
    ("extlinks", [{"*": 42}]), ("missing", ""),
])
async def test_link_lookup_must_match_requested_page_and_valid_discovery_provenance(wikipedia, field, value):
    wikipedia["pages"]["query"]["pages"]["10"][field] = value
    response = await search(await saved(wikipedia))
    assert response.status_code == 502 and response.json()["reason"] == "provider_invalid_response"
    assert response.json()["candidates"] == []


@pytest.mark.asyncio
async def test_concurrent_wikipedia_search_returns_busy_without_parallel_api_calls(wikipedia):
    request = await saved(wikipedia)
    entered, release = asyncio.Event(), asyncio.Event()
    async def wait(_):
        entered.set()
        await release.wait()
    wikipedia["wait"] = wait
    running = asyncio.create_task(search(request))
    try:
        await asyncio.wait_for(entered.wait(), 1)
        try:
            extra = await asyncio.wait_for(search(request), 0.1)
        except TimeoutError:
            pytest.fail("A second Wikipedia request entered the provider instead of returning busy")
        assert extra.status_code == 503 and extra.json()["reason"] == "busy"
        assert len(wikipedia["calls"]) == 1
    finally:
        release.set()
        first = await running
    assert first.status_code == 200
    assert (await search(request)).status_code == 200


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["warnings", "wrong_topic_url", "too_many_links", "unexpected_status"])
async def test_inconsistent_or_incomplete_wikipedia_reply_is_not_published(wikipedia, case):
    if case == "warnings":
        wikipedia["search"]["warnings"] = {"main": {"*": "unsupported parameter"}}
    elif case == "wrong_topic_url":
        wikipedia["pages"]["query"]["pages"]["10"]["fullurl"] = "https://en.wikipedia.org/wiki/Unrelated_topic"
    elif case == "too_many_links":
        wikipedia["search"]["query"]["searchinfo"]["totalhits"] = 2
        wikipedia["search"]["query"]["search"].append({"pageid": 20, "ns": 0, "title": "Second fixture topic"})
        wikipedia["pages"]["query"]["pages"]["10"]["extlinks"] = [{"*": f"https://nist.gov/page/{i}"} for i in range(50)]
        wikipedia["pages"]["query"]["pages"]["20"] = {"pageid": 20, "ns": 0, "title": "Second fixture topic",
            "fullurl": "https://en.wikipedia.org/wiki/Second_fixture_topic",
            "extlinks": [{"*": f"https://nist.gov/page/{i}"} for i in range(50, 101)]}
    else:
        wikipedia["override"] = lambda _: httpx.Response(202, json=wikipedia["search"])
    response = await search(await saved(wikipedia))
    assert response.status_code == 502 and response.json()["reason"] == "provider_invalid_response"
    assert response.json()["candidates"] == []
