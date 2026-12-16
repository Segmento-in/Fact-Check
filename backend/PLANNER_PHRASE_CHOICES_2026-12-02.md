# G1a — Numbered exact Search Anchor choices, 2 December 2026

User approved this focused correction after installed llm Google retrieval502
reported anchor_too_many_tokens/query0 before provider calls. The prompt already
specified <=3tokens; guessing another instruction was not justified. A separate
explicit deterministic request proved Google RSS/link resolution works, but
returned only original-story TOI URLs, correctly excluded. No useful non-origin
passage was returned. Saved Claim unchanged; no new extraction/storage writes.

## Contract and smallest implementation

One app file changes: app/evidence_query.py. Python enumerates bounded exact
1–3-token spans, excluding >80characters/quotes/backslashes/control characters.
It supplies only {id,text} menu rows plus untrusted original claim_text. At most
256+255+254=765choices. Local positions remain Python-owned. Model response:
queries:[{anchors:[integer ID,...]}], one/two queries, one/six raw choices;
existing validator still requires2–6distinct anchors and meaningful declared
subject/context roles. Long names may use several short exact anchors.

Unknown/negative/non-integer IDs, legacy free offsets and extra fields reject
without provider calls. Existing strict JSON/duplicate-field/refusal/tool-call/
byte/compression/deadline validation, dedup/role/broader rules and provider query
limits stay. Selected signed numbers/dates/tokens remain whole; no normalization
or automatic ranking/rewrite. New representation is internal to the one model
exchange, not a public HTTP input or saved-record migration. Schemas1/2 remain.

Existing POST /api/evidence/search and /retrieve are the agreed HTTP test seams;
read/restart/idempotent replay also exercised by existing public-interface tests.
Mocks cover external Appwrite/Groq/Google/publisher HTTP/DNS only. Old external
fixtures now select literal expected phrase IDs; malformed wire objects are
kept malformed. No own application methods/private state mocked. No dependency.

## Actual proof

`python run_offline_tests.py -q tests/test_planner_phrase_choices.py`:
red1failed3.42s, expected200/actual502; same tracer green1passed2.27s.
Focused first153cases:152passed/1failed14.93s, stale old diagnostic expectation
for an overlong phrase now absent from the menu. Corrected that expectation to
unknown-choice/invalid response; no application relaxation. Raw proof retained.

Final focused11files231passed7.51s. Full `python run_offline_tests.py -q`:
639passed38.93s isolated. Standard Windows loop in isolated source using canonical
venv interpreter, autoload/bytecode disabled, explicit pytest_asyncio plugin:
12newcases passed1.51s. Full/native-focused processes overlapped, unchanged source;
durations are not performance claims. User's installed G1 native pass is reported
separately; canonical-installed G1a639test run and live usefulness still pending.

## Separate review: correctness and security

Every selected ID is strict integer and checked against this request's local
span table before rendering. Python rechecks grounding/token/character fences;
queries and saved Claim text/flags remain separate. Prompt data cannot add
instructions, credentials, tools, providers or destinations. No raw model draft
logging, extra model/provider calls, fallback/repair/retry, Source expansion or DB changes.
Passage offsets/provenance/origin exclusion and unresolved warning gate remain.

## Separate review: complexity and intentional limits

Removed the obsolete offset-proposal Anchor model. Existing Pydantic/stdlib
support the change, no new abstraction/package/service/cache. Existing boundary
checks are retained; no wide cleanup or unrelated debt edit. Lean already. Ship.
Net lines removable:0. New bounded-menu debt has a measured prompt-size/latency
or multilingual revisit trigger. The menu can grow the outgoing prompt and
cannot guarantee meaningful model choices, completeness or useful Evidence.
No Stage4Judge/Stance/Verdict/Confidence/report/frontend implementation here.

## Delivery boundary

Agent cannot write Desktop. Deliver a pinned, allowlisted guarded installer;
User installs, runs native suite, restarts existing launcher, then agent executes
ONE llm/google_news saved-Claim attempt. No new extraction/key/table is needed.
If useful non-origin passages appear, stop finder polishing and proceed M2.
No commit/push/merge/deployment. Structural graph refresh is recorded separately,
preserving existing non-code knowledge without semantic doc/PDF refresh claims.


## Final structural and delivery review

Graph1299nodes/2499edges/91communities;535existing non-code nodes preserved.
No semantic documentation/PDF refresh claimed. Source debt harvest:31markers,
0without triggers. Shared glossary definitions remain identical.
WindowsPS5.1 guarded18file install/repeat/scoped backup/changed-local/payload/
pinned-manifest/path checks passed on disposable writable fixtures. Desktop
received CheckOnly, never an agent mutating install. Packaging initially stopped
on generated graph cache/bookkeeping files; those remain local and outside the
explicit18path delivery. No installer guard or reviewed payload scope was weakened.
Documentation preparation initially needed an additional canonical quality-spec
file; it was read/copied explicitly with its baseline hash before updating.

Application source was unchanged after final focused/full/native-focused passes.
Final test review made the string-ID negative fixtures emit literal malformed
wire replies instead of translating them through the ordinary fixture chooser.
Application source stayed unchanged. Rechecked full suite639passed45.90s and
normal Windows loop12newcases passed2.67s; raw initial and final proof retained.
Graph refreshed again with unchanged1299/2499/91counts. These repetitions address
that concrete test-fixture concern, not an expanded live quota or precision claim.

Canonical-installed native test run and one llm/google_news live result remain
pending. A successful installed Google URL resolution is not yet useful Evidence.
