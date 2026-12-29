"""Public API behavior; only external Groq and Appwrite HTTP are replaced."""
import importlib
import copy
import asyncio
import gzip
import json
from uuid import uuid4

import httpx
import pytest

import app.main as main


class AppwriteHTTP:
    """Small HTTP fixture: committed rows survive creation of a fresh app."""

    def __init__(self):
        self.rows = {}
        self.transactions = {}
        self.groq_calls = 0
        self.omit_claim = False
        self.proposal = None
        self.public_table = False
        self.corrupt = None
        self.commit_status = "committed"
        self.before_commit = None
        self.override = None
        self.drop_commit_reply = False

    async def handle(self, request):
        if request.url.host == "api.groq.com":
            self.groq_calls += 1
            proposal = {"items": [
                {"kind": "claim", "source_sentence": "Delhi is in India.",
                    "claim_text": "Delhi is in India.", "sensitive_domain": None,
                    "search_queries": ["Delhi in India", "Delhi India capital", "Delhi India fact"]},
                {"kind": "claim", "source_sentence": "It has 20 labs.",
                    "claim_text": "It has 20 labs.", "sensitive_domain": None,
                    "search_queries": ["20 labs", "twenty labs", "20 labs fact"]},
                {"kind": "opinion", "source_sentence": "I like tea."},
            ]}
            proposal = self.proposal or proposal
            return httpx.Response(200, json={"choices": [{"finish_reason": "stop",
                "message": {"content": json.dumps(proposal)}}]})
        assert request.url.host == "test.cloud.appwrite.io", "Unexpected external destination"
        assert request.headers["X-Appwrite-Key"] == "offline-storage-key"
        assert request.headers["X-Appwrite-Project"] == "offline-project"
        if self.override:
            reply = self.override(request)
            if reply is not None:
                return reply
        path = request.url.path.removeprefix("/v1/tablesdb")
        body = json.loads(request.content) if request.content else {}
        parts = path.strip("/").split("/")
        if parts == ["transactions"] and request.method == "POST":
            tx = uuid4().hex
            self.transactions[tx] = []
            return httpx.Response(201, json={"$id": tx, "status": "pending"})
        if parts[0] == "transactions":
            tx = parts[1]
            if len(parts) == 3 and parts[2] == "operations":
                if len(body["operations"]) > 100:
                    return httpx.Response(400, json={"type": "transaction_limit"})
                self.transactions[tx].extend(body["operations"])
                return httpx.Response(200, json={"$id": tx, "status": "pending"})
            if request.method == "PATCH":
                if body.get("commit") and self.before_commit:
                    await self.before_commit()
                operations = self.transactions.pop(tx)
                if body.get("commit") and self.commit_status == "committed":
                    if any((o["tableId"], o["rowId"]) in self.rows for o in operations):
                        return httpx.Response(409, json={"type": "document_already_exists"})
                    for operation in operations:
                        assert operation["databaseId"] == "offline-db"
                        assert operation["action"] == "create"
                        self.rows[operation["tableId"], operation["rowId"]] = {
                            **operation["data"], "$id": operation["rowId"], "$permissions": [],
                        }
                    if self.drop_commit_reply:
                        raise httpx.ReadTimeout("lost commit reply")
                return httpx.Response(200, json={"$id": tx, "status": self.commit_status if body.get("commit") else "rolled_back"})
        assert parts[:2] == ["offline-db", "tables"]
        table = parts[2]
        assert table in {"fact_checker_content", "fact_checker_claims"}, "Pulse table must never be touched"
        if len(parts) == 3:
            return httpx.Response(200, json={"$id": table, "$permissions": ["read(\"any\")"] if self.public_table else [],
                "rowSecurity": True, "enabled": True})
        if len(parts) == 5:
            row = self.rows.get((table, parts[4]))
            row = copy.deepcopy(row)
            if row and self.corrupt:
                row = self.corrupt(table, row)
            return httpx.Response(200, json=row) if row else httpx.Response(404, json={"type": "document_not_found"})
        queries = [json.loads(q) for q in request.url.params.get_list("queries[]")]
        content_id = next(q["values"][0] for q in queries if q["method"] == "equal" and q["attribute"] == "content_id")
        rows = [row for (name, _), row in self.rows.items() if name == table and row["content_id"] == content_id]
        rows = copy.deepcopy(rows)
        if self.corrupt:
            rows = [self.corrupt(table, row) for row in rows]
        if self.omit_claim:
            rows = rows[:-1]
        limit = next((q["values"][0] for q in queries if q["method"] == "limit"), 25)
        return httpx.Response(200, json={"rows": rows[:limit], "total": len(rows)})


@pytest.fixture
def storage(monkeypatch):
    for name, value in {
        "CLAIM_STORAGE_ENABLED": "true", "GROQ_API_KEY": "offline-groq-key",
        "APPWRITE_ENDPOINT": "https://test.cloud.appwrite.io/v1",
        "APPWRITE_PROJECT_ID": "offline-project", "APPWRITE_DATABASE_ID": "offline-db",
        "APPWRITE_API_KEY": "offline-storage-key",
    }.items():
        monkeypatch.setenv(name, value)
    boundary = AppwriteHTTP()
    transport = httpx.MockTransport(boundary.handle)
    real_client = httpx.AsyncClient

    def client(*args, **kwargs):
        # Replace external HTTP transport at construction, leaving ASGI callers
        # and real HTTPX clients intact. No live TLS setup for offline fixtures.
        kwargs.setdefault("transport", transport)
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)
    return boundary


async def post(text, key, *, application=None, input_kind=None):
    payload = {"text": text}
    if input_kind is not None:
        payload["input_kind"] = input_kind
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=application or main.app),
                                 base_url="http://localhost") as client:
        return await client.post("/api/claims/extract", json=payload,
                                 headers={"Idempotency-Key": key})


async def get(content_id, *, application=None):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=application or main.app),
                                 base_url="http://localhost") as client:
        return await client.get(f"/api/content/{content_id}/claims")


def seed_v2_claim(database, text, *, claims=None, skipped=None, key=None):
    """Seed a valid schema-2 Content and Claim fixture into AppwriteHTTP without calling /extract."""
    from uuid import UUID, uuid5
    key = key or str(uuid4())
    content_id = UUID(key).hex
    if claims is None:
        claims = [{
            "claim_text": text,
            "original_sentence": text,
            "place_in_content": 0,
            "previous_sentence": "",
            "start": 0,
            "end": len(text),
            "sentence_start": 0,
            "sentence_end": len(text),
            "sensitive_domain": None,
            "needs_review": True,
            "review_reasons": ["unresolved_reference"],
            "proposal_spans": [{"quote": text, "start": 0, "end": len(text),
                                "kind": "claim", "sensitive_domain": None}],
        }]
    claims = [{**c, "id": c.get("id") or uuid5(UUID(key), str(i)).hex} for i, c in enumerate(claims)]
    metadata = {
        "status": "ok",
        "reason": None,
        "schema_version": 2,
        "message": "Claims extracted. They have not been fact-checked.",
        "content_id": content_id,
        "skipped_statements": skipped or [],
    }
    database.rows["fact_checker_content", content_id] = {
        "$id": content_id, "$permissions": [], "text": text,
        "result_json": json.dumps(metadata), "claim_count": len(claims),
        "model_name": "legacy-v2-fixture", "schema_version": 2,
    }
    for i, claim in enumerate(claims):
        database.rows["fact_checker_claims", claim["id"]] = {
            "$id": claim["id"], "$permissions": [], "content_id": content_id,
            "position": i, "record_json": json.dumps(claim),
        }
    return {"content_id": content_id, "claims": claims, "key": key, **metadata}


@pytest.mark.asyncio
async def test_extracted_claims_and_original_text_can_be_read_after_app_restart(storage):
    text = "Delhi is in India. It has 20 labs. I like tea."
    response = await post(text, str(uuid4()))
    assert response.status_code == 200
    saved = response.json()
    assert saved.get("content_id"), "Successful durable extraction must identify saved Content"
    assert saved["schema_version"] == 3
    assert [(c["claim_text"], c["start"], c["end"]) for c in saved["claims"]] == [
        ("Delhi is in India.", 0, 18), ("It has 20 labs.", 19, 34),
    ]
    assert saved["claims"][0]["previous_sentence"] is None
    assert not {"needs_review", "review_reasons", "proposal_spans"} & set(saved["claims"][1])
    assert saved["claims"][1]["search_queries"]
    fresh_app = importlib.reload(main).app
    retrieved = await get(saved["content_id"], application=fresh_app)
    assert retrieved.status_code == 200
    assert retrieved.json()["text"] == text
    assert retrieved.json()["claims"] == saved["claims"]
    assert retrieved.json()["skipped_statements"] == saved["skipped_statements"]
    assert retrieved.headers["cache-control"] == "no-store"


@pytest.mark.asyncio
async def test_committed_retry_reuses_records_without_another_model_call(storage):
    text = "Delhi is in India. It has 20 labs. I like tea."
    key = str(uuid4())
    first = await post(text, key)
    second = await post(text, key)
    assert second.status_code == 200
    assert second.json() == first.json()
    assert storage.groq_calls == 1, "Retry of committed extraction must not spend model quota again"
    conflict = await post("Different submitted text.", key)
    assert conflict.status_code == 409
    assert conflict.json()["reason"] == "idempotency_conflict"
    assert (await get(first.json()["content_id"])).json()["text"] == text


@pytest.mark.asyncio
async def test_failed_extraction_saves_nothing_then_same_key_finishes_once_and_replays(storage, monkeypatch):
    text = 'A' * 200 + '.\n' + 'B' * 200 + '.'
    key = str(uuid4())
    seen, writes = [], []
    fail_first = True

    async def handle(request):
        if request.url.host != 'api.groq.com':
            if request.method != 'GET':
                writes.append(request.method + ' ' + request.url.path)
            return await storage.handle(request)
        article = json.loads(json.loads(request.content)['messages'][1]['content'])['article_text']
        seen.append(article)
        if fail_first:
            return httpx.Response(429, text='private quota')
        proposal = {'items': [
            {'kind': 'claim', 'source_sentence': 'A' * 200 + '.', 'claim_text': 'A' * 200 + '.',
             'sensitive_domain': None, 'search_queries': ['first sentence query']},
            {'kind': 'claim', 'source_sentence': 'B' * 200 + '.', 'claim_text': 'B' * 200 + '.',
             'sensitive_domain': None, 'search_queries': ['second sentence query']},
        ]}
        return httpx.Response(200, json={'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(proposal)}}]})

    transport = httpx.MockTransport(handle)
    real_client = httpx.AsyncClient

    def client(*args, **kwargs):
        kwargs.setdefault('transport', transport)
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, 'AsyncClient', client)
    failed = await post(text, key)
    assert failed.status_code == 503 and failed.json()['claims'] == []
    assert (await get(key)).status_code == 404
    assert writes == [] and len(seen) == 1
    fail_first = False
    complete = await post(text, key)
    assert complete.status_code == 200
    assert [row['start'] for row in complete.json()['claims']] == [0, 202]
    assert len(writes) == 3  # one transaction, operations and final commit
    fresh_app = importlib.reload(main).app
    assert (await get(key, application=fresh_app)).json()['claims'] == complete.json()['claims']
    replay = await post(text, key, application=fresh_app)
    assert replay.json() == complete.json()
    assert len(seen) == 2 and len(writes) == 3


@pytest.mark.asyncio
async def test_saved_success_cannot_carry_failure_diagnostics(storage):
    key = str(uuid4())
    assert (await post('Delhi is in India. It has 20 labs. I like tea.', key)).status_code == 200

    def corrupt(table, row):
        if table == 'fact_checker_content':
            metadata = json.loads(row['result_json'])
            metadata['claim_issue'] = {'rule': 'rate_limited', 'provider_status': 429}
            row['result_json'] = json.dumps(metadata)
        return row

    storage.corrupt = corrupt
    response = await get(key)
    assert response.status_code == 502
    assert response.json()['reason'] == 'storage_invalid_response'


@pytest.mark.asyncio
async def test_incomplete_saved_records_are_failure_not_success_with_missing_claims(storage):
    saved = await post("Delhi is in India. It has 20 labs. I like tea.", str(uuid4()))
    storage.omit_claim = True
    response = await get(saved.json()["content_id"])
    assert response.status_code == 502
    assert response.json()["reason"] == "storage_invalid_response"
    assert response.json()["status"] == "could_not_finish"


@pytest.mark.asyncio
async def test_storage_limit_rejects_whole_extraction_without_truncation(storage):
    from app.claim_storage import ClaimStore, StorageError
    from app.config import Settings
    key = uuid4().hex
    store = ClaimStore(Settings())
    with pytest.raises(StorageError) as exc:
        await store.save(key, "Delhi is in India.", {"schema_version": 3, "claims": [{"id": f"c-{i}"} for i in range(100)]})
    assert exc.value.reason == "storage_limit" and exc.value.status_code == 413
    assert (await get(key)).status_code == 404


@pytest.mark.asyncio
async def test_persistent_api_rejects_nonlocal_access_even_with_forwarded_local_address(storage):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app, client=("198.51.100.12", 123)),
                                 base_url="http://localhost") as client:
        response = await client.post("/api/claims/extract", json={"text": "Delhi is in India. It has 20 labs. I like tea."},
            headers={"Idempotency-Key": str(uuid4()), "X-Forwarded-For": "127.0.0.1"})
        assert response.status_code == 403
        assert response.json()["reason"] == "local_only"
        response = await client.get(f"/api/content/{uuid4()}/claims")
        assert response.status_code == 403
    assert storage.groq_calls == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", [
    "https://test.cloud.appwrite.io.attacker.example/v1",
    "https://user@test.cloud.appwrite.io/v1",
    "https://test.cloud.appwrite.io/v1/../databases",
])
async def test_untrusted_appwrite_endpoint_is_rejected_before_sending_credentials(storage, monkeypatch, endpoint):
    monkeypatch.setenv("APPWRITE_ENDPOINT", endpoint)
    response = await post("Delhi is in India. It has 20 labs. I like tea.", str(uuid4()))
    assert response.status_code == 503
    assert response.json()["reason"] == "storage_not_configured"
    assert storage.groq_calls == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("damage", ["invented_text", "bad_json", "foreign_content", "bad_position", "future_schema"])
async def test_corrupt_saved_claims_never_bypass_grounding_or_return_server_errors(storage, damage):
    key = str(uuid4())
    assert (await post("Delhi is in India. It has 20 labs. I like tea.", key)).status_code == 200

    def corrupt(table, row):
        if table == "fact_checker_content" and damage == "future_schema":
            row["schema_version"] = 4
        if table == "fact_checker_claims":
            if damage == "bad_json":
                row["record_json"] = "{broken"
            elif damage == "invented_text":
                data = json.loads(row["record_json"])
                data["original_sentence"] = "Invented details."
                row["record_json"] = json.dumps(data)
            elif damage == "foreign_content":
                row["content_id"] = uuid4().hex
            elif damage == "bad_position":
                row["position"] = 99
        return row

    storage.corrupt = corrupt
    response = await get(key)
    assert response.status_code == 502
    assert response.json()["reason"] == "storage_invalid_response"


@pytest.mark.asyncio
async def test_public_appwrite_table_is_rejected_before_model_or_writes(storage):
    storage.public_table = True
    response = await post("Delhi is in India. It has 20 labs. I like tea.", str(uuid4()))
    assert response.status_code == 503
    assert response.json()["reason"] == "storage_not_private"
    assert storage.groq_calls == 0


@pytest.mark.asyncio
async def test_unconfirmed_commit_never_becomes_success(storage):
    storage.commit_status = "committing"
    response = await post("Delhi is in India. It has 20 labs. I like tea.", str(uuid4()))
    assert response.status_code == 503
    assert response.json()["reason"] == "storage_unconfirmed"


@pytest.mark.asyncio
async def test_slow_storage_keeps_request_capacity_bounded_and_recovers(storage):
    ready, finish = asyncio.Event(), asyncio.Event()
    started = 0

    async def hold():
        nonlocal started
        started += 1
        if started == 5:
            ready.set()
        await finish.wait()

    storage.before_commit = hold
    text = "Delhi is in India. It has 20 labs. I like tea."
    tasks = [asyncio.create_task(post(text, str(uuid4()))) for _ in range(5)]
    try:
        await asyncio.wait_for(ready.wait(), timeout=5)
        response = await asyncio.wait_for(post(text, str(uuid4())), timeout=0.5)
        assert response.status_code == 503
        assert response.json()["reason"] == "busy"
        assert storage.groq_calls == 5
    finally:
        finish.set()
        results = await asyncio.gather(*tasks)
    assert all(r.status_code == 200 for r in results), [r.json() for r in results]
    assert (await get(results[0].json()["content_id"])).status_code == 200


@pytest.mark.asyncio
async def test_storage_has_total_deadline_and_same_key_can_retry_after_timeout(storage, monkeypatch):
    monkeypatch.setenv("CLAIM_STORAGE_TIMEOUT_SECONDS", "0.03")

    async def slow():
        await asyncio.sleep(1)

    storage.before_commit = slow
    key = str(uuid4())
    text = "Delhi is in India. It has 20 labs. I like tea."
    response = await post(text, key)
    assert response.status_code == 504
    assert response.json()["reason"] == "storage_timeout"
    storage.before_commit = None
    monkeypatch.setenv("CLAIM_STORAGE_TIMEOUT_SECONDS", "10")
    assert (await get(key)).status_code == 404
    assert (await post(text, key)).status_code == 200


@pytest.mark.asyncio
@pytest.mark.parametrize("reply_kind", ["compressed", "oversized"])
async def test_storage_reply_is_bounded_before_untrusted_decoding(storage, reply_kind):
    def override(request):
        if request.method == "GET" and request.url.path.endswith("/tables/fact_checker_content"):
            data = {"$permissions": [], "rowSecurity": True}
            if reply_kind == "compressed":
                return httpx.Response(200, content=gzip.compress(json.dumps(data).encode()), headers={"Content-Encoding": "gzip"})
            return httpx.Response(200, json={**data, "padding": "x" * 2_097_153})
    storage.override = override
    response = await post("Delhi is in India. It has 20 labs. I like tea.", str(uuid4()))
    assert response.status_code == 502
    assert response.json()["reason"] == "storage_invalid_response"
    assert storage.groq_calls == 0


@pytest.mark.asyncio
async def test_concurrent_same_key_requests_return_one_committed_result(storage):
    ready = asyncio.Event()
    commits = 0

    async def together():
        nonlocal commits
        commits += 1
        if commits == 2:
            ready.set()
        await asyncio.wait_for(ready.wait(), timeout=5)

    storage.before_commit = together
    key = str(uuid4())
    text = "Delhi is in India. It has 20 labs. I like tea."
    a, b = await asyncio.gather(post(text, key), post(text, key))
    assert a.status_code == b.status_code == 200
    assert a.json() == b.json()
    assert len((await get(key)).json()["claims"]) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("phase", ["stage", "commit"])
async def test_failed_save_is_not_success_and_never_exposes_partial_claims(storage, caplog, phase):
    marker = "PRIVATE-DUMMY-ERROR-NOT-FOR-LOGS"

    def fail(request):
        if ((phase == "stage" and request.url.path.endswith("/operations"))
                or (phase == "commit" and request.method == "PATCH")):
            return httpx.Response(503, json={"message": marker})

    storage.override = fail
    key = str(uuid4())
    text = "Delhi is in India. It has 20 labs. I like tea."
    response = await post(text, key)
    assert response.status_code == 503
    assert response.json()["status"] == "could_not_finish"
    assert response.json()["claims"] == []
    assert marker not in response.text and marker not in caplog.text
    assert text not in caplog.text and "offline-storage-key" not in caplog.text
    storage.override = None
    assert (await get(key)).status_code == 404
    assert (await post(text, key)).status_code == 200


@pytest.mark.asyncio
async def test_lost_commit_reply_can_be_retried_without_duplicate_model_call(storage):
    storage.drop_commit_reply = True
    key = str(uuid4())
    text = "Delhi is in India. It has 20 labs. I like tea."
    response = await post(text, key)
    assert response.status_code == 504
    assert response.json()["reason"] == "storage_timeout"
    storage.drop_commit_reply = False
    restored = await get(key)
    assert restored.status_code == 200
    retry = await post(text, key)
    assert retry.status_code == 200
    assert retry.json()["claims"] == restored.json()["claims"]
    assert storage.groq_calls == 1


@pytest.mark.asyncio
async def test_opinion_only_result_is_saved_without_fabricated_claims(storage):
    storage.proposal = {"items": [{"kind": "opinion", "source_sentence": "I like tea."}]}
    response = await post("I like tea.", str(uuid4()))
    assert response.status_code == 200
    assert response.json()["claims"] == []
    saved = await get(response.json()["content_id"])
    assert saved.status_code == 200
    assert saved.json()["claims"] == []
    assert saved.json()["skipped_statements"][0]["reason"] == "opinion"


@pytest.mark.asyncio
async def test_upper_bound_99_claims_is_retrievable_without_default_page_truncation(storage):
    quotes = [f"Lab {i} opened." for i in range(99)]
    storage.proposal = {"items": [{"kind": "claim", "source_sentence": q,
        "claim_text": q, "sensitive_domain": None, "search_queries": [q]} for q in quotes]}
    response = await post(" ".join(quotes), str(uuid4()))
    assert response.status_code == 200
    loaded = await get(response.json()["content_id"])
    assert loaded.status_code == 200
    assert [c["claim_text"] for c in loaded.json()["claims"]] == quotes


@pytest.mark.asyncio
async def test_large_context_payload_is_rejected_whole_instead_of_truncated(storage):
    lead = "A" + "😀" * 3000 + "."
    tail = "; ".join(f"Lab {i} opened" for i in range(99)) + "."
    text = f"{lead} {tail}"
    assert len(text) <= 8500
    storage.proposal = {"items": [
        {"kind": "claim", "source_sentence": f"Lab {i} opened", "claim_text": f"Lab {i} opened.",
         "sensitive_domain": None, "search_queries": [f"lab {i} opened query"]}
        for i in range(99)
    ]}
    key = str(uuid4())
    response = await post(text, key)
    assert response.status_code == 413
    assert response.json()["reason"] == "storage_limit"
    assert (await get(key)).status_code == 404


@pytest.mark.asyncio
@pytest.mark.parametrize("key", ["", "claim-1", "d2719cda-15c2-11e9-8d25-0002a5d5c51b"])
async def test_invalid_persistence_key_does_not_start_extraction(storage, key):
    response = await post("Delhi is in India. It has 20 labs. I like tea.", key)
    assert response.status_code == 422
    assert response.json()["reason"] == "invalid_idempotency_key"
    assert storage.groq_calls == 0


@pytest.mark.asyncio
async def test_disabled_storage_preserves_stateless_api_and_explicit_read_failure(storage, monkeypatch):
    monkeypatch.setenv("CLAIM_STORAGE_ENABLED", "false")
    response = await post("Delhi is in India. It has 20 labs. I like tea.", str(uuid4()))
    assert response.status_code == 200
    assert response.json()["claims"][0]["id"] == "claim-1"
    assert "content_id" not in response.json()
    response = await get(str(uuid4()))
    assert response.status_code == 503
    assert response.json()["reason"] == "storage_disabled"


@pytest.mark.asyncio
async def test_local_peer_with_public_host_is_rejected(storage):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://attacker.example") as client:
        response = await client.get(f"/api/content/{uuid4()}/claims", headers={"X-Forwarded-Host": "localhost"})
    assert response.status_code == 403
    assert response.json()["reason"] == "local_only"


@pytest.mark.asyncio
async def test_provider_failure_creates_no_saved_content(storage):
    storage.proposal = {"unexpected": True}
    key = str(uuid4())
    response = await post("Delhi is in India.", key)
    assert response.status_code == 502
    assert response.json()["reason"] == "invalid_response"
    assert (await get(key)).status_code == 404


# --- Ticket T1 (v3 storage, replay, and old evidence endpoint compatibility) TDD Red tests ---

@pytest.mark.asyncio
async def test_t1_c15_c16_v3_saves_search_queries_and_removed_counts_and_replays(storage):
    text = "Delhi is in India. Mumbai is in India. I like tea."
    storage.proposal = {
        "items": [
            {
                "kind": "claim",
                "source_sentence": "Delhi is in India.",
                "claim_text": "New Delhi is in India.",
                "sensitive_domain": "politics",
                "search_queries": ["Delhi India", "New Delhi capital", "Delhi India dispute"],
            },
            {
                "kind": "claim",
                "source_sentence": "Not in article.",
                "claim_text": "Dropped.",
                "sensitive_domain": None,
                "search_queries": ["dropped query"],
            },
            {"kind": "opinion", "source_sentence": "I like tea."},
        ]
    }
    key = str(uuid4())
    created = await post(text, key)
    assert created.status_code == 200
    saved = created.json()
    assert saved["schema_version"] == 3
    assert saved["removed_claims_count"] == 1
    assert saved["removed_claims_by_reason"] == {"source_sentence_not_found": 1}
    assert saved["claims"][0]["search_queries"] == ["Delhi India", "New Delhi capital", "Delhi India dispute"]
    assert saved["claims"][0]["sensitive_domain"] is None
    assert not {"needs_review", "review_reasons", "proposal_spans"} & set(saved["claims"][0])

    fresh_app = importlib.reload(main).app
    read = await get(saved["content_id"], application=fresh_app)
    assert read.status_code == 200
    assert read.json()["schema_version"] == 3
    assert read.json()["claims"] == saved["claims"]
    assert read.json()["removed_claims_count"] == 1
    assert read.json()["removed_claims_by_reason"] == {"source_sentence_not_found": 1}

    replay = await post(text, key, application=fresh_app)
    assert replay.status_code == 200
    assert replay.json() == saved
    assert storage.groq_calls == 1

    conflict = await post("Different text.", key, application=fresh_app)
    assert conflict.status_code == 409
    assert conflict.json()["reason"] == "idempotency_conflict"


@pytest.mark.asyncio
async def test_text_check_t1_typed_saves_input_kind_replays_and_conflicts_on_different_kind(storage):
    text = "Bro that big company fired everyone! Delhi is in India."
    storage.proposal = {
        "items": [
            {"kind": "unclear", "source_sentence": "Bro that big company fired everyone!"},
            {
                "kind": "claim",
                "source_sentence": "Delhi is in India.",
                "claim_text": "Delhi is in India.",
                "sensitive_domain": None,
                "search_queries": ["Delhi India"],
            },
        ]
    }
    key = str(uuid4())
    created = await post(text, key, input_kind="typed")
    assert created.status_code == 200
    saved = created.json()
    assert saved["input_kind"] == "typed"
    assert [s["reason"] for s in saved["skipped_statements"]] == ["unclear"]

    content_row = storage.rows["fact_checker_content", saved["content_id"]]
    assert json.loads(content_row["result_json"])["input_kind"] == "typed"

    fresh_app = importlib.reload(main).app
    read = await get(saved["content_id"], application=fresh_app)
    assert read.status_code == 200
    assert read.json()["input_kind"] == "typed"

    replay = await post(text, key, application=fresh_app, input_kind="typed")
    assert replay.status_code == 200
    assert replay.json() == saved
    assert storage.groq_calls == 1

    wrong_kind_link = await post(text, key, application=fresh_app, input_kind="link")
    assert wrong_kind_link.status_code == 409
    assert wrong_kind_link.json()["reason"] == "idempotency_conflict"

    wrong_kind_omitted = await post(text, key, application=fresh_app)
    assert wrong_kind_omitted.status_code == 409
    assert wrong_kind_omitted.json()["reason"] == "idempotency_conflict"


@pytest.mark.asyncio
async def test_text_check_t1_old_saved_rows_without_input_kind_load_and_replay_as_link(storage):
    text = "Delhi is in India."
    seeded = seed_v2_claim(storage, text)

    fresh_app = importlib.reload(main).app
    read = await get(seeded["content_id"], application=fresh_app)
    assert read.status_code == 200
    assert "input_kind" not in read.json()

    replay_link = await post(text, seeded["key"], application=fresh_app)
    assert replay_link.status_code == 200
    assert "input_kind" not in replay_link.json()
    assert storage.groq_calls == 0

    replay_typed = await post(text, seeded["key"], application=fresh_app, input_kind="typed")
    assert replay_typed.status_code == 409
    assert replay_typed.json()["reason"] == "idempotency_conflict"


@pytest.mark.asyncio
async def test_follow_up_f2_saves_and_replays_follow_up_questions_and_omits_when_claim_present(storage):
    unclear_text = "That company is planning to hire more people this year."
    storage.proposal = {
        "items": [{
            "kind": "unclear",
            "source_sentence": unclear_text,
            "questions": [
                {"about": "who", "text": "Which company?"},
                {"about": "when", "text": "Which year?"},
            ],
        }]
    }
    key = str(uuid4())
    created = await post(unclear_text, key, input_kind="typed")
    assert created.status_code == 200
    saved = created.json()
    expected_questions = [
        {"text": "Which company?", "required": True},
        {"text": "Which year?", "required": False},
    ]
    assert saved["follow_up_questions"] == expected_questions

    content_row = storage.rows["fact_checker_content", saved["content_id"]]
    assert json.loads(content_row["result_json"])["follow_up_questions"] == expected_questions

    fresh_app = importlib.reload(main).app
    read = await get(saved["content_id"], application=fresh_app)
    assert read.status_code == 200
    assert read.json()["follow_up_questions"] == expected_questions

    replay = await post(unclear_text, key, application=fresh_app, input_kind="typed")
    assert replay.status_code == 200
    assert replay.json() == saved
    assert replay.json()["follow_up_questions"] == expected_questions
    assert storage.groq_calls == 1

    clear_text = "RBI has stopped 500 rupee notes."
    storage.proposal = {
        "items": [{
            "kind": "claim",
            "source_sentence": clear_text,
            "claim_text": clear_text,
            "sensitive_domain": "money",
            "search_queries": ["RBI stopped 500 rupee notes"],
            "questions": None,
        }]
    }
    clear_res = await post(clear_text, str(uuid4()), application=fresh_app, input_kind="typed")
    assert clear_res.status_code == 200
    assert "follow_up_questions" not in clear_res.json()
    clear_row = storage.rows["fact_checker_content", clear_res.json()["content_id"]]
    assert "follow_up_questions" not in json.loads(clear_row["result_json"])



