# G1. Bounded experimental Google News discovery

User explicitly approved 2 December 2026: RSS plus undocumented Google link
resolution, maximum one broader RSS query, three Google article-page reads,
one resolution request, then existing maximum three publisher captures. Existing
deadlines remain. No package, proxy, CAPTCHA bypass, automatic retry or fallback.
Keep existing adapters available; next live smoke chooses google_news explicitly.
No new Source eligibility, table/write, Judge/Verdict/report or frontend change.

## Verified baseline and reason for the switch

User native598passed95.96s after diagnostic installation. Actual saved receipt
automatic-20261202-093322-178-564dcc3f2e7345ad85252fd062a774c1.json:
NewsData upstream422 on group0(AP/Reuters/FEC/NIST/arXiv), backend503. Not a
reported Groq rate limit; exact rejected parameter/domain still unknown. Park
NewsData investigation rather than guessing/exposing raw upstream messages.

Current Google Feed adapter preserves Google wrapper links; it does not resolve
publisher URLs. Actual ordinary RSS probe for Kachnar turn/accident found28items,
including2eligible publisher hints at indexes3/9(TOI/HT). A same-origin302 then
static200 Google page contained no publisher URL or refresh. No challenge/consent
form detected. User approved experimental resolution. One anonymous public
resolution POST returned200 and the actual previously captured HT article URL.
Receipts in sibling google-news-evaluation-20261202. No API keys/Groq used for
those probes; no proxy/header spoof/private login/alternate-path challenge bypass.
This is feasibility proof, not installed backend end-to-end evidence yet.

## Public contract and bounds

Existing POST /api/evidence/search and /api/evidence/retrieve accept the explicit
new provider google_news. Same saved IDs, query_strategy and warning acknowledgement.
Use the existing deterministic/grounded planner, then execute its last/broader
validated expression once. Google query ceiling500characters is an application
bound, not a promised Google API limit. Existing input/plan validation remains.
RSS uses existing public GOOGLE_NEWS_LANGUAGE/COUNTRY/EDITION settings; no new setup.

At most100RSSitems accepted, first40 examined, at most3eligible links resolved
or retained. RSS <=512KiB, each Google HTML <=1MiB, resolution reply <=512KiB.
One serial article-page request per selected wrapper, locale supplied initially;
no redirect following/retry or path switching. One batch POST correlates returned
publisher URLs by explicit request IDs; no positional fallback, duplicates/missing
IDs/unknown IDs or malformed response accepted. No runtime browser or new package.
RSS XML rejects DTD/entities; static HTML uses the existing lxml dependency.

Only fixed HTTPS news.google.com endpoints are requested during discovery.
RSS wrapper IDs/path/host/credentials/ports/control characters validated before
rebuilding the fixed URL. Publisher homepage metadata is only a prefilter, never
an Article URL or Evidence. Returned publisher URLs pass the exact existing Source
URL fence. Keep that fence shared without weakening it. Actual publisher fetch
and every redirect still use the existing stricter Safe Fetcher.

Return actual publisher Candidate URLs and optional discovery_url(the Google
wrapper page actually read). Existing fields remain; Google diagnostics use RSS
returned-item count, not total index matches, and Google-page reads. Counts do
not imply relevance, truth or independence. Explicitly state first40/3link limits.
Invalid/challenged/missing resolution is technical failure, not successful empty.
Zero eligible RSS items can be an honest empty result. Unknown dates stay unknown.

Google failures carry safe provider_issue with provider=google_news,
stage=feed|link_page|resolution, request_index0..4, nullable upstream http_status
and fixed failure_kind. No raw body/exception/signature/token/draft logging.
RSS0, link pages1..3, resolution4. Keep NewsData's existing issue shape unchanged.
All acquisition remains within existing search-phase and retrieval total deadlines,
local access/request slots, no storage changes. Acknowledgement never grants judging.

## Tickets and existing public test seam

G0 feasibility: complete, bounded normal public probes above. No backend changes.

G1 implementation, blocked by G0/user decision(both complete):
- [x] Existing HTTP seam: unsupported google_news behavior red, minimal tracer green.
- [x] Shared existing URL fence; exact original behavior retained.
- [x] Bounds, unsafe URLs/redirects, challenges, protocol matching and failures.
- [x] Retrieval composition, origin exclusion, exact passages, unchanged saved flags.
- [x] Separate correctness/security and complexity/debt review; focused/full checks.
- [x] Current contracts/glossary/debt/structural graph/architecture note and guard.
- [ ] Native installation and one explicit Google end-to-end saved-Claim live check.

Tests replace external Groq/Appwrite/Google/publisher HTTP and DNS only. No own
application method mocks or private-state manipulation; no quota in normal tests.
No broad ingestion rewrite or stateful resolver cache. Public Google wire context
reference: SSujitX/google-news-url-decoder _parse.py blob
a4aacfa8a3b6806469d7f4942dfed5aa6a3bd943 (MIT); no package installed. Protocol
shape is undocumented and can change. Do not copy its proxy/retry/fallback behavior.

G2 is existing M2 frontend, blocked by real API contracts(available), with live
readiness assessed honestly. Article URL -> Claims -> select one -> actual
passages/links, warnings and explicit empty/partial/failure states; no fake reportId.
M3 Stage4 pilot needs a separate Judge/readiness/budget contract. No remote issues,
commit/push/merge/deployment. Work one Ticket at a time.

Global provider-phase deadline failures use stage=discovery with unknown request_index/http_status(null). Other Google request_index values are fixed operation slots:feed0, pages1..3,resolution4, not a claim all five requests executed.


## Actual validation and separate reviews

Current User native baseline598passed95.96s. New code validated from a fresh
allowlisted canonical snapshot; no env/Git/reference/backups. Public HTTP red:
`python run_offline_tests.py -q tests/test_google_evidence.py`, expected200,
actual422 unsupported provider;1failed5.62s. Same tracer green1passed7.17s.
Twenty-nine Google HTTP cases now pass. External Groq/Appwrite/Google/publisher
HTTP/DNS only; no own app method mocks/private-state manipulation or live quota
in normal tests. Existing URL fence moved unchanged to the existing Source-policy
module; re-export preserves all existing imports and HTTP behavior.

Focused: `python run_offline_tests.py -q tests/test_google_evidence.py tests/test_evidence_search.py tests/test_evidence_query_planner.py tests/test_provider_diagnostics.py tests/test_evidence_retrieval.py tests/test_evidence_passages.py`
189passed17.93s. Full `python run_offline_tests.py -q`:627passed121.60s isolated,
socket-free runner. Full and focused processes overlapped; both ran identical
unchanged source. No timing/performance conclusion drawn from those durations.
Standard Windows loop in the isolated copy:
`<canonical backend>/.venv/Scripts/python.exe -m pytest -p pytest_asyncio.plugin -p no:cacheprovider -q tests/test_google_evidence.py`
29passed8.45s, auto plugin discovery/bytecode disabled for isolation. Not a new
canonical-installed627test result. Existing helper's four external HTTP fixtures
pass after adding explicit -Provider google_news; no request count increase.

Independent live probe received GoogleRSS200/28items(two eligible Publisher
hints), normal Google wrapper302to same-origin locale then200staticHTML with no
publisher URL or challenge/consent form. User approved the undocumented resolver.
One anonymous batch POST200/456bytes yielded the actual HT publisher URL. Saved
public wire context/signature shape/framing matches the implementation constraints;
no signature values printed or bundled. Earlier review-command quoting failed
before execution and was replaced by a file-based review script. All these are
feasibility facts, not completed installed backend retrieval or coverage claims.

Correctness/security review: only fixed HTTPS Google endpoints, bounded IDs/
payloads/responses, identity encoding, XML external entities/DTD disabled, no
redirect following or challenge bypass. No publisher homepage substituted for
an Article. Exact existing URL fence re-used after resolution; publisher fetch
and redirects still use Safe Fetcher. Explicit request IDs prevent swapped links;
no missing/duplicate/unknown mapping accepted. Warnings, immutable saved records,
origin exclusion, copy independence limits and all existing gates/budgets remain.
Safe failure metadata avoids the opaque NewsData503 problem; null means unknown.

Complexity review: existing HTTPX/lxml/stdlib used; no decoder package/framework,
cache/browser/proxy/retry abstraction added. Small bounded adapter is needed for
Google's different wire format. Lean already. Ship. Net lines removable:0.
Undocumented protocol fragility is an intentional limit, revisited after actual
format/rate changes or before production. No claim of general recall/relevance,
source independence, full articles automation, judging or production readiness.


## Delivery review completed

Structural graph refresh: 1290 nodes, 2481 edges, 91 communities; preserved
532 existing non-code nodes. No semantic documentation/PDF refresh claimed.
Windows PowerShell 5.1 installer checks passed: check-only, 18-file install,
scoped backup, safe repeat, unexpected local edit, damaged payload, pinned
manifest/path rejection and preservation of unrelated files. Canonical Desktop
was only checked with -CheckOnly; no agent mutation there. Exact original
candidate_url AST and both shared glossary sections verified identical.

Installation, canonical native suite and installed Google retrieval remain
pending. An isolated test pass is not a live coverage result. After User installs
and restarts, run one explicit google_news saved-Claim retrieval, record actual
Candidate URLs/capture problems/passages/offsets and stop discovery polishing if
useful non-origin passages are obtained. No automatic retry or provider fallback.


## Installed live results — 2026-12-02

User reports installation, all native tests passing and restart; no native count
or duration was supplied in that reply. Agent verified all15 non-graph payload
hashes and running SearchRequest/RetrievalRequest google_news choices. An initial
OpenAPI check used an incorrect schema name and stopped locally without sending
retrieval; following the actual request schema confirmed the option.

One llm retrieval:HTTP502/planner_weak_query,anchor_too_many_tokens/query0,
8.764s, zero Google calls/capture. A separate explicit deterministic check:
HTTP200/no_usable_passages,9.033s,5RSSitems,2resolved TOI URLs; known origin and
identical saved Content excluded. attempted_pages=1, zero retained captured
pages/passages, no problems. Google works in this installed request, but useful
non-origin automatic Evidence is not yet proven. Saved Claim unchanged in both.
No repeated model call, automatic fallback or retry; deterministic was explicitly
chosen for the separate provider check. Receipts end110425 and110541 in the
selected-claim-mvp-20261202 folder. User approved G1a numbered phrase selection;
see its dated record. No new extraction or stored-record write was requested.


## Follow-up installed planner result — 2026-12-02

The User installed the phrase-choice correction, ran the native backend suite
(639 passed in 39.43s), and restarted. All 15 non-graph payload hashes matched.
One deliberate llm/google_news retrieval returned HTTP 502 in 6.317s:
planner_weak_query, broader_query_drops_roles_or_adds_anchors, query_index 1.
No Google or capture call was reached; the saved Claim was unchanged. This
attempt did not repeat the earlier overlong-anchor failure. Its rejected query
text remains unknown; no anchor-specific diagnosis is claimed.

The mismatch is now addressed within Google's already approved single-query
contract: request exactly one broad plan query and reject an unexpected pair,
rather than asking for two and then executing only the last. Other providers
retain their existing planning policy. Native installation and live usefulness
of this follow-up remain pending; see GOOGLE_SINGLE_QUERY_2026-12-02.md.
