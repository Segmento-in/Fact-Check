# Tickets: durable Claims before Evidence Retrieval

Work one Ticket at a time. Tickets 1, 2, 2a, 2b, 2b.1 and 2c are approved for implementation. Later
items are a proposed roadmap, pending their own contracts and acceptance criteria.

## 1. Save and reload grounded Claim Records

**What to build:** Successful Claim Extraction can persist original Content and
Claim Records in dedicated tables of the existing Pulse Appwrite database, then
reload them after a backend restart.

**Status:** Complete for local/dev, 2026-11-29.

**Blocked by:** None; installation, private configuration and real smoke test completed.

- [x] Preserve existing stateless mode until storage is explicitly enabled.
- [x] Durable IDs, exact input, offsets, context, skips and review flags survive fresh-app reload in offline HTTP fixtures.
- [x] Adapter uses one transaction and enforces limits without truncation; real one-Claim save/reload passed (failure atomicity remains offline-tested).
- [x] Committed retries reuse saved records; conflicting input is rejected.
- [x] Storage/provider failure never becomes successful empty extraction.
- [x] Local/dev access only; fixed table IDs; no Pulse routing or public permissions.
- [x] Behavior-level red/green proof, focused/full suite, correctness/security and complexity reviews.
- [x] Glossary, deliberate limits and architecture status updated.
- [x] Both private Appwrite tables, eight columns and Content index created and read back Available; existing Pulse table metadata unchanged.
- [x] User-run real save/read/restart/retry smoke passed and recorded separately from offline tests; scoped Appwrite metadata shows one Content row and one linked Claim row.

Native user proof: **234 passed in 27.78s**. Detailed live output and limits:
`backend/CLAIM_STORAGE_VALIDATION_2026-11-29.md`.

## 2. Search Candidate Pages for one saved Claim

**Blocked by:** Ticket 1 (complete).

**Status:** Installed locally; User's real NewsAPI empty-result smoke passed
in 5.88s. Useful Candidate Page output and a native full-suite summary for this
installed search version remain unreported. Public HTTP seam approved by User.

**What it delivers:** POST /api/evidence/search loads one saved Claim, validates
grounding and review readiness, and discovers Candidate Pages through NewsAPI.
Only trusted HTTPS page URLs are retained. Results are not Evidence.

- [x] Saved Content/Claim membership and grounding checked; caller cannot replace text or flags.
- [x] Review-required Claims pause with unchanged context and no provider call.
- [x] Deterministic baseline: at most two bounded literal queries; names, numbers, dates and negation preserved.
- [x] Fixed domain policy, strict URL checks, exact URL deduplication; no page fetch.
- [x] Empty success, partial/provider failure, quota denial, timeout and malformed replies distinct.
- [x] Local/dev opt-in, bounded concurrency/download/deadline, no redirects/proxies or raw provider logs.
- [x] Public behavior TDD, focused/full suite and separate correctness/security/complexity review.
- [x] Both glossaries, limits/triggers and architecture note updated; code graph refreshed in validation copy.
- [x] User installed delivery and verified one real successful empty NewsAPI search.
- [ ] Record native full backend suite output after search installation.
- [ ] Record real provider compatibility and usable trusted page URLs; do not claim live search quality from offline fixtures.

NewsAPI uses existing configuration/dependencies; its development plan/window
is not a production or all-domain retrieval solution. See the search contract
and validation record. Capture, passages and orchestration remain separate.

## 2a. Discover trusted publisher URLs through Wikipedia

**Blocked by:** Saved Claims (Ticket 1) and existing stage-search contract (Ticket 2), both available.

**Status:** Installed by User; current source includes the Wikipedia adapter and
the User supplied a successful empty Wikipedia search. Native full-suite summary,
elapsed time and useful trusted publisher URLs remain unreported.

**What it delivers:** provider=wikipedia on the existing search endpoint finds
background pages and original outbound URLs on the existing eight-site policy.
Wiki page identity/title/URL is kept as discovery provenance; no Wiki Evidence.

- [x] Reuse saved grounding, uncertainty, local access and public HTTP seam.
- [x] Deterministic Wikipedia path needs no new key, dependency, table, model call or provider fallback.
- [x] Bounded serial official API calls; strict page identity, URL and reply validation.
- [x] Unknown publisher headlines stay null; outbound links are not called citations.
- [x] Empty, malformed, partial, rate/denial/lag, timeout and cancellation paths checked.
- [x] Meaningful red/green, full suite and correctness/security/complexity review recorded.
- [x] Shared glossary, debt triggers, architecture note and isolated code graph updated.
- [x] User reports installation; current source and successful empty Wiki response confirm the adapter.
- [ ] Report native suite after Wikipedia installation.
- [ ] Record elapsed time and useful trusted publisher URLs; empty responses are not retrieval-quality proof.

See WIKIPEDIA_DISCOVERY_SPEC.md and its contract/validation record. DuckDuckGo
HTML is parked after the confirmed User-run bot challenge, without bypass.

## 2b. Plan bounded grounded searches for one saved Claim

**Blocked by:** Saved Claims and the existing search endpoint (available).
**Status:** V1 installed by User; live Groq/NewsAPI compatibility confirmed by
a successful empty response. Useful retrieval remains unproven. Prompt v2 is
tracked in 2b.1; a native full-suite summary remains unreported.

**What it delivers:** Optional query_strategy=llm uses one Groq call to propose
up to two grounded Search Queries. Python validates exact token spans, renders
provider syntax and returns existing Candidate Pages plus filtering counts.
Deterministic requests keep their original queries and spend no planner quota.

- [x] Same saved-ID, local-access and review gates; no Claim rewrite.
- [x] One bounded planner call; strict structure/grounding, explicit failure.
- [x] Existing providers and eight-source policy; Wikipedia background only.
- [x] Per-query reported-match, examined, filtered, duplicate and retained counts.
- [x] Public HTTP red/green tests with external boundary fixtures only.
- [x] Correctness/security and complexity review; glossaries, debt and architecture note.
- [x] User installed v1 and supplied one live model/search response; both queries reported zero matches.
- [ ] Native full suite and usable Candidate Page quality evaluation.

See EVIDENCE_QUERY_PLANNER_SPEC.md and EVIDENCE_QUERY_PLANNER.md.

## 2b.1. Keep short identifying context in LLM searches

**Blocked by:** Installed Query Planner (2b, available).
**Status:** Approved by User; implemented and offline-tested in guarded delivery.
**What it delivers:** Prompt v2 and small query-shape checks reject long/generic
fallbacks before search. A broader subset must keep the model's declared first
two subject/context anchors. Original Claim and provider/source budgets remain.

- [x] Observed wedding output reproduced through public HTTP before the fix.
- [x] Short distinct anchors, retained broader context and equivalent-query quota checks.
- [x] Explicit weak-plan failure; no automatic repair/fallback or new provider.
- [x] Offline multi-shape checks; live held-out protocol provided separately.
- [x] Correctness/security and complexity review, glossary, debt and architecture note.
- [ ] User native installation/suite and actual v2 live response/quality trial.

See EVIDENCE_QUERY_QUALITY_SPEC.md and EVIDENCE_QUERY_QUALITY_EVALUATION.md.

## 2c. Restore approved regional-source coverage and add NewsData

**Blocked by:** Existing saved Claim/search seam (available).
**Status:** User approved regional Source expansion and confirmed NewsAPI free.
Implemented/offline-tested; native install and actual live retrieval pending.
**What it delivers:** Ten-source eligibility, independent generic-context guard,
provider=newsdata with existing key, strict bounded metadata discovery and
coverage_note explaining plan/index limits. One-command native live self-check.

- [x] Actual public matching reports found; prior source/freshness limits recorded.
- [x] New Source eligibility approved; parent/sibling/lookalikes stay ineligible.
- [x] Observed context bug and new provider behavior demonstrated red -> green.
- [x] No provider failure becomes empty success; no partial result/fallback.
- [x] No secret inspection, new dependency, database write or frontend work.
- [x] Correctness/security and complexity review, glossaries, debt, architecture note.
- [ ] User-run native suite and actual new-provider Candidate Pages; no live success inferred from fixtures.

See EVIDENCE_COVERAGE_SPEC.md and SOURCE_POLICY_2026-11-30.md.

## 3. Capture one allowed page safely — proposed

**Blocked by:** Ticket 1; not Ticket 2 (can start with an explicitly supplied allowed URL).

**What it delivers:** Validate all destinations, fetch safely and retain original
page text and provenance. Page-date handling must be specified; never fabricate dates.

## 4. Select grounded Evidence passages — proposed

**Blocked by:** Ticket 3.

**What it delivers:** Select 2–3 relevant passages, preserve exact locations and
provenance, and group copies. No Stance or truth judgment.

## 5. Retrieve Evidence end to end — proposed

**Blocked by:** Tickets 2 and 4.

**What it delivers:** One saved Claim drives search, capture and passage selection;
no-results, partial success and technical failure remain distinct. Internal Python
services are composed directly, without calls to the backend's own HTTP endpoints.

## Ticket: expose weak Search Plan validation failures - 2026-11-30

Public seam: existing POST /api/evidence/search. External Groq, Appwrite and
search HTTP mocked. Add fixed planner_issue.rule/query_index only on existing
planner_weak_query errors; retain status, reason, no-search behavior and budgets.
No raw model output or secrets. Exact curly-apostrophe Claim has a valid
grounded offline path. Full proof and limits: PLANNER_DIAGNOSTICS_2026-11-30.md.
Native installation and live model/search usefulness remain pending.


## C1.1. Retain explicit missing-reference warnings - 2026-12-01

**Blocked by:** V0 source/baseline verification (complete).
**Status:** User approved this narrow corrective scope on 2026-12-01.
Installed and verified on Desktop. User native suite: 457 passed in 22.01s;
backend restart confirmed. No publication is authorized.

**What it delivers:** New extractions flag whole-word `my`, `him`, `them`,
`hers` and `theirs` for unresolved-reference review, preserving exact text,
source context, saved identity and the existing search gate.

- [x] Real HTTP assertion failure before each warning correction; green proof retained.
- [x] Sample-derived and independent examples, word-boundary controls.
- [x] New flags survive saved read, fresh-app reload and committed retry.
- [x] Legacy schema-1 records retain historical flags without model work.
- [x] Newly flagged saved Claims return 409 before planner/provider calls.
- [x] Focused/full offline checks and separate correctness/security/complexity review.
- [x] Glossary, deliberate limits, architecture note and isolated code graph.
- [x] User-run installation, native suite and backend restart (457 passed in 22.01s).

No complete coreference claim or readiness relaxation. Restoration/coverage,
heading/poll extraction, review resolution and later pipeline stages remain
separate, unimplemented corrective proposals. See the dated validation record.

## C1.2-A/B. Precise restoration warnings and retained available tags

**Status:** User approved A followed by B on 2026-12-01. Both implemented and
verified sequentially in a fresh isolated snapshot; native installation remains
pending for this new delivery. No publication is authorized.

**Blocked by:** A has no blockers; B followed A's focused/full checks and review.
Detailed local decomposition and proposed downstream dependencies are recorded
in `claim_context_c12.md`; no remote issues or approved later-stage work implied.

- [x] A: real HTTP red -> green; only returned partial spans get the partial warning.
- [x] A: genuine model-classification gaps and all blocking uncertainty remain.
- [x] A: current saved read/restart/retry, historical schema-1 flags and 409 preserved.
- [x] B: real HTTP red -> green; available non-null model tag survives merging.
- [x] B: reversed proposal order, null/equal controls, separate locations and saved replay.
- [x] Separate correctness/security and complexity review; focused/full checks for each slice.
- [x] Relevant glossary, debt, architecture notes, code graph and raw proof.
- [ ] Native installation, native suite and backend restart for C1.2-A/B.

Conflicting non-null tags, atomic assertion/overlap representation, page widgets
and discovery-readiness policy remain separately scoped. Current gate unchanged.

## Continuation status and approved decomposition - 2026-12-01

C1.2-A/B are installed; User native suite 473 passed in 49.62s and backend/docs
startup succeeded. Earlier pending-install checkboxes above are historical.

The User subsequently approved proposal provenance/schema-2 compatibility,
explicit request-local warning acknowledgement, URL-only capture, saved-ID
passages/retrieval and conservative exact Copy Groups. Local implementation
decomposition and per-slice proof are in evidence_retrieval_20261201.md and
backend/EVIDENCE_RETRIEVAL_VALIDATION_2026-12-01.md. No remote issues were published.
Ticket 3 capture, Ticket 4 bounded passages/exact copies and Ticket 5 orchestration
are implemented in the isolated delivery; native installation and live usefulness
remain open. Retrieval performs no database writes. Later architecture stages,
atomic semantic identity/conflicting non-null tags and frontend remain separate.
