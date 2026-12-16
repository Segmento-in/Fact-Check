# Wikipedia discovery validation - 2026-11-30

## Fresh offline proof

Current canonical allowlisted source/docs were copied to a writable isolated
workspace. Actual environment files, Git metadata, backups and reference trees
were not copied or modified. Installed dependencies were reused; none added.
Desktop source installation remains a user action through the guarded installer.

This sandbox forbids the normal Windows asyncio socketpair. A sandbox-only
socket-free selector runner executed unchanged app/tests with external HTTP
fixtures. This runner is not installed in the production repository. Native
Windows tests and real API behavior remain separate evidence.

Actual focused output (before the final literal-query verification case):

```text
python run_offline_tests.py -q tests/test_wikipedia_discovery.py tests/test_evidence_search.py tests/test_claim_storage.py tests/test_claim_extraction.py
........................................................................ [ 41%]
........................................................................ [ 82%]
...............................                                          [100%]
175 passed in 21.08s
```

Final full output, including all final code/tests:

```text
python run_offline_tests.py -q
........................................................................ [ 22%]
........................................................................ [ 44%]
........................................................................ [ 66%]
........................................................................ [ 88%]
....................................                                     [100%]
324 passed in 23.73s
```

44 Wikipedia tests plus the existing 280 backend cases passed. Public HTTP tests
exercise saved lookup/grounding, unchanged Claims, review gating, trusted URLs,
discovery provenance, unknown headline handling, query details, malformed data,
page identity, explicit API/HTTP failures, partial work, caps, serial requests,
timeouts and cancellation. Only external HTTP boundaries are replaced. No own
application method or private state is replaced/manipulated. No live quota used.

Meaningful red/green cycles cover provider support, strict search replies,
page/provenance coherence, API error classification, serial capacity, response
consistency/limits and invalid control characters. Verification-only cases are
distinguished in the delivery's TDD proof; missing-provider 422 is not the sole
red evidence. Complete subprocess outputs are included under proof/.

Correctness/security review is separate from complexity review. A direct else
branch replaces a redundant provider loop/break; one bounded JSON HTTP operation
is shared. There is no provider framework, new table, dependency, model call,
hosting, automatic fallback or frontend implementation.

Code-only graph rebuilt in the isolated corpus: **628 nodes, 1198 edges,
45 communities**. This is not the canonical graph or a semantic document refresh.
The installer refreshes the canonical code graph. Shared glossary sections match.
Debt audit: **18 backend markers, zero without explicit revisit triggers**.

## Live evidence and outstanding checks

The User's DuckDuckGo probe returned HTTP 202 with a confirmed bot challenge:
not empty success. That HTML adapter was parked without bypass. The existing
NewsAPI Moon search returned ok/no_candidates in 5.88s; that proves only that
limited empty-result path. These observations are not fresh test-suite runs.

The agent's direct Wikipedia probe could not resolve en.wikipedia.org in this
execution environment. It does not prove Wikipedia is down. Official API docs
establish the documented contract; offline fixtures do not prove live compatibility
or useful publisher-link recall. No real Wiki results are fabricated here.

Still required: install delivery, run native full suite, restart backend, search
a saved public Claim with provider=wikipedia, and record response/elapsed time.
Inspect any actual original publisher URLs for relevance and accessibility.
No page capture, exact Evidence passage, Judge, Verdict, report, public exposure,
commit, push, merge or deployment is delivered by this Ticket.
