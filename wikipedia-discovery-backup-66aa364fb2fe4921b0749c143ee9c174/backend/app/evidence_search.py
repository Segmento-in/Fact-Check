"""Stage 3 discovery: saved Claim to Candidate Pages, never Evidence."""
import asyncio
import json
import re
from typing import Literal
from urllib.parse import urlsplit, urlunsplit

import httpx
from fastapi import APIRouter, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field

from app.claim_extraction import ClaimRecord, StrictModel, checked_saved, is_local_request, unique_object
from app.claim_storage import ClaimStore, StorageError
from app.config import Settings
from app.trusted_sources import TRUSTED_SOURCES

# ponytail: three requests per process, no shared quota or search cache; revisit before public/multi-replica access or measured repeated-search quota pressure.
_search_slots = asyncio.Semaphore(3)


class SearchRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def bounded(request):
            if not is_local_request(request):
                return failed("local_only", "Evidence discovery is available only on the local development backend.", 403)
            if _search_slots.locked():
                return failed("busy", "Evidence discovery is busy. Try again shortly.", 503)
            await _search_slots.acquire()
            try:
                return await handler(request)
            except RequestValidationError:
                return failed("invalid_request", "Supply saved Content ID, Claim ID and a supported provider only.", 422)
            finally:
                _search_slots.release()
        return bounded


router = APIRouter(prefix="/api/evidence", tags=["Evidence discovery"], route_class=SearchRoute)
NEWSAPI_URL = "https://newsapi.org/v2/everything"


class SearchRequest(StrictModel):
    content_id: str = Field(min_length=32, max_length=32, pattern=r"^[0-9a-f]{32}$")
    claim_id: str = Field(min_length=32, max_length=32, pattern=r"^[0-9a-f]{32}$")
    provider: Literal["newsapi"]


class CandidatePage(StrictModel):
    url: str
    title: str
    source_domain: str
    query_indexes: list[int]


class NewsArticle(BaseModel):
    model_config = ConfigDict(strict=True)
    url: str | None = Field(max_length=2048)
    title: str | None = Field(max_length=2000)


class NewsReply(BaseModel):
    model_config = ConfigDict(strict=True)
    status: Literal["ok"]
    totalResults: int = Field(ge=0)
    articles: list[NewsArticle] = Field(max_length=20)


class SearchResponse(StrictModel):
    status: Literal["ok", "could_not_finish"]
    outcome: Literal["candidates_found", "no_candidates"] | None
    reason: str | None
    message: str
    content_id: str | None = None
    claim: ClaimRecord | None = None
    provider: Literal["newsapi"] | None = None
    queries: list[str] = Field(default_factory=list)
    candidates: list[CandidatePage] = Field(default_factory=list)


def failed(reason, message, status_code, **context):
    return JSONResponse(status_code=status_code, headers={"Cache-Control": "no-store"},
                        content=SearchResponse(status="could_not_finish", outcome=None,
                                               reason=reason, message=message, **context).model_dump())


def candidate_url(value):
    if not isinstance(value, str) or any(c.isspace() or ord(c) <= 32 or ord(c) == 127 for c in value) or "\\" in value:
        return None
    try:
        parts = urlsplit(value)
        if (parts.scheme != "https" or parts.username is not None or parts.password is not None
                or parts.port not in (None, 443) or parts.path in ("", "/")):
            return None
        host = parts.hostname or ""
        if len(host) > 253 or not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", host):
            return None
        domain = next((source.domain for source in TRUSTED_SOURCES
                       if host == source.domain or host.endswith("." + source.domain)), None)
        if domain is None:
            return None
        return urlunsplit(("https", host, parts.path, parts.query, "")), domain
    except ValueError:
        return None


@router.post("/search", response_model=SearchResponse,
             summary="Search Candidate Pages for one saved Claim",
             responses={code: {"model": SearchResponse} for code in (403, 404, 409, 422, 502, 503, 504)})
async def search_evidence(body: SearchRequest, request: Request):
    config = Settings()
    if not config.EVIDENCE_SEARCH_ENABLED or not config.CLAIM_STORAGE_ENABLED:
        return failed("search_disabled", "Local/dev Evidence discovery is not enabled.", 503)
    try:
        saved = await ClaimStore(config).read(body.content_id)
        if saved is None:
            return failed("content_not_found", "Saved Content was not found.", 404)
        saved = checked_saved(saved)
    except StorageError as error:
        return failed(error.reason, "Saved Claims could not be loaded. Try again.", error.status_code)
    claim = next((claim for claim in saved["claims"] if claim["id"] == body.claim_id), None)
    if claim is None:
        return failed("claim_not_found", "Claim was not found in this saved Content.", 404)
    if claim["needs_review"]:
        return failed("claim_needs_review", "Review this Claim before searching. Original wording and flags are retained.", 409,
                      content_id=body.content_id, claim=claim, provider=body.provider)
    if not config.NEWSAPI_API_KEY or not config.NEWSAPI_API_KEY.get_secret_value().strip():
        return failed("provider_not_configured", "NewsAPI search is not configured.", 503)
    # ponytail: English phrase + keyword baseline, no semantic expansion; revisit on a held-out Candidate Page recall/precision trial before unattended retrieval.
    words = re.findall(r"[+\-\u2212]?[^\W_]+(?:[.'\u2019:/%-][^\W_]+)*%?|[$\u20ac\u00a3\u20b9]", claim["claim_text"])
    filler = {"a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
              "of", "to", "in", "on", "at", "by", "for", "with", "as", "and", "or", "but", "that", "this"}
    keywords = [word for word in words if word.casefold() not in filler] or words
    queries = list(dict.fromkeys(['"' + " ".join(words) + '"', " AND ".join('"' + word + '"' for word in keywords)]))
    if not words or any(len(query) > 500 for query in queries):
        return failed("query_too_long", "Claim cannot fit the search query limit without losing detail. Review or split it first.", 422)
    # ponytail: one NewsAPI page per query, at most 40 candidates, no persistence or Copy Groups; revisit after live coverage evaluation or before resumable page capture needs saved search provenance.
    candidates = {}
    try:
        async with asyncio.timeout(config.EVIDENCE_SEARCH_TIMEOUT_SECONDS):
            async with httpx.AsyncClient(timeout=config.EVIDENCE_SEARCH_TIMEOUT_SECONDS,
                                       trust_env=False, follow_redirects=False) as client:
                for index, query in enumerate(queries):
                    async with client.stream("GET", NEWSAPI_URL, params={
                        "q": query, "domains": ",".join(source.domain for source in TRUSTED_SOURCES),
                        "language": "en", "sortBy": "relevancy", "pageSize": 20, "page": 1,
                    }, headers={"X-Api-Key": config.NEWSAPI_API_KEY.get_secret_value(), "Accept-Encoding": "identity"}) as response:
                        response.raise_for_status()
                        if response.headers.get("content-encoding", "identity").lower() != "identity":
                            raise ValueError()
                        raw = bytearray()
                        if response.is_stream_consumed:
                            raw.extend(response.content)
                        else:
                            async for block in response.aiter_raw():
                                raw.extend(block)
                                if len(raw) > 524_288:
                                    break
                        if len(raw) > 524_288:
                            raise ValueError()
                    data = json.loads(raw, object_pairs_hook=unique_object)
                    if isinstance(data, dict) and data.get("status") == "error":
                        reason = "provider_rate_limited" if data.get("code") in ("rateLimited", "apiKeyExhausted") else "provider_unavailable"
                        return failed(reason, "NewsAPI search could not finish. Try again later.", 503)
                    data = NewsReply.model_validate(data)
                    if data.totalResults < len(data.articles):
                        raise ValueError()
                    for item in data.articles:
                        checked = candidate_url(item.url)
                        if checked is None:
                            continue
                        url, domain = checked
                        if item.title is None or not item.title.strip():
                            continue
                        if url not in candidates:
                            candidates[url] = {"url": url, "title": item.title, "source_domain": domain, "query_indexes": []}
                        if index not in candidates[url]["query_indexes"]:
                            candidates[url]["query_indexes"].append(index)
    except (TimeoutError, httpx.TimeoutException):
        return failed("provider_timeout", "NewsAPI search took too long. Try again.", 504)
    except httpx.HTTPStatusError as error:
        status = error.response.status_code
        reason = "provider_rate_limited" if status == 429 else "provider_denied" if status in (401, 403) else "provider_unavailable"
        return failed(reason, "NewsAPI search could not finish. Try again later.", 503)
    except httpx.HTTPError:
        return failed("provider_unavailable", "NewsAPI search could not finish. Try again later.", 503)
    except (ValueError, TypeError, KeyError, RecursionError):
        return failed("provider_invalid_response", "NewsAPI returned an unusable search reply.", 502)
    return JSONResponse(headers={"Cache-Control": "no-store"}, content=SearchResponse(
        status="ok", outcome="candidates_found" if candidates else "no_candidates", reason=None,
        message=("Candidate Pages only. Pages have not been fetched or checked." if candidates else
                 "No Candidate Pages retained from this bounded search. Evidence may still exist."),
        content_id=body.content_id, claim=claim, provider=body.provider,
        queries=queries, candidates=list(candidates.values()),
    ).model_dump())
