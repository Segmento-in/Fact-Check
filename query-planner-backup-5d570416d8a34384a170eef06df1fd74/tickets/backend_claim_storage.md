# Tickets: durable Claims before Evidence Retrieval

Work one Ticket at a time. Tickets 1, 2 and 2a are approved for implementation. Later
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
- [x] At most two bounded literal queries; names, numbers, dates and negation preserved.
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

**Status:** Approved by User; implemented and offline-tested in guarded delivery.
Native installation, native full suite and live Wikipedia usefulness still pending.

**What it delivers:** provider=wikipedia on the existing search endpoint finds
background pages and original outbound URLs on the existing eight-site policy.
Wiki page identity/title/URL is kept as discovery provenance; no Wiki Evidence.

- [x] Reuse saved grounding, uncertainty, local access and public HTTP seam.
- [x] No key, dependency, table, model call or provider fallback.
- [x] Bounded serial official API calls; strict page identity, URL and reply validation.
- [x] Unknown publisher headlines stay null; outbound links are not called citations.
- [x] Empty, malformed, partial, rate/denial/lag, timeout and cancellation paths checked.
- [x] Meaningful red/green, full suite and correctness/security/complexity review recorded.
- [x] Shared glossary, debt triggers, architecture note and isolated code graph updated.
- [ ] Apply guarded installer and report native suite.
- [ ] Record actual Wiki response, elapsed time and useful trusted publisher URLs.

See WIKIPEDIA_DISCOVERY_SPEC.md and its contract/validation record. DuckDuckGo
HTML is parked after the confirmed User-run bot challenge, without bypass.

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
