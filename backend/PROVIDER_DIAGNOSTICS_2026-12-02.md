# M1c: identify the actual NewsData failure safely

Scope: diagnose the User's three actual provider_unavailable503 responses after
M1b, without changing discovery policy, keys, query/provider budgets or retrying.
Existing public search/retrieval HTTP seams; implementation is necessary to the
authorized error investigation. No new endpoint, provider or policy decision.

## Verified state

All non-graph M1b payload hashes match canonical. Actual saved results at
07:37:32,07:39:12,07:39:31UTC all contain provider_unavailable503. The last took
5.801s, returned the saved Claim unchanged and attempted zero captures. The
code reaches this reason only in provider work, after a successful llm plan.
Groq HTTP429 maps to planner_rate_limited instead. This does not establish
whether NewsData rejected a request, denied access, was rate limited, had a
server problem or could not be reached. Its status is currently discarded.
M1b's new Source filters are the relevant recent change, not a proven cause.

## Contract

Keep existing reasons/HTTP statuses and gates. For NewsData provider failures,
add optional provider_issue inside the search response (and therefore inside
retrieval.discovery): provider=newsdata, request_index0or1, source_domains for the
failed group, nullable http_status (upstream, never the backend503), and a fixed
failure_kind=http_error|error_response|timeout|transport_error|invalid_response.
No inferred HTTP status when unknown. A returned JSON error on HTTP200 records
200/error_response. No raw upstream bodies/messages/headers/URLs, exception text,
API keys or raw model drafts are exposed or logged. Other providers and successful
responses omit this field. Preserve successful-empty vs technical-failure behavior.

Only report facts already observed during the same request; no diagnostic calls,
retry, repair, fallback, source-policy relaxation or extra Groq use. Failure in
either group still returns incomplete discovery, not partial success or no proof.
One public HTTP behavior red/green; external service fixtures only. Cover both
groups, actual HTTP400/429/5xx distinctions, connection/timeout/JSON errors,
privacy, propagation through retrieval, and unchanged warning/record behavior.
Focused/full suite and separate correctness/security/complexity reviews. Update
contract/debt/glossary/architecture/structural graph; shared definitions stay equal.

## Ticket frontier

- [x] Read actual failures and installed source; distinguish NewsData from Groq.
- [x] State safe additive contract and existing HTTP test boundary before changes.
- [x] Meaningful red -> smallest diagnostic implementation -> green.
- [x] Failure shapes, privacy/propagation, focused/full checks and separate review.
- [ ] Guarded delivery, User native suite/restart and one deliberate live check.
- [ ] Fix only the actual upstream rejection after its safe diagnostic is known.

No new dependency, schema/table, database write, frontend, Judge or Verdict.
Do not call this a fix for the underlying NewsData failure or a working automatic
finder. No precise new native test count inferred from the User's completion
statement alone. No commit/push/deployment. Stop blind retries.

## Actual verification and separate reviews

Fresh canonical snapshot76files; all Python code matched the previously tested
583-test source. Public HTTP command: `python run_offline_tests.py -q tests/test_provider_diagnostics.py`.
Meaningful red: missing provider_issue assertion failed,1failed2.17s. Same case
after minimal implementation:1passed3.08s. External services only; no collection
error represented as TDD proof. Fifteen added HTTP cases distinguish first/second
batch, HTTP400/403/429/503/302, JSON error on200, unknown transport/timeout status,
invalid JSON/schema, retrieval propagation, unchanged saved read, Groq429
before NewsData, and omission on successful NewsData/NewsAPI responses.

Focused command:
`python run_offline_tests.py -q tests/test_provider_diagnostics.py tests/test_newsdata_source_targeting.py tests/test_evidence_coverage.py tests/test_evidence_retrieval.py tests/test_planner_diagnostics.py`
Result:78passed4.73s. Full command `python run_offline_tests.py -q`:
598passed47.52s. Isolated socket-free validation, not a native/live result. No API
quota consumed by tests. Product event loop/own application methods are not mocked.

Correctness/security: fixed enum/integers/approved-domain scope only. Unknown
status remains null. Original reasons/statuses, warning/read gates, Source policy,
quotas, failed-discovery arrays, no capture/retry/fallback and saved records remain.
No raw messages/bodies/headers/exception text/error codes added to output or logs.
Groq failure never receives a NewsData issue; successful requests omit it.

Complexity: one model/optional field and local failure facts within existing code;
no new client, framework, parser or dependency. Lean already. Ship. Net removable:0.
29 source debt blocks retain revisit conditions. Shared definitions remain equal.
Graph structural1260nodes/2369edges/95communities preserves531non-code nodes;
no semantic document/PDF refresh or diagram change.

Existing local helper displays the optional issue without changing request body
or count. Four offline external-HTTP fixture checks still pass, including UTF-8,
Unicode offsets and one request per attempt. An initial helper-preparation
assertion failed before writes; the display-only edit was then applied directly.

Guarded12path delivery: WindowsPowerShell5.1 disposable install/check/backup/
repeat/edit/tamper/manifest checks passed. Initial long disposable-fixture paths
exceeded PowerShell5.1 path handling; only fixture paths were shortened, no installer
guards were weakened. Failed log retained separately. DesktopCheckOnly12updates
only;76canonical hashes unchanged. Real env/Git/unrelated ingestion files excluded.
Native suite/restart and one deliberate live diagnostic remain pending. These
fixture statuses are examples, not the actual hidden upstream response.
