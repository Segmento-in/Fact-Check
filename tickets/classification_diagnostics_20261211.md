# D4.1: safe classification rejection diagnostics

User approved 11 December 2026: investigate and resolve the classification
observability gap. Current installed/native baseline: 701 passing tests. One
live request previously captured a 485-word page and three exact passages but
returned 502/judge_invalid_response; the exact rejection rule was unavailable.

## Problem Statement

The User cannot distinguish a malformed Judge reply from a tag, quote or detail
check rejection. Blind model/prompt/ranking changes would not establish a cause.

## Solution and contract

Keep POST /api/evidence/classify and its existing reasons/statuses. Add optional
judge_issue only on judge_invalid_response: a fixed rule and an optional real
request-local passage tag. Never echo an unknown model tag, field values, draft,
prompt, exception, missing name/number or raw provider body. Success and unrelated
failures omit this field. One invalid entry still rejects the whole call.

Rules distinguish transport-envelope/JSON/schema failures, reply size/encoding,
truncation/refusal/tool calls, tag coverage, exact quote absence/ambiguity/bounds,
and the existing support detail/context qualifier checks. Diagnostics describe
the first observed rejection only; they never certify remaining output.

## User Stories

1. As a User, I want the exact fixed rejection rule, so we investigate the right boundary.
2. As a User, I want a real passage tag when applicable, so the rejection is locatable.
3. As an operator, I want private drafts and source details excluded from diagnostics.
4. As a User, I want invalid output to remain technical failure with no accepted labels.

## Testing Decisions

Previously agreed public HTTP seam: POST /api/evidence/classify, with extraction
and saved reads to verify immutable identity. Replace only external Groq,
Appwrite, publisher HTTP and DNS. Begin with missing quote diagnostic red, then
minimal green; add wire/detail cases as the next narrow tracer. No live quota.
Focused/full backend checks and separate correctness/security/complexity review.

## Boundaries

Prompts, models, call/payload/deadline budgets, eligibility, exact quote checks,
Source policy, saved schemas and selection remain unchanged. No apostrophe
normalisation/fence correction is bundled. The confirmed offline punctuation
false rejection remains a separately scoped correction; its role in the earlier
live result is unproven. No extra live attempt, embedding/provider/UI/table or
publication work is authorized here.

## Acceptance criteria

- [x] Public HTTP diagnostic red -> minimal green.
- [x] Fixed wire/schema/tag/quote/detail reasons, private output and no retry.
- [x] No diagnostic on success/empty/other technical gates; saved records unchanged.
- [x] Focused/full tests, separate reviews, glossary/debt/structural graph/note.
- [x] Guarded delivery tested in writable fixtures; Desktop CheckOnly only.

Another live check requires a fresh explicit budget after installation/native
tests/restart. The previous single-attempt budget is exhausted.
