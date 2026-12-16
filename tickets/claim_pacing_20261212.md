# Account for prompt space before the next Claim request

Observed 12 Dec: Groq 200 replies at 12:34:08, 12:34:18, 12:35:22, then 429
at 12:35:27 IST. The last rejection states 8000 TPM, 3403 used, 5345 requested
and a historical 5.61-second wait. This is current-account observation, not a
general model limit or a promise the wait remains valid later. No new live calls.

Existing code paces only when remaining tokens <4096, omitting prompt space.
One public HTTP regression must show the fourth request succeeding after a
provider-directed wait when 4597 remaining is insufficient for a 5345 request.

User approved longer waits: AI deadline 180 seconds, browser timeout 280 seconds.
Same configured model, four-call total, 4096 completion tokens/call and at most
16384 reserved generation tokens. No new dependency/provider/table/live call.

Use a deliberately conservative serialized UTF-8 prompt byte estimate plus
reply reservation and bounded chat-template margin; cap the pacing target at a
valid provider TPM limit, then obey its reset hint before sending. This is
scheduling, not an exact tokenizer or proof that a request fits the full limit.
Provider 413/splitting, output validation, finite retries and failure fences remain.
Do not guess reset durations or change old Claim records. All-or-nothing save,
exact provenance, review flags and replay stay unchanged. Current graph and both
glossaries reviewed; shared definitions unchanged. No diagram or dashboard work.

- [x] Public HTTP red -> green for prompt headroom at the fourth call.
- [x] Full allowance/malformed hints/long required wait retain honest bounded behavior.
- [x] 180/280 deadlines, meaningful browser timeout regression.
- [x] Focused/full relevant checks and separate correctness/complexity review.
- [x] Updated notes/debt/graph and pinned guarded local delivery.
- [ ] User native install/restart and bounded live result (separate).
