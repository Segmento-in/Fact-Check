# Ticket 2c: approved-source coverage and NewsData discovery

## Problem Statement

The User's live v2 request still returned zero NewsAPI matches. Its declared
context was only "arranged around", which the whole-query generic-word check
missed because names elsewhere were specific. Public web discovery found the
matching TOI report and an HT report attributing TOI; both were outside the
eight-site list. The User confirmed NewsAPI Developer/free, whose 24-hour delay
also limits today's coverage. More prompt changes alone cannot remove that.

## Solution

The User approved reviewing/expanding Source eligibility to the two exact
publisher domains. Add NewsData selection on the existing public HTTP search
seam with the existing key; keep bounded discovery and explicit freshness notes.
Independently reject generic-only context anchors before provider calls.

## User Stories

1. As a User, I want approved regional publishers to survive the Source filter.
2. As a User, I want eligibility to stay separate from proof and independence.
3. As a User, I want to select my existing NewsData service without a new key.
4. As a User, I want query/index/freshness limitations visible in empty results.
5. As a User, I want weak context rejected even when another anchor is a name.
6. As a User, I want one bounded native self-check instead of repeated guesswork.
7. As a developer, I want strict v2 responses, external mocks, shared URL policy
   and no unrelated ingestion/Claims changes.

## Implementation Decisions

- Existing POST /api/evidence/search, saved IDs, query_strategy and local-only
  gates. provider now newsapi, wikipedia or newsdata; no automatic fallback.
- Ten approved domains; exact TOI subdomain, HT root and existing host checks.
- Prompt v3 supplies generic-word guidance; context anchor is checked separately.
  Original Claim, numeric/date/negation grounding and review flags remain.
- NewsData fixed HTTPS v2 endpoint, q/English/relevancy, ten items/page and no
  pagination/country filter. Broad matches are locally filtered, avoiding
  plan-specific domain batches. At most twenty Candidate Pages and two calls.
- Existing private NEWSDATA_API_KEY; documented query authentication, no key in
  logs/responses. Reuse existing streamed 512 KiB identity-response limit,
  no-proxy/no-redirect TLS, provider deadline and three-request capacity.
- NewsData Free/Basic-compatible 100-character expressions, reject intact.
  Existing providers keep their original query budgets. No dependencies/settings.
- Strict status=success, total_results and results with original url/title.
  Ignore content, AI summaries, sentiment and source priority. Malformed/error/
  timeout/partial replies are Could Not Finish, never successful empty results.
- coverage_note states conditional free-plan delays: NewsAPI 24 hours, NewsData
  12 hours. It does not infer provider plan/index freshness from key values.
- A User-run one-command helper applies guarded source, runs native pytest,
  starts its OWN temporary loopback-only backend on an unused port, makes one
  saved-Claim search, records output and stops only that temporary process.
  Existing server/processes stay untouched. Empty success is not live retrieval
  validation; the helper returns a distinct nonzero exit for that case.

## Testing Decisions

Same approved public HTTP seam. External Groq/Appwrite/news HTTP only mocked.
Observed generic-context and rejected regional URLs fail first; then supported
NewsData behavior and query/freshness contract fail first. Preserve raw proof.
Cover schema/types, bounds, failures, privacy, exact-source/parent/sibling
rejection, no fallback, no partial result and original Claim preservation.
Focused then full suite, plus native guarded-installer checks. No quota in tests.

## Out of Scope

Paid upgrades, bypassing anti-bot challenges or provider delays, new hosting,
frontend, Evidence capture/passages, Copy Groups implementation, Stances,
Verdicts, history, automatic Source approval, push/merge/deployment.

## Further Notes

Official API references reviewed 2026-11-30:
- https://newsapi.org/pricing
- https://newsapi.org/docs/endpoints/everything
- https://newsdata.io/documentation/news-api
- https://newsdata.io/documentation/advanced-search
- https://newsdata.io/documentation/response-object
- https://newsdata.io/documentation/mcp-api-integration

Local HTTP probing failed in this agent environment; the original Chrome native
bridge failed and the newly listed Browser control tool was not exposed. No
live backend success can be inferred from public web discovery or mock fixtures.
