# D4.1 classification diagnostics validation - 11 December 2026

## Result and scope

Diagnostic-only POST /api/evidence/classify change adds a fixed judge_issue rule
and optional real passage tag on judge_invalid_response. It retains all-or-none
labels, quote/detail checks, eligibility and one-call limits. No live provider
request, model/prompt adjustment or fix to the existing apostrophe false rejection.
The old generic live 502 remains unexplained until a newly authorized check.

User-installed Stage 4 baseline: 701 native tests in 47.32 seconds, reported by
the User. This slice was implemented/tested in a fresh secret-free writable
snapshot. Agent Desktop access was read-only; current 85 baseline source/doc
hashes match canonical. No actual env, Git or backup files copied or hashed.

## Actual public HTTP red -> green

1. Missing-quote diagnostic test: 1 failed (missing judge_issue), then 1 passed
   in 3.62s after the smallest change. Proof: diagnostic-red.txt / diagnostic-green.txt.
2. Expanded wire/detail rules: 26 failed, 8 passed; then diagnostics plus existing
   classification checks: 89 passed in 16.07s. Proof: rules-red.txt / rules-green.txt.
3. Truncation distinction: 1 failed, 34 deselected before distinguishing length
   from other incomplete finishes. Proof: truncation-red.txt.
4. Final focused related suite: 170 passed in 32.21s. Proof: focused-final.txt.
5. Final full backend suite: **738 passed in 113.04s**. Proof: backend-full.txt.

Commands, from the isolated work folder:

```powershell
python -B run_offline_tests.py -q tests/test_classification_diagnostics.py tests/test_evidence_classification.py tests/test_evidence_passages.py tests/test_evidence_retrieval.py tests/test_discovery_warnings.py tests/test_claim_provenance.py tests/test_evidence_capture.py
python -B run_offline_tests.py -q
python -B review_snapshot.py
python -B refresh_graph.py
```

The runner uses installed backend packages with a socket-free event loop for
this restricted agent environment. This is isolated test proof, not a new native
User test run, server restart, live integration or semantic-quality pilot. The
37 new cases mock only external Groq/Appwrite/publisher HTTP and DNS; no live
quota is consumed. Existing product helpers and saved reads execute normally.

## Separate reviews and project records

Correctness/security and complexity/debt reviews are recorded separately in
proof/reviews.md. AST proof covers unchanged prompt/payload/input/details and
schemas. Whole-call rejection, safe null tags, no private draft/error echo and
field omission are covered through HTTP. No new blocking review finding in this
slice; known semantic/detail-cue limitations remain.

Shared glossary table identical; backend marker inventory 33, all revisit
triggers present. Structural graph: 1362 nodes, 2700 edges, 94 communities;
544 existing non-code nodes preserved. No semantic document re-extraction.
Architecture note preserves all six stages; no diagram change.

## Guarded local delivery

Guarded installer fixture checks passed; proof/installer-final.txt records Windows PowerShell 5.1 CheckOnly, scoped installation/backups, repeat safety, edit/payload/manifest rejection and untouched unrelated fixtures. Canonical Desktop received CheckOnly only.

User installation, native pytest and backend restart are pending. Another live
classification check requires an explicit fresh budget; the earlier one-attempt
budget is exhausted. No publication, deployment, table or frontend work.
