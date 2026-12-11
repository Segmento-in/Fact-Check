# Query quality: live evaluation protocol

Prompt v2. No live call or key read was made by the agent. Normal tests use
external HTTP fixtures. Offline examples prove query-shape handling, not live
model choices, publisher coverage or usable Evidence.

## Development case (already used for the correction)

Use the User's saved Content 517931d991794357a0bccd024b0b3be7 and Claim
54df3fb0a2565c49919cbebd0d6db62f (the wedding Claim). V1 actual output:

1. "Shamsher’s sons, Mehtab and Faiz" AND "Babbar’s daughters, Rukiya and Muskan"
2. "arranged around five months ago"

Both queries reported zero provider matches, zero examined/filtered URLs and
zero retained candidates. That does not identify which different query/provider
could find a page, and does not establish that Evidence is absent.

After applying the quality installer and restarting, repeat ONE request with
the same saved IDs, provider=newsapi and query_strategy=llm. Record the actual
HTTP status/reason, queries, diagnostics, candidate URLs and elapsed time. Do not
claim improvement from a rewritten example: only the actual response counts.
If successful, inspect whether each query retains a specific subject and event/
context. Long exact story fragments or generic time-only fallbacks are failures.
An honest 502 weak-plan rejection avoids wasted search quota, but is not useful
retrieval. Empty provider results can still occur under the eight-source policy.

## Small held-out trial

Choose FIVE other existing saved Claims BEFORE inspecting v2 outputs. Keep this
set fixed and do not tune the prompt against it during the trial. Prefer Claims
whose subject matter fits the existing trusted Sources. Use real saved IDs; no
fabricated Content or Claim IDs and no expected Evidence from model memory.

| Case | Pick an existing saved Claim | Inspect |
| --- | --- | --- |
| A | Named person/organisation plus an event | Subject and event retained in both queries |
| B | Number, signed amount or percentage plus date | Exact selected values; unchanged full Claim |
| C | Negation or an explicit condition | Original Claim preserved; no unsupported rewrite |
| D | Checkable subject without a proper name | Specific subject/topic and event/context, not generic words |
| E | Long name, Unicode name or quoted wording | Short grounded spans; no invented abbreviation/alias |

For each, make one normal endpoint request. At most FIVE Groq planning calls and
TEN NewsAPI requests; if using Wikipedia instead, at most TWENTY Wiki API calls.
No automatic retry loop. Existing shared rate/quota limits still apply. This
manual evaluation is optional; it is never run by pytest or the installer.

Record counts out of five, not truth scores: usable plans; retained subject and
context; unsupported details (must be zero); failures by reason; useful trusted
Candidate Page URLs; actual latency and API calls. Inspect actual pages only as
Candidate Pages. No captured passage or Stance is delivered by this Ticket.

Do not equate accepting a plan with correct semantic selection. The English
generic-word backstop is deliberately incomplete and can reject ambiguous
names/date-like words; the first two roles are model proposals. Preserve these
failures as evaluation cases. Revisit the heuristic after measured false
rejections or weak accepted plans, before claiming unattended research quality.

No held-out live results have been supplied yet. The six new offline proposal
examples are rule-generalisation checks only, not this five-Claim live trial.
