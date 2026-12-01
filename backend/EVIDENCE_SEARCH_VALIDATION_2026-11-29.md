# Candidate Page search validation - 2026-11-29

## Verified now

Tests ran in a writable isolated copy of current allowlisted canonical source.
No actual environment file, secret value or Git metadata was copied/read by the
preparation scripts. The Desktop repository is write-restricted for the agent;
installation there remains a user action through a guarded delivery.

The sandbox forbids Windows asyncio loopback/socketpair. A sandbox-only runner
used the existing installed dependencies and a socket-free selector loop for
offline fixtures. It is not production code and is not installed in the repo.
All network responses in the suite were offline fixtures; no search/Groq quota
was spent and no live Appwrite rows were created by this Ticket.

Actual command/output:

```text
python run_offline_tests.py -q tests/test_evidence_search.py tests/test_claim_storage.py tests/test_claim_extraction.py
........................................................................ [ 55%]
..........................................................               [100%]
130 passed in 14.94s
```

That focused run preceded final remote-body and Unicode-minus regressions. The final
complete suite includes it and all final code changes:

```text
python run_offline_tests.py -q
........................................................................ [ 25%]
........................................................................ [ 51%]
........................................................................ [ 77%]
................................................................         [100%]
280 passed in 17.93s
```

46 search cases plus the existing 234 backend cases passed. Coverage includes
saved grounding/membership, uncertainty, numbers/dates/negation, URL policy,
input errors, no-results, partial failure, provider failures, raw stream size,
deadlines, cancellation and three-request capacity through public HTTP APIs.
Groq/Appwrite/NewsAPI HTTP are the replaced external boundaries; application
methods and private state are not replaced or manipulated.

Behavior-level red/green proof exists for missing search behavior, URL filtering,
API error-body handling, review gating, malformed reply validation, failure
classification/encoding, numeric sign/query bounds, capacity, safe validation
errors, malformed trusted subdomains and pre-parse remote rejection. A few
boundary checks already passed before their grouped fixes, including oversized
non-JSON replies and invalid Unicode titles. Those are verification, not claimed
as red-first evidence. The first route-absence failure alone is not the TDD proof.

Code-only graph rebuilt in the isolated corpus: **597 nodes, 1092 edges, 39 communities**. This is not the canonical repository graph or a semantic
document refresh. The installer refreshes canonical code graph after applying
changes. Both shared glossary sections match. Debt audit: 16 backend markers,
zero without revisit triggers. The dated architecture note records boundaries.

## Still required

- User installation and native `.\.venv\Scripts\python.exe -m pytest -q`.
- Private opt-in settings and backend restart.
- One real NewsAPI request through this endpoint, then evaluation across relevant
  recent Claims for real, accessible trusted page URLs and useful relevance.
- Capture/date policy, grounded passage selection and Copy Groups in later Tickets.

No claim of live provider compatibility, search recall/precision, accessible
publisher text, real Evidence or deployment is made from offline fixture tests.
Historical successful Claim persistence is recorded separately. No commit, push,
merge, hosting change, table migration or production activation in this Ticket.
