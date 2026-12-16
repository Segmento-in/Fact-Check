# Backend deliberate limits

Updated: 2026-11-30. Paths are relative to backend/.

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/content_extraction.py:84 | Per-process worker capacity; no shared per-client quota | Multiple API replicas or evidence that one client starves others: add a shared quota |
| app/extraction/safe_fetcher.py:105 | One validated public address, preferring IPv4 | A representative publisher fails because its first address is unavailable: add validated address fallback |
| app/extraction/article_text.py:99 | Static HTML extraction only | Representative publisher failures justify the cost: evaluate an approved renderer; never invent blocked content |

## Claim Extraction slice

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/claim_extraction.py: request slots | Five concurrent requests per process; no shared client quota | Multiple replicas or evidence of one client starving others: add a shared quota |
| app/claim_extraction.py: sentences | English-oriented deterministic sentence boundaries | A multilingual/abbreviation evaluation set shows incorrect splits: improve segmentation with measured examples |
| app/claim_extraction.py: normalisation fence | Exact source wording only; proposed rewrites are retained in original words for review | A held-out entity/coreference fence evaluation passes: consider semantic normalisation |
| app/claim_extraction.py: endpoint input | Whole-sentence batches, at most four calls of 4,096 completion tokens and 180 seconds; no durable in-progress resume or cross-process account pacing | Measured failures within these bounds: reassess work sizing/resume before increasing work; never truncate or save a partial extraction |



Classification quality is a separate evaluation limit: offline boundary fixtures
do not establish live model precision/recall, correct opinion filtering, complete
Sensitive Domain tagging, or resistance to prompt injection. Before unattended
checking, evaluate a held-out publisher corpus and preserve uncertainty for review.

Separate existing scope limit: the legacy GET /api/articles fetch path has not
been migrated to SafeFetcher. It requires its own Feed extraction hardening work.

## Claim persistence slice

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/claim_extraction.py: is_local_request | Loopback-only backend; no identity or ownership model | Before public access, reverse proxies or multiple users: design authenticated ownership |
| app/claim_extraction.py: replay_claims | Idempotency replays committed results, not in-progress model work | Concurrent retries/crashes cause measured duplicate model quota: add durable in-progress lease/recovery |
| app/claim_storage.py: save limits | One transaction, 1 Content + at most 99 Claims, serialized operations <= 1 MiB | Representative extractions exceed bounds: design atomic staging/publication or reassess plan; never truncate |
| app/claim_storage.py: record_json | Canonical Claim Records stored as JSON; database index is Content ID only | An approved query needs fields inside Claim Records: add typed columns/indexes with schema migration |
| app/claim_storage.py: transaction TTL | Failed/uncommitted staging relies on native 60-second expiry; no cleanup worker | Pending transactions approach shared quota or need faster release: add bounded explicit cleanup |
| app/claim_storage.py: append-only storage | Local/dev records have no automatic retention or delete API | Before sustained shared-project use or first quota alert: agree retention and deletion behavior |

Schema version 1 covers record shape, ID derivation and text segmentation.
Before changing any of these, plan backward reads or migration; never
silently accept incompatible saved grounding.

Tables share Pulse's project quotas and server-key security boundary.
Dedicated names and fixed routing are not hard table-scoped credentials.
Before public deployment or stronger separation requirements, revisit the
database/project boundary along with authentication.

Offline HTTP fixtures do not verify live Appwrite compatibility, real
transactions, configured scopes or remaining quota. The user-run smoke
test in CLAIM_STORAGE.md remains required.

## Candidate Page search slice

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/evidence_search.py: request slots | Three requests per process; no shared quota or search cache | Before public/multi-replica access, or repeated-search quota pressure: agree ownership/quota and measured cache policy |
| app/evidence_search.py: query baseline | English phrase + keywords; no semantic/entity expansion | Held-out Candidate Page recall/relevance trial before unattended retrieval: compare query methods using actual usable URLs |
| app/evidence_search.py: search pages | One NewsAPI page/query, up to 40 candidates; ephemeral results and exact URL deduplication only | After live coverage evaluation, or before resumable capture needs saved search provenance: decide pagination/provider coverage and persistence; Copy Groups belong to passage work |

NewsAPI's development allowance, delay, archive window and news-focused index
limit coverage. Search quality and accessible publisher text remain unproven
until a live trial. A successful empty search is never No Proof Found. No
automatic paid upgrade or fallback is introduced. See EVIDENCE_SEARCH.md.

## Wikipedia background discovery slice

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/evidence_search.py: Wikipedia slot | One provider phase at a time per process; no cross-replica coordinator | Before replicas or measured rate pressure: add shared coordination/caching only as needed |
| app/evidence_search.py: wikipedia_candidates | English; two queries, three pages/query, first 100 outbound links/lookup, 40 candidates; no continuation/persistence | Measured trusted-link recall failures or resumable capture requirements: reassess query/page limits and provenance storage |

Only main-namespace pages and HTTPS outward links are used. Old HTTP citations,
later link batches and pages outside the first three matches can be missed.
The lookup is not an immutable Wikipedia revision or proof an outbound link is
a citation/relevant Evidence. Live usefulness is unmeasured. Wikipedia text
stays background and eligibility follows the current approved Source policy. DuckDuckGo
HTML's confirmed challenge is a failed evaluation, not implemented code debt.

## Bounded Query Planner slice

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/evidence_query.py: input and anchors | English extractive anchors only; 4,000 characters/256 tokens; no aliases or relative-date resolution | Held-out valid-plan/recall evaluation rejects useful Claims, or multilingual retrieval is approved: reassess bounded input and grounded expansion |
| app/evidence_query.py: request budget | One Groq call, two queries, 2,048 completion tokens; no repair, fallback or persistence | Measured malformed-plan failures, or unattended retrieval needs durable budgets: evaluate bounded repair/recovery and audit storage |

The existing deterministic baseline remains a comparison method. Both methods
need held-out retrieval evaluation; shorter grounded queries do not guarantee
relevance, publisher coverage or accessible text. Shared Groq/Feed quotas remain
finite. Repeat searches may spend quota again. The prompt does not replace a
search index, bypass DuckDuckGo's challenge, or change Source eligibility.

## Query-quality correction

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/evidence_query.py: short-anchor rules and generic words | <=3 tokens/anchor; >=2 distinct anchors; broader subset keeps both roles; context may lose three literal occurrence suffixes; small English generic/time-word guard, not entity recognition | Held-out false rejections, unhelpful accepted plans, or multilingual search: reassess rules using actual model and usable-page results |

Model-proposed subject/context roles are not semantically certified by code.
Do not grow the generic-word list without measured examples or add a new entity
dependency to claim certainty. V1 live zero matches are recorded separately from
v2 offline rule checks; live v2 and held-out usefulness remain unproven.

## NewsData coverage slice

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/evidence_query.py: query budgets | NewsData capped at Free/Basic-compatible 100 characters for every plan | Measured useful-query rejections or reviewed plan limits change: revisit budget without truncation |
| app/evidence_search.py: NewsData branch | One broader expression, two five-domain batches, ten items each; no pagination/cache | Measured approved-page recall misses: evaluate bounded domain targeting or pagination before widening quota |

Free-plan delays and missing provider coverage are external limits, not errors
that prompts can repair. Source eligibility now includes two approved reporting
publishers; it does not establish truth, topical authority or independence.
Context checks are lexical, not a semantic role/entity guarantee. The original
eight-site PDF label is superseded by the approved Source policy text; its
editable diagram source was not available for an in-place diagram revision.

## Current marker audit

- `app/claim_extraction.py:47` - five concurrent requests per process; add a shared client quota if replicas or traffic allow one client to starve others.
- `app/claim_extraction.py:151` - replay committed requests only; add a durable in-progress lease if concurrent retries or crashes make duplicate model calls a measured quota problem.
- `app/claim_extraction.py:160` - loopback-only development API; replace with authenticated ownership before public access, reverse proxies or multiple users.
- `app/claim_extraction.py:193` - English-oriented boundaries, not an NLP parser; revisit when a multilingual/abbreviation evaluation set shows incorrect splits.
- `app/claim_extraction.py:257` - extractive wording only; enable semantic normalisation only after a held-out entity/coreference fence evaluation passes.
- `app/claim_extraction.py:308` - one bounded Article Text call, up to 100 sentences; add batching when representative articles exceed this limit.
- `app/claim_storage.py:85` - append-only local/dev records, no retention/delete API; agree retention before sustained shared-project use or the first quota alert.
- `app/claim_storage.py:86` - one Free-plan transaction, 1 Content + at most 99 Claims, payload <= 1 MiB; revisit when representative extractions exceed either bound.
- `app/claim_storage.py:94` - Claim Records remain JSON, indexed only by Content; add typed columns when an approved query needs fields inside a Claim Record.
- `app/claim_storage.py:110` - uncommitted staging relies on Appwrite's 60-second expiry; add explicit cleanup if pending transactions approach shared quota or require faster release.
- `app/content_extraction.py:84` - worker capacity is per process; add a shared quota when using multiple API replicas or when one client can starve others.
- `app/evidence_query.py:64` - conservative 100-character NewsData query budget for all plans; revisit on measured useful-query rejections or reviewed provider limit changes.
- `app/evidence_query.py:66` - short-anchor/subset rules and an English generic/time-word backstop, not entity recognition; revisit on held-out false rejections, unhelpful accepted plans, or before multilingual search.
- `app/evidence_query.py:81` - English extractive spans only, <=4,000 characters/256 tokens, no aliases/date resolution; revisit when held-out valid-plan/recall evaluation rejects useful Claims or before multilingual retrieval.
- `app/evidence_query.py:84` - one Groq call, <=2 queries/2,048 completion tokens, no repair/fallback/persistence; revisit after measured malformed-plan failures or before unattended retrieval needs durable budgets.
- `app/evidence_search.py:21` - three requests per process, no shared quota or search cache; revisit before public/multi-replica access or measured repeated-search quota pressure.
- `app/evidence_search.py:23` - Wikipedia calls serialize per process; add shared coordination before replicas or measured rate pressure allow overlapping requests from this service.
- `app/evidence_search.py:196` - two English queries, three pages/query, 100 outbound links/lookup and 40 candidates, without continuation or persistence; revisit after measured trusted-link recall failures or before resumable capture needs saved provenance.
- `app/evidence_search.py:298` - English phrase + keyword baseline, no semantic expansion; revisit on a held-out Candidate Page recall/precision trial before unattended retrieval.
- `app/evidence_search.py:307` - one NewsAPI page per query, at most 40 candidates, no persistence or Copy Groups; revisit after live coverage evaluation or before resumable page capture needs saved search provenance.
- `app/evidence_search.py:330` - first 10 broad NewsData matches/query, no pagination or domain batches; revisit after measured approved-page recall misses before widening quota.
- `app/extraction/article_text.py:99` - static HTML only; consider an approved renderer when representative publisher failures justify its cost, keeping blocked pages as failures.
- `app/extraction/safe_fetcher.py:105` - try one public IP, preferring IPv4; add validated address fallback when a real publisher fails because its first address is unavailable.

Backend markers: 23. Markers without a revisit trigger: 0.

## Observed planner failure - 2026-11-30

The live NewsData/LLM request triggered the existing measured-plan-failure
revisit condition. Added fixed rule/query-index diagnostics before changing
search semantics or increasing quota. The existing one-call/no-repair ceiling
remains. Revisit role/subset/generic-word rules after the next actual diagnostic
identifies the rejected shape; use held-out examples before relaxing them.
No automatic retry, silent fallback or claim-specific production seed is added.


## Missing-reference warning correction - 2026-12-01

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/claim_extraction.py: reference warning | Bounded English lexical cues, not complete coreference, speaker resolution or semantic context certification | Held-out missed or falsely flagged references, and before widening search readiness: evaluate context-aware detection without unsupported rewrites |

This correction adds only `my`, `him`, `them`, `hers` and `theirs` to the
existing whole-word cues. It does not certify an antecedent, remove blanket
partial/restoration warnings, fix heading/poll classification, or rewrite saved
flags. Schema-1 historical reads/replays remain immutable. The existing 23
markers above remain; this new marker brings the current total to 24, all with
revisit triggers. The code graph is refreshed in the isolated code snapshot;
no semantic documentation/PDF re-extraction is claimed.

## C1.2 debt review and corrections - 2026-12-01

Closed narrow problems: restored full sentences no longer receive a misleading
partial-span label; `classified` now names model-proposal coverage clearly;
an available model tag no longer disappears when the merged record's first tag
was null. Genuine classification gaps and all review blocking remain.

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/claim_extraction.py: same-span domain merge | Keep the first non-null model tag; no resolution of conflicting non-null tags | Before automated triage: agree conflict representation and record semantics without silently changing historical Claims |

Current backend markers: 25; no marker lacks a revisit trigger. One marker
makes an existing limitation explicit; marker count is not a debt-reduction
metric. Conflicting tags, semantic coreference, atomic assertion identity and
overlapping restored assertions remain open. No source deletion based solely
on span containment, blanket flag clearing or speculative framework is added.
Separate correctness/security and ponytail-review results are included in the
delivery proof. The latter found no avoidable application lines to remove.

## Bounded retrieval review - 2026-12-01

Closed concrete debt: original model selections are now auditable after sentence
restoration; duplicate saved-load/grounding/review-gate code is shared by discovery
and retrieval; capture reuses the established Safe Fetcher/held-worker lifecycle
rather than introducing a second downloader. The observed widget leak is fixed
at its measured DOM boundary. Optional malformed metadata no longer discards text.

| Deliberate limit | Revisit trigger |
| --- | --- |
| One measured TOI poll class token, not complete widget detection | Publisher DOM changes or a captured widget survives; retain real poll reporting |
| Explicit current-page metadata only, bounded JSON-LD; dates may be null | Measured missing publisher dates; never infer from modified dates/URL |
| English lexical overlap, 400 sentences, 1200 characters/window | Held-out passage precision/recall misses before unattended retrieval; compare BM25 |
| First three serial captures, total 60 seconds, request-local records only | Measured candidate-order misses or approved durable/resumable Evidence contract |
| Exact text/final-URL copies only; all independence unproven | Syndication/reworded-copy evaluation before any independent-source count or Verdict |
| Optional origin is caller-known, otherwise explicit unknown | Approved origin provenance storage contract; do not guess the first appearance |

Existing semantic coreference, atomic assertion identity/overlap, conflicting
non-null Sensitive Domain tags and public/shared quotas remain open. Acknowledged
warnings are never resolved or made eligible for judging by this Ticket.
No dependency, generic provider/ranking framework, automatic retry, LLM passage
rewriting or Evidence database schema was introduced. Separate review records
preserve actual findings and limits; marker counts do not measure debt reduction.

Current backend markers: 29; markers lacking a revisit trigger: 0.

## HT measured-component revisit - 2026-12-01

Observed capture contamination triggered the existing publisher-parser revisit.
Closed the two demonstrated component leaks using native pruning, without a
custom cleanup layer, broad text blacklist or new dependency. The existing
component marker now covers measured TOI and HT UI signatures. Revisit when
those DOM markers change or boilerplate survives; preserve genuine reporting
and ordinary links. Parser cleanliness and lexical passage quality are separate.
Weak E2, semantic quote context and the zero-match NewsAPI request remain open.

### Current backend marker inventory

The following replaces older line-number inventories for current code. Each
marker states its deliberate ceiling/simplification and upgrade trigger.


- `app/claim_extraction.py:47` - ponytail: five concurrent requests per process; add a shared client quota if replicas or traffic allow one client to starve others.
- `app/claim_extraction.py:179` - ponytail: replay committed requests only; add a durable in-progress lease if concurrent retries or crashes make duplicate model calls a measured quota problem.
- `app/claim_extraction.py:189` - ponytail: loopback-only development API; replace with authenticated ownership before public access, reverse proxies or multiple users.
- `app/claim_extraction.py:222` - ponytail: English-oriented boundaries, not an NLP parser; revisit when a multilingual/abbreviation evaluation set shows incorrect splits.
- `app/claim_extraction.py:268` - ponytail: keep the first non-null tag; agree conflicting-tag representation before automated triage.
- `app/claim_extraction.py:295` - ponytail: extractive wording only; enable semantic normalisation only after a held-out entity/coreference fence evaluation passes.
- `app/claim_extraction.py:308` - ponytail: lexical reference cues, not coreference; revisit on held-out missed or falsely flagged references before widening search readiness.
- `app/claim_extraction.py:348` - ponytail: one bounded Article Text call, up to 100 sentences; add batching when representative articles exceed this limit.
- `app/claim_storage.py:85` - ponytail: append-only local/dev records, no retention/delete API; agree retention before sustained shared-project use or the first quota alert.
- `app/claim_storage.py:86` - ponytail: one Free-plan transaction, 1 Content + at most 99 Claims, payload <= 1 MiB; revisit when representative extractions exceed either bound.
- `app/claim_storage.py:94` - ponytail: Claim Records remain JSON, indexed only by Content; add typed columns when an approved query needs fields inside a Claim Record.
- `app/claim_storage.py:110` - ponytail: uncommitted staging relies on Appwrite's 60-second expiry; add explicit cleanup if pending transactions approach shared quota or require faster release.
- `app/content_extraction.py:87` - ponytail: worker capacity is per process; add a shared quota when using multiple API replicas or when one client can starve others.
- `app/evidence_passages.py:83` - ponytail: English exact-token overlap, 400 sentences and 1200-character windows; revisit with held-out relevance/recall results before unattended retrieval.
- `app/evidence_query.py:65` - ponytail: conservative 100-character NewsData query budget for all plans; revisit on measured useful-query rejections or reviewed provider limit changes.
- `app/evidence_query.py:67` - ponytail: short-anchor/subset rules and an English generic/time-word backstop, not entity recognition; revisit on held-out false rejections, unhelpful accepted plans, or before multilingual search.
- `app/evidence_query.py:82` - ponytail: English extractive spans only, <=4,000 characters/256 tokens, no aliases/date resolution; revisit when held-out valid-plan/recall evaluation rejects useful Claims or before multilingual retrieval.
- `app/evidence_query.py:85` - ponytail: one Groq call, <=2 queries/2,048 completion tokens, no repair/fallback/persistence; revisit after measured malformed-plan failures or before unattended retrieval needs durable budgets.
- `app/evidence_retrieval.py:144` - ponytail: first three candidates, serial capture, 60-second ceiling and no durable state; revisit after held-out recall misses or an approved resumable-retrieval contract.
- `app/evidence_search.py:21` - ponytail: three requests per process, no shared quota or search cache; revisit before public/multi-replica access or measured repeated-search quota pressure.
- `app/evidence_search.py:23` - ponytail: Wikipedia calls serialize per process; add shared coordination before replicas or measured rate pressure allow overlapping requests from this service.
- `app/evidence_search.py:213` - ponytail: two English queries, three pages/query, 100 outbound links/lookup and 40 candidates, without continuation or persistence; revisit after measured trusted-link recall failures or before resumable capture needs saved provenance.
- `app/evidence_search.py:323` - ponytail: English phrase + keyword baseline, no semantic expansion; revisit on a held-out Candidate Page recall/precision trial before unattended retrieval.
- `app/evidence_search.py:332` - ponytail: one NewsAPI page per query, at most 40 candidates, no persistence or Copy Groups; revisit after live coverage evaluation or before resumable page capture needs saved search provenance.
- `app/evidence_search.py:355` - ponytail: first 10 broad NewsData matches/query, no pagination or domain batches; revisit after measured approved-page recall misses before widening quota.
- `app/extraction/article_text.py:100` - ponytail: static HTML only; consider an approved renderer when representative publisher failures justify its cost, keeping blocked pages as failures.
- `app/extraction/article_text.py:107` - ponytail: measured publisher UI components only; revisit if DOM markers change or boilerplate survives, preserving reported text and ordinary links.
- `app/extraction/page_metadata.py:65` - ponytail: 64 KiB/100 JSON-LD objects, explicit current-page publication only; revisit on measured missing publisher dates, never infer from modified dates or URLs.
- `app/extraction/safe_fetcher.py:107` - ponytail: try one public IP, preferring IPv4; add validated address fallback when a real publisher fails because its first address is unavailable.

Backend markers: 29. Markers without a revisit trigger: 0.

## Event-query broadening - 2026-12-02

The existing short-anchor marker now also bounds three lower-case occurrence
suffixes: ` took place`, ` occurred`, ` happened`. Only the second role may
retain a shorter exact prefix; the identifying role and other retained anchors
stay unchanged. Trigger: measured useful-plan rejection or multilingual search.
No new marker count, dependency, fallback or quota is introduced. Historical
line-number inventories above describe their earlier snapshots. Live usefulness
still needs a non-origin page; the first measured NewsData attempt retained only
the original TOI article. See the dated broadening validation for the current audit.


## NewsData Source targeting - 2026-12-02

The measured first-page rejection/only-origin results triggered the existing
domain-targeting revisit condition. Its active marker now limits NewsData to
one broader validated expression, two groups of five approved domains and ten
results per group. Upgrade trigger: measured approved-page misses or before
Source policy exceeds ten. Fail rather than silently truncate/add requests.
Historical line inventories describe old snapshots; current validation contains
the latest source-comment audit. No new source marker or dependency introduced.
Remaining limits: indexed/first-page coverage, exact wording, language, weak
lexical passages and unproven source independence. No generic prompt extension
or further provider work is included. Revisit only with measured acceptance gaps.


## Observed opaque provider failures - 2026-12-02

Three actual provider_unavailable503s triggered bounded diagnostics before any
further query/domain changes. NewsData status, failed scope and a fixed failure
kind are retained; raw bodies/messages/codes are deliberately not exposed. This
does not repair a rejected filter or establish quota pressure. Revisit after an
actual observed provider_issue identifies the failure class; do not add retries
or expose arbitrary upstream text. No new source marker/dependency introduced.


## Experimental Google protocol - 2026-12-02

| File | Shortcut | Ceiling | Revisit trigger |
| --- | --- | --- | --- |
| app/evidence_google_news.py | Undocumented public link-resolution format; no resolver cache/browser/retry | Up to two RSS queries (unquoted fallback if first keeps zero), first 40 items/query, five page reads, one batch; existing deadlines | Observed protocol/rate changes or before production access |

Publisher hints cannot certify a page; only decoded URLs passing the unchanged
Source fence become Candidate Pages. Index completeness/first-page caps, English
exact wording, weak lexical passages and source independence remain open limits.
No third-party decoder package/proxy/retry defaults were imported. Anonymous
protocol proof is local evaluation input, not a runtime cache or seeded Evidence.
Native/client support and actual end-to-end usefulness require the live check.


## Bounded phrase menu — 2026-12-02

| File | Shortcut | Ceiling | Revisit trigger |
| --- | --- | --- | --- |
| app/evidence_query.py | Enumerate contiguous exact phrases without semantic ranking | At most765 choices from256tokens, <=3tokens/80characters each; one existing model call | Measured prompt-size/latency failures or before multilingual planning |

This removes the model's offset/token-counting task, not semantic query mistakes.
The menu increases possible prompt size; deadlines/completion/response bounds are
unchanged. Unknown choices fail without repair. Do not claim fixtures prove live
model quality or broaden prompts blindly after failure. All prior debt remains.


## Google plan/execution alignment — 2026-12-02

The existing one-model-call planner marker now names Google's one-query limit
separately from other providers' two-query ceiling. No new marker or framework
was needed. The redundant Google focused/broader task is removed, without
loosening grounding or automatically salvaging rejected model output. The same
observed malformed-plan or unattended-budget trigger remains. Numbered phrase
menus, English semantic limitations and undocumented Google protocol debt remain;
one-query instructions do not guarantee useful model choices or indexed coverage.


## Stage 4 classification pilot - 2026-12-11

Only warning-free saved Claims enter judging; absence of warnings is not truth
or certified context sufficiency. One supplied page is recaptured, not an earlier
browser snapshot. No database, token-signing layer, cache or search is added.

| Limit | Revisit trigger |
| --- | --- |
| One supplied page, up to three existing lexical passages | Held-out usefulness failures; separately scope multi-page classification rather than expanding this tracer |
| One Judge call, 12,000 input characters, 2,048 output tokens, 64 KiB reply, 30-second Judge and 60-second total ceilings | Measured malformed/payload/deadline failures in the approved held-out pilot |
| Exact complete-sentence quotes and English capitalization/numeric/qualifier cues | Held-out missed conflicts or false rejections before public labels; these are not semantic entailment or NER |
| Request-local results only; recapture may change prior displayed passages | Explicit exact-snapshot reuse/resume requirement; agree provenance and retention first |

No live Stance quality, general prompt-injection resistance, source independence,
report aggregation or public access is proved by offline tests. Invalid model
output remains whole-call technical failure, not says_nothing. Existing semantic
coreference and conflicting-domain limits remain. No dependency was added.

Current application marker inventory (supersedes earlier line inventories):
- `backend/app/claim_extraction.py:47` — five concurrent requests per process; add a shared client quota if replicas or traffic allow one client to starve others.
- `backend/app/claim_extraction.py:179` — replay committed requests only; add a durable in-progress lease if concurrent retries or crashes make duplicate model calls a measured quota problem.
- `backend/app/claim_extraction.py:189` — loopback-only development API; replace with authenticated ownership before public access, reverse proxies or multiple users.
- `backend/app/claim_extraction.py:222` — English-oriented boundaries, not an NLP parser; revisit when a multilingual/abbreviation evaluation set shows incorrect splits.
- `backend/app/claim_extraction.py:268` — keep the first non-null tag; agree conflicting-tag representation before automated triage.
- `backend/app/claim_extraction.py:295` — extractive wording only; enable semantic normalisation only after a held-out entity/coreference fence evaluation passes.
- `backend/app/claim_extraction.py:308` — lexical reference cues, not coreference; revisit on held-out missed or falsely flagged references before widening search readiness.
- `backend/app/claim_extraction.py:348` — one bounded Article Text call, up to 100 sentences; add batching when representative articles exceed this limit.
- `backend/app/claim_storage.py:85` — append-only local/dev records, no retention/delete API; agree retention before sustained shared-project use or the first quota alert.
- `backend/app/claim_storage.py:86` — one Free-plan transaction, 1 Content + at most 99 Claims, payload <= 1 MiB; revisit when representative extractions exceed either bound.
- `backend/app/claim_storage.py:94` — Claim Records remain JSON, indexed only by Content; add typed columns when an approved query needs fields inside a Claim Record.
- `backend/app/claim_storage.py:110` — uncommitted staging relies on Appwrite's 60-second expiry; add explicit cleanup if pending transactions approach shared quota or require faster release.
- `backend/app/content_extraction.py:87` — worker capacity is per process; add a shared quota when using multiple API replicas or when one client can starve others.
- `backend/app/evidence_classification.py:101` — English numeric/capitalization/qualifier cues, not NER or entailment; revisit on held-out missed conflicts or false rejections before public labels.
- `backend/app/evidence_classification.py:117` — 12,000 input characters, one call/2,048 output tokens/64 KiB, no repair or persistence; revisit on measured held-out failures before widening this pilot.
- `backend/app/evidence_google_news.py:18` — experimental wire format, one RSS/five page reads/one batch per query, up to two queries when first retains zero, no cache/retry; revisit on format/rate changes or before production access.
- `backend/app/evidence_passages.py:83` — English exact-token overlap, 400 sentences and 1200-character windows; revisit with held-out relevance/recall results before unattended retrieval.
- `backend/app/evidence_query.py:69` — conservative 100-character NewsData query budget for all plans; revisit on measured useful-query rejections or reviewed provider limit changes.
- `backend/app/evidence_query.py:71` — short anchors, an English generic/time backstop and three literal occurrence suffixes, not entity recognition; revisit on held-out false rejections, unhelpful accepted plans, or before multilingual search.
- `backend/app/evidence_query.py:87` — English extractive spans only, <=4,000 characters/256 tokens, no aliases/date resolution; revisit when held-out valid-plan/recall evaluation rejects useful Claims or before multilingual retrieval.
- `backend/app/evidence_query.py:90` — <=765 exact 1-3-token choices, no phrase ranking; revisit after measured prompt-size/latency failures or before multilingual planning.
- `backend/app/evidence_query.py:107` — one Groq call; exactly one query for Google, at most two for others; 2,048 completion tokens, no repair/fallback/persistence; revisit after measured malformed-plan failures or before unattended retrieval needs durable budgets.
- `backend/app/evidence_retrieval.py:157` — up to 5 attempts to reach 3 readable pages serially within 60 seconds, no durable state; revisit if held-out retrieval misses usable pages beyond 5 attempts or requires resumable capture.
- `backend/app/evidence_search.py:22` — three requests per process, no shared quota or search cache; revisit before public/multi-replica access or measured repeated-search quota pressure.
- `backend/app/evidence_search.py:24` — Wikipedia calls serialize per process; add shared coordination before replicas or measured rate pressure allow overlapping requests from this service.
- `backend/app/evidence_search.py:209` — two English queries, three pages/query, 100 outbound links/lookup and 40 candidates, without continuation or persistence; revisit after measured trusted-link recall failures or before resumable capture needs saved provenance.
- `backend/app/evidence_search.py:321` — English phrase + keyword baseline, no semantic expansion; revisit on a held-out Candidate Page recall/precision trial before unattended retrieval.
- `backend/app/evidence_search.py:330` — one NewsAPI page per query, at most 40 candidates, no persistence or Copy Groups; revisit after live coverage evaluation or before resumable page capture needs saved search provenance.
- `backend/app/evidence_search.py:365` — broader query, two groups of five Sources, ten results/group; revisit after measured approved-page misses or before Source policy grows beyond ten domains, without silently widening quota.
- `backend/app/extraction/article_text.py:100` — static HTML only; consider an approved renderer when representative publisher failures justify its cost, keeping blocked pages as failures.
- `backend/app/extraction/article_text.py:107` — measured publisher UI components only; revisit if DOM markers change or boilerplate survives, preserving reported text and ordinary links.
- `backend/app/extraction/page_metadata.py:65` — 64 KiB/100 JSON-LD objects, explicit current-page publication only; revisit on measured missing publisher dates, never infer from modified dates or URLs.
- `backend/app/extraction/safe_fetcher.py:107` — try one public IP, preferring IPv4; add validated address fallback when a real publisher fails because its first address is unavailable.

Backend markers: 33. Markers without an explicit revisit trigger: 0.


## D4.1 observed classification failure - 2026-12-11

A real generic judge_invalid_response triggered fixed safe rejection diagnostics.
This closes the observability gap without changing acceptance rules, prompts or
quotas. Diagnostics reveal only the first code rejection; unknown draft content
and semantic accuracy remain unavailable. No new marker or abstraction is needed.
The apostrophe-style name-cue false rejection is reproduced offline but remains
unfixed in this diagnostic-only slice. Its role in the old live failure is
unproven. Revisit the existing lexical-cue limit with an explicitly scoped narrow
correction, preserving exact saved text/quotes and rejecting actual name changes.
Backend application markers remain 33, all with explicit revisit triggers.

## Claim provider budget closure - 2026-12-12

Observed account 429/TPM and request-size 413 failures supersede the old no-batching
row. Header-directed waiting and at most one 429 retry remain request-local;
five concurrent requests and other apps may still share the account allowance.
More than four initial groups is rejected before AI work. Splits/repairs consume
the same finite call budget. Extra prompt overhead may change actual usage.
No claim of live reliability, semantic quality, quota ownership or automatic
background resume. Existing committed replay remains the recovery contract.

## Request pacing follow-up - 2026-12-12

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/claim_extraction.py: propose_batches pacing | Serialized UTF-8 prompt bytes + 256 margin + reply allowance; no exact tokenizer | Measured over-waiting: evaluate an approved exact tokenizer before increasing work budgets |

Observed final-call 429 exposed the omitted prompt allowance. Pacing now includes
serialized prompt UTF-8 bytes + 256 chat-template margin + the completion cap,
limited to a positive reported TPM cap. This deliberately overestimates ordinary
prose and can wait longer than exact token counting. It is not an exact tokenizer
for every configured model. Revisit only if measured waits/failures remain a
blocker; evaluate an approved tokenizer/work split before increasing call/token
budgets. Missing/malformed hints and shared-account traffic remain bounded by
existing failure/retry rules. No new dependency or cross-process scheduler.


## Review flags narrowed - 2026-12-16

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/claim_extraction.py: has_unresolved_reference | English-only lexical pronoun/name rule, not coreference; a common noun capitalized only because it starts the sentence (e.g. "Officials pulled them out.") counts as a proper-name candidate | Held-out missed or falsely flagged references: evaluate context-aware coreference without unsupported rewrites |


## Evidence retrieval skips unreadable pages - 2026-12-16

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/evidence_retrieval.py: retrieve | Up to 5 attempts to reach 3 readable pages serially within 60 seconds, no durable state | Held-out retrieval misses usable pages beyond 5 attempts or requires resumable capture |


## Google site scope and trusted list - 2026-12-16

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/evidence_google_news.py: google_candidates | Experimental wire format, up to two queries (unquoted fallback if first retains zero), five page reads/batch per query, no cache/retry | Observed protocol/rate changes or before production access |
| app/evidence_search.py: BOUNDED_DISCOVERY_SOURCES | NewsAPI and NewsData stay bounded to the first 10 Trusted Sources | Revisit before expanding provider source quotas beyond 10 domains |


## Judge omission rule and Reuters skip - 2026-12-16

| Location | Deliberate limit | Trigger and upgrade |
| --- | --- | --- |
| app/trusted_sources.py: FETCH_BLOCKED_DOMAINS | `reuters.com` skipped in Google News discovery because it returns HTTP 401 to our static fetcher; stays in `TRUSTED_SOURCES` | Remove when a working fetch path exists |
