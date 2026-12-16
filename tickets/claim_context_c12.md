# Tickets: precise Claim restoration and Evidence Retrieval continuation

Approved work: C1.2-A followed by C1.2-B, as selected by the User on 2026-12-01.
A was implemented, verified and reviewed before B began. Both are complete
in the isolated delivery; User native installation remains pending.
Later items below are proposed boundaries, not authorization to implement them.
No remote tracker publication, commit, push, merge or deployment is authorized.

## C1.2-A. Describe the returned Claim span accurately

**What to build:** A new restored whole-sentence Claim has context_restored,
not partial_sentence_context. A genuinely partial returned clause retains its
partial warning. Words not classified by model proposals retain unclassified_text
even if restoration includes those words in the returned sentence.

**Blocked by:** None; current C1.1 installation and native 457-test proof verified.

- [x] Run one public extraction assertion red before changing application code.
- [x] Apply only the warning correction; clarify classified coverage locally.
- [x] Preserve exact text, locations, classification gaps, other warnings and skipped statements.
- [x] Cover the supplied Article sentence, independent examples, real clause splits and polarity/condition protection.
- [x] Verify saved read/restart/retry, legacy schema-1 flag preservation and unchanged 409 before planning/search.
- [x] Focused then full offline suite; separate correctness/security and complexity reviews.
- [x] Record actual output, glossary meaning, limits, architecture boundary and code graph.

Public test seams: existing POST Claims extraction, GET saved Claims and POST
Evidence search. External Groq/Appwrite/search HTTP fixtures only. No new API,
schema, normalization, readiness policy, provider, dependency or live quota.

## C1.2-B. Keep an available Sensitive Domain when restored Claims merge

**What to build:** If exact same-span restored records merge and one proposed
Sensitive Domain is null while the other is non-null, retain the non-null tag
regardless of proposal order. Existing warning unions and exact source identity
remain. A tag is a model proposal, not proof or complete risk classification.

**Blocked by:** Completion and review of C1.2-A, so warning expectations are settled.

- [x] Run a public HTTP failure proving the later non-null tag is lost today.
- [x] Make the smallest merge correction and show the same test green.
- [x] Cover both proposal orders, both-null and equal-tag controls, separate sentence occurrences and saved round-trip/retry.
- [x] Keep conflicting non-null tag behavior unchanged and explicitly deferred.
- [x] Focused then full offline checks; separate correctness/security and complexity reviews.
- [x] Record the reduced metadata-loss debt, remaining conflict policy and actual proof.

No conflict resolver, new domain priority, multi-tag schema or historical rewrite.
Agree conflicting tag representation before future automated triage relies on it.

## C1 remainder. Atomic assertions and restored-record overlap

**What to build:** Agree how a single assertion stays identifiable when its
context includes other assertions; address redundant overlapping restored output
without deleting distinct assertions or treating span containment as equivalence.

**Blocked by:** Review of C1.2-A/B and an explicit representation contract.

- [ ] Inspect sample-derived and held-out overlap cases.
- [ ] Agree assertion identity, exact supporting context and schema-1 compatibility.
- [ ] Scope one behavior Ticket before implementation.

## C2. Separate page widgets from Article Text

**What to build:** Correct demonstrated page-boundary contamination while keeping
genuine reported polls, quotes, numbers and context.

**Blocked by:** Representative public page/HTML fixture, currently missing.
Independent of C1.2 in implementation; kept separate to avoid mixing extraction
boundaries with Claim Fence semantics.

## C3. Decide how review-required Claims progress

**What to build:** An explicit review-resolution workflow or separately authorized
discovery-with-warnings policy, with stable identity/audit/retry rules if needed.

**Blocked by:** Agreed Claim-warning meanings and the User's readiness policy.
No review override exists; current 409 remains throughout C1.2-A/B.

## C4. Diagnose planning and measure useful discovery

**What to build:** One bounded live request with actual diagnostics and retained
URLs, followed by a small held-out usefulness evaluation. Repair only measured
planner/provider problems; no blind retries or speculative adapters.

**Blocked by:** A suitable saved Claim meeting current readiness policy and an
explicit live request. Does not require all C1-C3 work if such a Claim exists.

## Ticket 3. Capture one allowed page safely

**What to build:** Fetch real publisher text using the existing Safe Fetcher with
stricter Evidence destination policy and an agreed provenance/date contract.

**Blocked by:** Capture contract; saved Claims foundation already exists.
Search is not a blocker when an allowed URL is explicitly supplied.

## Ticket 4a. Select exact useful passages

**What to build:** Select 2-3 useful passages linked to captured text, original
Claim and provenance, with exact grounding and honest no-usable-text outcomes.

**Blocked by:** Safe capture and an agreed passage record contract.

## Ticket 4b. Group copies before counting independent support

**What to build:** An agreed canonical/copy grouping policy so copied reports
are not presented as independent corroboration.

**Blocked by:** Captured page data and an agreed grouping contract.
Ticket 4a need not block development if enough captured fixtures exist.
This split of the old Ticket 4 is a proposal only.

## Ticket 5. Retrieve Evidence end to end

**What to build:** Compose search, safe capture and grounded passage selection
directly in Python with total budgets and explicit no-results/partial/failure states.

**Blocked by:** Discovery plus capture/passages; integrate copy grouping before
claiming independent support. Persistence/resume support needs its own contract.

## Later stages: separately scoped

Judge/Stances/Code Fence require grounded passages. Verdict/Confidence/report
rules require the agreed judging contracts. Editor/history, frontend integration,
ownership/quota and production deployment require separate designs. No invented
Evidence, report IDs, Stances or Verdicts are permitted in earlier Tickets.
