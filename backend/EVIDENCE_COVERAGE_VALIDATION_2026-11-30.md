# Evidence coverage validation - 2026-11-30 (Asia/Kolkata)

## Actual diagnosis

The User's v2 NewsAPI response reported zero matches for both queries and no
examined/filtered URLs. It retained generic context "arranged around". Public
web discovery found matching TOI and HT pages; the latter attributes TOI. Both
were outside the eight-domain list sent to NewsAPI. The User approved adding
the two exact domains and confirmed NewsAPI Developer/free. Official pricing
documents a 24-hour delay. NewsData Free also has a documented 12-hour delay;
the User's NewsData plan was not inspected.

Public discovery proves those matching pages can be found through that search
service, not that NewsAPI/NewsData currently index them, that the Claim is true,
or that HT independently confirms TOI. These are not backend-captured Evidence.

## Fresh actual command output

```text
python run_record.py baseline -q
407 passed in 57.17s

python run_record.py focused -q tests/test_evidence_coverage.py tests/test_evidence_query_planner.py tests/test_evidence_query_quality.py tests/test_evidence_search.py tests/test_wikipedia_discovery.py tests/test_contract_and_api.py --tb=short
220 passed in 14.85s

python run_record.py full -q
436 passed in 32.62s

graphify update .
[graphify watch] Rebuilt: 772 nodes, 1472 edges, 48 communities
```

Tests ran in a new source validation copy with no secret env/Git files. Windows
sandbox sockets are restricted, so the existing socket-free test runner was
used; it is not installed into production. User native command remains
.\.venv\Scripts\python.exe -m pytest -q. Raw red/green proof is included.

The graph above is code-only and separate from the canonical graph, which
reported 900 nodes, 1632 edges and 62 communities at inspection. Native install
refreshes the original graph in place. Doc/PDF/image semantic extraction was
not rerun; Source policy and architecture notes record the approved change.

## Live access limitation

An agent-side localhost OpenAPI probe failed with HttpRequestException. Chrome's
native pipe failed; the later Browser skill was present but its control tool
was not exposed. No native backend live success or real quota-consuming call
was made by the agent. No actual env file or key value was read. Desktop source
remains unchanged until the User runs the guarded installer.

Apply-And-CheckEvidence.ps1 applies source, runs native tests and starts its own
temporary loopback backend using the NORMAL private configuration. It checks
the ten-source policy, makes one saved-Claim search and stops only that process.
It does not inspect keys, create Claims, replace the usual server or upgrade a
plan. Exit 0 means Candidate Pages returned (not Evidence); exit 2 explicitly
means successful empty search and live retrieval NOT validated. Exit 1 means
failure. Save actual response/status/diagnostics before claiming usefulness.

No new dependency, table, frontend behavior, commit, push, merge or deployment.

Native PowerShell 5.1 delivery checks passed in disposable workspace targets:
exact scoped install, safe repeat, unrelated file preservation, unexpected-edit
and damaged-payload refusal before writes. Both live helpers parsed without
being executed. Read-only canonical preflight passed with 19 pending files.
No canonical file or actual environment value was written/read by those checks.
