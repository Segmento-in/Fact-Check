# Claim provider budget validation - 2026-12-12

## Result and scope

The observed Groq account had both exhausted TPM (429) and a request larger than
its TPM allowance (413). This patch retains the configured model/allowance and
implements bounded smaller whole-sentence requests, low GPT-OSS reasoning effort,
header-directed waits and safe distinct errors. EVIDENCE_SEARCH_ENABLED does not
control Claim Extraction. No Dashboard, discovery, classification or publication
work is included. Canonical Desktop source and User servers remain unchanged.

## Actual checks

| Check | Command | Result |
| --- | --- | --- |
| Focused Claims | socket-free runner: test_claim_budget.py test_claim_extraction.py test_claim_storage.py -q | 107 passed in 34.52s, before the two added save-integrity cases |
| Save integrity | same runner, test_claim_storage.py -k 'failed_later_batch or failure_diagnostics' -q | 2 passed in 2.50s after meaningful corruption red |
| Full backend | python run_offline_tests.py -q | 761 passed in 108.32s |
| Full frontend, final 200s timeout | node node_modules/vitest/vitest.mjs run | 232 passed, 22 files, 55.93s |
| TypeScript | node node_modules/typescript/lib/tsc.js --noEmit | passed |
| Scoped lint | node node_modules/eslint/bin/eslint.js src/lib/data-source/evidence-live.ts src/app/evidence-flow.test.tsx | passed |
| Live-mode optimized build | node node_modules/next/dist/bin/next build | compiled; TypeScript and all routes passed |

Backend checks use a temporary socket-free selector runner because this agent
sandbox denies Windows event-loop socketpair. It is never installed in the app.
Tests execute real public ASGI routes/application/fences; external Groq/Appwrite
HTTP and browser fetch are synthetic. Fresh source uses existing dependencies,
dummy test settings and no copied env/Git/backups. Native User pytest/npm checks
remain required after installation; these are agent snapshot results.

Public red -> green includes grouped 413 (503 before split), proven length
truncation (502 before split), supported reasoning control absent before fix,
rate wait/headroom, stored-success diagnostic corruption (200 -> 502), and client
timeout. Bound/privacy cases cover invalid Retry-After, a repeated 429, wait past
deadline, zero-call initial budget rejection, combined repair ceiling, unclipped
long single sentence, truncation followed by 429, zero writes after later failure
and one final atomic save with exact committed replay after a fresh app.

## Reviews and artifacts

Correctness/security and complexity reviews were recorded separately. Existing
grounding/segmentation/proposal/provenance/replay ASTs and ClaimStore bytes are
unchanged. Shared glossary definitions match. All 33 backend/6 frontend debt
markers have revisit triggers. Structural backend graph is 1388 nodes/2773 edges;
frontend 509/717 (no topology change). All original non-code nodes were preserved:
545 backend and 94 frontend. No semantic documentation/PDF extraction is claimed.
An initial graph helper omitted the Windows main guard and failed; it was fixed
and the final structural verification passed. No production code was affected.

## Remaining validation

No actual Groq call, new saved Claim, browser live run, canonical installation,
remote push/merge or deployment was performed for this patch. Offline tests do
not establish semantic accuracy, actual latency/cost, or that every article fits
four calls/100 seconds. Source code-point targeting is not exact token counting;
other apps/processes may consume the shared account allowance. Explicit limits
fail honestly rather than clipping text, saving a partial result or guessing.

The installer uses reviewed pinned manifest/payload/target hashes, exact allowlist,
linked-path rejection, backups and repeat safety. Desktop is read-only to the
agent. Native installer execution is not claimed; User CheckOnly/install/restart
and a bounded actual extraction remain pending. Existing actual env is untouched;
set process CLAIM_TIMEOUT_SECONDS=100 when starting to override an older 20.
