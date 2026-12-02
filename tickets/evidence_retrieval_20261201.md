# Evidence Retrieval continuation - approved scope, 2026-12-01

User native baseline: 473 passed in 49.62s; server startup and docs confirmed.
Current installed C1.2 files verified against all eleven payload hashes.
Implementation completed one public behavior slice at a time, with separate
correctness/security and ponytail complexity reviews. No publication/deployment.

## P1. Preserve exact model proposal provenance

Blocked by: none; new format and backward-compatible schema-1 reads approved.
- [x] New Claim Records retain exact original proposal quote/spans, kind and model tag.
- [x] Restored records keep full source wording and all original contributing spans.
- [x] Classification-only fallback does not invent model proposals.
- [x] Strict schema-2 grounding; malformed/corrupt saved provenance rejected.
- [x] Schema-1 records and exact-key replay remain unchanged, with no backfill.
- [x] Stable IDs, atomic storage, budgets and no live quota in normal tests.
- [x] Test and review before widening the single Appwrite version-column bound.

Public seams: existing extraction, saved read/retry and search HTTP APIs.
Proposal spans are provenance, not certified complete assertions. Atomic semantic
decomposition and span-containment deduplication are not assumed correct.

## D1. Explicit discovery with unchanged review warnings

Blocked by: policy decision (approved); saved Claims already exist.
- [x] Existing calls keep the default 409 gate.
- [x] Explicit acknowledgement enables discovery while returning unchanged saved flags/text.
- [x] No approval, stored mutation, judgment eligibility or implicit fallback.
- [x] Strict request type, existing local access and bounded provider/model budgets.
- [x] HTTP red/green and saved-read checks prove warnings remain unchanged.

## F1. Capture one approved publisher URL

Blocked by: public seam/contract (approved); independent of successful discovery.
- [x] POST /api/evidence/capture accepts URL only, local/dev access, no DB writes.
- [x] Reuse Safe Fetcher; approved HTTPS policy before DNS at every redirect/hop.
- [x] Real cleaned text, requested/final URLs, UTC fetch time and nullable page date.
- [x] No inferred page date or automatic canonical-link fetch; unknown metadata explicit.
- [x] SSRF/TLS/redirect/size/deadline/worker-resource failures checked through HTTP.
- [x] Default Article fetching behavior remains compatible.

## C2. Remove the measured interactive poll component

Approved source URL and actual downloaded HTML were supplied by the User.
- [x] Reproduce counter contamination through POST /api/content/extract.
- [x] Prune the semantic widget DOM boundary with existing trafilatura.
- [x] Preserve genuine reported poll results, article quotes and numbers.
- [x] Focused/full checks; explicit marker-change revisit trigger.

## F2. Ground useful passages in captured text

Blocked by: F1 (complete), approved bounded URL/saved-ID contract (settled).
- [x] POST /api/evidence/passages reads/grounds saved Claim membership.
- [x] Capture actual publisher text; never accept caller-provided passages.
- [x] Up to 3 exact non-overlapping windows, 2 sentences/1200 characters each.
- [x] 400-sentence bound explicit; English lexical baseline limit documented.
- [x] Original/identical Content exclusions, unknown origin explicit.
- [x] Warning acknowledgement, schema-1 reads, unchanged records and HTTP controls.

## F3. Group copies

Blocked by: captured pages (complete), approved conservative exact grouping.
- [x] Identical cleaned text OR identical final URL; transitive connected groups.
- [x] Preserve pages/passages/provenance, including redirected copies.
- [x] Canonical alone does not group pages; all independence remains unproven.
- [x] Public retrieval checks; no semantic syndication or independent-source tally.

## R1. Compose Evidence Retrieval

Blocked by: discovery/capture/passages (complete), approved bounded contract.
- [x] POST /api/evidence/retrieve composes Python services, no self-HTTP.
- [x] At most 3 serial captures and 3 exact passages, 60-second total ceiling.
- [x] Existing provider/model budgets and shared search/held-worker capacity.
- [x] Completed diagnostics and planner_issue survive composition.
- [x] Partial progress, successful empty selection and technical failure distinct.
- [x] No fallback/retry, DB writes, Judge, Verdict, Confidence or report IDs.
- [x] Separate correctness/security and complexity/debt review, focused/full proof.

Implementation is an isolated delivery, not an installed/native or live-quality
claim. Current raw commands/results and graph scope are in the dated validation.

## Measured live discovery

Blocked by: installation of the chosen readiness policy and one suitable saved
Claim. One bounded live check, inspect actual diagnostics; no blind retries.
Offline tests do not establish usable-page recall or live model query quality.

## Remaining contracts and external inputs

- [ ] User-run guarded installation, native full suite and backend restart.
- [ ] One explicit live retrieval and retained diagnostics/URLs/passages/elapsed time.
- [ ] Held-out query/passage relevance and recall, BM25 comparison and copy evaluation.
- Atomic assertion identity and conflicting non-null domain representation need
  a settled semantic contract; proposal provenance alone does not certify them.
- Judge/Verdict/report/editor/history/frontend/public ownership remain later
  separately reviewed stages; no fabricated outputs or automatic deployment.
