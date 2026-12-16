# C1.2-A/B: contract, reviews and actual proof - 2026-12-01

## Approved scope

The User requested review/debt reduction, surgical changes and to-tickets
decomposition, then selected A followed by B. The local Ticket plan records
acceptance criteria, blocking edges and proposed later work without remote issues.

A: `partial_sentence_context` describes a newly returned partial span, not a
whole sentence restored by the fence. `context_restored` and real unclassified
model-proposal words remain blocking warnings. No text retained through
restoration is silently treated as classified. B: fill an empty tag when exact
same-span merging has an available non-null Sensitive Domain. No conflict
priority, normalization, schema or readiness relaxation is introduced.

Public test seams: existing extraction, saved read/restart/retry and Evidence
search HTTP APIs. Only external Groq/Appwrite/search HTTP is replaced. Existing
dependencies are reused; no installs or live quota. Historical schema-1 records
are not reclassified or rewritten. Tests are not live model/coverage evaluation.

## Provenance

Fresh allowlisted snapshot of the current Desktop source after verified C1.1
installation and the User's native 457 passed in 22.01s run/restart confirmation.
No real environment files, Git, backups or references were copied. The unrelated
local ingestion test is preserved. Desktop remains outside agent write access.

The inspected scratch-only socket-free asyncio harness runs unchanged pytest
assertions/application logic against the existing backend Python environment.
It is excluded from installation and is not new native validation. Agent did
not run a mutating installer against Desktop or modify real Appwrite records.

## Actual commands and results

Every command used the existing backend .venv Python with -B, followed by the
fresh working directory's run_offline_tests.py. Selections and raw stdout:

### baseline-focused

```powershell
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B 'C:\Users\Dell\Documents\ChatGPT\Fact checking app\claim-context-c12-20261201\run_offline_tests.py' tests/test_claim_extraction.py tests/test_claim_references.py tests/test_claim_storage.py tests/test_evidence_search.py -q
```

```text
145 passed in 14.46s
```

### A-red

```powershell
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B 'C:\Users\Dell\Documents\ChatGPT\Fact checking app\claim-context-c12-20261201\run_offline_tests.py' tests/test_restored_claims.py -q
```

```text
1 failed in 1.37s
```

### A-green

```powershell
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B 'C:\Users\Dell\Documents\ChatGPT\Fact checking app\claim-context-c12-20261201\run_offline_tests.py' tests/test_restored_claims.py -q
```

```text
1 passed in 1.17s
```

### A-focused

```powershell
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B 'C:\Users\Dell\Documents\ChatGPT\Fact checking app\claim-context-c12-20261201\run_offline_tests.py' tests/test_restored_claims.py tests/test_claim_extraction.py tests/test_claim_references.py tests/test_claim_storage.py tests/test_evidence_search.py -q
```

```text
154 passed in 15.62s
```

### A-full

```powershell
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B 'C:\Users\Dell\Documents\ChatGPT\Fact checking app\claim-context-c12-20261201\run_offline_tests.py' -q
```

```text
466 passed in 22.07s
```

### B-red

```powershell
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B 'C:\Users\Dell\Documents\ChatGPT\Fact checking app\claim-context-c12-20261201\run_offline_tests.py' tests/test_restored_claim_domains.py -q
```

```text
1 failed in 1.36s
```

### B-green

```powershell
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B 'C:\Users\Dell\Documents\ChatGPT\Fact checking app\claim-context-c12-20261201\run_offline_tests.py' tests/test_restored_claim_domains.py -q
```

```text
1 passed in 1.15s
```

### B-focused

```powershell
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B 'C:\Users\Dell\Documents\ChatGPT\Fact checking app\claim-context-c12-20261201\run_offline_tests.py' tests/test_restored_claims.py tests/test_restored_claim_domains.py tests/test_claim_extraction.py tests/test_claim_references.py tests/test_claim_storage.py tests/test_evidence_search.py -q
```

```text
161 passed in 16.99s
```

### B-full

```powershell
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B 'C:\Users\Dell\Documents\ChatGPT\Fact checking app\claim-context-c12-20261201\run_offline_tests.py' -q
```

```text
473 passed in 29.02s
```

A red was an extra partial-span warning on a restored full sentence.
B red was expected safety versus actual None. No collection failure is counted
as TDD proof. A's application/test checkpoint is retained before B's change.

## Separate reviews and reduced debt

Correctness/security: exact text, source offsets, polarity/conditions, unsupported
rewrite/reference/ambiguity warnings, classification gaps and saved identity
remain. Search still stops with 409 before any planner/provider call, even when
restoration is the only warning. Historical flags/tags remain unchanged on read
and same-key retry. Same text at different source locations cannot exchange tags.
No new destinations, logging, secrets, API/schema, provider budget or ownership.

Ponytail-review (complexity only): Lean already. Ship. Net lines removable: 0.
No new abstraction, dependency or merge framework. Relevant cleanup clarified
classification coverage; two merge lines preserve an available model tag. Broad
refactoring, dictionary indexes and semantic parsers had no demonstrated need.
Separate review files and raw outputs are included in proof/.

Reduced debt: contradictory new-record span warnings, ambiguous coverage naming
and lost available merge metadata. Backend markers: 25, all with explicit
revisit triggers. One new marker exposes an existing conflicting-tag limitation;
marker count is not treated as a quality or debt-reduction metric.

Remaining limits: the original Satna Claim can still be blocked. Atomic assertion
identity/overlapping restored records, conflicting non-null domains, page widgets,
complete coreference and review resolution require separate scoped work. Two
conflicting non-null model tags retain the historical first non-null behavior;
agree representation before automated triage. No live discovery usefulness claim.

Code graph refreshed separately; no LLM semantic document/PDF extraction or
editable-diagram redraw. Six stages and ten-source eligibility stay unchanged.

## Delivery

Guarded explicit-file installer: all target/payload hashes checked before writes,
unexpected edits refused, scoped backups, output hash verification and repeat
safety. Current Desktop receives only check-only preflight from the agent.
User native installation/full suite/restart are pending for this delivery.
No commit, push, merge, main update or deployment is performed.

## Subsequent native completion - 2026-12-01

The User supplied the native command .\.venv\Scripts\python.exe -m pytest -q:
473 passed in 49.62s, followed by successful Uvicorn startup and HTTP 200 on
/docs and /openapi.json. Installed C1.2 payload hashes were rechecked before this
continuation. This is User-provided native proof for C1.2, not the new retrieval
delivery. Current isolated proof and remaining native/live closure are separate
in EVIDENCE_RETRIEVAL_VALIDATION_2026-12-01.md.
