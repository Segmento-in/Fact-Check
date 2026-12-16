# Query-quality validation - 2026-11-30 (Asia/Kolkata)

Source read from the current installed Desktop repository, not an earlier
temporary copy. Installed prompt was v1. Canonical graph reported 864 nodes,
1570 edges, 64 communities; local dev ref still d60d52e7. No Git reconciliation,
publication or deployment was attempted. Actual secret env files/values were
not read, copied, hashed or included. Desktop source was not written by agent.

## Fresh actual command output

```text
python run_record.py baseline -q
388 passed in 29.60s

python run_record.py 05-green -q tests/test_evidence_query_quality.py tests/test_evidence_query_planner.py tests/test_evidence_search.py tests/test_wikipedia_discovery.py --tb=short
173 passed in 8.57s

python run_record.py full -q
407 passed in 29.38s

graphify update .
[graphify watch] Rebuilt: 745 nodes, 1415 edges, 53 communities
```

Five observed behavior red/green cycles and raw proof are in the delivery.
The new 19 tests include the observed regression and six independent offline
Claim-shape proposal fixtures. Those fixtures are not live model outputs or
Evidence. No normal test spends API quota or mocks an application method.

The sandbox-only runner uses a socket-free selector loop because normal Windows
loopback sockets are restricted here. Production app and tests are unchanged
by that runner. It is not installed. User native command remains
.\.venv\Scripts\python.exe -m pytest -q from backend/.

Validation graph is code-only and separate from the canonical graph. The
installer updates the User's code graph in place; it does not replace it with
this smaller isolated artifact. Semantic documentation/PDF/image extraction
was not rerun. Updated glossaries and architecture note record the text boundary.

## Live evidence and limits

The User's supplied v1 response had grounded but long family-description queries
and a relative-time fallback, each with provider_matches=0. urls_examined and
filtered_urls were both zero. Original Claim remained unchanged. This confirms
live Groq-to-NewsAPI compatibility under the eight-site policy, not useful
retrieval. No v2 response or held-out live result has yet been supplied.

Query shape checks cannot prove that a model selected an identifying subject
and event. The model declares the first two anchors; Python retains them in
the broader subset. English word filtering remains a conservative heuristic.
Use EVIDENCE_QUERY_QUALITY_EVALUATION.md to measure actual choices, failures,
retained relevant Candidate Pages and latency. No fabricated Evidence/results.

No real API calls, key reads, new dependencies, database changes, frontend code,
commits, pushes, merges or deployments were performed for this correction.
