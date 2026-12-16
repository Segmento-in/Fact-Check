# Tickets: one selected Claim first

Order approved by the User on 2 December 2026. Local working labels, not remote
issue IDs. See SPEC.md. Work one behavior slice at a time.

## M1. Inspect one automatic retrieval attempt

**Blocked by:** none; saved IDs and existing retrieval API are available.

**What it delivers:** a bounded check that identifies whether automatic discovery
can supply pages to the already working capture/selection path.

- [x] Read current canonical code, actual latest result and existing limits.
- [x] Run one explicit NewsData/LLM retrieval using the existing selected Claim.
- [x] Retain HTTP status, queries, safe planner diagnostics, per-query counts,
      captured URLs, exact passages, problems, exclusions and elapsed time.
- [x] Verify returned IDs and unchanged saved Claim; no passages to check offsets.
- [x] Decide from the actual result: one narrow proposed query correction,
      or an explicit coverage limitation. No blind retries/prompt patches.

Actual result: only the original TOI URL retained, correctly excluded; no page
capture attempted. See LIVE_RETRIEVAL_REVIEW.md. Automatic usefulness is unproven.
The current agent cannot open the user's localhost socket; the User ran the helper.

## M1a. Broaden an event phrase without inventing words (approved)

**Blocked by:** M1 (complete), agreement to extend whole-anchor subset semantics (received).

**What it delivers:** a second search can use a shorter exact event span while
retaining identifying context, rather than repeating an unnecessarily long phrase.

- [x] Agree the narrow validation/preservation rule before code changes.
- [x] Existing search HTTP test: meaningful failure, minimal implementation, green.
- [x] Independent cases, negation/names/numbers/dates, invalid plans and budgets.
- [x] Focused/full backend checks and separate correctness/complexity review.
- [ ] Guarded install/native check; one live attempt after code is verified.
- [ ] Record failure or useful non-origin passages honestly; no blind retry.

Implementation changes one application source file. Public HTTP red: expected
200, got 502; green: 1 passed. Focused 123 passed in 9.10s; full isolated backend
576 passed in 67.11s. No native/live claim for this new patch. It accepts only
three literal trailing occurrence suffixes, preserving the first anchor and
all other retained anchors. See the dated backend validation for exact limits.

## M2. Article URL to visible evidence for one selected Claim

**Blocked by:** existing extraction/storage/retrieval contracts (complete).
M1 determines live readiness and whether a targeted backend correction is needed;
it does not block implementing honest UI empty/failure states.

**What it delivers:** paste an Article URL, view saved Claims, select one, search
using an existing provider and read actual returned passages and links.

- [x] Reconcile live submission with evidence output, without a fabricated report.
- [x] One selected Claim; original context/warnings and explicit acknowledgement.
- [x] Preserve extraction retry identity; no automatic extraction/search retry.
- [x] Actual quotes/URLs/date; partial/empty/technical-failure states are distinct.
- [x] HTTP-boundary UI red/green, existing frontend checks and scoped review.
- [ ] Guarded installation and live check; no secrets or unrelated changes.

## M3. Small passage-classification pilot

**Blocked by:** useful captured passages; approved public contract, judging
readiness policy and call budget. Frontend completion is not a backend blocker.

**What it delivers:** one Claim's passages receive code-checked Stances and exact
quotes. This is Stage 4 only; no code-generated Verdict or report yet.

- [ ] Settle flagged-Claim readiness without reusing discovery acknowledgement.
- [ ] Scope one bounded Judge call and validation/failure behavior.
- [ ] HTTP behavior red/green, grounding and invalid-output rejection.
- [ ] Small held-out pilot; state findings and limits before wiring labels to UI.

## Deferred work

Improve measured discovery misses or passage relevance only when a first-version
acceptance failure warrants it. Semantic copies, all-Claim processing, Stage 5/6,
report persistence and production readiness remain separate future Tickets.


## M1a live closure and approved M1b Source targeting

M1a installed: nine non-graph payload hashes match, graph regenerated on User
machine. User reports native suite/restart completed; no new raw native pytest
summary supplied. Actual second retrieval:HTTP200/no_usable_passages8.138s;
shortened event expression used,81reported matches for broader expression, ten
examined/ten filtered, no new retained page. Only first-query TOI origin retained
and correctly excluded; no capture attempted. Saved Claim unchanged.

**M1b blocked by:** M1a measured result (complete), targeted-discovery decision
(approved). Existing public search/retrieval seams and saved IDs are settled.

**What it delivers:** NewsData searches approved Sources before broad result pages
fill the bounded slots, using one broader expression in two five-domain requests.

- [x] Official V2 source_url capability and five-domain bounds checked.
- [x] HTTP behavior red (no_candidates instead of candidates_found), green.
- [x] Same two-request ceiling, unchanged model/input validation and no fallback.
- [x] Scope diagnostics, filtering/dedup, failures, warnings/read/exact replay.
- [x] Retrieval composition/origin exclusion/exact passages via external fixtures.
- [x] Full final583passed42.50s isolated, focused92passed4.78s; separate review and guarded18-path delivery validation.
- [ ] Native installation/testing and ONE live retrieval result.

No other Ticket is completed by this patch. M2 remains next; M3 needs an explicit
Judge/readiness/budget decision. This does not certify arbitrary-article coverage.


## M1b live outcome and M1c safe provider diagnostics

User reports installing/testing/restarting M1b; all non-graph payload hashes
match. Three actual live attempts returned provider_unavailable503, not a planner
rate-limit reason. No pages captured; saved Claim unchanged. The upstream status
was hidden; do not attribute these failures to Groq, quota or a specific rejected
Source without the new detail. Pause blind retries.

M1c is necessary to the authorized error investigation at existing public HTTP
seams: additive provider_issue records NewsData status/failed group/fixed kind,
no raw private response. Underlying rejection remains unresolved. Model/provider
budgets, gates and Source targeting are unchanged. See dated provider diagnostics.

- [x] Public behavior red: required safe detail missing; green after minimal change.
- [x] HTTP/transport/JSON classes, two Source groups, privacy and retrieval.
- [ ] Final full check/review/guarded delivery and one deliberate live diagnostic.
- [ ] Fix only the actual observed upstream cause, or explicitly park the provider.

M2 frontend/M3 classification still separate; no automatic finder success claimed.


## G1. Approved experimental Google discovery

**Blocked by:** bounded public feasibility proof and explicit user approval(both
complete). NewsData's actual group0 upstream422 is parked; no guessed fix.

**Delivers:** explicit google_news discovery resolves publisher URLs and composes
with existing capture/passages. Keep the other adapters. No new package, proxy,
CAPTCHA bypass, retry, table/write, Judge/report or frontend implementation.

- [x] Actual RSS found the HT report; one public batch resolved its real URL.
- [x] Existing HTTP seam red422 unsupported-provider -> green publisher Candidate.
- [x] One RSS/three page reads/one batch; shared exact Source fence, explicit failures.
- [x] Protocol ID matching, URL/byte/deadline/challenge limits and saved flags.
- [x] Retrieval composition, origin exclusion and exact source-linked passages.
- [x] Full isolated627passed121.60s; focused189passed17.93s; standard-Windows-loop
      Google29passed8.45s in the isolated copy. Native canonical/live still pending.
- [x] Separate final reviews, structural graph and guarded installer checks.
- [ ] Canonical native installation/suite and one saved-Claim Google live check.

After useful automatic non-origin passages, stop discovery improvements and do
M2 article input/Claim selection/evidence display. M3 Stage4 readiness/call budget
remains a separate decision. Do not fabricate reports to reuse old live submit.


## G1 installed outcome and G1a approved correction

G1 installed by User, native tests reported passing,15non-graph hashes verified;
running OpenAPI exposes google_news. Real llm request failed before provider
with anchor_too_many_tokens. Explicit deterministic Google request resolved two
original-story URLs correctly excluded, no usable non-origin passages. Stop
blind retries and leave NewsData422 parked. See dated Google/phrase records.

G1a blocked by that measured result and narrow decision(both complete). User
approved selecting numbered, Python-generated short phrases instead of offsets.
Same public seams, exact Claim text, warnings and request/deadline budgets.

- [x] HTTP behavior red502instead200, same tracer green.
- [x] Small application change; external fixture wire migration only.
- [x] Invalid choices, signed/date/Unicode/name/negation, bounds and unsafe text.
- [x] Role/broadening/duplicate rules, saved read/replay and retrieval composition.
- [x] Focused231passed7.51s; isolated full639passed38.93s; standard Windows
      event-loop12newcases passed1.51s in isolated source. No live quota in tests.
- [x] Separate reviews, structural graph and guarded delivery checks.
- [ ] Canonical native installation, suite and restart.
- [ ] One deliberate llm Google retrieval after installation/restart.

M2 frontend remains next after useful retrieval; no fake reportId or Claim truth
approval. M3 readiness/route/call budget requires separate scope.


## G1a installed result and G1b single-query alignment

G1a: User native suite 639 passed in 39.43s, backend restarted; all 15 non-graph
installed files verified. One actual llm attempt returned planner_weak_query
with broader_query_drops_roles_or_adds_anchors/query 1, before Google calls.
Saved Claim unchanged. Useful automatic non-origin passages remain unproven.

G1b is a narrow alignment with the already approved Google single-query budget.
Blocked by the measured G1a result (complete). Request exactly one broad model
query for Google and reject an unexpected pair; retain existing grounding and
other-provider pair policy. Existing public search/retrieve seams are reused.

- [x] HTTP behavior red: two-query Google plan accepted instead of rejected.
- [x] Minimal count/schema/instruction alignment; same tracer green.
- [x] Valid, duplicate and role-changing unexpected pairs rejected before search.
- [x] Valid single Google query, other-provider pairs and llm retrieval composition.
- [x] Full/focused checks, separate reviews, glossary/debt and structural graph.
- [x] Guarded 14-path delivery checks; Desktop CheckOnly only.
- [ ] User native installation/suite/restart and one deliberate Google live check.

No new public request, model call, fallback, provider, table or later-stage
scope. M2 remains next after a useful automatic non-origin exact passage.


## M2 implementation and verified entry state

G1b installed: User native 646 passed in 34.79s and restart. One actual Google
retrieval returned passages_found in 10.007s, an excluded original, one HT page,
two exact passages, unchanged Claim and valid Unicode offsets. E1 is useful for
location; E2 is weaker. Discovery tuning stops for this iteration.

M2 is the previously approved Article URL/one selected Claim screen, using the
existing three APIs and a live Data Source capability. No report ID or judgment.

- [x] UI/HTTP red then green; new requests use actual saved IDs.
- [x] Exact failed-save key/text retry, no URL refetch; new intent gets a new key.
- [x] Original context/proposals/flags, per-Claim acknowledgement and no auto search.
- [x] Real Unicode-grounded passages/links/dates; partial/empty/failure distinctions.
- [x] Existing sample mode and report illustrations remain separate.
- [x] Full 231 frontend tests, TypeScript, scoped ESLint, production build.
- [x] Two live-mode fixture browser checks at desktop/mobile with Axe; 21 existing
      sample browser cases pass. Screenshots inspected. No live quota in UI tests.
- [x] Glossary/debt/structural graph and separate correctness/complexity review.
- [x] Final 21-path guarded delivery checks; canonical Desktop CheckOnly only.
- [x] One real UI run: 580 words, 31 saved Claims, two HT passages; all three APIs 200.
- [ ] User Desktop frontend installation/native checks/start.

M3 remains a separate passage-classification pilot requiring a judging-readiness,
HTTP contract and call-budget decision. Discovery acknowledgement is insufficient.
No remote issues, commit/push/merge, deployment or new Appwrite tables are implied.


## Current closure, 2 December 2026

Earlier unchecked install/live boxes above are historical checkpoints. Current
G1b is installed and its native suite/restart plus actual Google retrieval are
verified. M2 implementation, isolated frontend checks, real UI acceptance and
guarded delivery are complete. Final frontend run: 231/22 files passed in 35.91s.
The only M2 action remaining is User installation/native frontend check/start.
Use selected-claim-screen-20261202/delivery; do not reapply older installers.
No further live provider tuning is required for this demonstrated first flow.
Arbitrary-article coverage, weaker lexical passage matches and independence remain
limits; Stage 4 still requires its own readiness, contract and budget agreement.
