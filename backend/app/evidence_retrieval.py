"""Local, bounded composition of saved Claim reads, safe capture and exact passages."""
import asyncio
import json

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import Field, field_validator

from app.claim_extraction import ClaimRecord
from app.config import Settings
from app.content_extraction import ContentExtractionService
from app.evidence_capture import captured_page, get_capture_service
from app.evidence_passages import CapturedPage, PageProblem, RetrievalResponse, select_passages
from app.evidence_search import SavedClaimRequest, SearchRequest, SearchResponse, load_saved_claim, discover_saved_claim
from app.evidence_shared import SearchRoute
from app.extraction.safe_fetcher import validate_article_url
from app.trusted_sources import candidate_url

MAX_READABLE_PAGES = 3
MAX_ATTEMPTS = 5
HARD_PROBLEM_REASONS = frozenset({"retrieval_timeout", "timeout", "busy"})


class PassageRequest(SavedClaimRequest):
    url: str = Field(min_length=1, max_length=2048)
    origin_url: str | None = Field(default=None, max_length=2048)

    @field_validator("url")
    @classmethod
    def public_page(cls, value):
        checked = candidate_url(value)
        if checked is None:
            raise ValueError("Supply an approved HTTPS publisher page URL")
        return checked[0]

    @field_validator("origin_url")
    @classmethod
    def original_page(cls, value):
        return str(validate_article_url(value)) if value is not None else None


class RetrievalRequest(SearchRequest):
    origin_url: str | None = Field(default=None, max_length=2048)

    @field_validator("origin_url")
    @classmethod
    def original_page(cls, value):
        return str(validate_article_url(value)) if value is not None else None


def retrieval_failure(reason, message, status_code, **context):
    return JSONResponse(status_code=status_code, headers={"Cache-Control": "no-store"},
        content=RetrievalResponse(status="could_not_finish", outcome=None, reason=reason, message=message, **context).model_dump())


def saved_failure(response):
    data = json.loads(response.body)
    return retrieval_failure(data["reason"], data["message"], response.status_code,
                             content_id=data.get("content_id"), claim=data.get("claim"))


class RetrievalRoute(SearchRoute):
    failure = staticmethod(retrieval_failure)
    validation_message = "Supply saved IDs and the fields required by this Evidence endpoint."


router = APIRouter(prefix="/api/evidence", tags=["Evidence retrieval"], route_class=RetrievalRoute)


def finish(data, *, allow_unreadable=False):
    data.passages, data.copy_groups = select_passages(data.claim.claim_text, data.pages, data.problems) if data.claim else ([], [])
    hard_reason = next((problem.reason for problem in data.problems if problem.reason in HARD_PROBLEM_REASONS), None)
    if data.problems:
        if data.pages:
            data.status, data.outcome, data.reason = "ok", "partial", None
        elif allow_unreadable and hard_reason is None:
            data.status, data.outcome, data.reason = "ok", "no_usable_passages", None
        else:
            data.status, data.outcome, data.reason = "could_not_finish", None, hard_reason or data.problems[0].reason
    else:
        data.outcome = "passages_found" if data.passages else "no_usable_passages"
    data.message = (
        "Pages were found but none could be read. This is not evidence that the Claim is false."
        if data.status == "ok" and data.problems and not data.pages else
        "Bounded captured passages only. Review warnings remain unresolved; no truth judgment."
        if data.status == "ok" else
        "Retrieval could not finish. This is not evidence that the Claim is false."
    )
    code = 200 if data.status == "ok" else {"retrieval_timeout": 504, "timeout": 504, "busy": 503}.get(data.reason, 502)
    return JSONResponse(status_code=code, headers={"Cache-Control": "no-store"}, content=data.model_dump())


async def collect_page(url, body, saved_text, data, service):
    if body.origin_url == url:
        data.excluded_pages.append(PageProblem(url=url, reason="origin_url", message="Known original page excluded."))
        return
    data.attempted_pages += 1
    page = await captured_page(url, service)
    if isinstance(page, JSONResponse):
        failure = json.loads(page.body)
        data.problems.append(PageProblem(url=url, reason=failure["reason"], message=failure["message"]))
        return
    if (body.origin_url and body.origin_url in {page.final_url, page.canonical_url}) or page.text == saved_text:
        data.excluded_pages.append(PageProblem(url=url, reason="original_content", message="Original URL or identical saved Content excluded."))
        return
    data.pages.append(CapturedPage(**page.model_dump(), page_index=len(data.pages), source_domain=candidate_url(page.final_url)[1]))


@router.post("/passages", response_model=RetrievalResponse)
async def passages(body: PassageRequest, service: ContentExtractionService = Depends(get_capture_service)):
    config = Settings()
    if not config.EVIDENCE_CAPTURE_ENABLED:
        return retrieval_failure("capture_disabled", "Publisher page capture is not enabled.", 503)
    data = RetrievalResponse(status="ok", outcome=None, message="", content_id=body.content_id,
                             origin_status="known" if body.origin_url else "unknown")
    try:
        async with asyncio.timeout(config.EVIDENCE_RETRIEVAL_TIMEOUT_SECONDS):
            loaded = await load_saved_claim(body, config)
            if isinstance(loaded, JSONResponse):
                return saved_failure(loaded)
            saved, claim = loaded
            data.claim = ClaimRecord.model_validate(claim)
            data.review_warnings_acknowledged = bool(claim.get("needs_review")) and body.acknowledge_review_warnings
            await collect_page(body.url, body, saved["text"], data, service)
    except TimeoutError:
        data.problems.append(PageProblem(url=body.url, reason="retrieval_timeout", message="Total retrieval deadline reached."))
    return finish(data)


@router.post("/retrieve", response_model=RetrievalResponse)
async def retrieve(body: RetrievalRequest, service: ContentExtractionService = Depends(get_capture_service)):
    config = Settings()
    if not config.EVIDENCE_CAPTURE_ENABLED or not config.EVIDENCE_SEARCH_ENABLED:
        return retrieval_failure("retrieval_disabled", "Local/dev discovery and page capture must be enabled.", 503)
    data = RetrievalResponse(status="ok", outcome=None, message="", content_id=body.content_id,
                             origin_status="known" if body.origin_url else "unknown")
    pending_url = None
    try:
        async with asyncio.timeout(config.EVIDENCE_RETRIEVAL_TIMEOUT_SECONDS):
            loaded = await load_saved_claim(body, config)
            if isinstance(loaded, JSONResponse):
                return saved_failure(loaded)
            saved, claim = loaded
            data.claim = ClaimRecord.model_validate(claim)
            data.review_warnings_acknowledged = bool(claim.get("needs_review")) and body.acknowledge_review_warnings
            discovery = await discover_saved_claim(body, config, loaded)
            if isinstance(discovery, JSONResponse):
                failed_discovery = SearchResponse.model_validate_json(discovery.body)
                return retrieval_failure(failed_discovery.reason, failed_discovery.message, discovery.status_code,
                    content_id=body.content_id, claim=claim, discovery=failed_discovery,
                    origin_status=data.origin_status, review_warnings_acknowledged=data.review_warnings_acknowledged)
            data.discovery = discovery
            eligible = []
            for candidate in discovery.candidates:
                if candidate.url == body.origin_url:
                    data.excluded_pages.append(PageProblem(url=candidate.url, reason="origin_url", message="Known original page excluded."))
                else:
                    eligible.append(candidate)
            # ponytail: up to 5 attempts to reach 3 readable pages serially within 60 seconds, no durable state; revisit if held-out retrieval misses usable pages beyond 5 attempts or requires resumable capture.
            for candidate in eligible:
                if len(data.pages) >= MAX_READABLE_PAGES or data.attempted_pages >= MAX_ATTEMPTS:
                    data.candidate_limit_reached = True
                    break
                pending_url = candidate.url
                await collect_page(candidate.url, body, saved["text"], data, service)
    except TimeoutError:
        data.problems.append(PageProblem(url=pending_url, reason="retrieval_timeout", message="Total retrieval deadline reached; completed pages are retained."))
    return finish(data, allow_unreadable=True)
