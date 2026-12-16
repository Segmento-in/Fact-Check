# Ticket 2b: bounded, grounded Search Plans

Status: approved by the User on 2026-11-30. Local/dev only.

## Problem Statement

Successful NewsAPI and Wikipedia searches returned no Candidate Pages for the
User's saved wedding Claim. The current whole-sentence/every-keyword baseline
can be too restrictive. Empty results alone cannot show whether the provider
matched nothing or every returned URL was filtered. Useful retrieval remains
unproven; changing prompts cannot create missing publisher coverage.

## Solution

Extend the existing search endpoint with an explicit LLM query strategy. A
single Groq call proposes up to two Search Queries using exact spans from the
saved Claim. Python validates spans and constructs provider syntax. The
original Claim Record stays unchanged. Search diagnostics explain the bounded
search and filtering. Results remain Candidate Pages, never Evidence.

## User Stories

1. As a User, I want shorter searches without changing the saved Claim.
2. As a User, I want new model calls to require an explicit request option.
3. As a User, I want names, signed numbers, dates and negation retained exactly
   whenever selected as search anchors.
4. As a User, I want invented terms, invalid spans and malformed plans rejected.
5. As a User, I want ambiguous saved Claims to keep their existing review gate.
6. As a User, I want to distinguish zero provider matches from filtered URLs.
7. As a User, I want explicit model failures instead of an empty success or
   silent fallback.
8. As a developer, I want an application-owned prompt and portable plan schema,
   with the current Groq HTTP adapter isolated from provider syntax.
9. As a developer, I want deterministic default requests preserved and all
   automated tests to replace external services only.

## Implementation Decisions

- Keep POST /api/evidence/search and saved content_id, claim_id and provider.
- Add query_strategy: deterministic (default) or llm.
- Keep NewsAPI and Wikipedia; NewsData requires its own later Ticket.
- Load and validate the saved Claim, review flags and search-provider config
  before spending planner quota. Clients cannot supply prompts, query text,
  new Claim wording, destinations or source policy.
- One Groq request; no tools, browser search, model retry or automatic fallback.
  Reuse the existing secret key. An optional GROQ_QUERY_MODEL overrides the
  existing Claim model for planning; otherwise reuse GROQ_CLAIM_MODEL.
- The application owns the prompt and strict JSON plan schema. The model
  proposes one or two lists of at most six exact Claim-text spans. Python
  calculates anchor text from the supplied offsets, validates whole tokens,
  rejects search-syntax injection, and renders quoted provider expressions.
- Search anchors may omit Claim details to broaden discovery. Omission never
  changes the Claim or establishes support. No invented aliases, synonyms,
  dates, names or model-suggested URLs. Relative dates remain unresolved.
- Keep queries <= 500 characters and deduplicate equal rendered queries.
- Code supplies token text/positions so the model copies boundaries instead
  of counting characters. Reject Claim input above 4,000 Unicode code points or
  256 tokens without truncation or a model call.
- Planner deadline defaults to 10 seconds, independently bounded to <= 30;
  completion is capped at 2,048 tokens and identity-encoded output at 64 KiB. Existing search deadline and request slots remain.
- Return query_strategy plus per-query provider match totals, Discovery Pages
  examined and counts of URLs examined, filtered, duplicated and newly retained.
  These are bounded observations, never relevance or truth scores.
- No partial search is presented as complete. Planner failures return
  Could Not Finish with safe fixed messages; no upstream bodies or secrets.
- Keep the eight-site policy, local-only access and no-store responses.

## Testing Decisions

Test through POST /api/evidence/search. Replace external Appwrite, Groq,
NewsAPI and Wikipedia HTTP transports only. Save Claims through the existing
public extraction endpoint. Observe real red -> green behavior, including
shorter queries, unchanged defaults, grounding, Unicode offsets, signed values,
dates, negation, prompt injection, malformed/truncated/refused replies,
timeouts, unavailable services, bounded output, quota limits and filtering.
Do not use real keys or spend normal-suite quota. A later bounded User-run
live smoke checks model compatibility and useful retrieval separately.

## Out of Scope

Publisher capture, Evidence passages, extraction of new Claims from search
results, judgments, Stances, Verdicts, Confidence, database changes, frontend,
DuckDuckGo challenge bypass, new hosting or dependencies, and deployment.

## Further Notes

The competitor's pasted code calls plain chat completions without search or
fetch tools. Its suggested sources and verdicts are not retrieved Evidence.
Groq built-in browser search exists for selected models, but is a separate
provider-specific evaluation. It is not enabled by this Ticket.

## Approved query-quality correction

EVIDENCE_QUERY_QUALITY_SPEC.md extends this v1 slice with prompt v2, short-anchor
checks, retained subject/context anchors in a broader subset, equivalent-query
deduplication and explicit planner_weak_query failures. The public request shape
and provider/budget policy remain unchanged. V1 live compatibility was confirmed
by the User's empty NewsAPI result; v2 live quality remains to be measured.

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
