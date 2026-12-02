# Ticket 2b.1: short Search Queries with retained context

Approved by the User on 2026-11-30. Public boundary stays
POST /api/evidence/search with query_strategy=llm. Local/dev only.

## Problem Statement

The User's real v1 planner output was grounded but unhelpful: long quoted family
descriptions, then only "arranged around five months ago". NewsAPI reported zero
matches for both queries under the eight-source restriction. No URLs reached
filtering. Live model/endpoint compatibility is established; retrieval utility
is not. This is the development regression, not a held-out success result.

## Solution

Improve the application-owned prompt and apply small deterministic query-shape
checks before search. Keep the existing proposal JSON shape, providers, saved
Claims, eight Sources, request budgets and deterministic strategy unchanged.

## User Stories

1. As a User, I want short identifying anchors instead of quoted story fragments.
2. As a User, I want a broader search to retain useful context from the first.
3. As a User, I want clearly generic/time-only queries rejected before quota.
4. As a User, I want exact Claim wording and grounding preserved.
5. As a User, I want an unusable plan to fail explicitly without retry/fallback.
6. As a developer, I want examples across multiple Claim shapes and honest
   separation between offline rule checks and live model/retrieval evaluation.

## Implementation Decisions

- Prompt v2 requests short subject/entity plus event/topic anchors and neutral
  searches. Relative time never resolves without an Article date.
- Each distinct query needs at least two distinct grounded anchors. Each anchor
  contains at most three existing tokenizer tokens, retaining the 80-character
  cap. Longer names can be split into separate grounded anchors.
- A second distinct query must be a proper subset of the first query's anchors,
  with at least two retained. Prompt v2 assigns the first two distinct anchors
  to subject/topic and event/context; code requires BOTH to remain in the
  broader query. It broadens by dropping optional details. The model still
  owns those semantic selections; code does not certify their meaning.
  Equivalent reordered anchor sets spend one search only.
- A small explicit English generic/time-word guard rejects queries whose
  alphabetic terms all fall in that set, or which contain only numbers/dates.
  This is a lexical backstop, not named-entity recognition or semantic proof
  that a query retained an identity and an event. Prompt selections still need
  empirical evaluation. No Claim or specific family names are hardcoded.
- Reject a weak but structurally grounded plan with HTTP 502,
  reason=planner_weak_query and status=could_not_finish. No provider call,
  partial results, automatic repair or silent fallback. Hard grounding/schema
  failures keep planner_invalid_response.
- Keep one Groq call, at most two searches, existing deadlines/input/output
  limits, no new settings/dependencies/providers or database writes.

## Testing Decisions

Behavior-level red -> green through the existing public HTTP seam. Replace
external HTTP only. Keep the real saved-Claim and grounding path. Cover observed
long quotes, one-anchor/time-only queries, broader subset/context rules,
equivalent-query quota, valid shorter queries, malformed grounding and unchanged
default mode. Offline unseen examples test rule generality; they do not prove
the live model chooses these plans or retrieves useful publisher pages.

Provide a small separate live evaluation protocol after install, using saved
Claims the prompt has not been tuned against. No quota spent by normal tests.

## Out of Scope

NewsData, search-policy expansion, aliases, named-entity models, autonomous
research loops, publisher fetching, Evidence passages, Stances/Verdicts,
frontend, new infrastructure, commit/push/merge/deployment.

## Further Notes

The eight-source restriction or provider coverage may still yield no matches
after better queries. Do not weaken URL policy or invent Evidence to improve
counts. Preserve actual live results and evaluate both plan usability and
Candidate Page relevance separately.


## v5 selection boundary — 2026-12-02

The same short-anchor/role/broadening policy now operates on Python-generated
phrase choices. The model selects integer IDs; free offsets are not accepted.
An unoffered long/unsafe phrase cannot be selected; an unknown ID is malformed,
not a weak-plan quality rule. Existing HTTP callers and saved schemas are unchanged.
See EVIDENCE_QUERY_PLANNER.md current v5 section. This does not settle semantic
relevance, classifier readiness or independent Source corroboration.


## Provider query counts — 2026-12-02

Google's existing single broad query has a matching exactly-one-query model
schema and runtime count check. Its sole query must retain a declared identifying
subject/topic and meaningful event/context. A focused/broader relationship is
checked only when a provider permits a second query; other providers retain the
existing pair policy. Unexpected Google pairs fail before provider calls, even
if individually valid or identical. No model-output salvage or warning override.
