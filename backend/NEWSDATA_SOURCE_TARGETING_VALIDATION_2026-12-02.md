# NewsData Source-targeting validation

Scope M1b approved 2 December 2026. Existing public search/retrieval endpoints;
one application source file changed, no dependency/config/schema/table/write.
One broader validated expression, two five-domain requests, ten results each.
Source policy, warning gate, origin exclusion and capture bounds remain.

## Actual trigger and installation check

Read the User's second result directly from the working folder:
automatic-20261202-071718-013-d2161ed73fbf48e98763090a3e7882d8.json.
HTTP200/no_usable_passages8.138s. The shortened event anchor was used. Broader
query reported81 matches, examined10 URLs and filtered10. The other query kept
only the original TOI page, correctly excluded; zero captures, no capture error.
Saved Claim unchanged. Counts combine URL/Source rejection and missing titles;
do not claim exact rejection reasons for hidden URLs or independent matches.

Nine non-graph M1a delivery hashes match current canonical files. The User's
graph was regenerated (1242 nodes/2309edges/87communities), so its three graph
hashes differ normally. User reports finishing native suite/restart steps; no
raw native summary for that new run was supplied, so no new native count claimed.

## Behavior proof

Fresh canonical snapshot76 allowed files. All63 Python files match the prior
source validated by the576-test isolated suite. No env/Git/reference/backups.
Actual command: `python run_offline_tests.py -q tests/test_newsdata_source_targeting.py`.
Red:1failed2.05s, expected candidates_found, actual no_candidates. The external
provider fixture returns a useful approved page only when targeted correctly;
this is an HTTP behavior failure, not a missing module or collection failure.
After the minimal source change, same test:1passed1.12s.

Seven new HTTP cases cover approved-page discovery across both groups, one-query
and deterministic plans, unsafe/lookalike/sibling URLs/missing titles/dedup,
unchanged warning gate/read/exact-key replay, caller policy-override rejection,
and real Python retrieval composition through origin exclusion to grounded
passages. External Groq/Appwrite/NewsData/publisher HTTP and DNS fixtures only.
The existing retrieval fixture supplies real application services; no own
application methods are mocked. Existing batch-failure cases still reject partial
discovery, preserve safe errors and never fall back or retry.

Older NewsData expression/index assertions were updated for the approved executed-
query/batch contract. One intermediate run found an outdated expectation; a later
edit introduced an apostrophe quoting error in that test. It was corrected using
an explicit Unicode escape. The collection failure is retained in proof and is
not counted as behavior red/green or passing validation. Application code was
unaffected by that test-edit error.

Final focused command:
`python run_offline_tests.py -q tests/test_newsdata_source_targeting.py tests/test_evidence_coverage.py tests/test_query_event_broadening.py tests/test_planner_diagnostics.py tests/test_evidence_retrieval.py tests/test_evidence_passages.py`
Result:92passed4.78s.

Full final command: `python run_offline_tests.py -q`.
Result:583passed42.50s. These are isolated socket-free runs with the standard
asyncio selector adapted for sandbox wakeups, not a native or live precision
test. No product loop replacement or external API quota was used.

## Separate review

Correctness/security: five-domain filters derived solely from the existing ten
approved Sources, future >10/empty policy refused before planning/search. Query
validation happens before selecting the last expression, so no malformed plan
is bypassed. Return only actual executed expressions, with batch scope diagnostics.
Source filters do not replace local validation; titles and unsafe/sibling URLs
remain checked. Candidate indexes remain valid. Existing saved schema1/2 reads,
privacy/error handling, resource bounds and total retrieval deadline retain full-
suite coverage. The source_domains field describes requested scope, never truth
or provider compliance. No secrets read/logged or credentials moved to clients.

Complexity: one bounded execution list and one optional diagnostic field; existing
provider parsing/filtering/error logic reused. No adapter framework, parser class,
retry layer or new package. Lean already. Ship. Net lines removable:0.

## Remaining limits

Coverage/indexing, first pages, English exact phrases, weak lexical candidates
and source independence remain unproven. One-query plans now use two provider
requests (within the explicitly approved maximum) to cover both domain groups.
No domain-specific guaranteed coverage or relevance claim. No new Judge, Stance,
Verdict/Confidence/report, frontend integration, durable Evidence or deployment.

Update graph/debt/guard validation is recorded with the delivery. After native
installation and restart, perform one explicit live attempt with the same saved
IDs and inspect actual non-origin pages/passages. No blind repeat on failure.


## Artifact and delivery checks

Structural graph1251nodes/2337edges/83communities; all530existing non-code
nodes retained. No semantic documentation/PDF refresh or diagram redraw. Shared
glossary definitions unchanged/identical. Source debt audit29comment blocks,
all with revisit conditions. WindowsPowerShell5.1 disposable fixture checks
passed:18file install/check-only/scoped-backup/repeat, unexpected-edit rejection,
payload and pinned-manifest/path tamper rejection, unrelated-file preservation.
DesktopCheckOnly passed18updates; no mutating installer ran there. All76
snapshotted canonical hashes remained unchanged. Native installation/full suite
and one explicit live check remain pending; no new native/live pass is claimed.
