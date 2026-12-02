# HT Article Text boundaries: proof and review - 2026-12-01

## Baseline and scope

All 42 payload hashes from the previous retrieval delivery match current
Desktop files, confirming installation (not a native full-suite result). The
User's live NewsAPI query returned zero reported matches; supplied-URL HT capture
and passage selection succeeded but exposed biography/related-link contamination
and a weak E2 passage. Only the two measured text-boundary corrections are scoped
here. No ranking, provider or saved-Claim change. No publication/deployment.

A fresh explicit snapshot copied only current app/tests/HTML fixtures and
requirements/pytest configuration. No actual env, Git, references or backups.
The unrelated local test_ingestion.py remains byte-identical and is not delivered.
Desktop is readable/outside writable roots; only the User may run this patch's
mutating installer there. Agent installer tests mutate disposable fixtures only.

## Actual commands and results

Installed virtual-environment packages reused, including trafilatura 2.3.1;
no dependency install. Test runner is separate socket-free sandbox validation
infrastructure, not production code or a native user-terminal run. Every normal
HTTP test controls external HTTP/DNS/Groq/Appwrite only, with real application
services/parser; no live provider/model quota. Pre-agreed seams remain Content
extraction, eligible capture and saved-ID passages/read.

```powershell
$w = 'C:\Users\Dell\Documents\ChatGPT\Fact checking app\ht-boundaries-20261201'
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B "$w\run_offline_tests.py" tests/test_ht_boundaries.py -q
# First red: HTTP 200 still contained biography; first green after its selector.
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B "$w\run_offline_tests.py" tests/test_ht_boundaries.py::test_capture_excludes_related_link_promotion_without_losing_surrounding_reporting -q
# Second red: promoted unrelated headline still present; green after its selector.
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B "$w\run_offline_tests.py" tests/test_ht_boundaries.py tests/test_page_widgets.py tests/test_evidence_capture.py tests/test_content_extraction.py tests/test_article_text.py tests/test_evidence_passages.py -q
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B "$w\run_offline_tests.py" -q
& 'C:\Users\Dell\Desktop\Segmento\fact-checker\backend\.venv\Scripts\python.exe' -B "$w\run_offline_tests.py" "$w\test_full_source.py" -c "$w\repo\backend\pytest.ini" -q -s
```

Raw logs/checkpoint A source and separate reviews are delivered in proof/.
Both reds are meaningful HTTP assertions, not missing-module/collection errors.
Full A passed before the second tracer began; no bulk speculative tests/code.

| Check | Actual final output |
| --- | --- |
| baseline-focused | 68 passed in 7.47s |
| A-red | 1 failed in 2.11s |
| A-green | 1 passed in 1.50s |
| A-focused | 85 passed in 9.73s |
| A-full | 557 passed in 43.71s |
| B-red | 1 failed in 1.83s |
| B-green | 1 passed in 1.52s |
| B-focused | 107 passed in 11.98s |
| B-full | 563 passed in 41.77s |
| whole-page | 1 passed in 1.68s |

The complete User-supplied 476781-byte HTML is checked offline through capture:
headline, quoted reporting, named officer, publication 2026-11-30 and canonical
URL retained, both measured UI components absent. It is not a fresh live download
or a bundled full-page fixture. A 19977-byte source-derived fixture reproduces
both leaks and keeps the measured DOM; full-source verification is one-off.

## Separate reviews

Security/correctness: native pruning targets specific measured components,
preserves surrounding reporting, ordinary links and quoted recommendations;
author-only pages do not become successful articles. Saved-ID passage checks
verify exact offsets against cleaned text and unchanged saved Claim/read.
Safe Fetcher, Source policy, TLS/DNS, worker/time/size bounds, metadata, default
409/acknowledgement, IDs, schema and storage remain unchanged.

Complexity/debt: existing native prune_xpath, no custom parser, dependency,
dispatcher, generic blacklist, LLM cleanup or host framework. Net application
lines removable: 0; details in A-review.md/B-review.md. Existing marker updated
with measured-component limits/revisit trigger; 29 backend markers, all with
triggers. Shared glossary definitions remain identical; frontend not modified.
Six stages/ten-site policy preserved, architecture note updated; no diagram edit.

## Structural graph refresh

```powershell
& 'C:\Program Files\Python312\python.exe' -B "$w\refresh_graph.py"
```

[graphify watch] Rebuilt: 1196 nodes, 2255 edges, 81 communities
[graphify watch] graph.json, graph.html and GRAPH_REPORT.md updated in C:\Users\Dell\Documents\ChatGPT\Fact checking app\ht-boundaries-20261201\repo\backend\graphify-out
Preserved 488 existing non-code nodes; no semantic documentation/PDF re-extraction claimed.
Reviewed graph: 1196 nodes, 2255 edges.

Existing non-code knowledge preserved. No semantic documentation/PDF refresh
claimed. Snapshot graph is proof, not installed wholesale; the installer refreshes
the actual live graph after replacing the reviewed files.

## Limits and closure

Future publisher DOM changes or other boilerplate can still evade these narrow
rules. Article text is heuristic extraction, not perfect completeness. Current
ranking can still select weak E2; discovery still missed the Claim in NewsAPI.
Neither is fixed or hidden by this patch. No truth or independence judgment.
Saved Content/Claims are not silently rewritten; old captured offsets must not
be reused with newly cleaned text. Fresh captures return their own exact offsets.

User-run guarded installation, native backend suite and fresh live capture/
passages remain pending. No new key/table/setup, Groq call, override, provider,
Judge/Stance/Verdict/report/history/frontend, commit/push/merge or deployment.
