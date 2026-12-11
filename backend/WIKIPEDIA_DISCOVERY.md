# Wikipedia outbound-link discovery - local/dev

Use POST /api/evidence/search with existing saved content_id and claim_id and
provider=wikipedia. No new key, environment variable, dependency or table.
Existing EVIDENCE_SEARCH_ENABLED and CLAIM_STORAGE_ENABLED must be enabled.
Both IDs remain lowercase 32-character hex, as returned by saved extraction.
There is no Idempotency-Key for search and no additional Claim Extraction call.

The User chose discovery of trusted publisher URLs from matching Wikipedia
pages. Wikipedia remains background, outside the eight-site Evidence trust list.
Only original allowed URLs become Candidate Pages. No publisher page is opened.

## Contract

Inputs, saved grounding/membership checks, review gate, local access and outcomes
are shared with NewsAPI. Failure returns could_not_finish, never successful empty
results. Empty bounded discovery does not establish No Proof Found or a Verdict.

Wikipedia candidates include:

| Field | Meaning |
| --- | --- |
| url | Original outbound URL retained under the fixed HTTPS Trusted Source policy |
| title | null: no publisher headline was supplied; do not substitute a Wikipedia title |
| source_domain | Matching domain from the existing eight-site list |
| query_indexes | Zero-based indexes into the actual returned Search Queries |
| discovery_pages | Wikipedia page_id, title and URL where this outbound link was found |

The MediaWiki page_id is an external Wikipedia identifier, not a Content or
Claim ID. Discovery Page metadata is untrusted background data; render as text.
It is not a passage, Evidence Record, page date, fetch date, Stance or Verdict.
NewsAPI candidates keep their existing JSON shape; empty discovery_pages is
omitted. Their supplied publisher titles remain unchanged.

The API's outbound links include references and other external links. **They
are not all citations.** Finding a trusted URL on Wikipedia does not establish
that it supports the Claim or that its page is accessible. Safe capture, actual
publisher text/provenance and passage validation remain separate Tickets.

## Requests and limits

Use English Wikipedia's documented Action API at a fixed HTTPS destination.
Two distinct forms at most: literal phrase, then quoted keywords with whitespace
between them (CirrusSearch's ordinary all-terms search). NewsAPI keeps AND.
No entity guesses, LLM expansion or rewriting. Names, numbers, dates, numeric
signs and negation remain. Reject queries above the existing 500-character bound
rather than truncating. This English baseline still needs a held-out evaluation.

For each query:

1. list=search, namespace 0, limit 3, explicit total-hit metadata, no snippets.
2. If matched pages exist, one batched prop=extlinks|info lookup by those page IDs,
   asking for up to 100 HTTPS outbound links. No continuation is followed.

At most four provider calls, six Discovery Pages and 40 unique Candidate Pages.
Requests run serially; only one Wikipedia search per process can enter its
provider phase. Another returns 503/busy without issuing a parallel Wiki call.
The shared three-request search limit still applies. No cache or auto retry.

Existing total provider deadline (15s default, up to 30s), 512 KiB raw/reply cap,
identity-only encoding, TLS verification, no proxy environment and no redirects
are reused. Informative User-Agent includes the public project URL. maxlag=5
is sent. No NewsAPI, Appwrite or Groq credential is sent to Wikipedia.

Malformed counts, duplicate/mismatched page IDs, wrong namespace, changed titles,
unsafe or unrelated discovery URLs, API warnings, malformed fields and oversized
replies fail explicitly. Page lookup IDs/titles and decoded full URLs must agree.
If a later query/lookup fails, earlier candidates are not published as complete.

API error maxlag becomes 503/provider_busy when supplied in a valid HTTP-200 API
error body; ratelimited becomes provider_rate_limited and readapidenied becomes
provider_denied. HTTP 503 remains provider_unavailable. All mean stopped work,
not empty discovery. Response bodies/raw exception details are not logged or echoed.

## Important limits

- English/main namespace only; no open-web search and no guarantee of current
  news coverage. The first three page matches can miss useful publisher links.
- HTTPS only, first outbound batch only; old HTTP citations and later links may
  be excluded. Do not silently upgrade or invent replacement URLs.
- URL deduplication merges query indexes and Discovery Pages. This is not Copy
  Group detection or proof of independent Sources.
- Metadata describes the lookup response, not an immutable Wikipedia revision.
  Discovery/page contents may change; safe capture must recheck the real target.
- Results remain ephemeral. Claim words are sent to Wikipedia; use public Content
  in live trials. No automatic fallback to NewsAPI or DuckDuckGo.

## Verification

Run native backend tests, restart Uvicorn, then select provider=wikipedia in
Swagger with an existing saved Claim without review flags. The delivery's
Smoke-WikipediaDiscovery.ps1 makes this same request without another model call.
Record actual response/elapsed time and inspect any original trusted page URLs.
Offline fixtures do not prove live API compatibility, recall or page access.

DuckDuckGo HTML is parked: the User's real search returned HTTP 202 and a bot
challenge. It was not treated as successful empty discovery or bypassed.

Official references reviewed:
- https://www.mediawiki.org/wiki/API:Search
- https://www.mediawiki.org/wiki/API:Extlinks
- https://www.mediawiki.org/wiki/API:Info
- https://www.mediawiki.org/wiki/Help:CirrusSearch
- https://www.mediawiki.org/wiki/API:Etiquette
