"""Public-mode guard tests across guarded and local-only endpoints."""
from datetime import datetime, timezone
import json
import logging
from uuid import uuid4

import httpx
import pytest

import app.main as main
from app.config import Settings
from test_claim_storage import AppwriteHTTP
from test_evidence_check import judge_ok, tavily_ok


ALLOWED_ORIGIN = "https://fact-checker.example"
FOREIGN_ORIGIN = "https://evil.example"
REMOTE_HOST = "api.fact-checker.example"
REMOTE_PEER = "198.51.100.42"


@pytest.fixture(autouse=True)
def reset_guard():
    import app.public_guard as public_guard

    public_guard.reset_public_guard()
    yield
    public_guard.reset_public_guard()


@pytest.fixture
def public_env(monkeypatch):
    for name, value in {
        "PUBLIC_MODE": "true",
        "CORS_ORIGINS": json.dumps([ALLOWED_ORIGIN]),
        "PUBLIC_DAILY_CHECKS": "10",
        "PUBLIC_DAILY_EXTRACTS": "30",
        "CLAIM_STORAGE_ENABLED": "true",
        "EVIDENCE_SEARCH_ENABLED": "true",
        "EVIDENCE_JUDGE_ENABLED": "true",
        "EVIDENCE_CAPTURE_ENABLED": "false",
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
        "judge_calls": [],
        "extract_replies": [],
    }

    async def handle(request):
        if request.url.host == "api.tavily.com":
            state["tavily_calls"].append(request)
            return tavily_ok([
                {
                    "url": "https://apnews.com/article/one",
                    "title": "AP Report",
                    "content": "Delhi opened 20 new science labs on May 1, 2026 in the capital district.",
                    "score": 0.9,
                    "published_date": "2026-05-01",
                },
                {
                    "url": "https://www.bbc.com/news/one",
                    "title": "BBC Report",
                    "content": "Officials confirmed Delhi opened 20 labs on 2026-05-01 during the ceremony.",
                    "score": 0.85,
                    "published_date": "2026-05-01",
                },
            ])
        if request.url.host == "api.groq.com":
            body = json.loads(request.content)
            user_msg = json.loads(body["messages"][-1]["content"])
            if "passages" in user_msg:
                state["judge_calls"].append(request)
                return judge_ok([
                    {"tag": p["tag"], "stance": "supports", "quote": p["text"][:40]}
                    for p in user_msg["passages"]
                ])
            if state["extract_replies"]:
                reply = state["extract_replies"].pop(0)
                return httpx.Response(200, json={
                    "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(reply), "refusal": None}}]
                })
            return await database.handle(request)
        return await database.handle(request)

    transport = httpx.MockTransport(handle)
    real_client = httpx.AsyncClient

    def client(*args, **kwargs):
        kwargs.setdefault("transport", transport)
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", transport.handle_async_request)
    return state


async def post_extract(
    text="Delhi is in India. It has 20 labs. I like tea.",
    key=None,
    *,
    host=REMOTE_HOST,
    peer=REMOTE_PEER,
    headers=None,
):
    req_headers = {"Content-Type": "application/json"}
    if key is not None:
        req_headers["Idempotency-Key"] = key
    if headers:
        req_headers.update(headers)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=main.app, client=(peer, 1234)),
        base_url=f"http://{host}",
    ) as client:
        return await client.post("/api/claims/extract", json={"text": text}, headers=req_headers)


async def post_check(
    body,
    *,
    host=REMOTE_HOST,
    peer=REMOTE_PEER,
    headers=None,
):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=main.app, client=(peer, 1234)),
        base_url=f"http://{host}",
    ) as client:
        return await client.post("/api/evidence/check", json=body, headers=headers or {})


async def get_saved_claims(content_id, *, host=REMOTE_HOST, peer=REMOTE_PEER, headers=None):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=main.app, client=(peer, 1234)),
        base_url=f"http://{host}",
    ) as client:
        return await client.get(f"/api/content/{content_id}/claims", headers=headers or {})


async def post_capture(url="https://apnews.com/article/one", *, host=REMOTE_HOST, peer=REMOTE_PEER, headers=None):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=main.app, client=(peer, 1234)),
        base_url=f"http://{host}",
    ) as client:
        return await client.post("/api/evidence/capture", json={"url": url}, headers=headers or {})


async def seed_claim(state):
    from app.claim_storage import ClaimStore

    saved = await ClaimStore(Settings(_env_file=None)).save(
        uuid4().hex,
        "Delhi opened 20 labs on 2026-05-01.",
        {
            "status": "ok",
            "reason": None,
            "schema_version": 3,
            "message": "Claims extracted. They have not been fact-checked.",
            "claims": [{
                "id": "b" * 32,
                "claim_text": "Delhi opened 20 labs on 2026-05-01.",
                "original_sentence": "Delhi opened 20 labs on 2026-05-01.",
                "place_in_content": 0,
                "previous_sentence": None,
                "start": 0,
                "end": 35,
                "sentence_start": 0,
                "sentence_end": 35,
                "sensitive_domain": None,
                "search_queries": ["Delhi 20 labs May 2026"],
            }],
            "skipped_statements": [],
            "removed_claims_count": 0,
            "removed_claims_by_reason": {},
        },
    )
    return saved["content_id"], saved["claims"][0]["id"]


def test_public_mode_defaults(monkeypatch):
    for name in ("PUBLIC_MODE", "PUBLIC_DAILY_CHECKS", "PUBLIC_DAILY_EXTRACTS"):
        monkeypatch.delenv(name, raising=False)
    cfg = Settings(_env_file=None)
    assert cfg.PUBLIC_MODE is False
    assert cfg.PUBLIC_DAILY_CHECKS == 10
    assert cfg.PUBLIC_DAILY_EXTRACTS == 30


@pytest.mark.asyncio
async def test_public_mode_false_keeps_local_only_and_no_caps(public_env, monkeypatch):
    monkeypatch.setenv("PUBLIC_MODE", "false")
    cid, claim_id = await seed_claim(public_env)

    assert (await post_extract(key=str(uuid4()), headers={"Origin": ALLOWED_ORIGIN})).status_code == 403
    assert (await post_check({"content_id": cid, "claim_id": claim_id}, headers={"Origin": ALLOWED_ORIGIN})).status_code == 403
    assert (await get_saved_claims(cid, headers={"Origin": ALLOWED_ORIGIN})).status_code == 403
    assert (await post_capture(headers={"Origin": ALLOWED_ORIGIN})).status_code == 403

    # Local calls stay allowed without caps even past 6 extracts / 3 checks.
    for _ in range(7):
        res = await post_extract(key=str(uuid4()), host="localhost", peer="127.0.0.1")
        assert res.status_code == 200
    for _ in range(4):
        res = await post_check({"content_id": cid, "claim_id": claim_id}, host="localhost", peer="127.0.0.1")
        assert res.status_code == 200


@pytest.mark.asyncio
async def test_public_mode_allows_configured_origin_on_paid_endpoints(public_env):
    ext = await post_extract(key=str(uuid4()), headers={"Origin": ALLOWED_ORIGIN})
    assert ext.status_code == 200
    data = ext.json()
    chk = await post_check(
        {"content_id": data["content_id"], "claim_id": data["claims"][0]["id"]},
        headers={"Origin": ALLOWED_ORIGIN},
    )
    assert chk.status_code == 200
    assert chk.json()["verdict"] == "supported"


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_headers", [{}, {"Origin": ""}, {"Origin": FOREIGN_ORIGIN}, {"Origin": "*"}])
async def test_public_mode_rejects_missing_or_foreign_origin_on_paid_endpoints(public_env, bad_headers, monkeypatch):
    ext = await post_extract(key=str(uuid4()), headers=bad_headers)
    assert ext.status_code == 403
    assert ext.json()["status"] == "could_not_finish"
    assert ext.json()["reason"] == "origin_not_allowed"
    assert ext.json()["message"] == "This request is not allowed from this website."

    chk = await post_check({"content_id": "a" * 32, "claim_id": "b" * 32}, headers=bad_headers)
    assert chk.status_code == 403
    assert chk.json() == {
        "status": "could_not_finish",
        "reason": "origin_not_allowed",
        "message": "This request is not allowed from this website.",
    }

    # Wildcard "*" in CORS_ORIGINS must never open missing/foreign Origin in public mode.
    monkeypatch.setenv("CORS_ORIGINS", json.dumps(["*"]))
    ext_wild = await post_extract(key=str(uuid4()), headers={"Origin": FOREIGN_ORIGIN})
    assert ext_wild.status_code == 403
    assert ext_wild.json()["reason"] == "origin_not_allowed"


@pytest.mark.asyncio
async def test_public_mode_wildcard_cors_rejects_every_origin_on_both_paid_endpoints(public_env, monkeypatch):
    cid, claim_id = await seed_claim(public_env)
    monkeypatch.setenv("CORS_ORIGINS", json.dumps(["*"]))
    for headers in ({}, {"Origin": ""}, {"Origin": ALLOWED_ORIGIN}, {"Origin": FOREIGN_ORIGIN}, {"Origin": "*"}):
        ext = await post_extract(key=str(uuid4()), headers=headers)
        assert ext.status_code == 403
        assert ext.json()["reason"] == "origin_not_allowed"
        chk = await post_check({"content_id": cid, "claim_id": claim_id}, headers=headers)
        assert chk.status_code == 403
        assert chk.json()["reason"] == "origin_not_allowed"


@pytest.mark.asyncio
async def test_public_mode_keeps_read_only_and_capture_local_only_even_with_allowed_origin(public_env):
    cid, _ = await seed_claim(public_env)
    read_remote = await get_saved_claims(cid, headers={"Origin": ALLOWED_ORIGIN})
    assert read_remote.status_code == 403
    assert read_remote.json()["reason"] == "local_only"
    read_no_origin = await get_saved_claims(cid)
    assert read_no_origin.status_code == 403
    assert read_no_origin.json()["reason"] == "local_only"

    cap_remote = await post_capture(headers={"Origin": ALLOWED_ORIGIN})
    assert cap_remote.status_code == 403
    assert cap_remote.json()["reason"] == "local_only"

    # Local read stays allowed and spends no extract/check quota.
    read_local = await get_saved_claims(cid, host="localhost", peer="127.0.0.1")
    assert read_local.status_code == 200


@pytest.mark.asyncio
async def test_public_mode_options_preflight_from_allowed_origin_returns_200(public_env):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=main.app, client=(REMOTE_PEER, 1234)),
        base_url=f"http://{REMOTE_HOST}",
    ) as client:
        for path in ("/api/claims/extract", "/api/evidence/check"):
            res = await client.options(
                path,
                headers={
                    "Origin": "http://localhost:3000",
                    "Access-Control-Request-Method": "POST",
                },
            )
            assert res.status_code == 200


@pytest.mark.asyncio
async def test_public_mode_per_visitor_limits_and_separate_counters(public_env):
    cid, claim_id = await seed_claim(public_env)
    headers_v1 = {"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.10"}
    headers_v2 = {"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.11"}

    for _ in range(6):
        res = await post_extract(key=str(uuid4()), headers=headers_v1)
        assert res.status_code == 200

    blocked_ext = await post_extract(key=str(uuid4()), headers=headers_v1)
    assert blocked_ext.status_code == 429
    assert blocked_ext.json()["reason"] == "visitor_limit_reached"
    assert blocked_ext.json()["message"] == "You have used your free checks for today. Please try again tomorrow."
    assert int(blocked_ext.headers["retry-after"]) > 0
    assert blocked_ext.headers["cache-control"] == "no-store"

    # Extract and check counters are separate: visitor 1 still has all 3 checks.
    for _ in range(3):
        res = await post_check({"content_id": cid, "claim_id": claim_id}, headers=headers_v1)
        assert res.status_code == 200

    blocked_chk = await post_check({"content_id": cid, "claim_id": claim_id}, headers=headers_v1)
    assert blocked_chk.status_code == 429
    assert blocked_chk.json() == {
        "status": "could_not_finish",
        "reason": "visitor_limit_reached",
        "message": "You have used your free checks for today. Please try again tomorrow.",
    }
    assert int(blocked_chk.headers["retry-after"]) > 0
    assert blocked_chk.headers["cache-control"] == "no-store"

    # Visitor 2 still has quota on both endpoints.
    assert (await post_extract(key=str(uuid4()), headers=headers_v2)).status_code == 200
    assert (await post_check({"content_id": cid, "claim_id": claim_id}, headers=headers_v2)).status_code == 200


@pytest.mark.asyncio
async def test_public_mode_global_daily_limits(public_env, monkeypatch):
    cid, claim_id = await seed_claim(public_env)
    monkeypatch.setenv("PUBLIC_DAILY_EXTRACTS", "2")
    monkeypatch.setenv("PUBLIC_DAILY_CHECKS", "2")

    assert (await post_extract(key=str(uuid4()), headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.1"})).status_code == 200
    assert (await post_extract(key=str(uuid4()), headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.2"})).status_code == 200
    over_ext = await post_extract(key=str(uuid4()), headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.3"})
    assert over_ext.status_code == 429
    assert over_ext.json()["reason"] == "daily_limit_reached"
    assert over_ext.json()["message"] == "The free daily limit is used up. Please try again tomorrow."
    assert int(over_ext.headers["retry-after"]) > 0
    assert over_ext.headers["cache-control"] == "no-store"

    assert (await post_check({"content_id": cid, "claim_id": claim_id}, headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.1"})).status_code == 200
    assert (await post_check({"content_id": cid, "claim_id": claim_id}, headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.2"})).status_code == 200
    over_chk = await post_check({"content_id": cid, "claim_id": claim_id}, headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.3"})
    assert over_chk.status_code == 429
    assert over_chk.json() == {
        "status": "could_not_finish",
        "reason": "daily_limit_reached",
        "message": "The free daily limit is used up. Please try again tomorrow.",
    }
    assert int(over_chk.headers["retry-after"]) > 0
    assert over_chk.headers["cache-control"] == "no-store"


@pytest.mark.asyncio
async def test_public_mode_caps_apply_with_claim_storage_disabled(public_env, monkeypatch):
    monkeypatch.setenv("CLAIM_STORAGE_ENABLED", "false")
    monkeypatch.setenv("PUBLIC_DAILY_EXTRACTS", "2")
    public_env["extract_replies"].extend([
        {"items": [{"kind": "claim", "source_sentence": "Delhi is in India.", "claim_text": "Delhi is in India.", "sensitive_domain": None, "search_queries": ["Delhi India"]}]},
        {"items": [{"kind": "claim", "source_sentence": "Delhi is in India.", "claim_text": "Delhi is in India.", "sensitive_domain": None, "search_queries": ["Delhi India"]}]},
    ])

    assert (await post_extract("Delhi is in India.")).status_code == 403
    assert (await post_extract("Delhi is in India.", headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.20"})).status_code == 200
    assert (await post_extract("Delhi is in India.", headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.21"})).status_code == 200
    blocked = await post_extract("Delhi is in India.", headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.22"})
    assert blocked.status_code == 429
    assert blocked.json()["reason"] == "daily_limit_reached"


@pytest.mark.asyncio
async def test_public_mode_422_validation_error_not_counted(public_env, monkeypatch):
    cid, claim_id = await seed_claim(public_env)
    monkeypatch.setenv("PUBLIC_DAILY_EXTRACTS", "1")
    monkeypatch.setenv("PUBLIC_DAILY_CHECKS", "1")
    headers = {"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.30"}

    bad_ext = await post_extract("", key=str(uuid4()), headers=headers)
    assert bad_ext.status_code == 422
    bad_key = await post_extract("Delhi is in India.", key="not-a-uuid", headers=headers)
    assert bad_key.status_code == 422
    bad_chk = await post_check({"content_id": "bad", "claim_id": claim_id}, headers=headers)
    assert bad_chk.status_code == 422

    # Real calls still succeed because 422s did not consume the 1-call quotas.
    assert (await post_extract(key=str(uuid4()), headers=headers)).status_code == 200
    assert (await post_check({"content_id": cid, "claim_id": claim_id}, headers=headers)).status_code == 200


@pytest.mark.asyncio
async def test_public_mode_503_busy_not_counted(public_env, monkeypatch):
    import app.claim_extraction as claim_extraction
    import app.evidence_check as evidence_check

    cid, claim_id = await seed_claim(public_env)
    monkeypatch.setenv("PUBLIC_DAILY_EXTRACTS", "1")
    monkeypatch.setenv("PUBLIC_DAILY_CHECKS", "1")
    headers = {"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.40"}

    for _ in range(5):
        await claim_extraction._claim_slots.acquire()
    try:
        busy_ext = await post_extract(key=str(uuid4()), headers=headers)
        assert busy_ext.status_code == 503
        assert busy_ext.json()["reason"] == "busy"
    finally:
        for _ in range(5):
            claim_extraction._claim_slots.release()

    for _ in range(3):
        await evidence_check._search_slots.acquire()
    try:
        busy_chk = await post_check({"content_id": cid, "claim_id": claim_id}, headers=headers)
        assert busy_chk.status_code == 503
        assert busy_chk.json()["reason"] == "busy"
    finally:
        for _ in range(3):
            evidence_check._search_slots.release()

    assert (await post_extract(key=str(uuid4()), headers=headers)).status_code == 200
    assert (await post_check({"content_id": cid, "claim_id": claim_id}, headers=headers)).status_code == 200


@pytest.mark.asyncio
async def test_public_mode_committed_replay_not_counted(public_env, monkeypatch):
    monkeypatch.setenv("PUBLIC_DAILY_EXTRACTS", "1")
    headers = {"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.50"}
    key = str(uuid4())
    text = "Delhi is in India. It has 20 labs. I like tea."

    first = await post_extract(text, key=key, headers=headers)
    assert first.status_code == 200
    calls_before = public_env["database"].groq_calls

    # Replays cost zero Groq calls and succeed even though PUBLIC_DAILY_EXTRACTS=1 is reached.
    for _ in range(3):
        replay = await post_extract(text, key=key, headers=headers)
        assert replay.status_code == 200
        assert replay.json() == first.json()
    assert public_env["database"].groq_calls == calls_before

    # A new extraction still hits the global daily limit of 1.
    fresh = await post_extract(text, key=str(uuid4()), headers=headers)
    assert fresh.status_code == 429
    assert fresh.json()["reason"] == "daily_limit_reached"


@pytest.mark.asyncio
async def test_public_mode_retry_after_midnight_and_reset(public_env, monkeypatch):
    import app.public_guard as public_guard

    now = [datetime(2026, 12, 22, 23, 59, 15, tzinfo=timezone.utc)]
    public_guard.reset_public_guard(clock=lambda: now[0])

    cid, claim_id = await seed_claim(public_env)
    monkeypatch.setenv("PUBLIC_DAILY_EXTRACTS", "1")
    headers = {"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.60"}

    assert (await post_extract(key=str(uuid4()), headers=headers)).status_code == 200
    blocked_ext = await post_extract(key=str(uuid4()), headers=headers)
    assert blocked_ext.status_code == 429
    assert blocked_ext.headers["retry-after"] == "45"

    for _ in range(3):
        assert (await post_check({"content_id": cid, "claim_id": claim_id}, headers=headers)).status_code == 200
    blocked_chk = await post_check({"content_id": cid, "claim_id": claim_id}, headers=headers)
    assert blocked_chk.status_code == 429
    assert blocked_chk.headers["retry-after"] == "45"

    # Cross UTC midnight: counters and visitor table reset.
    now[0] = datetime(2026, 12, 23, 0, 0, 1, tzinfo=timezone.utc)
    assert (await post_extract(key=str(uuid4()), headers=headers)).status_code == 200
    assert (await post_check({"content_id": cid, "claim_id": claim_id}, headers=headers)).status_code == 200


@pytest.mark.asyncio
async def test_public_mode_forged_xff_cannot_bypass_global_quota(public_env, monkeypatch):
    cid, claim_id = await seed_claim(public_env)
    monkeypatch.setenv("PUBLIC_DAILY_CHECKS", "4")

    for idx in range(4):
        res = await post_check(
            {"content_id": cid, "claim_id": claim_id},
            headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": f"198.51.100.{idx + 1}"},
        )
        assert res.status_code == 200

    forged = await post_check(
        {"content_id": cid, "claim_id": claim_id},
        headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "198.51.100.250"},
    )
    assert forged.status_code == 429
    assert forged.json()["reason"] == "daily_limit_reached"


@pytest.mark.asyncio
async def test_public_mode_visitor_table_full_fails_closed(public_env, monkeypatch):
    import app.public_guard as public_guard

    monkeypatch.setenv("PUBLIC_DAILY_EXTRACTS", "10000")
    existing_ip = "203.0.113.1"
    assert (await post_extract(key=str(uuid4()), headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": existing_ip})).status_code == 200

    public_guard._state["visitors"].update(
        {f"198.51.{i // 256}.{i % 256}": {"extract": 1, "check": 0} for i in range(4_999)}
    )

    # New visitor is refused (fail closed) when 5,000 keys are full.
    new_visitor = await post_extract(key=str(uuid4()), headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.254"})
    assert new_visitor.status_code == 429
    assert new_visitor.json()["reason"] == "visitor_limit_reached"

    # Existing visitor still works within its per-visitor limit.
    still_allowed = await post_extract(key=str(uuid4()), headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": existing_ip})
    assert still_allowed.status_code == 200


@pytest.mark.asyncio
async def test_public_mode_never_logs_or_returns_visitor_address_or_keys(public_env, monkeypatch, caplog):
    cid, claim_id = await seed_claim(public_env)
    monkeypatch.setenv("PUBLIC_DAILY_CHECKS", "1")
    secret_xff = "203.0.113.77"
    secret_peer = "198.51.100.88"
    caplog.set_level(logging.DEBUG)

    ok_res = await post_check(
        {"content_id": cid, "claim_id": claim_id},
        peer=secret_peer,
        headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": f"{secret_xff}, 10.0.0.9"},
    )
    assert ok_res.status_code == 200
    over_res = await post_check(
        {"content_id": cid, "claim_id": claim_id},
        peer=secret_peer,
        headers={"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": f"{secret_xff}, 10.0.0.9"},
    )
    assert over_res.status_code == 429

    combined = caplog.text + ok_res.text + over_res.text
    for sensitive in (
        secret_xff,
        secret_peer,
        "10.0.0.9",
        "offline-groq-claim-key",
        "offline-groq-judge-key",
        "tvly-offline-secret-key",
        "offline-storage-key",
    ):
        assert sensitive not in combined


@pytest.mark.asyncio
async def test_public_mode_typed_length_and_english_checks_spend_no_quota(public_env, monkeypatch):
    monkeypatch.setenv("PUBLIC_DAILY_EXTRACTS", "1")
    headers = {"Origin": ALLOWED_ORIGIN, "X-Forwarded-For": "203.0.113.99"}

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=main.app, client=(REMOTE_PEER, 1234)),
        base_url=f"http://{REMOTE_HOST}",
    ) as client:
        too_long = await client.post(
            "/api/claims/extract",
            json={"text": "A" * 2001, "input_kind": "typed"},
            headers={**headers, "Idempotency-Key": str(uuid4())},
        )
        assert too_long.status_code == 413
        assert too_long.json()["reason"] == "typed_text_too_long"

        non_english = await client.post(
            "/api/claims/extract",
            json={"text": "తెలుగులో ఈ వార్త నిజమా", "input_kind": "typed"},
            headers={**headers, "Idempotency-Key": str(uuid4())},
        )
        assert non_english.status_code == 422
        assert non_english.json()["reason"] == "not_english"

        assert public_env["database"].groq_calls == 0

        valid = await client.post(
            "/api/claims/extract",
            json={"text": "Delhi is in India. It has 20 labs. I like tea.", "input_kind": "typed"},
            headers={**headers, "Idempotency-Key": str(uuid4())},
        )
        assert valid.status_code == 200
        assert valid.json()["input_kind"] == "typed"


