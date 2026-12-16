# Focused source comparison validation - 12 Dec 2026

## Result and limits

Frontend-only focused results view implemented on the current canonical source.
Selected Claim appears above publisher cards; explicit find/compare actions,
plain per-quote labels, source links, Change claim/Back to sources, expandable
article/context/settings and review restrictions are preserved. No final Verdict.

Claim Extraction's unusable-reply failure is PARKED and unresolved. UI checks use
synthetic external HTTP fixtures. They prove frontend behavior/layout, not live
extraction, model quality, independence or production availability. Backend behavior
and records are unchanged. No remote publication or deployment performed.

## Checks actually run

Commands below ran against a secret-free source snapshot with existing installed
dependencies in an owned writable runtime. No ordinary test calls real services.

| Check | Actual command / result |
| --- | --- |
| Public tracer red | `node node_modules/vitest/vitest.mjs run src/app/source-dashboard.test.tsx -t "focuses one selected Claim"`; current finder lacked the Selected claim region. Later selector-only failures were corrected without weakening behavior. |
| Focused | `node node_modules/vitest/vitest.mjs run src/app/evidence-flow.test.tsx src/app/source-dashboard.test.tsx`; 45 passed before the added pending-comparison regression. |
| Full frontend | `node node_modules/vitest/vitest.mjs run`; 259 passed, 23 files, 134.98 seconds. |
| Types | `node node_modules/typescript/lib/tsc.js --noEmit`; passed. |
| Scoped lint | `node node_modules/eslint/bin/eslint.js src/lib/data-source/evidence-live.ts src/components/EvidenceCheck.tsx src/components/SourceResults.tsx src/app/evidence-flow.test.tsx src/app/source-dashboard.test.tsx e2e-evidence/source-dashboard.spec.ts`; passed. |
| Browser | `node node_modules/@playwright/test/cli.js test -c <isolated local config> source-dashboard.spec.ts --reporter=line`; 2 passed, 17.1 seconds, Chrome at 1280 and 390 pixels. |
| Accessibility | Axe zero violations in both browser cases; keyboard focus, no horizontal overflow, quote expansion and explicit call counts checked. |
| Visual inspection | Desktop/mobile screenshots inspected. Screenshots have an example-data annotation added by the test harness only. |
| Design detector | Context and one final source detector run; detector returned `[]`. |
| Production build | `node node_modules/next/dist/bin/next build`; compilation and TypeScript passed. Prerendering `/feed` blocked by Windows EPERM creating `feed.segments/feed`. A fresh output directory hit the same error. Full optimized build remains unverified; native User build is required. |

Build configuration changes used for isolation are harness-only and excluded from
the delivery. A separate temporary build attempt could not create its dependency
junction under the sandbox; it did not run a build or change canonical files.
Browser initially encountered an already-running owned preview on port 3212; the
final checks reused that source-verified preview. User ports 3000/8000 untouched.

## Preservation and reviews

218 public baseline paths and five separately protected backend/local paths were
hash-checked unchanged in canonical. Actual article/Claim extraction and retrieval
request methods are preserved; client Claim timeout 280 seconds remains. Current
backend pacing/config files are not delivered. Shared Source Comparison definitions
match. No env, Git, dependencies or backups are in the package. Correctness/security
and complexity reviews are recorded separately, with no blocking scoped finding.
Seven frontend debt markers/rows match. Structural graph refreshed: 552 nodes,
795 edges, 38 communities, 94 previous non-code nodes preserved, zero paid semantic
calls. See graph report for navigation.

## Delivery and pending acceptance

New pinned installer is based on current local bytes, checks every path and payload
before writing, refuses unexpected local changes/linked paths, backs up only its
reviewed existing targets, verifies writes and supports no-op rerun. Installer
syntax and manifest/payload/current-base hashes are checked. Native installer
execution in a disposable secret-free repository was blocked by this environment
with AuthorizationManager check failed; those execution cases remain unverified.
No policy was changed. It is never executed by the agent against Desktop. Native User install,
`npm test`, `npm run build`, restart and any live UI acceptance remain pending.
Do not install the older SourceDashboard ZIP over the newer Claim fixes.
