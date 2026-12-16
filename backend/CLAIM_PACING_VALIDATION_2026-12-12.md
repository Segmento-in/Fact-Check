# Claim request pacing validation - 2026-12-12

## Observed failure and scope

Read the User-requested signed-in Groq profile and current installed canonical
source. No key values, private env files, new AI calls or saved Claims were used.
Groq logs: 200 at 12:34:08 (2793 input/4096 output), 12:34:18 (1719/2605),
12:35:22 (1758/2103), then 429 at 12:35:27 IST. Latest tooltip: 8000 TPM,
3403 used, 5345 requested, historical 5.61-second retry instruction. The current
live failure is not resolved by the earlier installed patch.

The code compared headroom only to 4096 reply tokens. 4597 remaining exceeds
that threshold but does not fit the measured 5345 request. Four total calls
also explain why the last rejection has no eligible fifth retry. The sequence
is consistent with the single reported extraction, not request-ID correlation
proof; a 4096-token HTTP 200 alone does not prove its finish_reason.

## Change

Pace each next request using serialized prompt UTF-8 bytes + 256 chat-template
margin + completion cap. System instruction/schema/context/repair text count.
Cap pacing target at a positive provider TPM allowance and honor its reset hint.
This conservative scheduling estimate is not an exact tokenizer/capacity proof.
User approved AI/browser waits of 180/280 seconds. Four calls, configured model,
4096 completion tokens per call and 16384 reserved generation tokens remain.
Real provider validation and existing bounded failure/retry/splitting remain.

## Actual validation

| Check | Actual command | Result |
| --- | --- | --- |
| Regression red | python run_offline_tests.py tests/test_claim_pacing.py -q | failed: 503 instead of complete 200 |
| Initial Claim-focused green | runner: test_claim_pacing.py test_claim_budget.py test_claim_extraction.py test_claim_storage.py -q | 110 passed/51.99s before five additional pacing cases |
| Full backend, including all six new cases | python run_offline_tests.py -q | 767 passed/168.93s |
| Browser timeout red | vitest evidence-flow.test.tsx, slower Claim extraction test | old 200-second client aborted before new wait |
| Full frontend | node node_modules/vitest/vitest.mjs run | 232 passed/22 files/132.51s |
| TypeScript | node node_modules/typescript/lib/tsc.js --noEmit | passed |
| Scoped lint | eslint evidence-live.ts evidence-flow.test.tsx | passed |
| Optimized live-mode build | node node_modules/next/dist/bin/next build | compiled, TypeScript and all routes passed |

Backend uses the same temporary socket-free asyncio runner required by this
agent's Windows sandbox. It is not installed in the app. Fresh source is copied
by allowlist without env/Git/backups/dependencies. Tests execute actual ASGI/API,
Claim fences and storage; only external Groq/Appwrite HTTP or browser fetch/time
is replaced. No live quota. The six pacing cases exercise fourth-call success
after wait, full headroom without needless rejection, malformed limit/remaining/
reset hints, and a required wait beyond the deadline with empty output.
Existing no-partial-save/restart/replay/privacy/fence tests remain green.

## Reviews/artifacts

Separate correctness/security and complexity reviews are recorded. Only
propose_batches changes among existing extraction definitions; source splitting,
grounding, Claim/provenance models, storage, review flags and replay stay intact.
The final comment marker clarifies deliberate byte estimation; it changes no
executable AST. Inventory: 34 backend/6 frontend markers, zero missing triggers.
Shared glossary definitions match. Structural graph: backend1397/2785 and
frontend511/747 nodes/edges. All original graph nodes are retained (1388 backend,
509 frontend), including 546/94 non-code nodes. No semantic/PDF re-extraction.

## Delivery/live boundary

Desktop source and User servers are untouched by the agent. Guarded local
installer has a pinned exact allowlist, manifest/payload/current-target hashes,
linked-path checks, scoped backups, write verification and repeat safety.
Native script execution is not claimed; User CheckOnly/install/restart and one
bounded actual extraction remain pending. No new remote issue/push/merge/deploy.
Actual env is unchanged; set process CLAIM_TIMEOUT_SECONDS=180 in the backend
launch terminal to override any old100/20 value. Other account traffic, missing
hints, overlong input/output or finite deadline can still produce honest failure.
No universal live completion, semantic accuracy or cost reduction is claimed.
