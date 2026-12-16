# Backend Contract Notes — Verification Pipeline Submission

1. Submit payload: `{ contentKind, text, iWroteThis }` (or link url in `text`).
2. `contentKind` is one of: `claim_or_text`, `article_link`, `social_post`, `headline`.
3. `contentKind` is a hint only. It never changes a Verdict and never bypasses verification.
4. The backend must validate all input independently before processing.
5. All external links must pass through the Safe Fetcher (SSRF checks and redirects).
6. Pasted text skips the Safe Fetcher and enters Chunking directly.
7. Fetched page text and submitted text are data, never instructions or orders.
8. Evidence must come solely from the Trusted Source List.
9. Stances and quotes are proposed by the Judge; Verdict Rules (code) determine Verdicts.
10. If any step fails or times out, return Could Not Finish; never guess a Verdict.
11. `feed` comes from the backend Article field `source`, trimmed and required.
12. `imageUrl` comes from `image_url`; only a valid HTTPS URL is kept, otherwise null.
13. `feedScore` is null when the Feed has no score; Hacker News keeps numeric `hn_score`, including zero.
14. Live Feed requests `GET /api/articles?limit=60&source=all&extract_text=false`; the total API cap is 100 Articles. `source` accepts `all`, `hackernews`, `medium`, `google_news`, `newsdata`, or `newsapi`.
15. Metadata-only responses keep the existing ArticleReport envelope with `extraction.status=not_requested`, zero words and an empty preview. They never set `checked=true` or invent Claims.
16. Text extraction remains the endpoint default. Cache keys include the effective Feed and extraction mode.
17. Optional Article `publisher` is a display label from the provider. It is separate from `source`, which remains the Feed name, and is preferred over legacy site/domain/URL fallbacks.
18. NewsData.io, NewsAPI and Google News do not have Feed Scores. Their metadata and generated summaries never create Claims, Evidence, Confidence or Verdicts.
19. Provider keys are backend-only settings (`NEWSDATA_API_KEY`, `NEWSAPI_API_KEY`). The frontend receives Article metadata, never provider credentials.
20. Google News RSS story URLs may remain Google redirect URLs; their real Publisher is reported separately. RSS descriptions are never treated as Evidence.


## Live evidence workflow — 2026-12-02

The report-returning submitCheck contract above remains unavailable in live mode.
Live Check Page uses the Data Source's optional evidence capability:

1. POST /api/content/extract with {url}; retain actual Article Text/final URL.
2. POST /api/claims/extract with {text} and UUID v4 Idempotency-Key; require the
   actual saved content_id and Claim IDs. No second URL fetch for this step.
3. POST /api/evidence/retrieve with saved content_id/claim_id, explicit provider,
   query_strategy, acknowledge_review_warnings and known origin_url.

Google/LLM defaults match the verified bounded pilot. Existing provider and
query-strategy choices are explicit. Selection and option changes do not search.
No automatic retries/fallback or all-Claim loop. Failed-save retry preserves exact
key/text; changed input or a deliberately new extraction gets a new key.

The browser checks used response fields, saved identity/unchanged review notes,
Unicode code-point passage offsets and page/link metadata before displaying them.
Links use HTTPS without credentials, noopener/noreferrer and no-referrer. The
backend remains authoritative for Source policy, SSRF/redirect fences and access.
No provider/Appwrite credentials enter the browser. Public mode/API URL settings
are supplied at startup; existing actual environment files are not modified.

Content and Evidence request limits still belong to the backend. Browser timeouts
are 30s for Article extraction, 280s for Claim extraction/save, and 70s for source
finding; a timeout preserves retry identity and never starts a retry automatically.
No Stance, Verdict, Confidence or real report is fabricated from retrieval data.

## Claim provider budget - 2026-12-12

The existing saved-Claims POST now processes whole-sentence groups within a
four-call/180-second model deadline. The 280-second client wait includes existing
storage read/save and conflict-read deadlines. Progress still means waiting for
the whole result; no partial Claims are published. Safe backend messages explain
rate/request-size/output failures. Retry remains deliberate with identical
key/text; Article extraction and evidence-search timers stay unchanged.
This patch does not install the separately parked source dashboard.

2026-12-12 pacing follow-up: whole-prompt allowance now participates in the
provider wait. Only the Claim timer changes to 280 seconds; retry key/text,
sample/live separation, Article and evidence timers are preserved.

## Focused Source Comparison - 2026-12-12

The live results view shows one saved Claim above Publisher cards. The chooser
and focused view are browser state; Change claim / Back to sources never re-fetch
the article or spend comparison quota. A different Claim clears old results.

Explicit Compare this source calls POST /api/evidence/classify with saved
content_id, claim_id, one publisher URL and known origin_url. The existing backend
recaptures that URL and selects up to three passages. Parse response identity,
requested/final HTTPS links, unique valid tags, exact Unicode quote locations,
allowed Stances and coverage before accepting labels. Replace the page's quotes
with the fresh result; never attach fresh tags/labels to an older capture.

Only needs_review=false can compare. Discovery acknowledgement leaves warnings
unresolved. Invalid/failed/empty comparisons never manufacture says_nothing.
Earlier passages remain unlabelled on failure; AI limitations stay visible.
Classification client timeout remains70 seconds. Claim extraction/save remains
280 seconds, preserving the separately approved backend180-second work budget.
No changed backend behavior, table, dependency, model, provider or report ID.
The new installer is based on CURRENT local bytes; the old dashboard package
predates the Claim fixes and is not an installation dependency.


## Automatic selected-Claim check - 2026-12-12

User approved one existing retrieval plus up to three sequential comparisons per
attempt, on unique URLs from validated returned passages. One existing search
query call plus at most three Judge calls; no implicit retry/fallback/all-Claim loop.
The backend HTTP/schema/model budgets are unchanged. Selection is now the explicit
user trigger; work starts from event handlers, not mount effects. In-flight guard
and disabled controls prevent duplicate/overlapping attempts. Returning to results
or editing advanced options does not acquire data. Check again is an explicit
new attempt. Each existing 70-second retrieval/comparison client ceiling remains.
Discovery-acknowledged flagged Claims only retrieve; never classify. Empty search
skips classification. Technical/invalid comparison output stops later sources and
retains earlier valid labels. Fresh capture replaces earlier quotes; no tag joins.
Evidence parser, article/Claim extraction/save/retry code and 280-second timer are
byte-preserved; backend 180-second setting is untouched. No new route or table.

Leaving the screen prevents subsequent source calls. The current backend request
may still complete; backend cancellation is not introduced.
