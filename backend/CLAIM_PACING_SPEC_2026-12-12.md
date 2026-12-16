# Whole-request Claim pacing

## Problem Statement
The installed Claim budget patch compares headroom only with 4096 completion
tokens. A measured fourth request needed 5345 tokens when 4597 remained and was
rejected after three successful HTTP replies. Final-call budget prevents retry.

## Solution
Compare a conservative prompt-plus-reply scheduling estimate with provider
headroom before each next call, including split/repair payloads. Respect the
provider's token reset hint without spending another call to learn it is too early.

## User Stories
- Finish a complete article under the existing model/work allowance when waits fit.
- Preserve all source words, locations, context, review flags and saved retry identity.
- Receive an honest failure when required work/wait exceeds the finite deadline.

## Implementation Decisions
Prompt estimate: UTF-8 bytes of serialized messages (instructions/schema/context
included) plus 256 chat-template margin and max_completion_tokens. This is a
conservative scheduling estimate, not an exact tokenizer or capacity proof.
Cap its pacing target at a positive provider token limit so a full bucket can
proceed to ordinary provider validation/splitting. Missing/invalid hints are not
invented. Requests still validate real responses and preserve bounded 429 retry.

User approved 180-second model deadline and 280-second browser timeout, including
existing storage read/save/conflict read (at most 90 seconds plus client margin).
Same model, at most four provider calls and 4096 completion tokens/call; same
maximum 16384 reserved generation tokens. No live calls/new saved records here.
One atomic save follows complete validation; no old-record rewrite or schema change.

## Testing Decisions
Public ASGI HTTP regression recreates a prior length split, two valid halves,
then insufficient headroom before the fourth call. External HTTP only is mocked.
Assert complete exact Claims/global locations and four calls after the wait.
Cover full headroom, invalid hints, over-deadline wait, and existing fences/replay.
Public browser HTTP/UI fake-timer test waits past the previous timeout, then
offers explicit retry with identical key/text. Focused/full checks, separate
correctness/security and complexity review, graph/glossary/debt notes.

## Out of Scope
New provider/model/dependency/tokenizer download, larger call/token budget,
classification/dashboard/discovery changes, background jobs, remote publication.
Offline tests do not prove live semantic accuracy, cost or universal completion.
