# Stage 4 pilot: actual validation and limits - 11 December 2026

## Re-established baseline

Read the entire attached 732-line handoff and current governance, both glossaries,
debt ledgers, Stage 3 contracts, source/tests, graph and six-stage design.
GitHub dev remains 90ac28e6df80a8dd2de4d71281afb1d8f089258c; main remains
2ee986fe7bfb636a33d454306212ae07fb0cd356, the existing PR #5 merge. Both have tree
edff7f73844bc2f7d321fcb5f880cb80a30ac9c8. No branch or remote resource changed.

196 scoped paths compared: 145 exact matches, 48 differing only in CRLF/BOM,
one genuine local ingestion-test difference preserved, and two remote status
notes absent locally. The local storage-validation note currently matches the
published blob, unlike its older handoff status. Local Git reads were denied;
no Git repair/reset/clean/staging operation was attempted. Canonical source is
read-only for this agent. Existing User servers/tabs and actual env files stayed
untouched. Runtime/deployed commits were not reverified by source checks.

## Approved behavior

User explicitly accepted warning-free saved Claims, one server-recaptured URL,
up to three passages, one Judge call, four separate Stance keys and whole-call
technical failure on invalid output. Budget: 30s Judge/60s total, 2048 completion
tokens, no search/retry/repair/fallback/live evaluation. See the contract.

## Actual commands and outputs

All completed backend checks ran in the fresh secret-free writable snapshot.
Existing installed dependencies were reused, no installation or new package.
The sandbox-only offline runner uses a socket-free selector; it is neither
product code nor included in installation. It leaves app/tests unchanged.

```text
python -B run_offline_tests.py -q tests/test_evidence_classification.py
Initial meaningful HTTP red: expected 200, actual 404; 1 failed in 4.06s.
Same tracer green: 1 passed in 4.85s.

Numeric fence red: expected 502, actual 200; 1 failed in 6.38s.
Same tracer plus initial success green: 2 passed in 5.07s.

Qualifier/attribution reds: 2 failed, 6 passed in 6.84s.
After equality check: 49 passed in 9.29s.

Focused classification + passages + retrieval + warnings + provenance + capture:
132 passed in 31.10s.
Final classification suite including payload bound:
55 passed in 9.58s.

python -B run_offline_tests.py -q
701 passed in 120.38s (0:02:00).
```

The full suite includes the User's unchanged local ingestion tests. This is a
new isolated full-suite result, not the historical 646-test publication proof
or a native installed User run. No live quota or actual database records used.
A native-interpreter attempt produced no result before it was stopped; no setup
issue is counted as behavior red. Standard Windows-loop follow-up, if completed,
is recorded separately in the delivery proof rather than inferred here.

## Reviews and artifacts

Correctness/security and complexity reviews are separate in proof/REVIEW.md.
New HTTP tests replace external network/database boundaries only. They cover all
four Stances, exact Unicode locations, whole-call schema/tag/quote failures,
invalid wire/oversized/compressed/refused/tool output, unsupported names/numbers/
dates/negation/conditions/attribution, access/default gates, no-evidence skip,
no search/retry, phase/total deadlines, shared capacity and immutable saved reads.

Both shared glossary sections remain identical. Backend deliberate markers: 33,
all with revisit triggers. Structural graph refreshed from snapshot code:
1350 nodes, 2661 edges, 91 communities; all 538 pre-existing non-code nodes kept.
No semantic document/PDF refresh or diagram edit. Frontend code is unchanged;
only its boundary note is updated alongside the backend glossary. Six stages
remain intact. No actual environment files, keys, dependencies or Git are shipped.

## Delivery and next work

A pinned allowlisted installer is for the User to run. Agent executes only
CheckOnly against Desktop, and tests mutations only on disposable writable
fixtures. Installation/native restart result remains pending. Classification is
disabled by default; existing private Groq/storage/capture setup can be reused
when an explicit local evaluation is agreed. No new table, publication or deploy.

This is a grounded backend pilot, not validated semantic accuracy. Conservative
English cues can miss conflicts or reject useful support. Detail warnings remain
visible; exact quotes do not establish truth or independence. One recaptured
page may differ from a previously displayed snapshot. Stage 4 held-out live
pilot needs a separate explicit budget. UI labels, Stage 5 Verdict/Confidence/
actual report and Stage 6 review/history remain separately scoped.


## Guarded delivery closure

Windows PowerShell 5.1 checks passed: check-only, 18-file install on a disposable
writable fixture, scoped backup, safe repeat, unexpected-edit rejection,
damaged-payload rejection and pinned-manifest/path rejection. Unrelated fixture
files stayed unchanged. Desktop preflight reports 18 updates; CheckOnly made no
changes. All 78 original canonical snapshot paths retain their baseline hashes.

The default PowerShell file invocation initially hit AuthorizationManager policy.
The existing reviewed helper's process-local invocation then completed these
checks; no machine policy or sandbox write permission was changed. Both attempts
remain in proof. Two standard-loop application test attempts produced no completed
result and were stopped; only the completed isolated socket-free results above
are claimed. Native User tests/restart and live classification remain pending.
