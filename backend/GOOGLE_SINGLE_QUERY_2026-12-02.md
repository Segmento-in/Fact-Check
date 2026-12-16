# G1b: Google single-query alignment — 2 December 2026

## Observed problem and governing contract

User installed G1a; native suite: 639 passed in 39.43s, then restarted. All 15
non-graph installed hashes matched and running OpenAPI exposed google_news.
One explicit llm retrieval returned HTTP 502 in 6.317s, planner_weak_query,
broader_query_drops_roles_or_adds_anchors at query_index 1. No Google/capture
request was reached and the saved Claim was unchanged. Receipt:
automatic-20261202-112446-954-e0c849b82400406f9ebd184d23216e5c.json in the
selected-claim-mvp-20261202 folder. No rejected draft was exposed or guessed.
The earlier overlong-anchor failure did not recur in this particular attempt.

The already approved Google contract executes one broad RSS query. Planning
still requested up to two, validated their relationship, then executed only the
last. This Ticket aligns internal planning with that existing one-query budget;
it does not introduce a new warning/Source/HTTP policy or increase calls.

## Smallest implementation and public seam

One app file changes: evidence_query.py. Common exact-phrase, neutral-search,
subject/context and grounding instructions remain. Other providers keep the
focused/broader instructions. Google requests one broad query, advertises a
maxItems=1 schema and independently checks that count after strict parsing.
Any unexpected pair is rejected as planner_invalid_response before discovery,
including otherwise valid or duplicate pairs. Nothing is salvaged/discarded
silently. Short event wording advice is retained in common instructions.

Existing POST /api/evidence/search and /retrieve are the agreed public seams.
The public request/response fields, saved schema-1/schema-2 records, warning
acknowledgement, token/character limits, role checks, source fences, phase/total
deadlines, request capacity, capture and passage budgets stay unchanged. No
dependency, provider fallback, retry, storage write or extra model call.

## Actual behavior proof

Initial test setup missed an imported fixture; fixed before the behavior red.
The setup error is retained separately and does not count as TDD proof.
`python run_offline_tests.py -q tests/test_google_single_query.py`: meaningful
HTTP red, expected 502/actual 200; 1 failed in 3.46s. Same tracer green:
1 passed in 3.06s. New cases cover valid single Google output/schema, three
unexpected pair shapes, and unchanged two-query planning for three providers.
Existing Google retrieval test now composes llm planning through capture and
exact passages, with origin exclusion. Existing saved reads/replay/warnings and
all provider/capture failure checks remain in the full suite.

Focused 12 files: 238 passed in 13.15s. Initial full: 646 passed in 58.02s.
Review moved the existing short-event wording instruction into the common
section so Google retained it. After that concrete application change, focused
Google/event checks: 49 passed in 4.64s; final full: 646 passed in 51.73s.
Final standard Windows loop in the isolated copy, canonical venv interpreter,
explicit pytest_asyncio plugin/autoload disabled: 7 passed in 2.79s.
Raw outputs are retained. Full/native/graph tasks overlapped on unchanged final
application source; durations are not performance claims. Normal tests replace
external Appwrite/Groq/Google/publisher HTTP/DNS only and spend no live quota.
No own application method/private-state mocking was added.

## Correctness and security review

Strict model parsing and request-local phrase ID grounding still run. Runtime
count validation agrees with the external model schema; an unexpected pair is
not used as a reason to bypass other validation or take a fallback. Other-provider
pair/role/shortening rules retain their full HTTP regression coverage. No raw
draft, key, provider response or exception logging is introduced. Eligibility,
origin exclusion, exact passage offsets and independence limits remain separate
from Claim truth. Discovery acknowledgement never approves judging.

## Complexity and debt review

The existing paired instructions are a plain string shared by providers that
use them. A small provider branch aligns schema, instructions and runtime count;
no subclass, configuration, new abstraction or dependency is needed. Removes
Google's redundant paired planning task while keeping all validation. Lean
already. Ship. Net lines removable: 0. Source debt: 31 markers, 0 without triggers.
The existing one-call marker now distinguishes Google one/other providers two.
Semantic query quality, prompt size and experimental Google protocol limits
remain; a schema does not guarantee the model obeys it or finds useful pages.

## Artifacts and pending validation

Structural graph: 1,304 nodes, 2,513 edges, 93 communities; preserved 537 existing
non-code nodes. No semantic document/PDF refresh or diagram change is claimed.
Shared glossary definitions remain identical. The existing architecture note,
contracts, debt ledger and local Ticket are updated. Six stages remain intact.

Delivery is restricted to 14 reviewed paths. Agent cannot mutate Desktop; User
installs the guarded package, runs native tests and restarts. Then agent makes
ONE explicit llm/google_news attempt on the existing saved Claim. No extraction,
new key or record rewrite is required. Canonical native/live result remains
pending; isolated tests do not prove useful non-origin Evidence or general recall.
If useful passages are returned, stop finder polishing and proceed approved M2.
No frontend/Judge/Verdict/report, remote issue, commit, push, merge or deployment.


## Guarded delivery result

Windows PowerShell 5.1 checks passed on disposable writable fixtures: check-only,
14-file install, scoped backup, safe repeat, unexpected local edit, damaged
payload and pinned-manifest/path rejection. Unrelated ingestion/frontend files
were preserved. Canonical Desktop received CheckOnly only; 87 allowlisted
baseline hashes remained unchanged. No agent mutating installer ran there.
Final documentation is repinned into the manifest and checked again before
delivery. This is installer proof, not a canonical installed/live result.


## Installed bounded pilot succeeded — 2026-12-02

User installed the 14-path package, ran the native backend suite (646 passed in
34.79s), then restarted. All 11 non-graph installed hashes matched. One explicit
llm/google_news saved-Claim retrieval returned HTTP 200, passages_found, in
10.007s. It examined 19 RSS items, resolved two eligible URLs, excluded the TOI
original and captured one 475-word Hindustan Times page. It selected two exact
passages; returned Claim was unchanged and both code-point offsets were valid.

The first passage addresses the accident location. The second has weaker lexical
overlap. This is a useful bounded development pilot, not an independence, Stance,
truth or general recall result. Receipt:
automatic-20261202-114003-364-7c40bb83c18a4a84aa49b989f8beca4b.json in the sibling
selected-claim-mvp-20261202 working area. No new extraction, DB write, retry or
fallback was requested. Stop discovery tuning and proceed to approved M2.
