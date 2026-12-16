# M2: live selected-Claim evidence screen — 2 December 2026

## Delivered behavior

Live mode on the existing Check Page accepts an Article URL, extracts Article
Text, extracts/saves Claims, lets the User select exactly one, then explicitly
finds source passages. Original sentence, preceding context, proposal spans and
review notes stay available. The acknowledgement is next to Find sources and
never clears warnings or approves judging. Long Claim lists scroll rather than
pushing the required acknowledgement below every Claim.

Existing Data Source has an optional evidence capability using the existing
three HTTP APIs. The report-returning submitCheck/getReport contract remains
unavailable in live mode. No fabricated report ID, Stance, Verdict, Confidence,
independence count or history is produced. Existing sample mode stays separate.
No backend application, Source policy, storage schema/table or dependency changed.

Exact failed-save retry reuses its UUID v4 key/text without another URL fetch.
A deliberately new extraction gets a new key. Search takes the returned saved
Content/Claim IDs, explicit provider/strategy/acknowledgement and known origin.
Selection, URL and option changes never start a search. No automatic retries,
fallback, all-Claim loop or extra provider/model work is added by the screen.

## Real acceptance proof

User native backend: 646 passed in 34.79s and restart. Verified all 11 non-graph
G1b files. First saved-Claim Google run returned HTTP 200/passages_found in
10.007s: 19 RSS items, TOI/HT candidates, excluded TOI original, one captured
475-word HT page, two exact passages, unchanged Claim and valid Unicode offsets.
Discovery tuning stopped after this useful bounded pilot; E2 remains weaker.

One additional explicitly announced REAL UI run used the writable live frontend
at localhost:3000 against the User's actual backend, with no fixture responses.
The supplied TOI Article URL produced 580 words, saved 31 Claims, and returned
two real HT passages for the selected location Claim. All three POST operations
returned HTTP 200. The Claim and both review reasons remained unchanged; both
code-point offsets were valid and two blockquotes appeared in the actual screen.
The run took about 39 seconds including screen interactions, not a benchmark.

Saved Content ID: a1fc7b2134834f148ac18da237d1bd70.
Selected Claim ID: 954332395eac5f6885167a7eae8656c5.
Flags: needs_review=true, context_restored and unclassified_text.
Receipt and viewport screenshot: proof/real-ui.json and proof/real-ui.png in the
selected-claim-screen-20261202 working area. This intentionally saved ONE new
extraction; no older record was rewritten. No judging request occurred.

That real run exposed a long-list usability issue. Only layout was then changed:
the Claim list scrolls and review acknowledgement sits beside the search action.
A 31-Claim fixture reproduced the inaccessible checkbox before the fix and passed
after it. No second real extraction/search was spent on the layout check.

## Actual validation

Fresh 73-path canonical snapshot; only existing dependency files reused in the
writable runtime. Baseline: 213 tests/21 files passed in 42.70s.

UI/HTTP tracer: missing live Article URL control failed, 1 failed in 4.63s;
same complete URL/save/select/acknowledge/passage flow passed in 5.88s.
Additional HTTP red: a contradictory HTTP 503/body-ok response was displayed as
success. Runtime status check added; the two cases passed in 8.76s. Eighteen new
DOM/HTTP cases cover exact key retry/new intent, schema-1/2, sensitivity alone,
warning reset, no auto search, partial/empty/503, mismatched IDs/flags, unsafe
links/Unicode offsets, unsaved/empty Claims, changed URL and bounded timeout.
NEW tests replace external fetch/framework boundaries, never our Data Source
or application methods; legacy sample tests retain their existing fixtures.

The first full run caught use of a reserved Verdict color outside vocabulary.
Changed to neutral styling without relaxing the guard. Browser Axe then caught
4.49:1 contrast in a small Claim label; used the existing darker text token.
Both browser widths passed Axe without exclusions. The 31-Claim regression then
failed with checkbox viewport ratio 0, and passed after the bounded-list/layout
fix. A prior connection-refused setup attempt is retained separately, not counted
as its behavior red. Browser tests intercept all API replies; they spend no quota.

Final layout checks: focused 36 passed in 24.47s; full 231/22 files passed in
59.71s. Desktop 1280px with 31 Claims and mobile 390px browser checks both passed
in 17.8s, including Axe and no horizontal overflow. Screenshots inspected.
Existing sample browser suite: 21 passed in 50.3s. These use an isolated Chrome
profile and mock only external HTTP, not the User's browser tabs.

TypeScript and scoped ESLint passed with exit 0, including the new browser files.
Optimized live-mode Next build passed after the final layout change, including
its TypeScript check. Sample mode is pinned in Vitest setup; live HTTP tests
explicitly opt in, so public local launch settings cannot change sample tests.
Final full run after that setup clarification: 231 tests/22 files passed in
35.91s; proof/frontend-full-native-mode-safe.txt retains the actual output.
No backend test rerun was necessary for documentation-only changes here.

## Environment verification limits

The earlier dependency-only copy omitted extensionless CLI files, .d.mts and
Next .jsonc/font assets. Restored the SAME installed package files into the
writable copy: no npm install, package/version/configuration change or TLS bypass.
The initial startup errors and failing outputs remain in proof. Own test servers
were stopped through their sessions; the User's backend/browser were untouched.
CIM inspection was unavailable and was not needed. Final browser runs used an
explicitly managed isolated server to avoid cleanup hangs; all tests completed.
Next's generated next-env declaration was restored to canonical bytes and is
excluded from delivery. No dependencies, build outputs or actual env files ship.

Actual CORS preflight returned 200 and allowed localhost:3000 plus content-type
and idempotency-key. No credential setting, model call or storage write was used
for that check. Private provider/Appwrite keys remain backend-only.

## Correctness and security review

The browser requires real saved IDs and rejects changed selected-Claim identity,
context/review notes, wrong Content IDs, duplicate Claim IDs, unsafe link schemes,
inconsistent page metadata or non-exact Unicode passage offsets. It renders
source strings as React text, never raw HTML. Publisher links are HTTPS without
credentials and use noopener/noreferrer/no-referrer. The backend still owns
Source eligibility, SSRF/redirect/access checks and all acquisition budgets.

Empty, partial, technical failure and malformed-response states remain distinct.
Acknowledgement resets on a different Claim and never writes review resolution.
No current warning means neither truth nor sufficient context. No speculative
success/report state is derived from a provider timeout or missing Evidence.

## Complexity and debt review

Existing React state, fetch, AbortController, URL and the Data Source are enough.
No global state library, schema package, new service, credentials or endpoint.
Removed unused view metadata fields during review; retained provenance checks.
Old report stubs are deliberately kept until real reports exist, with corrected
debt triggers. Browser retry/selection state remains in memory; a refresh/resume
screen is separate while backend Claims remain durable.

Lean already. Ship. Net lines removable: 0.
Frontend debt harvest: 6 markers, 0 without revisit triggers.

## Architecture and readiness

Frontend structural graph refresh preserves old non-code knowledge; no semantic
document/PDF or editable diagram refresh is claimed. An initial Windows helper
omitted its __main__ guard and fell back to sequential extraction; the helper
was corrected and the final refresh completed normally. The six stages and
shared glossary definitions are unchanged. Final graph: 509 nodes, 717 edges,
35 communities; 94 existing non-code records preserved. Stage 4 classification still needs
its readiness/route/call-budget decision; discovery acknowledgement is not one.

Real UI acceptance above used the writable source copy. The Desktop frontend
installation/native frontend run remains pending. Keep the backend running and
use the guarded installer, then start the frontend in live mode. No new extraction
or provider check is needed just to verify installation. No commit, push, merge,
deployment, remote issue, new database table or production access is authorized.


Guarded delivery validation passed under Windows PowerShell 5.1: check-only,
21-file installation into a writable fixture, scoped backup, repeat safety,
unexpected-edit rejection, damaged-payload rejection and pinned manifest/path
rejection. Unrelated fixture files stayed unchanged. Desktop was checked only;
no mutating installer ran there. The launcher is syntax-checked only, since
starting the canonical frontend would write outside the allowed working area.
