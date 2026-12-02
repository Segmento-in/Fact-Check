# Claim-reference correction: contract and validation - 2026-12-01

## Approved narrow contract

The User selected missing-reference correction first, leaving restoration and
coverage for a separate Ticket. Public seams are the existing extraction,
saved-read and search HTTP APIs. No endpoint/schema/identity change is needed.
New extractions add unresolved_reference for whole-word, case-insensitive my,
him, them, hers and theirs. Exact wording/context remains. New warnings block
search under the existing needs_review policy. Historical saved schema-1 flags
remain unchanged on read/retry; no stored backfill is performed.

This is a bounded lexical correction, not a complete pronoun list or semantic
coreference resolver. It does not certify any antecedent, alter skips, fix page
widgets/headings, or make every rich Claim ready for discovery. In particular,
the original Satna Claim can remain blocked by its existing review reasons.

## Baseline provenance

Remote refs re-read on 2026-12-01:
- dev: a8078f04020dfe8dd754c48fedee10be61f23688
- main: 689d282c009d1c3e65908e2d46eccdd19fe09afc

Desktop runtime Python source matches dev after CRLF normalization. The local
ingestion test differs only by two trailing blank lines and is preserved.
Five historical documents differ by UTF-8 BOM only; their text matches dev.
The remote publication note is absent on Desktop and was read at the pinned
dev commit. Both glossary shared sections match. No applicable root/backend
AGENTS.md was found; the conversation's instructions govern this scope.

Fresh snapshot: allowlisted app/tests Python, the existing public HTML test
fixture, requirements and pytest configuration. No environment files, Git,
backups or references copied. Existing dependencies reused; no installs.
Native pytest stalled in this environment and was stopped. It established no
behavior failure or native pass. The copied snapshot initially omitted its
HTML fixture: a collection failure, corrected before the baseline, not TDD red.

## Actual isolated checks

Runtime: backend's existing Python 3.12 environment. The inspected scratch-only
run_offline_tests.py harness supplies a socket-free selector loop and loads the
existing pytest/pytest-asyncio dependencies. App code and pytest assertions run
unchanged. This runner is not an application change or native validation.

Commands (WORK is the fresh claim-context-v0-20261201 working directory):

```powershell
& '<repo>\backend\.venv\Scripts\python.exe' -B '<WORK>\run_offline_tests.py' -q
# Baseline: 444 passed in 20.66s

& '<repo>\backend\.venv\Scripts\python.exe' -B '<WORK>\run_offline_tests.py' tests/test_claim_references.py -q
# First assertion red: 1 failed in 1.74s (expected needs_review=True, got False).
# Same test green: 1 passed in 1.45s.
# Object/possessive red: 4 failed, 1 passed in 2.71s.
# Same cases green: 5 passed in 1.95s.

& '<repo>\backend\.venv\Scripts\python.exe' -B '<WORK>\run_offline_tests.py' tests/test_claim_references.py tests/test_claim_extraction.py tests/test_claim_storage.py tests/test_evidence_search.py -q
# 145 passed in 14.67s

& '<repo>\backend\.venv\Scripts\python.exe' -B '<WORK>\run_offline_tests.py' -q
# 457 passed in 21.52s
```

Raw stdout is included in the delivery proof folder. Tests replace external
Groq/Appwrite/search HTTP only; application methods/private state are not mocked.
Legacy rows are seeded in the external Appwrite HTTP fixture, never a live DB.
Checks cover exact spans/context, negative word-boundary controls, new flags
after fresh-app reload and idempotent replay, legacy schema-1 read/replay, and
409 with zero planner/search calls. No API quota or live precision/recall claim.

## Separate reviews

Correctness/security: only five lexical alternatives and one documented limit
were added to application code. Grounding, normalization/coverage, local access,
resource bounds, provider policy and storage verification are unchanged.
Legacy records remain readable without re-running current flag heuristics.
No new logging, destinations, credentials, schema or dependency.

Complexity review: no new resolver, abstraction, package or model call.
The literal matcher remains bounded and linear in the existing input limit.
Lean already. No avoidable application lines identified for removal.

Debt review: 24 backend ponytail markers, all with explicit revisit triggers.
Final isolated graph: 643 nodes, 1,396 edges, 38 communities. Code was
refreshed after the documentation additions; no LLM document/PDF semantic
re-extraction was run. Counts are
not directly comparable to the Desktop 950-node graph. User installation can
refresh the canonical code graph. Architecture topology remains six stages.

## Delivery limits

The guarded installer checks every scoped original/payload hash before any
write, refuses unexpected edits/path escapes, backs up listed changed files,
verifies outputs and is repeat-safe. Native install/full suite/restart remain
User steps because Desktop is outside agent write permission. Agent did not
run a mutating installer there. No commit/push/merge/deployment or live table
write is included. Broader context/restoration/coverage work is still pending.

## Subsequent native completion - 2026-12-01

The User installed all eight C1.1 files with the guarded installer. Agent
readback confirmed every installed payload hash. User graph refresh reported
969 nodes, 1,764 edges and 74 communities. User then ran the native backend suite:

```text
.\.venv\Scripts\python.exe -m pytest -q
457 passed in 22.01s
```

The User confirmed backend restart. C1.1 installation/native verification is
complete; earlier delivery-pending wording above records its historical state.
This does not establish live Evidence discovery quality or authorize publication.
