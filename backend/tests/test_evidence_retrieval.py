"""End-to-end HTTP composition with external network fixtures and real services."""
import asyncio
import copy
import json

import httpx
import pytest

from test_claim_storage import seed_v2_claim
from test_evidence_passages import retrieval_http, saved_claim, evidence
from test_evidence_capture import BASE_HTML, PAGE_URL
from test_evidence_search import search


@pytest.mark.asyncio
async def test_retrieval_groups_exact_copies_transitively_and_caps_capture_at_three_pages(retrieval_http):
    ids, claim = await saved_claim(retrieval_http)
    urls = ["https://apnews.com/article/a", "https://apnews.com/article/b", "https://www.reuters.com/world/c", "https://apnews.com/article/not-fetched"]
    retrieval_http["urls"] = urls

    async def pages(request):
        if request.url.path == "/world/c":
            return httpx.Response(302, headers={"location": urls[1]})
        text = retrieval_http["html"]
        if len(retrieval_http["pages"]) == 4:
            text = text.replace(b"Its administration runs local services.", b"The administration did not open 20 labs.")
        return httpx.Response(200, headers={"content-type": "text/html"}, content=text)

    retrieval_http["handler"] = pages
    before = copy.deepcopy(retrieval_http["database"].rows)
    response = await evidence("retrieve", {**ids, "provider": "newsapi"})

    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "passages_found"
    assert data["claim"] == claim
    assert data["attempted_pages"] == len(data["pages"]) == 3
    assert data["candidate_limit_reached"] is True
    assert len(retrieval_http["pages"]) == 4  # Three captures, including one safe redirect.
    assert all(request.url.path != "/article/not-fetched" for request in retrieval_http["pages"])
    assert len(data["copy_groups"]) == 1
    assert data["copy_groups"][0]["page_indexes"] == [0, 1, 2]
    assert data["copy_groups"][0]["independence"] == "not_established"
    assert data["pages"][0]["text"] == data["pages"][1]["text"] != data["pages"][2]["text"]
    assert data["pages"][1]["final_url"] == data["pages"][2]["final_url"]
    assert len(data["passages"]) <= 3
    for passage in data["passages"]:
        assert passage["copy_group_id"] == "G1"
        assert data["pages"][passage["page_index"]]["text"][passage["start"]:passage["end"]] == passage["text"]
    assert len(retrieval_http["searches"]) == 2
    assert len(data["discovery"]["queries"]) == len(data["discovery"]["diagnostics"]) == 2
    assert "Coverage" in data["discovery"]["coverage_note"]
    assert retrieval_http["database"].rows == before
    assert not {"stance", "confidence", "verdict", "report_id"} & data.keys()


@pytest.mark.asyncio
async def test_distinct_pages_remain_independence_unproven_even_with_same_canonical(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["urls"] = [PAGE_URL, "https://www.reuters.com/world/second"]

    async def page(request):
        text = retrieval_http["html"]
        if request.headers["host"] == "www.reuters.com":
            text = text.replace(b"Its administration runs local services.", b"Delhi's administration reported 20 clinics in India.")
        text = text.replace(b"</head>", b'<link rel="canonical" href="https://apnews.com/article/shared"></head>')
        return httpx.Response(200, headers={"content-type": "text/html"}, content=text)

    retrieval_http["handler"] = page
    response = await evidence("retrieve", {**ids, "provider": "newsapi"})
    data = response.json()
    assert response.status_code == 200
    assert len(data["copy_groups"]) == 2
    assert all(group["independence"] == "not_established" for group in data["copy_groups"])
    assert data["pages"][0]["canonical_url"] == data["pages"][1]["canonical_url"]


@pytest.mark.asyncio
@pytest.mark.parametrize("failure_count", [1, 2])
async def test_capture_failures_preserve_partial_pages_or_return_technical_failure(retrieval_http, failure_count):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["urls"] = [PAGE_URL, "https://apnews.com/article/second"]

    async def page(request):
        if len(retrieval_http["pages"]) <= failure_count:
            return httpx.Response(403, content=b"Publisher denied access")
        return httpx.Response(200, headers={"content-type": "text/html"}, content=retrieval_http["html"])

    retrieval_http["handler"] = page
    response = await evidence("retrieve", {**ids, "provider": "newsapi"})
    data = response.json()
    assert response.status_code == 200
    assert data["status"] == "ok"
    assert data["outcome"] == ("partial" if failure_count == 1 else "no_usable_passages")
    assert data["reason"] is None
    assert len(data["pages"]) == 2 - failure_count
    assert len(data["problems"]) == failure_count
    assert data["discovery"]["queries"]
    assert all(problem["reason"] == "fetch_failed" for problem in data["problems"])
    assert "Publisher denied access" not in response.text


@pytest.mark.asyncio
async def test_completed_empty_discovery_is_no_usable_passages_without_capture(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["urls"] = []
    response = await evidence("retrieve", {**ids, "provider": "newsapi"})
    assert response.status_code == 200
    assert response.json()["outcome"] == "no_usable_passages"
    assert response.json()["discovery"]["outcome"] == "no_candidates"
    assert retrieval_http["pages"] == []


@pytest.mark.asyncio
async def test_provider_failure_is_not_successful_empty_retrieval(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["search_reply"] = httpx.Response(429, json={"message": "Private provider detail"})
    response = await evidence("retrieve", {**ids, "provider": "newsapi"})
    assert response.status_code == 503
    assert response.json()["status"] == "could_not_finish"
    assert response.json()["outcome"] is None
    assert response.json()["reason"] == "provider_rate_limited"
    assert len(retrieval_http["searches"]) == 1
    assert retrieval_http["pages"] == []
    assert "Private provider detail" not in response.text


@pytest.mark.asyncio
async def test_known_origin_is_skipped_before_capture_budget_is_spent(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["urls"] = [PAGE_URL] + ["https://apnews.com/article/" + str(i) for i in range(3)]
    response = await evidence("retrieve", {**ids, "provider": "newsapi", "origin_url": PAGE_URL})
    assert response.status_code == 200
    data = response.json()
    assert data["origin_status"] == "known"
    assert data["attempted_pages"] == len(data["pages"]) == 3
    assert data["candidate_limit_reached"] is False
    assert data["excluded_pages"][0]["url"] == PAGE_URL
    assert all(request.url.path != "/article/fixture" for request in retrieval_http["pages"])


@pytest.mark.asyncio
async def test_warning_acknowledgement_enables_only_this_retrieval(retrieval_http):
    seeded = seed_v2_claim(retrieval_http["database"], "It has 20 labs.")
    claim = seeded["claims"][0]
    ids = {"content_id": seeded["content_id"], "claim_id": claim["id"]}
    body = {**ids, "provider": "newsapi"}
    assert (await evidence("retrieve", body)).status_code == 409
    assert retrieval_http["pages"] == retrieval_http["searches"] == []
    response = await evidence("retrieve", {**body, "acknowledge_review_warnings": True})
    assert response.status_code == 200
    assert response.json()["claim"] == claim
    assert response.json()["review_warnings_acknowledged"] is True
    count = len(retrieval_http["pages"])
    assert (await evidence("retrieve", body)).status_code == 409
    assert len(retrieval_http["pages"]) == count


@pytest.mark.asyncio
async def test_weak_planner_diagnostics_survive_composition_without_retry_or_capture(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["plan"] = {"queries": [{"anchors": ["Delhi"]}]}
    response = await evidence("retrieve", {**ids, "provider": "newsapi", "query_strategy": "llm"})
    assert response.status_code == 502
    data = response.json()
    assert data["reason"] == "planner_weak_query"
    assert data["discovery"]["planner_issue"] == {"rule": "too_few_distinct_anchors", "query_index": 0}
    assert len(retrieval_http["plans"]) == 1
    assert retrieval_http["searches"] == retrieval_http["pages"] == []


@pytest.mark.asyncio
async def test_valid_planner_is_called_once_and_preserves_its_actual_query(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["plan"] = {"queries": [{"anchors": ["Delhi", "India"]}]}
    response = await evidence("retrieve", {**ids, "provider": "newsapi", "query_strategy": "llm"})
    assert response.status_code == 200
    assert response.json()["discovery"]["queries"] == ['"Delhi" AND "India"']
    assert len(retrieval_http["plans"]) == len(retrieval_http["searches"]) == len(retrieval_http["pages"]) == 1


@pytest.mark.asyncio
async def test_total_deadline_includes_saved_reads_and_returns_no_fabricated_progress(retrieval_http, monkeypatch):
    ids, _ = await saved_claim(retrieval_http)
    monkeypatch.setenv("EVIDENCE_RETRIEVAL_TIMEOUT_SECONDS", "0.03")

    async def read_wait():
        await asyncio.sleep(0.3)

    retrieval_http["read_wait"] = read_wait
    response = await evidence("retrieve", {**ids, "provider": "newsapi"})
    assert response.status_code == 504
    assert response.json()["reason"] == "retrieval_timeout"
    assert response.json()["claim"] is None
    assert response.json()["pages"] == response.json()["passages"] == []
    assert retrieval_http["searches"] == retrieval_http["pages"] == []


@pytest.mark.asyncio
async def test_total_deadline_retains_completed_pages_and_discovery(retrieval_http, monkeypatch):
    ids, _ = await saved_claim(retrieval_http)
    monkeypatch.setenv("EVIDENCE_RETRIEVAL_TIMEOUT_SECONDS", "0.5")
    retrieval_http["urls"] = [PAGE_URL, "https://apnews.com/article/slow"]
    release, completed = asyncio.Event(), asyncio.Event()

    async def page(request):
        if request.url.path == "/article/slow":
            await release.wait()
            completed.set()
        return httpx.Response(200, headers={"content-type": "text/html"}, content=retrieval_http["html"])

    retrieval_http["handler"] = page
    try:
        response = await evidence("retrieve", {**ids, "provider": "newsapi"})
        assert response.status_code == 200
        data = response.json()
        assert data["outcome"] == "partial"
        assert len(data["pages"]) == len(data["passages"]) == 1
        assert data["problems"][0]["reason"] == "retrieval_timeout"
        assert data["discovery"]["queries"]
    finally:
        release.set()
        await asyncio.wait_for(completed.wait(), 1)
        await asyncio.sleep(0.02)


@pytest.mark.asyncio
async def test_retrieval_and_search_share_request_capacity_without_spending_extra_quota(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    entered, release = asyncio.Event(), asyncio.Event()

    async def wait():
        if len(retrieval_http["searches"]) >= 3:
            entered.set()
        await release.wait()

    retrieval_http["search_wait"] = wait
    running = [asyncio.create_task(evidence("retrieve", {**ids, "provider": "newsapi"})) for _ in range(3)]
    try:
        await asyncio.wait_for(entered.wait(), 1)
        extra = await search({**ids, "provider": "newsapi"})
        assert extra.status_code == 503
        assert extra.json()["reason"] == "busy"
        assert len(retrieval_http["searches"]) == 3
    finally:
        release.set()
        replies = await asyncio.gather(*running)
    assert all(response.status_code == 200 for response in replies)
    assert (await evidence("retrieve", {**ids, "provider": "newsapi"})).status_code == 200


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["disabled", "remote", "override"])
async def test_retrieval_rejects_disabled_remote_or_overridden_input(retrieval_http, monkeypatch, mode):
    body = {"content_id": "0" * 32, "claim_id": "1" * 32, "provider": "newsapi"}
    if mode == "disabled":
        monkeypatch.setenv("EVIDENCE_CAPTURE_ENABLED", "false")
    if mode == "override":
        body["passages"] = ["Forged page text"]
    response = await evidence("retrieve", body, peer="203.0.113.1" if mode == "remote" else "127.0.0.1")
    assert response.status_code == {"disabled": 503, "remote": 403, "override": 422}[mode]
    assert retrieval_http["searches"] == retrieval_http["pages"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", ["passages", "retrieve"])
async def test_legacy_schema_one_claims_remain_readable_without_invented_provenance(retrieval_http, endpoint):
    seeded = seed_v2_claim(retrieval_http["database"], "Delhi is in India.", claims=[{
        "claim_text": "Delhi is in India.", "original_sentence": "Delhi is in India.",
        "place_in_content": 0, "previous_sentence": "", "start": 0, "end": 18,
        "sentence_start": 0, "sentence_end": 18, "sensitive_domain": None,
        "needs_review": False, "review_reasons": [],
    }])
    claim = seeded["claims"][0]
    ids = {"content_id": seeded["content_id"], "claim_id": claim["id"]}

    def legacy_reply(table, row):
        if table == "fact_checker_content":
            row["schema_version"] = 1
            metadata = json.loads(row["result_json"])
            metadata.pop("schema_version", None)
            row["result_json"] = json.dumps(metadata)
        return row

    retrieval_http["database"].corrupt = legacy_reply
    body = {**ids, **({"url": PAGE_URL} if endpoint == "passages" else {"provider": "newsapi"})}
    response = await evidence(endpoint, body)
    assert response.status_code == 200
    assert response.json()["claim"] == claim
    assert retrieval_http["database"].groq_calls == 0


@pytest.mark.asyncio
async def test_corrupt_saved_grounding_is_rejected_before_discovery_or_capture(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)

    def damaged_reply(table, row):
        if table == "fact_checker_claims":
            record = json.loads(row["record_json"])
            record["start"] += 1
            row["record_json"] = json.dumps(record)
        return row

    retrieval_http["database"].corrupt = damaged_reply
    response = await evidence("retrieve", {**ids, "provider": "newsapi"})
    assert response.status_code == 502
    assert response.json()["reason"] == "storage_invalid_response"
    assert retrieval_http["searches"] == retrieval_http["pages"] == []


@pytest.mark.asyncio
async def test_retrieve_skips_failing_first_page_and_uses_second_readable_page(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["urls"] = ["https://apnews.com/article/bad", "https://apnews.com/article/good"]

    async def page(request):
        if request.url.path == "/article/bad":
            return httpx.Response(403, content=b"denied")
        return httpx.Response(200, headers={"content-type": "text/html"}, content=retrieval_http["html"])

    retrieval_http["handler"] = page
    response = await evidence("retrieve", {**ids, "provider": "newsapi"})
    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "partial"
    assert len(data["pages"]) == 1
    assert data["pages"][0]["requested_url"] == "https://apnews.com/article/good"
    assert data["passages"]
    assert data["passages"][0]["requested_url"] == "https://apnews.com/article/good"
    assert len(data["problems"]) == 1


@pytest.mark.asyncio
async def test_retrieve_stops_after_three_readable_pages_from_five_candidates(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["urls"] = [f"https://apnews.com/article/{i}" for i in range(5)]

    response = await evidence("retrieve", {**ids, "provider": "newsapi"})
    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "passages_found"
    assert len(data["pages"]) == 3
    assert data["attempted_pages"] == 3
    assert data["candidate_limit_reached"] is True
    assert len(retrieval_http["pages"]) == 3


@pytest.mark.asyncio
async def test_retrieve_stops_after_five_failed_attempts_and_marks_limit_reached(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["urls"] = [f"https://apnews.com/article/{i}" for i in range(7)]
    retrieval_http["handler"] = lambda _: asyncio.sleep(0, result=httpx.Response(403, content=b"denied"))

    response = await evidence("retrieve", {**ids, "provider": "newsapi"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["outcome"] == "no_usable_passages"
    assert data["reason"] is None
    assert data["attempted_pages"] == 5
    assert len(retrieval_http["pages"]) == 5
    assert data["candidate_limit_reached"] is True
    assert data["pages"] == []
    assert len(data["problems"]) == 5


@pytest.mark.asyncio
async def test_retrieve_returns_ok_no_usable_passages_when_all_pages_fail_softly(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["urls"] = ["https://apnews.com/article/short", "https://apnews.com/article/denied"]

    async def page(request):
        if request.url.path == "/article/short":
            return httpx.Response(200, headers={"content-type": "text/html"}, content=b"<html><body><article><p>Too short.</p></article></body></html>")
        return httpx.Response(403, content=b"denied")

    retrieval_http["handler"] = page
    response = await evidence("retrieve", {**ids, "provider": "newsapi"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["outcome"] == "no_usable_passages"
    assert data["reason"] is None
    assert data["pages"] == []
    assert data["passages"] == []
    assert [p["reason"] for p in data["problems"]] == ["too_short", "fetch_failed"]
    assert "not evidence that the claim is false" in data["message"].lower()


@pytest.mark.asyncio
@pytest.mark.parametrize("mode,expected_status,expected_reason", [
    ("timeout", 504, "timeout"),
    ("busy", 503, "busy"),
])
async def test_retrieve_fails_when_no_pages_readable_and_timeout_or_busy_occurs(
    retrieval_http, monkeypatch, mode, expected_status, expected_reason
):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["urls"] = ["https://apnews.com/article/denied", "https://apnews.com/article/hard"]

    async def page(request):
        if request.url.path == "/article/denied":
            return httpx.Response(403, content=b"denied")
        if mode == "timeout":
            raise httpx.ReadTimeout("slow")
        return httpx.Response(200, headers={"content-type": "text/html"}, content=retrieval_http["html"])

    retrieval_http["handler"] = page
    if mode == "busy":
        import app.main as main
        from app.evidence_capture import get_capture_service
        from app.content_extraction import result as extract_result
        service = main.app.dependency_overrides[get_capture_service]()
        real_extract = service.extract

        async def busy_on_second(url):
            if url.endswith("/article/hard"):
                return extract_result("busy")
            return await real_extract(url)

        monkeypatch.setattr(service, "extract", busy_on_second)

    response = await evidence("retrieve", {**ids, "provider": "newsapi"})
    assert response.status_code == expected_status
    data = response.json()
    assert data["status"] == "could_not_finish"
    assert data["outcome"] is None
    assert data["reason"] == expected_reason


@pytest.mark.asyncio
async def test_passages_single_failing_page_still_returns_could_not_finish_502(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["handler"] = lambda _: asyncio.sleep(0, result=httpx.Response(403, content=b"denied"))

    response = await evidence("passages", {**ids, "url": PAGE_URL})
    assert response.status_code == 502
    data = response.json()
    assert data["status"] == "could_not_finish"
    assert data["outcome"] is None
    assert data["reason"] == "fetch_failed"


@pytest.mark.asyncio
async def test_retrieve_mixed_readable_and_failing_pages_returns_partial(retrieval_http):
    ids, _ = await saved_claim(retrieval_http)
    retrieval_http["urls"] = [
        "https://apnews.com/article/ok1",
        "https://apnews.com/article/fail1",
        "https://apnews.com/article/ok2",
    ]

    async def page(request):
        if request.url.path == "/article/fail1":
            return httpx.Response(403, content=b"denied")
        return httpx.Response(200, headers={"content-type": "text/html"}, content=retrieval_http["html"])

    retrieval_http["handler"] = page
    response = await evidence("retrieve", {**ids, "provider": "newsapi"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["outcome"] == "partial"
    assert len(data["pages"]) == 2
    assert len(data["problems"]) == 1
