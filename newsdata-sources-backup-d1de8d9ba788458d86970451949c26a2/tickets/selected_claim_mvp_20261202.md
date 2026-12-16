# Tickets: one selected Claim first

Order approved by the User on 2 December 2026. Local working labels, not remote
issue IDs. See SPEC.md. Work one behavior slice at a time.

## M1. Inspect one automatic retrieval attempt

**Blocked by:** none; saved IDs and existing retrieval API are available.

**What it delivers:** a bounded check that identifies whether automatic discovery
can supply pages to the already working capture/selection path.

- [x] Read current canonical code, actual latest result and existing limits.
- [x] Run one explicit NewsData/LLM retrieval using the existing selected Claim.
- [x] Retain HTTP status, queries, safe planner diagnostics, per-query counts,
      captured URLs, exact passages, problems, exclusions and elapsed time.
- [x] Verify returned IDs and unchanged saved Claim; no passages to check offsets.
- [x] Decide from the actual result: one narrow proposed query correction,
      or an explicit coverage limitation. No blind retries/prompt patches.

Actual result: only the original TOI URL retained, correctly excluded; no page
capture attempted. See LIVE_RETRIEVAL_REVIEW.md. Automatic usefulness is unproven.
The current agent cannot open the user's localhost socket; the User ran the helper.

## M1a. Broaden an event phrase without inventing words (approved)

**Blocked by:** M1 (complete), agreement to extend whole-anchor subset semantics (received).

**What it delivers:** a second search can use a shorter exact event span while
retaining identifying context, rather than repeating an unnecessarily long phrase.

- [x] Agree the narrow validation/preservation rule before code changes.
- [x] Existing search HTTP test: meaningful failure, minimal implementation, green.
- [x] Independent cases, negation/names/numbers/dates, invalid plans and budgets.
- [x] Focused/full backend checks and separate correctness/complexity review.
- [ ] Guarded install/native check; one live attempt after code is verified.
- [ ] Record failure or useful non-origin passages honestly; no blind retry.

Implementation changes one application source file. Public HTTP red: expected
200, got 502; green: 1 passed. Focused 123 passed in 9.10s; full isolated backend
576 passed in 67.11s. No native/live claim for this new patch. It accepts only
three literal trailing occurrence suffixes, preserving the first anchor and
all other retained anchors. See the dated backend validation for exact limits.

## M2. Article URL to visible evidence for one selected Claim

**Blocked by:** existing extraction/storage/retrieval contracts (complete).
M1 determines live readiness and whether a targeted backend correction is needed;
it does not block implementing honest UI empty/failure states.

**What it delivers:** paste an Article URL, view saved Claims, select one, search
using an existing provider and read actual returned passages and links.

- [ ] Reconcile live submission with evidence output, without a fabricated report.
- [ ] One selected Claim; original context/warnings and explicit acknowledgement.
- [ ] Preserve extraction retry identity; no automatic extraction/search retry.
- [ ] Actual quotes/URLs/date; partial/empty/technical-failure states are distinct.
- [ ] HTTP-boundary UI red/green, existing frontend checks and scoped review.
- [ ] Guarded installation and live check; no secrets or unrelated changes.

## M3. Small passage-classification pilot

**Blocked by:** useful captured passages; approved public contract, judging
readiness policy and call budget. Frontend completion is not a backend blocker.

**What it delivers:** one Claim's passages receive code-checked Stances and exact
quotes. This is Stage 4 only; no code-generated Verdict or report yet.

- [ ] Settle flagged-Claim readiness without reusing discovery acknowledgement.
- [ ] Scope one bounded Judge call and validation/failure behavior.
- [ ] HTTP behavior red/green, grounding and invalid-output rejection.
- [ ] Small held-out pilot; state findings and limits before wiring labels to UI.

## Deferred work

Improve measured discovery misses or passage relevance only when a first-version
acceptance failure warrants it. Semantic copies, all-Claim processing, Stage 5/6,
report persistence and production readiness remain separate future Tickets.
