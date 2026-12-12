# One saved Claim, one captured page, bounded Stage 4 pilot

The endpoint accepts one saved warning-free Claim and one eligible publisher URL.
It recaptures the page, selects at most three exact passages and makes at most one
bounded Judge call. Four Stances are allowed; invalid output fails the whole call.
The endpoint performs no search, storage write, final Verdict or report creation.
The frontend may orchestrate up to three sequential page comparisons after one
retrieval under the approved selected-Claim attempt budget. Hosted access remains
blocked by the current local-only gate; see the root deployment guide.

## Problem Statement

The working finder shows real passages but does not classify their relationship
to the selected Claim. Earlier discovery acknowledgement never permits judging.

## Solution

An explicit local/dev POST /api/evidence/classify reads one saved Claim, rejects
review-required Claims, captures one eligible publisher page using the existing
Safe Fetcher and selects at most three exact passages. One Groq call proposes
a Stance and exact quote for every passage. Python checks the complete result.

## User Stories

1. As a User, I want one saved Claim classified against real captured passages.
2. As a User, I want the original Claim and warnings unchanged.
3. As a User, I want exact quotes and page locations beside each proposed Stance.
4. As a User, I want invalid output distinguished from valid says_nothing.
5. As an operator, I want bounded work and no automatic retries or new searches.

## Implementation Decisions

- Request: content_id, claim_id, url; optional origin_url. No supplied text,
  Evidence tags, credentials, queries or discovery-warning override accepted.
- Response: status/outcome/reason/message, unchanged Claim, actual capture and
  passages, and classifications with tag, stance, quote, absolute quote offsets
  and details warnings. Request-local tags never become durable IDs.
- Four separate pilot keys: supports, opposes, supports_only_part, says_nothing.
  Leave legacy report/Evidence/StanceKey contracts unchanged.
- Require exactly one result per actual passage; reject duplicate/unknown tags,
  malformed/extra fields, tool calls, refusals, truncation, duplicate JSON keys,
  invented or ambiguous quotes. A nonempty quote is required for all Stances.
- Quotes must retain complete source sentence boundaries within the passage,
  preserving surrounding negation, attribution and conditions. Supporting output
  must retain Claim numeric tokens, capitalized name cues and explicit qualifier
  cues in its exact quote. Details checks are conservative English lexical
  checks, not entity resolution or semantic entailment; suspicious extra details
  and says_nothing with overlapping details get explicit request-local warnings.
- Zero selected passages: successful no_usable_passages; skip Judge. Capture or
  selection failure: could_not_finish, never successful empty classification.
  Invalid Judge output: 502/judge_invalid_response with no accepted labels.
  Transport/config/capacity/timeout failures remain technical failures.
- One Judge call, no retry/repair/fallback; 2,048 output tokens, 64 KiB streamed
  identity-encoded reply, 30-second Judge deadline and 60-second total ceiling.
  Claim/context/passages JSON input <=12,000 code points; reject, never truncate.
- Reuse existing shared three-request capacity and safe held capture workers.
  Default disabled local/dev feature; existing Groq credentials and configured
  Claim model reused unless an explicit Judge model override is configured.
- No raw prompts, draft/error bodies, private text or credentials in logs.

## Testing Decisions

Public HTTP seam: POST /api/evidence/classify plus existing extraction/saved-read
APIs to establish and verify immutable identity. This is the HTTP test boundary
in the approved backend tracer. Mock only external Groq/Appwrite/publisher HTTP,
DNS and time as needed. No own method/private-state mocks and no live quota.
One meaningful HTTP red, minimal green, then independent contract regressions.
Focused then full backend checks; correctness/security and complexity reviews
remain separate. Tests do not establish live Stance accuracy or independence.

## Out of Scope

Flagged-Claim review resolution, provenance tokens/cache/tables, search/provider
changes, aggregation, UI labels, report/history, deployment and live evaluation.

## Further Notes

The supplied page is recaptured; this does not classify an earlier displayed
snapshot. Nullable publication dates remain valid. Source eligibility and exact
grounding do not prove truth. This pilot supersedes the old invalid-support to
says-nothing downgrade and diagram retry wording only for this new contract.


## Safe rejection diagnostics - 2026-12-11

Existing 502/judge_invalid_response now adds optional judge_issue with a fixed
rule and a valid request-local passage tag or null. Other outcomes omit it.
It reports the first observed rejection without raw drafts/values or any retry.
See EVIDENCE_CLASSIFICATION_DIAGNOSTICS.md. No earlier live failure is
retroactively diagnosed. Acceptance/fence policy and model budgets are unchanged.
