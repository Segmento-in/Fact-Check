# Search Plan failure diagnostics - 2026-11-30

The User reported NewsData/LLM planner_weak_query, no queries or provider
diagnostics. This proves planning stopped before search, not which rule failed.
No actual failed plan was captured; do not attribute this instance to a specific
anchor, configuration or key. Do not describe it as NewsData no_candidates.

Implemented: optional planner_issue = {rule, query_index} on weak-plan failures.
Fixed labels documented in EVIDENCE_QUERY_PLANNER.md. Existing reasons/statuses,
validation, one-call budget, no retry/fallback, storage and Source policy stay.
No raw model output or exceptions are returned or logged. No dependency added.

Observed behavior TDD: missing planner_issue assertion failed (1 failed4.02s),
then same case passed (1 passed2.24s). Focused120 passed8.39s.
Full isolated suite:444 passed60.95s. Eight new public HTTP cases; external HTTP
fixtures only. Exact reported curly-apostrophe Claim accepts grounded short
name/event anchors offline. This does not prove live plan/model/index behavior.

Reviewed correctness, privacy, existing access gates and complexity. Existing
repair/quality-rule debt trigger is observed; the next actual rule label should
guide a measured correction before adding quota or weakening validation.
Both shared glossary sections remain identical; no term meaning changed.
Six-stage architecture unchanged; diagram boundary annotated in the existing
coverage repair note. Code graph refreshed separately (803/1518/50); no document
semantic re-extraction or editable diagram change is claimed.

Delivery includes raw proof and guarded installer. Agent cannot write Desktop;
native installation, native suite and live retrieval are pending. No commit,
push, merge or deployment. Local Git commands were denied; no branch/head claim
was refreshed. Real environment files and Git metadata were not opened/changed.
