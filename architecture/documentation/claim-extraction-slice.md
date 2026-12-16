# Stage 2 implementation boundary: supplied Article Text to Claims

The working six-stage architecture remains unchanged. This note records the
implemented slice alongside the existing working diagram; it does not present
later stages as delivered.

| Boundary | Current implementation |
| --- | --- |
| Article URL to Article Text | Existing `POST /api/content/extract`; unchanged |
| Supplied Article Text to sentence-sized Chunks | Deterministic Python segmentation inside the Claims endpoint, preserving exact input offsets and preceding-sentence context |
| Chunks to proposed Claims | Groq JSON proposals via existing HTTPX dependency; Article Text is untrusted data |
| Claim Fence and Check-worthiness Filter | Strict structure and grounding; exact source wording; opinions/jokes/plans returned with reasons; ambiguous/partial/unclassified text retained for review |
| Output | Request-local Claim Records, skipped statements, review flags, or explicit Could Not Finish |

The API is `POST /api/claims/extract` with `{text}`. It does not fetch a link again
and does not extend the Data Source/report navigation contract. Claim Records
retain the glossary's id, Claim wording, original sentence, place in Content,
previous sentence and Sensitive Domain tag, plus machine-checked source spans.

Normalisation remains extractive. Free rewrites and uncertain pronoun resolution
are not accepted. Exact clause splits are review candidates with their full
source context. This conservative implementation is a documented limit within
the Claim Fence, not a replacement six-stage design.

Seen Before, Evidence Retrieval, the Judge/Code Fence, Verdict/Confidence rules,
Verification Reports, Editor queues and Postgres history remain outside this
Ticket. A review flag is only output data; no editor workflow is implemented.
The primary API/debt documents are `backend/CLAIM_EXTRACTION.md` and
`backend/PONYTAIL_DEBT.md`. Frontend integration remains pending.

## C1.2-A/B: warning precision and merge metadata - 2026-12-01

The six-stage topology is unchanged. New returned partial spans carry the
partial-context warning; restored whole sentences carry restoration history.
Original model-classification gaps remain explicit even when text is restored.
Same-span merge retains an available tag when the earlier tag was empty.
Conflicting non-null tags remain a policy boundary before automated triage.

Saved schema-1 records keep their historical flags/tags; new records retain
exact text and source locations. The Stage 3 409 readiness gate is unchanged.
Atomic assertion identity, widget boundaries and readiness review remain
separate work. No passages, Judge, Verdict, report, history or diagram redraw.
Code graph refresh is recorded separately; no LLM semantic PDF/doc refresh.

## Proposal provenance and bounded Stage 3 delivery - 2026-12-01

The six-stage topology is preserved. Stage 2 new schema-2 Claims keep original
proposal spans alongside restored exact wording; schema-1 history is immutable.
Explicit request-local acknowledgement permits discovery/retrieval with unchanged
warnings and never authorizes judging. The measured Article widget correction
uses DOM structure, preserving genuine reported poll text.

Stage 3 now has safe URL-only capture, saved-Claim passage selection and bounded
search -> capture -> passages composition through Python services. At most three
serial captures and three exact passages, 60-second total ceiling, existing
shared request/held-worker bounds, explicit partial/technical states. Exact text
and final-URL Copy Groups are conservative; independence and semantic copying
remain unproven. Publication dates can be null; canonical links are metadata only.
No Evidence database writes, Stance/Judge/Code Fence, Verdict, Confidence, report,
editor workflow/history, frontend wiring or deployment. Live usefulness remains
to be measured after native installation. The diagram's old eight-site label is
superseded by the approved ten-site policy; no diagram redraw was needed.

## Measured HT page-text boundary correction - 2026-12-01

Stage 1 shared parsing now excludes the measured author-bio and standalone
related-link UI components, preserving genuine reported text and ordinary links.
Stage 3 capture/passages use that same parser and exact offsets into the newly
cleaned page. No changes to the six-stage topology, ten-source policy, saved
Claim identity/schema/warnings, model/provider budgets or retrieval contracts.
Weak passage relevance and automated discovery recall remain separate. No
Judge/Stance/Verdict/report/history/frontend work, diagram redraw or deployment.
Graph refresh is structural code only, preserving existing non-code knowledge.


## Stage 3 query extension - 2026-12-02

One selected Claim remains the approved first-version scope. The Query Planner
may shorten an event anchor by removing three literal occurrence suffixes,
while retaining the identifying anchor, grounding and existing two-query budget.
The latest automatic NewsData attempt retained only the original article; origin
exclusion worked and no publisher capture ran. This is a discovery limitation,
not a completed article-only evidence demo. See the dated backend query
broadening validation. The six stages and ten-domain policy are unchanged;
no Judge, Verdict, report, frontend integration or deployment is delivered by
this query correction.


## Stage 3 Source-targeted discovery - 2026-12-02

NewsData now searches the broader validated expression across ten approved
domains in two groups of five, within the existing two-request ceiling. Each
batch's requested scope remains in diagnostics; returned URLs are checked
locally. Origin exclusion and safe capture/passages are unchanged. This responds
to an actual origin-only discovery result, not a provider outage. See the dated
backend Source-targeting spec/validation. Six stages remain unchanged; no Judge,
Verdict, report, frontend implementation or deployment is part of this Ticket.


## Stage 3 failure diagnostics - 2026-12-02

NewsData's observed upstream HTTP status and failed Source group survive into
retrieval.discovery on failure. This resolves an observability gap after three
actual503s; it does not change Source policy, discovery/capture budgets or the
six-stage architecture. Groq planning failures remain distinct. No Judge,
Verdict/report or frontend implementation is introduced by this diagnostic.


## Stage 3 experimental Google path - 2026-12-02

Google News RSS and one bounded link-resolution batch can supply actual publisher
Candidate URLs to the existing capture/passage pipeline. One broader query,
three Google page reads and one batch; original capture/deadline/warning/Source
rules remain. This is not a Google Evidence Source or Feed extraction rewrite.
Only fetched publisher passages supply Evidence. See dated Google discovery
contract/proof. Six stages stay unchanged; no new Judge, Verdict/report or frontend.


## Stage 3 grounded phrase choices — 2026-12-02

Within the existing Query Planner, Python provides bounded exact Search Anchor
choices and the model returns request-local IDs. Code still renders/validates
Search Queries; no changes to the six stages, Source policy, capture or saved
Claim schemas. Live Google can resolve publisher URLs; the observed detailed
deterministic query found only the original story, correctly excluded. Useful
non-origin automatic passages remain unproven. No diagram or later-stage change.


## Stage 3 Google plan/execution alignment — 2026-12-02

The existing Google discovery budget is one broad RSS query. Query Planner
instructions/schema and Python runtime checks now use that same cardinality.
Other providers keep their paired-query rules. No new six-stage boundary,
diagram change, Source-policy expansion, capture bypass, persistence or later
Judge/Verdict/report stage is introduced.


## Stage 1–3 live screen connection — 2026-12-02

The live Check Page composes existing Article extraction, saved Claim extraction
and one selected Claim's bounded retrieval through the Data Source. It presents
real passages and provenance, context/review notes, acknowledgement and distinct
partial/empty/failure states. It does not route incomplete evidence to a report
ID or fill the report contract with invented judgments. Backend API/service
composition, Source policy, storage and the six stages remain unchanged.

One actual Google retrieval supplied a useful non-origin HT passage; the weaker
second passage remains an explicit lexical-selection limit. Stage 4 judging and
Stages 5–6 reports/editor/history still require their own reviewed contracts.
No editable diagram changed; frontend code graph is refreshed structurally only.
