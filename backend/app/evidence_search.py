"""Stage 3 discovery: saved Claim to Candidate Pages, never Evidence."""
import asyncio
import json
import re
from typing import Literal
from urllib.parse import unquote, urlsplit

import httpx
from fastapi import APIRouter, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field

from app.claim_extraction import ClaimRecord, StrictModel, checked_saved, is_local_request, unique_object
from app.claim_storage import ClaimStore, StorageError
from app.config import Settings
from app.evidence_query import QUERY_CHAR_LIMITS, TOKEN_PATTERN, PlanError, planned_queries
from app.trusted_sources import TRUSTED_SOURCES, candidate_url
from app.evidence_google_news import GoogleDiscoveryError, GoogleProviderIssue, google_candidates

# ponytail: NewsAPI and NewsData stay bounded to the first 10 Trusted Sources; revisit before expanding provider source quotas.
BOUNDED_DISCOVERY_SOURCES = TRUSTED_SOURCES[:10]

# ponytail: three requests per process, no shared quota or search cache; revisit before public/multi-replica access or measured repeated-search quota pressure.
_search_slots = asyncio.Semaphore(3)
# ponytail: Wikipedia calls serialize per process; add shared coordination before replicas or measured rate pressure allow overlapping requests from this service.
_wikipedia_slot = asyncio.Semaphore(1)


class SearchRoute(APIRoute):
    validation_message = "Supply saved Content ID, Claim ID, a supported provider and query strategy."
    local_message = "Evidence discovery is available only on the local development backend."
    busy_message = "Evidence discovery is busy. Try again shortly."
    @staticmethod
    def failure(*args, **kwargs):
        return failed(*args, **kwargs)

    def get_route_handler(self):
        handler = super().get_route_handler()

        async def bounded(request):
            if not is_local_request(request):
                return self.failure("local_only", self.local_message, 403)
            if _search_slots.locked():
                return self.failure("busy", self.busy_message, 503)
            await _search_slots.acquire()
            try:
                return await handler(request)
            except RequestValidationError:
                return self.failure("invalid_request", self.validation_message, 422)
            finally:
                _search_slots.release()
        return bounded


router = APIRouter(prefix="/api/evidence", tags=["Evidence discovery"], route_class=SearchRoute)
NEWSAPI_URL = "https://newsapi.org/v2/everything"
NEWSDATA_URL = "https://newsdata.io/api/2/news"
WIKIPEDIA_URL = "https://en.wikipedia.org/w/api.php"
SearchProvider = Literal["newsapi", "wikipedia", "newsdata", "google_news"]


class ProviderError(Exception):
    def __init__(self, reason):
        self.reason = reason


class SavedClaimRequest(StrictModel):
    content_id: str = Field(min_length=32, max_length=32, pattern=r"^[0-9a-f]{32}$")
    claim_id: str = Field(min_length=32, max_length=32, pattern=r"^[0-9a-f]{32}$")
    acknowledge_review_warnings: bool = False


class SearchRequest(SavedClaimRequest):
    provider: SearchProvider
    query_strategy: Literal["deterministic", "llm"] = "deterministic"


class DiscoveryPage(StrictModel):
    page_id: int
    title: str
    url: str


class CandidatePage(StrictModel):
    url: str
    title: str | None
    source_domain: str
    query_indexes: list[int]
    discovery_url: str | None = Field(default=None, max_length=2048, exclude_if=lambda value: value is None)
    discovery_pages: list[DiscoveryPage] = Field(default_factory=list, exclude_if=lambda pages: not pages)


class NewsArticle(BaseModel):
    model_config = ConfigDict(strict=True)
    url: str | None = Field(max_length=2048)
    title: str | None = Field(max_length=2000)


class NewsReply(BaseModel):
    model_config = ConfigDict(strict=True)
    status: Literal["ok"]
    totalResults: int = Field(ge=0)
    articles: list[NewsArticle] = Field(max_length=20)


class NewsDataReply(BaseModel):
    model_config = ConfigDict(strict=True)
    status: Literal["success"]
    total_results: int = Field(ge=0)
    results: list[NewsArticle] = Field(max_length=10)


class WikiSearchHit(BaseModel):
    model_config = ConfigDict(strict=True)
    pageid: int = Field(gt=0)
    ns: int = Field(ge=0, le=0)
    title: str = Field(min_length=1, max_length=300, pattern=r"^[^\x00-\x1f\x7f]+$")


class WikiLink(BaseModel):
    model_config = ConfigDict(strict=True)
    url: str = Field(alias="*", max_length=2048)


class WikiPage(WikiSearchHit):
    fullurl: str = Field(max_length=2048)
    extlinks: list[WikiLink] = Field(default_factory=list, max_length=100)
    missing: None = None
    invalid: None = None


class SearchDiagnostic(StrictModel):
    query_index: int
    provider_matches: int
    discovery_pages_examined: int = 0
    urls_examined: int = 0
    filtered_urls: int = 0
    duplicate_urls: int = 0
    retained_urls: int = 0
    source_domains: list[str] | None = Field(default=None, max_length=5, exclude_if=lambda domains: domains is None)


class PlannerIssue(StrictModel):
    rule: Literal["anchor_too_many_tokens", "too_few_distinct_anchors", "generic_query",
                  "generic_context", "broader_query_drops_roles_or_adds_anchors"]
    query_index: int = Field(ge=0, le=1)


class ProviderIssue(StrictModel):
    provider: Literal["newsdata"] = "newsdata"
    request_index: int = Field(ge=0, le=1)
    source_domains: list[str] = Field(min_length=1, max_length=5)
    http_status: int | None = Field(default=None, ge=100, le=599)
    failure_kind: Literal["http_error", "error_response", "timeout", "transport_error", "invalid_response"]


class SearchResponse(StrictModel):
    status: Literal["ok", "could_not_finish"]
    outcome: Literal["candidates_found", "no_candidates"] | None
    reason: str | None
    message: str
    content_id: str | None = None
    claim: ClaimRecord | None = None
    provider: SearchProvider | None = None
    queries: list[str] = Field(default_factory=list)
    candidates: list[CandidatePage] = Field(default_factory=list)
    query_strategy: Literal["deterministic", "llm"] | None = Field(default=None, exclude_if=lambda value: value is None)
    diagnostics: list[SearchDiagnostic] = Field(default_factory=list)
    coverage_note: str | None = Field(default=None, exclude_if=lambda value: value is None)
    planner_issue: PlannerIssue | None = Field(default=None, exclude_if=lambda value: value is None)
    provider_issue: ProviderIssue | GoogleProviderIssue | None = Field(default=None, exclude_if=lambda value: value is None)
    review_warnings_acknowledged: bool = Field(default=False, exclude_if=lambda value: not value)


def failed(reason, message, status_code, **context):
    return JSONResponse(status_code=status_code, headers={"Cache-Control": "no-store"},
                        content=SearchResponse(status="could_not_finish", outcome=None,
                                               reason=reason, message=message, **context).model_dump())




async def provider_json(client, url, params, headers):
    async with client.stream("GET", url, params=params, headers={"Accept-Encoding": "identity", **headers}) as response:
        response.raise_for_status()
        if response.status_code != 200 or response.headers.get("content-encoding", "identity").lower() != "identity":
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
    if url == WIKIPEDIA_URL and isinstance(data, dict) and "warnings" in data:
        raise ValueError()
    if url == WIKIPEDIA_URL and isinstance(data, dict) and "error" in data:
        code = data["error"]["code"]
        if not isinstance(code, str):
            raise ValueError()
        raise ProviderError({"maxlag": "provider_busy", "ratelimited": "provider_rate_limited",
                             "readapidenied": "provider_denied"}.get(code, "provider_unavailable"))
    return data


# ponytail: two English queries, three pages/query, 100 outbound links/lookup and 40 candidates, without continuation or persistence; revisit after measured trusted-link recall failures or before resumable capture needs saved provenance.
async def wikipedia_candidates(client, queries, diagnostics):
    candidates = {}
    headers = {"User-Agent": "FactCheckerBot/0.1 (https://github.com/Segmento-in/Fact-Check; local/dev)"}
    for index, query in enumerate(queries):
        data = await provider_json(client, WIKIPEDIA_URL, {
            "action": "query", "list": "search", "srsearch": query,
            "srnamespace": 0, "srlimit": 3, "srprop": "", "srinfo": "totalhits",
            "format": "json", "formatversion": 1, "maxlag": 5,
        }, headers)
        hits = data["query"]["search"]
        total = data["query"]["searchinfo"]["totalhits"]
        if not isinstance(hits, list) or len(hits) > 3 or type(total) is not int or total < len(hits):
            raise ValueError()
        hits = [WikiSearchHit.model_validate(hit).model_dump() for hit in hits]
        if len({hit["pageid"] for hit in hits}) != len(hits):
            raise ValueError()
        diagnostic = SearchDiagnostic(query_index=index, provider_matches=total, discovery_pages_examined=len(hits))
        diagnostics.append(diagnostic)
        if not hits:
            continue
        data = await provider_json(client, WIKIPEDIA_URL, {
            "action": "query", "pageids": "|".join(str(hit["pageid"]) for hit in hits),
            "prop": "extlinks|info", "inprop": "url", "ellimit": 100, "elprotocol": "https",
            "format": "json", "formatversion": 1, "maxlag": 5,
        }, headers)
        pages = data["query"]["pages"]
        if not isinstance(pages, dict) or set(pages) != {str(hit["pageid"]) for hit in hits}:
            raise ValueError()
        link_count = 0
        for hit in hits:
            page = WikiPage.model_validate(pages[str(hit["pageid"])])
            link_count += len(page.extlinks)
            parts = urlsplit(page.fullurl)
            if (page.pageid != hit["pageid"] or page.title != hit["title"] or link_count > 100
                    or parts.scheme != "https" or parts.hostname != "en.wikipedia.org"
                    or parts.username is not None or parts.password is not None or parts.port not in (None, 443)
                    or not parts.path.startswith("/wiki/") or parts.path == "/wiki/" or parts.query or parts.fragment
                    or unquote(parts.path[6:], errors="strict").replace("_", " ") != page.title.replace("_", " ")
                    or "\\" in page.fullurl or any(c.isspace() or ord(c) <= 32 or ord(c) == 127 for c in page.fullurl)):
                raise ValueError()
            discovery = {"page_id": page.pageid, "title": page.title, "url": page.fullurl}
            for link in page.extlinks:
                diagnostic.urls_examined += 1
                checked = candidate_url(link.url)
                if checked is None:
                    diagnostic.filtered_urls += 1
                    continue
                url, domain = checked
                if url not in candidates:
                    if len(candidates) == 40:
                        diagnostic.filtered_urls += 1
                        continue
                    candidates[url] = {"url": url, "title": None, "source_domain": domain,
                                       "query_indexes": [], "discovery_pages": []}
                    diagnostic.retained_urls += 1
                else:
                    diagnostic.duplicate_urls += 1
                candidate = candidates[url]
                if index not in candidate["query_indexes"]:
                    candidate["query_indexes"].append(index)
                if discovery not in candidate["discovery_pages"]:
                    candidate["discovery_pages"].append(discovery)
    return candidates


async def load_saved_claim(body, config):
    if not config.CLAIM_STORAGE_ENABLED:
        return failed("storage_disabled", "Local/dev Claim storage is not enabled.", 503)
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
    if claim.get("needs_review") and not body.acknowledge_review_warnings:
        return failed("claim_needs_review", "Review this Claim before searching. Original wording and flags are retained.", 409,
                      content_id=body.content_id, claim=claim, provider=getattr(body, "provider", None))
    return saved, claim


async def discover_saved_claim(body, config, loaded=None):
    if not config.EVIDENCE_SEARCH_ENABLED or not config.CLAIM_STORAGE_ENABLED:
        return failed("search_disabled", "Local/dev Evidence discovery is not enabled.", 503)
    loaded = loaded if loaded is not None else await load_saved_claim(body, config)
    if isinstance(loaded, JSONResponse):
        return loaded
    _, claim = loaded
    if body.provider == "newsapi" and (not config.NEWSAPI_API_KEY or not config.NEWSAPI_API_KEY.get_secret_value().strip()):
        return failed("provider_not_configured", "NewsAPI search is not configured.", 503)
    if body.provider == "newsdata" and (not config.NEWSDATA_API_KEY or not config.NEWSDATA_API_KEY.get_secret_value().strip()):
        return failed("provider_not_configured", "NewsData search is not configured.", 503)
    if body.provider == "newsdata" and not 1 <= len(BOUNDED_DISCOVERY_SOURCES) <= 10:
        return failed("source_policy_limit", "Source policy exceeds the bounded NewsData search scope.", 503)
    if body.query_strategy == "llm":
        try:
            queries = await planned_queries(config, claim["claim_text"], body.provider)
        except PlanError as error:
            message = ("The planned query exceeds this provider's limit. Try shorter queries." if error.reason == "query_too_long" else
                       "Claim exceeds search-planning input limits. Review or split it first." if error.status_code == 422 else
                       "Search planner returned a query that failed validation. See planner_issue; no provider search was made." if error.reason == "planner_weak_query" else
                       "Search planning could not finish. Try again or choose deterministic queries.")
            return failed(error.reason, message,
                          error.status_code, content_id=body.content_id, claim=claim, provider=body.provider,
                          query_strategy=body.query_strategy,
                          planner_issue=PlannerIssue(rule=error.rule, query_index=error.query_index)
                          if error.rule is not None else None)
    else:
        # ponytail: English phrase + keyword baseline, no semantic expansion; revisit on a held-out Candidate Page recall/precision trial before unattended retrieval.
        words = re.findall(TOKEN_PATTERN, claim["claim_text"])
        filler = {"a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
                  "of", "to", "in", "on", "at", "by", "for", "with", "as", "and", "or", "but", "that", "this"}
        keywords = [word for word in words if word.casefold() not in filler] or words
        joiner = " AND " if body.provider in ("newsapi", "newsdata") else " "
        queries = list(dict.fromkeys(['"' + " ".join(words) + '"', joiner.join('"' + word + '"' for word in keywords)]))
        if not words or any(len(query) > QUERY_CHAR_LIMITS[body.provider] for query in queries):
            return failed("query_too_long", "Claim cannot fit the search query limit without losing detail. Review or split it first.", 422)
    # ponytail: one NewsAPI page per query, at most 40 candidates, no persistence or Copy Groups; revisit after live coverage evaluation or before resumable page capture needs saved search provenance.
    candidates = {}
    diagnostics = []
    provider_issue = None
    try:
        async with asyncio.timeout(config.EVIDENCE_SEARCH_TIMEOUT_SECONDS):
            async with httpx.AsyncClient(timeout=config.EVIDENCE_SEARCH_TIMEOUT_SECONDS,
                                       trust_env=False, follow_redirects=False) as client:
                if body.provider == "google_news":
                    base_query = queries[-1]
                    site_clause = (" (" + " OR ".join(f"site:{source.domain}" for source in TRUSTED_SOURCES) + ")"
                                   if config.GOOGLE_NEWS_SITE_SCOPE else "")
                    queries = [base_query + site_clause]
                    candidates, diagnostic = await google_candidates(client, queries[0], config, query_index=0)
                    diagnostics.append(SearchDiagnostic(**diagnostic))
                    if not candidates:
                        fallback_query = base_query.replace('"', "") + site_clause
                        queries.append(fallback_query)
                        candidates, diagnostic = await google_candidates(client, fallback_query, config, query_index=1)
                        diagnostics.append(SearchDiagnostic(**diagnostic))
                elif body.provider == "wikipedia":
                    if _wikipedia_slot.locked():
                        return failed("busy", "Wikipedia discovery is busy. Try again shortly.", 503)
                    await _wikipedia_slot.acquire()
                    try:
                        candidates = await wikipedia_candidates(client, queries, diagnostics)
                    finally:
                        _wikipedia_slot.release()
                else:
                    searches = [(index, query, None) for index, query in enumerate(queries)]
                    if body.provider == "newsdata":
                        queries = queries[-1:]
                        searches = [(0, queries[0], [source.domain for source in BOUNDED_DISCOVERY_SOURCES[start:start + 5]])
                                    for start in range(0, len(BOUNDED_DISCOVERY_SOURCES), 5)]
                    for index, query, source_domains in searches:
                        if body.provider == "newsapi":
                            data = await provider_json(client, NEWSAPI_URL, {
                                "q": query, "domains": ",".join(source.domain for source in BOUNDED_DISCOVERY_SOURCES),
                                "language": "en", "sortBy": "relevancy", "pageSize": 20, "page": 1,
                            }, {"X-Api-Key": config.NEWSAPI_API_KEY.get_secret_value()})
                        else:
                            provider_issue = ProviderIssue(request_index=len(diagnostics), source_domains=source_domains,
                                                           failure_kind="transport_error")
                            # ponytail: broader query, two groups of five Sources, ten results/group; revisit after measured approved-page misses or before Source policy grows beyond ten domains, without silently widening quota.
                            data = await provider_json(client, NEWSDATA_URL, {
                                "q": query, "language": "en", "size": 10, "sort": "relevancy",
                                "source_url": ",".join(source_domains),
                                "exclude_field": "content", "apikey": config.NEWSDATA_API_KEY.get_secret_value(),
                            }, {})
                            provider_issue.http_status = 200
                        if isinstance(data, dict) and data.get("status") == "error":
                            reason = "provider_rate_limited" if data.get("code") in ("rateLimited", "apiKeyExhausted", "RateLimitExceeded", "CreditsExceeded") else "provider_unavailable"
                            if provider_issue:
                                provider_issue.failure_kind = "error_response"
                            return failed(reason, "Search provider could not finish. Try again later.", 503,
                                          provider_issue=provider_issue)
                        if body.provider == "newsapi":
                            page = NewsReply.model_validate(data)
                            total, items = page.totalResults, page.articles
                        else:
                            page = NewsDataReply.model_validate(data)
                            total, items = page.total_results, page.results
                        if total < len(items):
                            raise ValueError()
                        diagnostic = SearchDiagnostic(query_index=index, provider_matches=total, source_domains=source_domains)
                        diagnostics.append(diagnostic)
                        for item in items:
                            diagnostic.urls_examined += 1
                            checked = candidate_url(item.url)
                            if checked is None or item.title is None or not item.title.strip():
                                diagnostic.filtered_urls += 1
                                continue
                            url, domain = checked
                            if url not in candidates:
                                candidates[url] = {"url": url, "title": item.title, "source_domain": domain, "query_indexes": []}
                                diagnostic.retained_urls += 1
                            else:
                                diagnostic.duplicate_urls += 1
                            if index not in candidates[url]["query_indexes"]:
                                candidates[url]["query_indexes"].append(index)
    except GoogleDiscoveryError as error:
        return failed(error.reason, "Google News discovery could not finish. See provider_issue; no automatic retry was made.",
                      error.status_code, provider="google_news", query_strategy=body.query_strategy, provider_issue=error.issue)
    except ProviderError as error:
        return failed(error.reason, "Search provider could not finish. Try again later.", 503)
    except (TimeoutError, httpx.TimeoutException):
        if body.provider == "google_news":
            provider_issue = GoogleProviderIssue(stage="discovery", failure_kind="timeout")
        if provider_issue:
            provider_issue.failure_kind = "timeout"
        return failed("provider_timeout", "Search provider took too long. Try again.", 504, provider_issue=provider_issue)
    except httpx.HTTPStatusError as error:
        status = error.response.status_code
        reason = "provider_rate_limited" if status == 429 else "provider_denied" if status in (401, 403) else "provider_unavailable"
        if provider_issue:
            provider_issue.http_status = status if 100 <= status <= 599 else None
            provider_issue.failure_kind = "http_error"
        return failed(reason, "Search provider could not finish. Try again later.", 503, provider_issue=provider_issue)
    except httpx.HTTPError:
        return failed("provider_unavailable", "Search provider could not finish. Try again later.", 503, provider_issue=provider_issue)
    except (ValueError, TypeError, KeyError, RecursionError):
        if provider_issue:
            provider_issue.failure_kind = "invalid_response"
        return failed("provider_invalid_response", "Search provider returned an unusable reply.", 502, provider_issue=provider_issue)
    return SearchResponse(
        status="ok", outcome="candidates_found" if candidates else "no_candidates", reason=None,
        message=("Candidate Pages only. Pages have not been fetched or checked." if candidates else
                 "No Candidate Pages retained from this bounded search. Evidence may still exist.")
                + (" Review warnings remain unresolved; discovery is not approval." if claim.get("needs_review") else ""),
        content_id=body.content_id, claim=claim, provider=body.provider,
        queries=queries, candidates=list(candidates.values()), query_strategy=body.query_strategy, diagnostics=diagnostics,
        coverage_note={
            "google_news": "Experimental Google News RSS discovery with undocumented link resolution. Up to two queries (with an unquoted fallback if the first retains none), first 40 RSS items examined per query, up to five Google links resolved. The match count is returned feed items, not total indexed matches. Missing or filtered results do not prove Evidence is absent; Google headlines are not Evidence.",
            "newsapi": "NewsAPI's free Developer plan has a 24-hour article delay. Coverage and first-page limits can omit relevant pages. Empty results are not proof that Evidence is absent.",
            "newsdata": "NewsData's free plan has a 12-hour article delay. The broader validated query targets approved Sources in two groups of five, examining at most ten results per group. Index coverage and first-page limits can omit relevant pages. Returned URLs are checked locally. Empty results are not proof that Evidence is absent.",
        }.get(body.provider),
        review_warnings_acknowledged=bool(claim.get("needs_review")) and body.acknowledge_review_warnings,
    )


@router.post("/search", response_model=SearchResponse,
             summary="Search Candidate Pages for one saved Claim",
             responses={code: {"model": SearchResponse} for code in (403, 404, 409, 422, 502, 503, 504)})
async def search_evidence(body: SearchRequest, request: Request):
    data = await discover_saved_claim(body, Settings())
    if isinstance(data, JSONResponse):
        return data
    return JSONResponse(headers={"Cache-Control": "no-store"}, content=data.model_dump())
