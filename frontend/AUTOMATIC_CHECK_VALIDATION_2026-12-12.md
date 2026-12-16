# Automatic selected-Claim validation - 12 Dec 2026

## Delivered behavior

Select one warning-free saved Claim -> one retrieval -> up to three unique source
URLs compared sequentially -> validated per-quote labels and source links. Normal
Find sources/Compare this source buttons removed. Progress names the current step.
Change claim/Back to sources preserve focus and returning makes no call. Advanced
options remain collapsed and changes make no call. Check again is an explicit new
bounded attempt. Review-required Claims pause for discovery acknowledgement and
remain blocked from judging. No Evidence means no manufactured label or Verdict.

User explicitly approved the increased budget: up to three Judge calls plus the
existing search-query call per attempt; no automatic retry/fallback/all-Claim loop.
No backend behavior, parser, API contract, provider/model/table/dependency changes.
Fresh provenance/tag/Unicode quote validation and 180/280-second Claim timing stay.
No remote issue/commit/push/merge/deployment or live API evaluation performed.

## Actual verification

Commands ran on a fresh secret-free snapshot in an owned writable runtime using
existing installed dependencies. External fetch responses only; no own-method or
private-state mocks and no actual env/Git/dependency/backups copied into delivery.

| Check | Command and actual result |
| --- | --- |
| Meaningful red | `node node_modules/vitest/vitest.mjs run src/app/source-dashboard.test.tsx -t "automatically finds and labels"`; existing manual UI never produced a label after selecting a Claim. |
| Focused initial green | `node node_modules/vitest/vitest.mjs run src/app/evidence-flow.test.tsx src/app/source-dashboard.test.tsx`; 47 passed; then approved sequential/duplicate/failure/empty regressions passed. |
| Navigation red | Same public DOM/fetch seam, `-t "after the reader leaves"`; expected 4 calls, observed 5 because another source started after unmount. |
| Focused final green | Same two-file command; 52 passed, 26.31 seconds. |
| Full final frontend | `node node_modules/vitest/vitest.mjs run`; 265 passed, 23 files, 123.44 seconds. |
| Types | `node node_modules/typescript/lib/tsc.js --noEmit`; passed. |
| Scoped lint | `node node_modules/eslint/bin/eslint.js src/lib/data-source/evidence-live.ts src/components/EvidenceCheck.tsx src/components/SourceResults.tsx src/app/evidence-flow.test.tsx src/app/source-dashboard.test.tsx e2e-evidence/source-dashboard.spec.ts`; passed. |
| Browser | `node node_modules/@playwright/test/cli.js test -c <isolated local config> source-dashboard.spec.ts --reporter=line`; 2 passed, 1.2 minutes; Chrome at 1280/390 pixels. |
| Accessibility/visual | Axe zero findings on both; no horizontal overflow, Claim/chooser focus, quote expansion, automatic calls and source links checked. Desktop/mobile screenshots inspected together; no visual correction required. Example banner is test annotation only. |
| Production build | `node node_modules/next/dist/bin/next build`; passed, including all static routes and report route. Fresh harness-only `.next-automatic-check-20261212` output directory; no shipped config change. |
| Design detector | Final UI-source detector returned `[]`. |

Regression coverage retains malformed identities/tags/quotes/Stances/links/HTTP
bodies, flagged Claims, exact retry text/key and 280-second stall limit. New tests
prove three sequential calls, duplicate URL once, stop on technical failure, no
classification on empty search and no repeat on chooser return. Leaving stops
future source calls; an already-running backend request may finish.

A first browser wrapper kept inherited output pipes open after assertions. The
final wrapper wrote to a log file and exited successfully with 2 passing cases;
no User server was stopped. No need to broaden test scope or repeat backend tests
for this frontend-only implementation plus shared glossary documentation.

## Preservation and reviews

223 canonical public paths and five separately protected backend/local paths hash
unchanged. Request parser and EvidenceWorkflow contract are byte-preserved; runtime
source matches the reviewed snapshot. Shared Source Comparison/Automatic Check
rows match in both glossaries. Seven debt markers/rows, zero missing triggers.
Graph: 556 nodes, 799 edges, 38 communities, 94 old non-code nodes retained, zero
paid semantic calls. Correctness/security and complexity reviewed separately. The
observed navigation issue is fixed; no blocking scoped review finding remains.

## Real-search limitation and pending acceptance

The User's existing Chrome tab was read-only inspected: unflagged Serbian-incident
Claim, Google News/short AI query, no usable passages. That screen does not expose
which internal discovery/filter/capture stage lost candidates. No new live call
was made and no cause or finder repair is claimed. UI fixtures prove automation,
not broad evidence recall, semantic quality, source independence or truth.

Pinned delivery checks syntax and static integrity of every reviewed path/payload
before writing; unexpected local edits stop, existing reviewed targets get scoped
backups, writes verify and repeats skip. Native installer execution is unverified
here (this environment previously blocked PowerShell file execution). The agent
does not execute against Desktop or change execution policy. Native User preflight,
install/restart/tests/build and live acceptance remain separate and pending.
