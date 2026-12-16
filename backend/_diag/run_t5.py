"""Throwaway T5 read-only diagnostic script. Delete after saving T5_REPORT_2026-12-16.md."""
import asyncio
from collections import Counter
from datetime import datetime, timezone
import json
import time
from urllib.parse import urlsplit
from uuid import uuid4

import httpx

import app.claim_extraction as ce
import app.content_extraction as ctx_mod
import app.evidence_classification as ec
import app.evidence_retrieval as er
from app.config import Settings
from app.evidence_capture import get_capture_service
from app.main import app

G20_URL = (
    "https://www.thehindubusinessline.com/news/world/"
    "trump-hands-over-g20-presidency-to-uks-andy-burnham-ai-guardrails-"
    "universal-health-top-2027-agenda/article71820727.ece"
)
S1_CONTENT_ID = "0b04955a69864dd9839105f26c426a0e"
S1_CLAIMS = [
    "ae768af0155f5e18b4dea051c564e27f",
    "658c8450e7ad5c80b090c6dc25e9c87e",
]
MAX_GROQ_CALLS = 14


def short(value, limit=80):
    if value is None:
        return None
    text = str(value).replace("\n", " ")
    return text if len(text) <= limit else text[: limit - 3] + "..."


async def main() -> None:
    groq_events = []
    last_groq_at = 0.0
    consecutive_rate_fail = 0
    stop_reason = None

    orig_handle = httpx.AsyncHTTPTransport.handle_async_request

    async def wait_groq_gap():
        if last_groq_at > 0:
            wait = 20.0 - (time.monotonic() - last_groq_at)
            if wait > 0:
                await asyncio.sleep(wait)

    async def tracked_handle(self, request: httpx.Request) -> httpx.Response:
        nonlocal last_groq_at, consecutive_rate_fail, stop_reason
        if request.url.host == "api.groq.com":
            if len(groq_events) >= MAX_GROQ_CALLS:
                stop_reason = "budget_14_reached"
                raise RuntimeError(stop_reason)
            if consecutive_rate_fail >= 3:
                stop_reason = "three_consecutive_429_503"
                raise RuntimeError(stop_reason)
            await wait_groq_gap()
            last_groq_at = time.monotonic()
            response = await orig_handle(self, request)
            retry_after = response.headers.get("retry-after")
            if response.status_code in (429, 503):
                consecutive_rate_fail += 1
            else:
                consecutive_rate_fail = 0
            finish_reason = None
            if response.status_code == 200:
                await response.aread()
                try:
                    parsed = json.loads(response.content)
                    finish_reason = parsed.get("choices", [{}])[0].get("finish_reason")
                except Exception:
                    finish_reason = "unparseable"
            groq_events.append({
                "index": len(groq_events) + 1,
                "time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "status": response.status_code,
                "retry_after": retry_after,
                "finish_reason": finish_reason,
            })
            return response
        return await orig_handle(self, request)

    httpx.AsyncHTTPTransport.handle_async_request = tracked_handle

    # Instrument capture details in-memory via the capture service without editing repo files.
    capture_service = get_capture_service()
    orig_client_factory = capture_service.fetcher._client_factory
    orig_extract_html = capture_service.extractor.extract_html
    page_traces = []
    current_trace = None

    def traced_client_factory(*args, **kwargs):
        client = orig_client_factory(*args, **kwargs)
        orig_stream = client.stream

        def traced_stream(method, target, *s_args, **s_kwargs):
            cm = orig_stream(method, target, *s_args, **s_kwargs)

            class _Wrap:
                async def __aenter__(self_inner):
                    resp = await cm.__aenter__()
                    if current_trace is not None:
                        current_trace["http_statuses"].append(resp.status_code)
                    return resp

                async def __aexit__(self_inner, exc_type, exc, tb):
                    return await cm.__aexit__(exc_type, exc, tb)

            return _Wrap()

        client.stream = traced_stream
        return client

    orig_fetch_html = capture_service.fetcher.fetch_html

    async def traced_fetch_html(value: str, *, deadline=None):
        nonlocal current_trace
        trace = {
            "url": value,
            "domain": urlsplit(value).hostname,
            "tail": urlsplit(value).path[:80],
            "http_statuses": [],
            "redirect_hops": 0,
            "extracted_word_count": None,
            "extract_status": None,
            "fetch_error": None,
        }
        page_traces.append(trace)
        current_trace = trace
        try:
            res = await orig_fetch_html(value, deadline=deadline)
            trace["redirect_hops"] = max(0, len(trace["http_statuses"]) - 1)
            return res
        except Exception as exc:
            trace["redirect_hops"] = max(0, len(trace["http_statuses"]) - 1)
            trace["fetch_error"] = getattr(exc, "status", type(exc).__name__)
            raise
        finally:
            current_trace = None

    async def traced_extract_html(content_bytes, final_url, **kwargs):
        res = await orig_extract_html(content_bytes, final_url, **kwargs)
        if page_traces:
            page_traces[-1]["extracted_word_count"] = res.word_count
            page_traces[-1]["extract_status"] = res.status
        return res

    capture_service.fetcher._client_factory = traced_client_factory
    capture_service.fetcher.fetch_html = traced_fetch_html
    capture_service.extractor.extract_html = traced_extract_html

    # Explicit Settings overrides per stage without touching .env or os.environ.
    scoped_cfg = Settings(GOOGLE_NEWS_SITE_SCOPE=True)
    default_cfg = Settings(GOOGLE_NEWS_SITE_SCOPE=False)
    active_cfg = scoped_cfg
    er.Settings = lambda: active_cfg
    ce.Settings = lambda: active_cfg
    ctx_mod.default_settings = active_cfg
    ec.Settings = lambda: active_cfg

    calls = []

    def summarize_call(name, res, groq_before):
        body = res.json()
        disc = body.get("discovery") or {}
        used = groq_events[groq_before:]
        finish_reasons = [g["finish_reason"] for g in used if g["finish_reason"] is not None]
        retry_afters = [g["retry_after"] for g in used if g["retry_after"] is not None]
        calls.append({
            "call": name,
            "time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "http_status": res.status_code,
            "retry_after": res.headers.get("retry-after") or (retry_afters[-1] if retry_afters else None),
            "status": body.get("status"),
            "reason": body.get("reason"),
            "outcome": body.get("outcome"),
            "message": short(body.get("message")),
            "judge_issue": body.get("judge_issue"),
            "finish_reason": finish_reasons[-1] if finish_reasons else ("not available" if "classify" in name and used else None),
            "groq_calls_used": len(used),
            "discovery_queries": [short(q) for q in (disc.get("queries") or [])],
            "discovery_diagnostics": disc.get("diagnostics") or [],
            "problems": [{"url": short(p.get("url")), "reason": p.get("reason"), "message": short(p.get("message"))}
                         for p in (body.get("problems") or [])],
            "attempted_pages": body.get("attempted_pages"),
            "passages_count": len(body.get("passages") or []) if "passages" in body else None,
            "passage_tags": [p.get("tag") for p in (body.get("passages") or [])],
            "classifications": [{"tag": c.get("tag"), "stance": c.get("stance")}
                                for c in (body.get("classifications") or [])],
        })
        return body

    s1_pages = []
    s2_summary = {}
    s3_summary = {"ran": False, "note": ""}

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app, client=("127.0.0.1", 1234)),
        base_url="http://localhost",
        timeout=200.0,
    ) as api:
        # S1
        active_cfg = scoped_cfg
        for cid in S1_CLAIMS:
            before_traces = len(page_traces)
            g_before = len(groq_events)
            try:
                await wait_groq_gap()
                res = await api.post("/api/evidence/retrieve", json={
                    "content_id": S1_CONTENT_ID, "claim_id": cid,
                    "provider": "google_news", "query_strategy": "llm",
                    "acknowledge_review_warnings": True,
                })
                body = summarize_call(f"S1_retrieve_{cid[:8]}", res, g_before)
                prob_by_url = {p.get("url"): p for p in (body.get("problems") or [])}
                for trace in page_traces[before_traces:]:
                    prob = prob_by_url.get(trace["url"], {})
                    s1_pages.append({
                        "claim": cid[:8],
                        "domain": trace["domain"],
                        "url_tail": trace["tail"],
                        "problem_reason": prob.get("reason") or trace["fetch_error"] or trace["extract_status"],
                        "message": short(prob.get("message")),
                        "http_statuses": trace["http_statuses"],
                        "redirect_hops": trace["redirect_hops"],
                        "extracted_word_count": trace["extracted_word_count"],
                    })
            except RuntimeError as exc:
                s3_summary["note"] = f"Stopped during S1: {exc}"
                break

        # S2
        active_cfg = default_cfg
        g_before = len(groq_events)
        content_res = await api.post("/api/content/extract", json={"url": G20_URL})
        content_body = summarize_call("S2_content_extract", content_res, g_before)
        article_text = content_body.get("text", "")
        review_free_claims = []
        if content_res.status_code == 200 and article_text and stop_reason is None:
            g_before = len(groq_events)
            try:
                await wait_groq_gap()
                claims_res = await api.post(
                    "/api/claims/extract",
                    json={"text": article_text},
                    headers={"Idempotency-Key": str(uuid4())},
                )
                claims_body = summarize_call("S2_claims_extract", claims_res, g_before)
                claims = claims_body.get("claims") or []
                reason_counts = Counter()
                for c in claims:
                    for r in c.get("review_reasons") or []:
                        reason_counts[r] += 1
                review_free_claims = [c for c in claims if not c.get("needs_review")]
                s2_summary = {
                    "content_id": claims_body.get("content_id"),
                    "claims_total": len(claims),
                    "needs_review_false": len(review_free_claims),
                    "review_reasons_distribution": dict(reason_counts),
                    "sample_review_free": [{"id": c["id"], "text": short(c["claim_text"])} for c in review_free_claims[:3]],
                }
            except RuntimeError as exc:
                s2_summary = {"stopped": str(exc)}

        # S3
        if not review_free_claims:
            s3_summary = {"ran": False, "note": "0 review-free Claims in S2; S3 stopped."}
        elif stop_reason is not None:
            s3_summary = {"ran": False, "note": f"Stopped before S3: {stop_reason}"}
        else:
            s3_summary["ran"] = True
            s3_groq_used = 0
            s3_content_id = s2_summary["content_id"]
            repeated_done = False
            for idx, claim in enumerate(review_free_claims[:3]):
                if len(groq_events) >= MAX_GROQ_CALLS or s3_groq_used >= 8 or stop_reason:
                    break
                g_before = len(groq_events)
                try:
                    await wait_groq_gap()
                    ret_res = await api.post("/api/evidence/retrieve", json={
                        "content_id": s3_content_id,
                        "claim_id": claim["id"],
                        "provider": "google_news",
                        "query_strategy": "llm",
                        "acknowledge_review_warnings": False,
                        "origin_url": G20_URL,
                    })
                    s3_groq_used += len(groq_events) - g_before
                    ret_body = summarize_call(f"S3_retrieve_{idx+1}_{claim['id'][:8]}", ret_res, g_before)
                except RuntimeError as exc:
                    s3_summary["note"] = str(exc)
                    break
                urls = list(dict.fromkeys(
                    p.get("requested_url") for p in (ret_body.get("passages") or []) if p.get("requested_url")
                ))[:2]
                for uidx, page_url in enumerate(urls):
                    if len(groq_events) >= MAX_GROQ_CALLS or s3_groq_used >= 8 or stop_reason:
                        break
                    g_before = len(groq_events)
                    try:
                        await wait_groq_gap()
                        cls_res = await api.post("/api/evidence/classify", json={
                            "content_id": s3_content_id,
                            "claim_id": claim["id"],
                            "url": page_url,
                            "origin_url": G20_URL,
                        })
                        s3_groq_used += len(groq_events) - g_before
                        summarize_call(f"S3_classify_{idx+1}_{uidx+1}", cls_res, g_before)
                    except RuntimeError as exc:
                        s3_summary["note"] = str(exc)
                        break
                    if not repeated_done and len(groq_events) < MAX_GROQ_CALLS and s3_groq_used < 8 and not stop_reason:
                        repeated_done = True
                        g_before = len(groq_events)
                        try:
                            await wait_groq_gap()
                            rep_res = await api.post("/api/evidence/classify", json={
                                "content_id": s3_content_id,
                                "claim_id": claim["id"],
                                "url": page_url,
                                "origin_url": G20_URL,
                            })
                            s3_groq_used += len(groq_events) - g_before
                            summarize_call(f"S3_classify_{idx+1}_{uidx+1}_repeat", rep_res, g_before)
                        except RuntimeError as exc:
                            s3_summary["note"] = str(exc)
                            break

    domain_counts = Counter(p["domain"] for p in s1_pages)
    reason_counts = Counter(p["problem_reason"] for p in s1_pages)
    print(json.dumps({
        "groq_calls_total": len(groq_events),
        "groq_events": groq_events,
        "stop_reason": stop_reason,
        "s1_pages": s1_pages,
        "s1_by_domain": dict(domain_counts),
        "s1_by_reason": dict(reason_counts),
        "s2_summary": s2_summary,
        "s3_summary": s3_summary,
        "calls": calls,
    }, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
