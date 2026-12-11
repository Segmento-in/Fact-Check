# Ticket 2: Search Candidate Pages for one saved Claim

## Problem Statement

Durable Claims can be reloaded, but cannot yet discover pages for later Evidence
capture. Feed delivery and search snippets do not establish Evidence.

## Solution

An opt-in local/dev search endpoint loads one saved, grounded Claim and uses
NewsAPI to discover Candidate Pages under the eight-site Trusted Source policy.
It returns URLs and discovery metadata. Pages are not fetched or judged.

## User Stories

1. As a User, I want to search a saved Claim without pasting or rewriting it.
2. As a User, I want Content and Claim IDs checked together to prevent mismatches.
3. As a User, I want original wording, context and review flags retained.
4. As a User, I want flagged Claims paused rather than guessed into a search.
5. As a User, I want Candidate Pages separated from Evidence and Verdicts.
6. As a User, I want lookalikes and unsupported destinations rejected.
7. As a User, I want duplicate URLs merged without calling copies independent.
8. As a User, I want technical failure separated from a successful empty search.
9. As a User, I want provider limits and incomplete coverage made clear.
10. As a developer, I want deterministic queries and bounded quota use.
11. As a developer, I want offline public API tests with no live API spending.
12. As a developer, I want existing Claims, storage and ingestion to keep working.

## Implementation Decisions

- POST /api/evidence/search accepts saved content_id, claim_id and provider.
- IDs use the existing durable lowercase 32-character hex representation.
- The sole implemented provider is newsapi; future providers need separate Tickets.
- Load and validate server-owned Content/Claim Records through existing storage;
  accept no client Claim text, review override, source list or search query.
- A Claim marked needs_review returns HTTP 409 with its unchanged Claim Record.
  Review resolution remains separate; callers cannot bypass the flag.
- Python builds at most two distinct queries: a literal phrase and literal
  keywords joined by AND. Small English filler removal affects keywords only;
  numbers, dates, signed values and negation remain. No LLM query rewriting.
- Reject queries over NewsAPI's 500-character limit; never truncate a Claim.
- Send the fixed eight domains to NewsAPI and independently check every returned
  URL. Keep HTTPS, standard port, valid trusted hosts and non-root page paths.
- Normalize host/default port and remove fragments for exact URL deduplication.
  Query parameters remain; this is not Copy Group or canonical-link detection.
- Two first-page searches, up to 20 articles each. No pagination, automatic
  provider retry, fallback, extra API key, dependency, database table or LLM call.
- Fixed provider destination; header authentication, TLS verification, no proxy
  environment, no redirects, identity encoding and 512 KiB per-reply raw cap.
- Total provider deadline defaults to 15 seconds; storage retains its own bounded
  read deadline. Three concurrent search requests per process; reject excess.
- Local peer and Host restriction runs before request body parsing. Private
  storage settings remain opt-in. No public ownership model is introduced.
- Success distinguishes candidates_found from no_candidates. Failure is
  could_not_finish, with no partial candidates presented as complete.
- Results are ephemeral and no-store. A repeat search can spend quota again.
- NewsAPI is a news-focused trial adapter. Its plan/window/index do not cover
  every Trusted Source or every Claim. Provider ranking is not evidential rank.

## Testing Decisions

The User confirmed the public HTTP endpoint as the test seam. Tests call the
real app and saved-Claim APIs. Only external Groq, Appwrite and NewsAPI HTTP
transports are replaced. No private application state or application methods
are mocked. Test fixtures are not Evidence. Red/green observations and separate
green verification cases are recorded in the delivery proof.

Cover grounding, ownership, review gates, queries, URL policy, empty success,
partial failure, malformed replies, authentication/rate failures, streaming
limits, deadlines, cancellation, concurrency, disabled settings and input errors.
Run focused tests, then the complete backend suite. Live coverage is a separate
user-run evaluation; offline fixtures cannot prove search quality or compatibility.

## Out of Scope

Page fetching, DNS/redirect capture checks, page dates, passages, ranking,
Copy Groups, Evidence storage, judging, Verdicts, Confidence, reports, frontend,
other providers, deployment, schema changes and automatic review resolution.

## Further Notes

The architecture's Stage 3 continues beyond this search slice. Existing no-key
spike results did not establish usable publisher URLs. The first live NewsAPI
trial remains required before this provider is treated as useful for retrieval.

## Approved extension - 2026-11-30

The original NewsAPI slice above is extended by WIKIPEDIA_DISCOVERY_SPEC.md.
The existing endpoint now also accepts provider=wikipedia for background
outbound-link discovery under the same Evidence trust policy. Publisher titles
can be null when unavailable; non-empty discovery_pages records provenance.
No Wikipedia text is accepted as Evidence.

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
