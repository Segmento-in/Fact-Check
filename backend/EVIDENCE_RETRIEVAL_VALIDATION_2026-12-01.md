# Evidence Retrieval continuation: actual proof and limits - 2026-12-01

## Native baseline versus current delivery

User-provided native C1.2 proof: `.\.venv\Scripts\python.exe -m pytest -q` ->
473 passed in 49.62s. Uvicorn startup, /docs and /openapi.json 200 followed.
All eleven installed C1.2 payload hashes were rechecked. This new delivery is
not installed by the agent: Desktop is outside the writable area. No live
provider usefulness, native post-install result or deployment is claimed.

Current implementation: P1 proposal provenance/schema 2; D1 strict request-local
warning acknowledgement with default 409; C2 actual widget DOM correction;
F1 safe capture; F2 exact lexical passages; F3 conservative exact Copy Groups;
R1 bounded Python-service orchestration. No later judging/report/history stages.

## Commands and actual output

All new tests ran in a fresh explicit source snapshot, without secrets or Git.
The installed backend virtual environment's dependencies were reused. No new
package/install, live Groq/search/publisher call or normal-test API quota.
Windows sandbox blocks asyncio socketpair; the separate socket-free test runner
uses the ordinary pytest/pytest-asyncio suite with a polling selector. It is
validation infrastructure only and is not installed into the repository.

```powershell
$w = 'C:\Users\Dell\Documents\ChatGPT\Fact checking app\evidence-frontier-20261201'
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B "$w\run_offline_tests.py" tests/test_evidence_retrieval.py tests/test_evidence_passages.py tests/test_evidence_capture.py tests/test_evidence_search.py tests/test_evidence_query_planner.py tests/test_planner_diagnostics.py tests/test_discovery_warnings.py -q
# 188 passed in 29.12s
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B "$w\run_offline_tests.py" tests/test_evidence_retrieval.py tests/test_evidence_passages.py -q
# Review follow-up: 35 passed in 6.16s
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B "$w\run_offline_tests.py" -q
# 553 passed in 92.09s
& 'C:\Program Files\Python312\python.exe' -B "$w\refresh_graph.py"
# 1162 nodes, 2215 edges, 77 communities; 439 non-code nodes preserved
```

Selections: P1 provenance and Claim storage/extraction; D1 discovery/search;
C2 widgets/content extraction; F1 capture/content extraction/widgets (full F1
ignored the then-pending F2 test); F2 passages/search/warnings; R1 retrieval,
passages, capture, search, planner, diagnostics and acknowledgement; final-full
has no selection and runs every backend test. Raw logs are in delivery/proof.
Meaningful reds are HTTP assertions (404/422/409/missing fields/counter present),
not collection errors. Earlier failing/interrupted exploratory logs are retained;
only the completed results listed below are used as proof.

| Check | Actual final output |
| --- | --- |
| P1-red | 1 failed in 4.01s |
| P1-green | 1 passed in 2.35s |
| P1-storage-red | 1 failed in 2.14s |
| P1-storage-green | 2 passed in 2.95s |
| P1-focused | 168 passed in 58.21s |
| P1-full | 480 passed in 67.43s (0:01:07) |
| D1-red | 1 failed in 4.66s |
| D1-green | 1 passed in 2.57s |
| D1-focused | 63 passed in 6.07s |
| D1-full | 490 passed in 74.79s (0:01:14) |
| C2-red | 1 failed in 3.65s |
| C2-green | 2 passed in 2.51s |
| C2-focused | 57 passed in 5.94s |
| C2-full | 492 passed in 44.53s |
| F1-red | 1 failed in 2.32s |
| F1-green | 1 passed in 3.95s |
| F1-metadata-red | 1 failed in 5.01s |
| F1-metadata-green | 1 passed in 3.78s |
| F1-focused | 68 passed in 19.53s |
| F1-full | 518 passed in 89.66s (0:01:29) |
| F2-red | 1 failed in 5.87s |
| F2-green | 1 passed in 8.01s |
| F2-focused | 71 passed in 49.55s |
| F2-full | 533 passed in 97.19s (0:01:37) |
| R1-red | 1 failed in 4.77s |
| R1-green | 1 passed in 3.29s |
| R1-focused | 188 passed in 29.12s |
| R1-full | 552 passed in 95.13s (0:01:35) |
| R1-review-focused | 35 passed in 6.16s |
| final-full | 553 passed in 92.09s (0:01:32) |

## Security/correctness and separate complexity review

See delivered proof/F1-review.md, F2-review.md and R1-review.md. Shared saved-load,
grounding and gate logic replace duplicate orchestration; discovery/capture are
composed directly, never through backend self-HTTP. Source policy is enforced
before every DNS/redirect with existing SSRF/TLS/pinning/worker bounds.
Original saved text/warnings/IDs remain. Acknowledgement never resolves review
or grants eligibility for Judge/Verdict. Passage offsets slice actual fetched
text, never model prose. Same-text/final-URL groups are not independence proof.
Partial/empty/technical outcomes are distinct; no automatic retry/fallback.

The User supplied the actual TOI HTML to input/toi-136286414.html. Minimized
article-plus-poll DOM reproduces the contamination; the full 846 KB page is
not packaged. A structure-based trafilatura prune removes the interactive
component while independent reported poll statistics remain. No bypass used.

## Existing Appwrite version-column migration receipt

After P1's 480 passing isolated tests, the approved existing
fact_checker_content.schema_version integer bound was widened 1..1 -> 1..2.
Readback: available, required=true, min=1, max=2, default=null; updated
2026-12-01T10:33:03.246Z. No rows, permissions, other fields or tables changed.
Receipt: proof/schema2-column-receipt.json. New writes use 2; old reads/retries
retain 1 unchanged. Do not downgrade the bound/readers after schema-2 rows exist.
This migration is complete; the installer must not repeat it.

## Graph and glossary/debt artifacts

Both shared glossary sections match exactly. Current debt markers: 29, all with
revisit triggers. Structural code graph refresh preserves all 439 existing
non-code nodes: 1162 nodes, 2215 edges, 77 communities; zero model token cost.
No semantic documentation/PDF extraction or diagram redraw claimed. The six
stages and approved ten-site policy remain. Code graph artifacts are delivered
as proof; the installer refreshes the live graph from the actual installed tree.

## Remaining closure and limits

User-run guarded installation, native full suite and backend restart are still
needed. Then one explicit live request using actual saved IDs/provider/strategy
and warning acknowledgement records diagnostics, retained URLs/passages and
elapsed time. No blind retries. The current old server cannot run these new
routes before installation. Failed/empty retrieval is never proof of falsity.

English lexical relevance, held-out query/passage recall, BM25 comparison and
semantic copying/independence remain unproven. Atomic assertion identity and
conflicting non-null domain semantics remain policy/design work. Durable
Evidence/resume, Judge/Code Fence, Verdict/Confidence/report, editor/history,
frontend/auth/public ownership and deployment remain later scoped work.
No commit/push/merge/deployment or remote issue publication was performed.
