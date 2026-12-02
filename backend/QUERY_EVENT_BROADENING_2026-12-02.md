# Bounded event-query broadening

User approved 2 December 2026, after one measured NewsData retrieval attempt.
This changes one Query Planner behavior; it does not deliver the whole first
working version, classification or frontend integration.

## Observed problem

The actual saved Satna Claim returned HTTP 200/no_usable_passages in 8.832 seconds.
Queries required `"accident took place"` in both forms. NewsData reported 20/27
matches, examined 10 URLs per query, filtered 9 per query and retained only the
original TOI URL, duplicated in the second query. Retrieval correctly excluded
that origin. Zero captures attempted; no provider or capture error.

Previously captured useful HT text says "accident occurred". Exact phrase search
can exclude different wording; this is a plausible restriction, not proof of
index membership or the sole cause of the miss. NewsData V2 documentation was
checked: https://newsdata.io/documentation/news-api. First-page filtering remains
a measured limit. No domain targeting, pagination or provider changes are bundled.

## Contract and implementation

Existing POST /api/evidence/search and /api/evidence/retrieve, unchanged schemas.
Prompt v4 may propose a broader second query with a shortened second/context
anchor. Code accepts it only when:

- The first identifying anchor is unchanged.
- The focused context equals the shorter exact prefix plus one literal suffix:
  ` took place`, ` occurred` or ` happened` (lower case, including leading space).
- Existing token-boundary, non-generic context, grounding, 3-token/80-character
  anchor and provider query-length checks all pass.
- Other retained anchors are unchanged optional focused-query anchors.

Existing proper subsets retaining both full role anchors and equivalent-query
deduplication continue to work. Subject edits, arbitrary subspans, added anchors,
number/date/name/negation deletion inside an anchor remain rejected. This does
not promise semantic entity recognition. Claims/proposal spans are never rewritten.

Budgets remain one Groq call, at most two provider queries, no repair/retry/fallback.
No new package, key, flag, schema, table or database write. Existing 409 warning
gate and explicit discovery acknowledgement remain unchanged; neither permits
judging. Safe weak-plan diagnostics retain their existing rule label.

## Verification

Fresh current canonical source copied by explicit code/test/doc allowlist, no
env/Git/reference/backups. Baseline command `python run_offline_tests.py -q`:
563 passed in 115.60s. This is isolated socket-free validation, not native execution.
The runner adapts Windows event-loop wakeups only; product code/tests are real.

Behavior red: `python run_offline_tests.py -q tests/test_query_event_broadening.py`
failed at the public HTTP status assertion: expected 200, actual 502 (3.95s).
After the minimal source change, same test: 1 passed in 3.03s.
Independent earthquake/collision/numeric cases and protected-detail rejections
were then checked through the same HTTP seam. Saved flagged Claims retain their
warnings through default-gate rejection, acknowledged search, app restart/read
and exact-key replay. External Groq/Appwrite/search HTTP fixtures only; no own
method mocks, real keys or API quota.

Focused command: `python run_offline_tests.py -q tests/test_query_event_broadening.py tests/test_evidence_query_quality.py tests/test_evidence_query_planner.py tests/test_planner_diagnostics.py tests/test_evidence_retrieval.py`
Result: 123 passed in 9.10s. Full final command `python run_offline_tests.py -q`: 576 passed in 67.11s.
Structural graph: 1225 nodes, 2294 edges, 84 communities; all 512 prior
non-code nodes preserved. No semantic documentation/PDF refresh claimed.

## Separate reviews and limits

Correctness/security: original Source policy/access/SSRF gates unchanged. No new
ungrounded text or weakening of saved validation. Fixed suffixes cannot erase a
numeric/date/negative token. Equivalent queries still spend once. Full saved
records remain immutable; legacy schema-1 reads are governed by existing tests.

Complexity: one source file, one small conditional and three literal suffixes;
no service/class/parser framework or dependency. Lean already. Ship.

ponytail: three English occurrence suffixes only; revisit after measured useful
plans are rejected or before multilingual retrieval. Do not extend the word list
blindly. Offline fixtures prove contract behavior, not model compliance, page
indexing, search recall or passage relevance. Code graph is a structural update;
existing non-code nodes preserved, no semantic PDF/document refresh.

After guarded installation/native suite/restart, run one explicit saved-Claim
retrieval and inspect queries/diagnostics/retained non-origin pages. A further
empty result is a result to diagnose, never permission for automatic retries.
No commit, push, merge or deployment is included.

## Delivery guard validation

Windows PowerShell 5.1: check-only, 12-file install, scoped backup and repeat
safety passed on disposable workspace fixtures. Unexpected local edits, payload
tampering and changed manifest/path entries were rejected before writes;
unrelated files were preserved. Desktop CheckOnly passed with 12 updates;
no mutating installer ran there. Both shared glossary sections match. All 135
snapshotted canonical source/doc fingerprints are unchanged. Application debt
audit: 29 comment blocks, all with revisit conditions (including multi-line,
if/after conditions); no active marker was added by this correction.
