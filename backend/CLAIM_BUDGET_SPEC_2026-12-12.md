# Bounded Claim Extraction under the current Groq allowance

User approved keeping the current model/allowance and accepting slower processing
to resolve the observed 429 and token-based 413 failures. Dashboard work is parked.

## Problem Statement

The Article Text is read successfully, but large whole-article proposals and
immediate validation repair can exhaust the current token allowance. The app
hides upstream limits behind a generic 503. Existing source/provenance/storage
rules must remain intact.

## Solution

Read the whole article in smaller contiguous groups of complete numbered
sentences, preserve global locations/context, wait according to provider rate
headers when possible, and publish Claims only after the entire extraction
passes the existing fence. Explain limits and invalid replies safely.

## User Stories

1. As a User, I want all submitted article sentences accounted for without truncation.
2. As a User, I want exact original Claim wording, offsets and review flags preserved.
3. As a User, I want the same model and current service allowance retained.
4. As a User, I want provider wait instructions respected within a finite deadline.
5. As a User, I want request-size and rate limits distinguished from invalid output.
6. As a User, I want no partially saved extraction after a later group fails.
7. As a User, I want a committed retry to return the same IDs without new AI calls.
8. As an operator, I want no key, prompt, provider draft or private error body logged.
9. As a User, I want the existing screen to allow the bounded slower request to finish.

## Implementation Decisions

- Existing public POST Claim Extraction and saved-Claims GET are the agreed test
  seams, reused unchanged. Input remains at most 20,000 code points/100 sentences.
- Plan contiguous batches targeting at most 4,000 source code points. A single
  longer sentence stays whole; it is never clipped. More than four initial
  groups is an explicit budget failure before any provider call, never partial
  success. This target is a workload bound, not an exact tokenizer/count proof.
- Global sentence IDs/locations remain original. A preceding sentence may be
  supplied as context, not as another sentence to classify. Existing proposal
  schema, grounding/provenance, domain tags and review rules remain unchanged.
- At most FOUR provider calls total, including repairs, size splits and one
  bounded 429 retry. Each call has 4,096 completion tokens: the same maximum
  16,384 reserved generation tokens as the previous two 8,192-token calls.
  Actual prompt overhead and provider usage may differ; no billing upgrade.
- Keep the configured model. GPT-OSS models use their documented low reasoning
  effort to reduce reasoning overhead; other models receive no unsupported
  reasoning parameter. No provider, dependency, embedding or source change.
- A 413 or proven truncated grouped reply may be split at an existing sentence
  boundary if the call ceiling still permits all remaining work. A single
  oversized sentence fails safely. No automatic model fallback or text loss.
- One ordinary invalid-output repair per group remains available within the
  same total call ceiling. It is never saved as successful partial Claims.
- Respect valid provider token reset hints when headroom is low. A 429 may be
  retried once per extraction only with a valid numeric Retry-After, enough
  time and call budget. Never guess a delay, retry forever, or claim quota across
  other apps/processes is controlled. Technical failures remain explicit.
- Default model-work deadline 180 seconds, hard maximum 180. Existing storage
  reads/writes retain their separate limits. Client Claim timeout 280 seconds
  covers maximum model work plus existing 30-second read/save and, on a
  storage conflict, one further read (at most 270 seconds plus client margin).
  Shorter explicitly configured deadlines still apply. No actual env is edited.
- Safe optional fixed rejection diagnostics may identify upstream HTTP status,
  final rule, preceding invalid/truncated reply and a numeric retry delay. Raw
  provider messages, model drafts and secrets are never returned or logged.
- Save exactly once after all groups pass. Legacy schema reads, exact saved
  replay and unrelated model/report contracts remain intact.

## Testing Decisions

One public HTTP red -> minimal green per behavior, mocking only external Groq,
Appwrite, acquisition and time when necessary. Start with a real API failure on
a request that the fake provider rejects above a source-work limit. Prove full
sentence coverage and unchanged locations through API responses. Then exercise
429 pacing, rejected waiting, size/truncation splitting, combined call ceiling,
later-failure atomicity, exact saved retry, safe errors and privacy. No live quota
in ordinary tests. Focused then full relevant checks; separate correctness/
security and complexity review; glossary, debt, structural graph and notes.

## Out of Scope

Dashboard redesign/installation, classification quality, new providers/models,
new storage tables, durable in-progress extraction, background jobs, unbounded
articles/queues/retries, final Verdict/Confidence/report, publication/deployment.
No live success or semantic quality claim until canonical installation/restart
and a bounded actual check are available.

## Further Notes

Observed account errors: 8,000 TPM; one 429 had used 7,964/requested 5,810; one
413 requested 8,662. An 8,192-token successful HTTP response is not proof that its
JSON was complete or grounded. These changes must not rewrite old records.

Primary references: https://console.groq.com/docs/rate-limits and
https://console.groq.com/docs/reasoning. Runtime account limits remain authoritative.

## Whole-request pacing correction - 2026-12-12

Supersedes completion-only headroom. Before each next request, include serialized
UTF-8 prompt bytes, 256 chat-template margin and the completion reservation in
a conservative scheduling estimate. Instructions, schema, preceding context and
repair messages count. Cap the pacing target at a positive provider TPM limit;
a full allowance proceeds to real provider validation, not a capacity guarantee.
When remaining headroom is lower, honor its valid token-reset duration within
the deadline. Missing/malformed hints are not invented. Other account traffic
can still use quota. Existing four calls/4096 tokens per call and one eligible
429 retry stay unchanged. User approved 180 seconds of model work and a 280-second
browser wait; set process CLAIM_TIMEOUT_SECONDS=180 if an older override remains.
See CLAIM_PACING_SPEC_2026-12-12.md and dated validation. No new live call here.
