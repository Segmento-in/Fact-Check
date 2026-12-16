# First working version: one selected Claim

Approved direction, 2 December 2026: paste an Article URL, extract and save its
Claims, select one Claim, then discover and display actual source-linked passages.
Keep the working extraction, storage and Safe Fetcher. Stop optimizing Stage 3
when this bounded flow demonstrates useful evidence; do not require exhaustive
coverage before the next stage.

## Existing state and evidence

- Native backend: user reported 563 passed in 91.20s, followed by restart.
- Latest actual local receipt: saved read, capture and passages HTTP 200; two
  exact passages, unchanged Claim, valid code-point offsets, no measured widgets.
- That receipt used a manually supplied HT URL. It proves capture and passage
  selection, not automatic discovery. E1 addresses location; E2 is weak overlap.
- Previous NewsAPI attempt: two accepted queries, zero provider matches, zero
  examined URLs. It does not demonstrate a provider outage or absence of Evidence.
- Frontend live submit currently throws; its report-ID contract cannot represent
  an unfinished evidence search. No real report service exists.

## User behavior

1. Submit an Article URL and see real extracted text and saved Claims.
2. Select exactly one Claim, with original sentence/context and warnings visible.
3. Explicitly acknowledge warnings before discovery when needed. Saved warnings
   stay unchanged; this grants no judging approval.
4. Choose one existing provider. One button starts one bounded retrieval attempt.
5. See actual passage text, source link, known/unknown page date and fetch time.
6. See partial progress, empty search and technical failure separately.
7. Retry only deliberately. Exact extraction retries keep the same text/key;
   changed input or a deliberately new extraction uses a new key.
8. Do not receive a fake report ID, Verdict, Confidence or independent-source tally.

## Contracts and budgets

Reuse content/extract, claims/extract and evidence/retrieve. Existing backend
validation, Source policy, local access, storage opt-in and warning gate govern.
Retrieval remains one Groq planning call at most, two queries, three serial page
captures, three passages and a 60-second total ceiling. No new provider, fallback,
pagination, table, migration or deployment. Keys remain backend-only.

Frontend public boundary: rendered controls and the HTTP requests they send.
Tests mock external HTTP, never our Data Source or own application methods.
Keep the existing sample reports clearly separate from live evidence results.

## Stop rule and remaining decisions

Stage 3 can support an internal first-iteration pilot once the article-to-selected-
Claim path demonstrates an automatically found, non-origin, useful exact passage
and displays empty/failure states honestly. This is not a precision/recall claim
for arbitrary articles. Weak incidental passages can remain a documented limit
only if they are presented as candidates, not support for a Claim.

Classification is a separate Stage 4 pilot: per-passage Stance plus exact quote,
followed by code validation. Its public contract, judging readiness for flagged
Claims and call budget must be settled before implementation. Discovery warning
acknowledgement is not judging permission. Stage 5/6 remain separate.

## Out of scope

All-Claim automation, semantic copy detection, exhaustive coverage, reports,
history, editor workflow, public production access and new remote issues.
