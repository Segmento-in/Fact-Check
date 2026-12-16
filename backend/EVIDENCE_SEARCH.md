# Search Candidate Pages - local/dev

POST /api/evidence/search begins Stage 3 discovery. It does not fetch pages,
extract Evidence, compare Claims or set Verdicts.

## Request

Supply exactly these fields, using IDs returned by saved Claim Extraction or
GET /api/content/{content_id}/claims:

| Field | Value |
| --- | --- |
| content_id | Saved Content ID, lowercase 32-character hex |
| claim_id | One Claim ID belonging to that Content |
| provider | newsapi or wikipedia |

The backend reloads and validates the saved Claim. Supplied text, queries,
source lists and review overrides are rejected. Flagged Claims return 409;
their wording, preceding context and review reasons remain in the response.
No review-edit API is delivered by this Ticket.

## Success

HTTP 200 contains status=ok; outcome is candidates_found or no_candidates.
Other fields: reason=null, plain message, content_id, full unchanged Claim
Record, provider, actual queries and candidates.

Each Candidate Page has url, title, source_domain and query_indexes (zero-based
indexes into queries). Titles are untrusted provider metadata; render as text.
Wikipedia leaves publisher title=null and adds discovery_pages provenance; it
does not substitute an encyclopaedia title for a publisher headline.
There is no passage, Stance, Evidence tag, page date, fetch date, Verdict,
Confidence or report ID. Candidate Pages are not stored. Every reply is no-store.

Only HTTPS URLs with valid trusted hostnames, standard port and a non-root
path survive. Credentials, wrappers on other sites, lookalikes, malformed hosts,
unsafe schemes and controls are excluded. Returned URL policy does not prove a
page exists or is safe to fetch: the next capture Ticket must resolve DNS,
validate every redirect/final destination and enforce safe download limits.

Host/default-port/fragment normalization merges exact URLs and their query
indexes. Query strings stay intact. No claim of semantic deduplication,
independence, page relevance, canonical publisher URL or accessible full text.

## Queries and bounds

Two distinct query forms at most: tokenized literal phrase; English keywords
joined with AND for NewsAPI or whitespace for Wikipedia. Tokens are quoted
so supplied search operators remain data.
No LLM, inferred entity, synonym, unsupported rewrite or Wikidata expansion.
Names, numbers, dates, signed values and negation remain in the query forms.
The saved Claim itself is never changed. Punctuation is tokenized, not treated
as a claim-normalisation step. Queries over 500 characters are rejected intact.

NewsAPI queries use the fixed eight domains, English and relevancy ordering,
first page only, 20 items maximum. Wikipedia uses bounded background search and
outbound-link lookups, then the same trusted-domain checks; see
WIKIPEDIA_DISCOVERY.md. At most 40 unique Candidate Pages; no pagination
or automatic retries. If either search fails, no partial result is published
as a completed search. Successful zero retained candidates does not mean no
Evidence exists and is never No Proof Found or a Verdict.

Three search requests maximum per process. Provider phase: 15-second total
deadline by default (configurable up to 30), 512 KiB raw bytes per reply,
identity encoding only, no redirects/proxies. Existing storage read retains
its separate 10-second default deadline. Search does not call Groq.

## Configuration

Keep existing private Appwrite Claim-storage configuration. Add these names
privately to the backend environment, then restart Uvicorn:

```dotenv
EVIDENCE_SEARCH_ENABLED=true
EVIDENCE_SEARCH_TIMEOUT_SECONDS=15
```

NewsAPI reuses the backend's NEWSAPI_API_KEY; do not share its value.
Wikipedia requires no key or additional environment variable. No new dependency
or Appwrite table is required. Search is disabled by default and limited to a
loopback peer plus localhost/127.0.0.1/::1 Host. Forwarded headers grant no access.
Do not enable public access without a separate authenticated ownership design.

Claims and search words are sent to the selected discovery provider. Do not use
private Content in live trials without agreeing that disclosure.

## Failure contract

Failure status=could_not_finish, outcome=null, fixed reason/message and an empty
candidates list. Unknown Content/Claim IDs never trigger provider search.

| HTTP | Reason | Meaning |
| --- | --- | --- |
| 403 | local_only | Caller is not local; rejected before body parsing |
| 404 | content_not_found / claim_not_found | No matching saved record |
| 409 | claim_needs_review | Search paused; Claim/context retained |
| 422 | invalid_request / query_too_long | Invalid contract or lossless query cannot fit |
| 502 | provider_invalid_response | Unusable JSON/schema, oversized or compressed reply |
| 503 | search_disabled / provider_not_configured | Required opt-in/configuration missing |
| 503 | busy | Three requests already occupied |
| 503 | provider_busy | Wikipedia API reported maxlag in an HTTP-200 error body |
| 503 | provider_denied | Provider authentication/permission failure |
| 503 | provider_rate_limited | Rate limit or exhausted provider allowance |
| 503 | provider_unavailable | Other provider network/HTTP/API failure |
| 504 | provider_timeout | Provider phase exceeded its deadline |

Existing storage_* failures retain their current 502/503/504 meanings. No raw
provider body, exception detail, keys or queries are written by this module to logs.

## Provider trial and limits

NewsAPI.org /everything supports keyword/phrase queries, a domains filter and
direct article URLs. Its content field is truncated and is never used as Evidence.
The Developer plan is development/testing only, with a 24-hour delay, one-month
history and 100 requests/day at review time (2026-11-29). Existing Feed ingestion
shares this allowance. Other plans and current limits must be checked before
production. No paid plan, provisioning or quota-consuming call was made here.

Official references:
- https://newsapi.org/docs/endpoints/everything
- https://newsapi.org/docs/authentication
- https://newsapi.org/docs/errors
- https://newsapi.org/pricing

The provider is news-focused; coverage of the eight domains is not guaranteed.
Test recent, already-saved public news Claims first. Record actual queries,
returned usable trusted URLs, elapsed time and whether URLs open as real pages.
An empty search for an old/scientific Claim says little about available Evidence.
Before unattended retrieval, evaluate a held-out set across relevant domains;
measure Candidate Page recall/relevance, accessible text, latency and API calls
separately. Add a different provider only through its own measured Ticket.

## Native verification

From backend:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Use Swagger at http://127.0.0.1:8000/docs. Select Evidence discovery, search,
Try it out, then paste the saved Content/Claim IDs and provider=newsapi.
The delivery also includes Smoke-EvidenceSearch.ps1 for one bounded live search.
Its returned URLs are Candidate Pages, never fabricated Evidence.

## Wikipedia extension - 2026-11-30

The User approved trusted publisher URL discovery via Wikipedia's supported API.
Wikipedia remains outside the Evidence trust list. See WIKIPEDIA_DISCOVERY.md
for bounds, provenance and failure behavior, and the dated validation record for
offline evidence versus pending live verification. DuckDuckGo HTML is parked
after the User's actual HTTP-202 challenge; no automatic fallback or bypass.

## Approved Query Planner extension - 2026-11-30

EVIDENCE_QUERY_PLANNER_SPEC.md extends this original baseline with optional
query_strategy=llm. Existing requests remain deterministic. Python validates
exact Claim-text anchors from one Groq call, constructs up to two queries, and
runs the selected existing provider. Both strategies now return per-query
diagnostics. See EVIDENCE_QUERY_PLANNER.md for limits and failure reasons.
Original Claims, eight-source policy and Candidate Page scope stay unchanged.
The User has supplied successful empty Wiki and NewsAPI responses for the same
saved wedding Claim. Useful trusted publisher discovery is still unproven;
those responses do not establish which stage produced the empty result.

## LLM query-quality correction

Optional llm mode now uses prompt v2. It keeps short exact anchors and requires
the broader query to retain the model's first two declared subject/context
anchors. Weak plans return HTTP 502 / planner_weak_query without a provider call
or silent fallback. Deterministic mode is unchanged. See
EVIDENCE_QUERY_QUALITY_SPEC.md and EVIDENCE_QUERY_QUALITY_EVALUATION.md.

## Approved coverage repair - 2026-11-30

The User approved adding timesofindia.indiatimes.com and hindustantimes.com to
the existing eight Sources: TEN eligible Sources now, with no wildcard approval
of indiatimes.com or its sibling publishers. Eligibility is not truth or
independence. See SOURCE_POLICY_2026-11-30.md; earlier eight-source statements
above describe the historical slice.

POST /api/evidence/search additionally accepts provider=newsdata using the
existing NEWSDATA_API_KEY and NewsData v2 /api/2/news. At most two first-page
requests, ten articles each; no country restriction, automatic fallback,
pagination, publisher fetch or new database write. Search is broad, then each
returned original URL is independently filtered against all ten approved Sites.
NewsData queries are capped at 100 characters (Free/Basic-compatible), with
no truncation. Overlong deterministic or model queries return query_too_long.

Prompt v3 and code reject a second/context anchor made only of generic action/
time words even when the subject is specific. Existing grounding, two retained
roles, budgets and uncertainty flags remain. Concrete numeric/date context is
not rejected merely for containing no alphabetic terms; role quality still
depends on the model, not a named-entity recognizer.

Success responses add coverage_note: NewsAPI free Developer articles have a
24-hour delay; NewsData Free has a 12-hour delay. These are conditional plan
facts, not an assertion that a particular request is on that plan or that a
specific page is indexed. The User confirmed NewsAPI Developer/free; NewsData
plan was not inspected. Index coverage, freshness and bounded first-page
filtering can still yield no_candidates. That is not a Verdict.

See EVIDENCE_COVERAGE_SPEC.md and its dated validation record. No actual native
backend live result is claimed from offline fixtures or the assistant's web
search. The new live self-check creates no Claims and does not judge them.

## Approved request-local discovery acknowledgement - 2026-12-01

acknowledge_review_warnings is a strict boolean, false by default. A flagged
saved Claim still returns 409 before planning/provider work unless the caller
explicitly supplies true. An acknowledged result returns the original Claim,
all warnings and review_warnings_acknowledged=true. This is request-local:
no flags/text/identity are changed, no review is resolved and no judging/Verdict
eligibility is granted. Sensitive Domain alone still does not cause 409.

The saved load/grounding/gate and discovery logic are shared Python services.
POST /api/evidence/retrieve composes them directly, with the same provider/model
budgets and shared three-request capacity. No self-HTTP calls, fallback or retries.
Completed queries, diagnostics, coverage note and failed-plan rule/index remain
available through the retrieval envelope. Capture/passages contracts and limits:
EVIDENCE_RETRIEVAL.md. Existing no-acknowledgement calls retain their behavior.


## Current NewsData Source targeting - 2026-12-02

The measured origin-only result triggered the domain-targeting debt condition.
NewsData now executes the last/broader validated expression across all ten
approved domains, in two disjoint five-domain `source_url` batches. Ten results
per batch, at most two provider requests. A single-query plan uses that query
for both batches. Deterministic/LLM input validation remains unchanged, including
the 100-character query limit. NewsAPI and Wikipedia retain their query behavior.

`queries` contains only the executed expression. Each batch adds a diagnostic
with query_index=0 and optional source_domains listing its requested filter.
Other providers omit source_domains. Candidate query_indexes refer to queries;
the same index can occur in two diagnostics with different Source filters.
Counts remain provider-reported totals, not unique or independent Evidence.
The existing filtered_urls count combines unsafe/ineligible URLs and missing
titles; it does not identify the exact rejection rule for each page.

Returned URLs/titles still pass local Source policy and dedup. Source targeting
is no guarantee of indexing, relevance or policy compliance by the provider.
No pagination, retry, fallback, new key/package/table/write or extra model call.
If either batch fails, return technical failure, not a complete empty search or
partial successful discovery. A future policy outside 1..10 domains is refused
with source_policy_limit503 before planning/search; review the budget first.
This section supersedes earlier NewsData broad-first-page wording. See the
dated Source-targeting spec/validation. Origin exclusion and warning gates stay.


## Safe NewsData failure facts - 2026-12-02

provider_unavailable identifies provider work, not Groq planning. Groq429 is
planner_rate_limited; neither a backend503 alone nor provider_unavailable proves
a rate limit. After three actual NewsData failures with hidden upstream status,
NewsData failures now include optional provider_issue: provider=newsdata,
request_index0or1, source_domains, nullable http_status, and fixed failure_kind
http_error|error_response|timeout|transport_error|invalid_response. http_status
is the upstream value when observed, not the backend's status. Unknown stays
null; no inferred429. HTTP200 JSON errors are 200/error_response. Malformed JSON
may have unknown status because the provider reader did not return a parsed reply.

This detail appears inside retrieval.discovery without losing the original
saved Claim. Successful results/other providers omit it. Existing reasons,
statuses, failed-discovery empty arrays, privacy/access gates and budgets remain.
No raw upstream body/message/code/header, exception text, URL/key or model draft
is returned or logged by the diagnostic. No new provider call, retry/fallback,
domain change or query relaxation. See PROVIDER_DIAGNOSTICS_2026-12-02.md.


## Experimental Google News discovery - 2026-12-02

Explicit provider=google_news reuses existing saved IDs/query strategy/warning
acknowledgement. It is a discovery option, not a new trusted Source. No API key,
new package or automatic provider fallback. Existing providers stay available.
Validate the original deterministic/planner queries normally, then execute only
the last/broader expression. Use existing GOOGLE_NEWS_LANGUAGE/COUNTRY/EDITION
settings; the500character query ceiling is an application bound.

One RSS query(<=512KiB), accept<=100items/examine first40; retain/resolve at most
three eligible entries. Google homepage Publisher metadata is only a prefilter.
For wrappers, rebuild a fixed news.google.com/rss/articles URL from a validated
opaque ID, one serial HTML read/link(<=1MiB), then one batch resolution POST
(<=512KiB). No redirects/proxies/CAPTCHA bypass/cache/retry/positional fallback.
The undocumented wire format can change. Stop on missing/duplicate/unknown IDs,
malformed protocol or a challenge; no partial discovery presented as complete.

Actual publisher URLs pass the existing shared Source URL fence, now located in
trusted_sources and re-exported by evidence_search for compatibility. The fence's
behavior is unchanged. Publisher fetch and every redirect still use Safe Fetcher.
Optional Candidate discovery_url is the actual Google wrapper page read; it is
not Evidence. RSS dates/headlines never replace fetched passages or page dates.

For Google, provider_matches is the returned RSS item count, not an index total;
discovery_pages_examined counts Google page reads, not publisher captures. The
one executed expression is returned with index0; counts/coverage are bounded and
do not prove relevance, independence or truth. Caps can omit useful results.
Google failures retain safe provider_issue with provider=google_news, stage,
nullable status/request slot and fixed failure_kind. Slots0=feed,1..3=pages,4=batch
are fixed operations, not a count of requests made. Phase timeout uses discovery
stage/null slot/status when the exact subrequest is unknown. No raw signatures,
responses, exception text or credentials exposed by the diagnostic. NewsData's
existing diagnostic shape remains unchanged. See GOOGLE_NEWS_DISCOVERY_2026-12-02.md.
