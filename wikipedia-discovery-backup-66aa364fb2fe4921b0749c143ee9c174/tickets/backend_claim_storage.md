# Tickets: durable Claims before Evidence Retrieval

Work one Ticket at a time. Tickets 1 and 2 are approved for implementation. Later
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

**Status:** Implemented and offline-verified in delivery; local installation and
real provider trial pending. Contract/public HTTP test seam approved by User.

**What it delivers:** POST /api/evidence/search loads one saved Claim, validates
grounding and review readiness, and discovers Candidate Pages through NewsAPI.
Only trusted HTTPS page URLs are retained. Results are not Evidence.

- [x] Saved Content/Claim membership and grounding checked; caller cannot replace text or flags.
- [x] Review-required Claims pause with unchanged context and no provider call.
- [x] At most two bounded literal queries; names, numbers, dates and negation preserved.
- [x] Fixed domain policy, strict URL checks, exact URL deduplication; no page fetch.
- [x] Empty success, partial/provider failure, quota denial, timeout and malformed replies distinct.
- [x] Local/dev opt-in, bounded concurrency/download/deadline, no redirects/proxies or raw provider logs.
- [x] Public behavior TDD, focused/full suite and separate correctness/security/complexity review.
- [x] Both glossaries, limits/triggers and architecture note updated; code graph refreshed in validation copy.
- [ ] Install guarded delivery and run native backend suite.
- [ ] Record real provider compatibility and usable trusted page URLs; do not claim live search quality from offline fixtures.

NewsAPI uses existing configuration/dependencies; its development plan/window
is not a production or all-domain retrieval solution. See the search contract
and validation record. Capture, passages and orchestration remain separate.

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
