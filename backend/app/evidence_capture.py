"""Local/dev capture of actual approved publisher page text, without judgment."""
from datetime import datetime, timezone
from functools import lru_cache
from typing import Literal

from fastapi import APIRouter, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
import httpx
from pydantic import BaseModel

from app.claim_extraction import is_local_request
from app.config import Settings
from app.content_extraction import ContentExtractionRequest, ContentExtractionService, HTTP_STATUSES
from app.evidence_search import candidate_url
from app.extraction.safe_fetcher import SafeFetcher, validate_article_url
from app.trusted_sources import public_https_url


class CaptureResponse(BaseModel):
    status: Literal["ok", "could_not_finish"]
    reason: str | None
    message: str
    text: str = ""
    word_count: int = 0
    requested_url: str | None = None
    final_url: str | None = None
    canonical_url: str | None = None
    page_date: str | None = None
    fetched_at: str | None = None


def capture_failure(reason, message, status_code, **fields):
    return JSONResponse(status_code=status_code, headers={"Cache-Control": "no-store"},
                        content=CaptureResponse(status="could_not_finish", reason=reason, message=message, **fields).model_dump())


class CaptureRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def local(request):
            if not is_local_request(request):
                return capture_failure("local_only", "Page capture is available only on the local development backend.", 403)
            try:
                return await handler(request)
            except RequestValidationError:
                return capture_failure("invalid_request", "Supply one publisher page URL.", 422)
        return local


router = APIRouter(prefix="/api/evidence", tags=["Evidence capture"], route_class=CaptureRoute)


def validate_capture_url(value):
    url = validate_article_url(value)
    if candidate_url(str(url)) is None:
        raise ValueError("Only approved HTTPS publisher page URLs are eligible")
    return url


def validate_fallback_capture_url(value):
    url = validate_article_url(value)
    if public_https_url(str(url)) is None:
        raise ValueError("Only public HTTPS article URLs are eligible")
    return url


@lru_cache(maxsize=1)
def get_capture_service():
    config = Settings()
    return ContentExtractionService(config, SafeFetcher(config, url_validator=validate_capture_url), include_metadata=True)


@lru_cache(maxsize=1)
def get_fallback_capture_service():
    config = Settings()
    return ContentExtractionService(
        config,
        SafeFetcher(config, client_factory=lambda **kw: httpx.AsyncClient(**kw), url_validator=validate_fallback_capture_url),
        include_metadata=True,
    )


async def captured_page(url, service, *, canonical_validator=None):
    extraction = await service.extract(url)
    if extraction.status != "ok":
        return capture_failure(extraction.status, extraction.message, HTTP_STATUSES[extraction.status],
                               requested_url=url, final_url=extraction.final_url)
    validator = canonical_validator or candidate_url
    canonical = validator(extraction.canonical_url) if extraction.canonical_url else None
    canonical_value = canonical[0] if isinstance(canonical, tuple) else canonical
    return CaptureResponse(status="ok", reason=None,
        message="Captured page text only; no relevance or truth judgment.", text=extraction.text,
        word_count=extraction.word_count, requested_url=url, final_url=extraction.final_url,
        canonical_url=canonical_value, page_date=extraction.page_date,
        fetched_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"))


@router.post("/capture", response_model=CaptureResponse)
async def capture_page(body: ContentExtractionRequest, service: ContentExtractionService = Depends(get_capture_service)):
    if not Settings().EVIDENCE_CAPTURE_ENABLED:
        return capture_failure("capture_disabled", "Publisher page capture is not enabled.", 503)
    data = await captured_page(body.url, service)
    if isinstance(data, JSONResponse):
        return data
    return JSONResponse(headers={"Cache-Control": "no-store"}, content=data.model_dump())
