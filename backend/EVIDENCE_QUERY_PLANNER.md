# Bounded Query Planner - 2026-11-30

Status: v1 installed by the User; one live Groq/NewsAPI empty-result path is
confirmed. Prompt v2 and its query-quality checks are offline-tested in the new
guarded delivery. Native v2 installation/suite and live usefulness are pending.
The prompt is application-owned in app/evidence_query.py. Search Plan schema
and prompt can be reused by another adapter; only Groq is implemented here.

## Request

POST /api/evidence/search still accepts a saved content_id, claim_id and provider.
Optional query_strategy is deterministic (default) or llm. Existing requests
remain deterministic and spend no planning quota. Use existing saved IDs; this
endpoint has no Idempotency-Key and does not create or store Claims.

```json
{
  "content_id": "517931d991794357a0bccd024b0b3be7",
  "claim_id": "54df3fb0a2565c49919cbebd0d6db62f",
  "provider": "newsapi",
  "query_strategy": "llm"
}
```

These are the User's previously supplied IDs, not fabricated storage records.
Choose newsapi or wikipedia. NewsData, DuckDuckGo and Groq browser search are
not enabled by this Ticket. Wikipedia remains background discovery only.

## Planning and grounding

After the existing saved-record, local-access, review and provider-key checks,
Python tokenizes the immutable Claim text and supplies token text/start/end
positions to one Groq request. System instructions are separate from untrusted
Claim data. The model proposes one or two lists of exact character spans, not
rewritten Claims, free-text searches, destinations, Evidence or judgments.

Python slices the supplied Claim, checks whole token boundaries, signed values,
dates, source bounds and strict schema, then builds quoted provider expressions.
NewsAPI joins anchors with AND; Wikipedia uses quoted phrases separated by
spaces. Anchors cannot contain ASCII quotes, backslashes or Unicode control/
format characters. Duplicate anchors and equivalent anchor sets (including reordered ones) are merged.
An invalid second query rejects the entire plan before any search begins.

Anchors may omit Claim details to broaden discovery. Selected terms stay exact;
omission never rewrites the Claim or establishes support. A neutral search can
find contrary material too. Relative dates such as "five months ago" are not
resolved from model memory. Entity aliases and semantic expansion remain out.

## Limits and configuration

| Bound | Limit |
| --- | --- |
| Planner input | 4,000 Unicode code points and 256 tokens; reject, never truncate |
| Model requests | One per explicit llm request; no repair/retry/fallback |
| Queries / anchors | At most 2 queries, 2-6 distinct anchors each, <=3 tokens and 80 characters per anchor |
| Rendered query | At most 500 characters |
| Completion / reply | 2,048 completion tokens; 64 KiB raw identity-encoded reply |
| Planner deadline | EVIDENCE_QUERY_TIMEOUT_SECONDS=10; configurable >0 and <=30 |
| Provider phase | Existing EVIDENCE_SEARCH_TIMEOUT_SECONDS=15; unchanged |
| Request capacity | Existing three requests per process, including planning |

Use private GROQ_EVIDENCE_API_KEY for the evidence Search Planner (if empty, it falls back to GROQ_API_KEY; Claim Extraction always uses GROQ_API_KEY). Optional GROQ_QUERY_MODEL overrides
GROQ_CLAIM_MODEL for planning; an absent/empty override reuses the Claim model.
The User previously configured openai/gpt-oss-120b; no environment values were
inspected here. The model must support the existing chat-completions JSON mode.
See EVIDENCE_QUERY_PLANNER.env.example for optional non-secret settings only.
No dependency installation, new key, table or hosting service is required.

Storage keeps its existing bounded read operations. Planner and search have
separate phase deadlines; this is not a new end-to-end request deadline.
Repeated requests can spend quota again; the shared Groq/Feed accounts keep
their existing rate and billing limits. Nothing automatically upgrades a plan.

## Response and diagnostics

Successful responses retain the original Claim Record, queries and Candidate
Pages, and add query_strategy plus diagnostics, one entry per executed query.

| Field | Meaning |
| --- | --- |
| query_index | Zero-based index into queries |
| provider_matches | Provider-reported total matches, not all downloaded or usable |
| discovery_pages_examined | Wikipedia pages checked for links; zero for NewsAPI |
| urls_examined | Returned URL entries considered, including repeated entries |
| filtered_urls | Rejected destination/title entries, or URLs beyond the candidate cap |
| duplicate_urls | Eligible entries whose normalized URL was already retained |
| retained_urls | New Candidate Pages added by this query |

urls_examined equals filtered_urls + duplicate_urls + retained_urls. Counts do
not measure relevance, independent Sources, truth or search completeness. Wiki
outbound links are not necessarily citations. provider_matches can exceed the
bounded entries examined; absence from the first page is not proof of absence.
Two empty cases are distinguishable: zero reported matches, or returned URL
entries filtered under policy. Neither is a Verdict or No Proof Found.

## Explicit planning failures

All failures use status=could_not_finish, outcome=null, no candidates and no
partial diagnostics presented as complete. No raw reply or exception is logged.

| HTTP | Reason |
| --- | --- |
| 422 | planner_input_too_large |
| 502 | planner_invalid_response / planner_weak_query |
| 503 | planner_not_configured / planner_rate_limited / planner_denied / planner_unavailable |
| 504 | planner_timeout |

Malformed JSON/schema, duplicate JSON fields, invalid spans, compressed/oversized
replies, refusals, truncation and unexpected tool calls fail explicitly. The
existing search/storage failures retain their contracts. No silent deterministic
fallback occurs. A caller can explicitly request deterministic mode instead.

## Verification and next boundary

Automated tests use the public search endpoint and external HTTP fixtures only.
They prove validation and quota/failure behavior, not live model quality. Use the
delivery's optional Smoke-QueryPlanner.ps1 for one live request after native
tests/restart. Record actual queries, diagnostics, retained URLs and elapsed time.
Do not call this research useful merely because an empty response succeeds.

After this Ticket: evaluate a NewsData adapter separately, then safely capture
real allowed publisher pages and exact passages. Do not convert every search
article into new Claims; passages are compared with the original saved Claim.
Judge/Code Fence/Verdict stages remain separate, explicitly scoped work.

## Query-quality extension - 2026-11-30

Prompt v2 puts the identifying subject/topic FIRST and event/relation/concrete
context SECOND. Remaining anchors are optional details. A distinct broader
query must be a proper subset of the focused query and keep BOTH first two
distinct anchors. It cannot discard context just to issue another search.
If no useful broader subset exists, the model should return one query.

Each anchor has at most three existing tokenizer tokens, plus the existing
80-character limit. Every query needs at least two distinct anchors. An explicit
English generic/time-word backstop rejects plans containing only those words
or numbers/dates. Weak queries fail as planner_weak_query (HTTP 502), before
provider calls. No automatic model repair or deterministic fallback is added.

These checks enforce structure and retention of the model's declared anchors.
They do not certify that the model chose a real identity or the right event.
They are not NER or semantic understanding. A useful plan can still be rejected
by the conservative lexical rule, and a weak semantic choice can still pass.
Measure both on held-out saved Claims; do not treat fixture success as live
model/retrieval success. See EVIDENCE_QUERY_QUALITY_SPEC.md and
EVIDENCE_QUERY_QUALITY_EVALUATION.md.

The User's v1 wedding search returned two queries and zero provider matches for
each; urls_examined=filtered_urls=0. No returned URLs reached filtering. The
query strings were long family descriptions and a relative-time-only fallback.
This confirms live compatibility, not usable publisher discovery. V2 live
results have not yet been supplied. All Sources and provider limits stay fixed.

## Approved coverage repair - 2026-11-30

The User approved adding timesofindia.indiatimes.com and hindustantimes.com to
the existing eight Sources: TEN eligible Sources now, with no wildcard approval
of indiatimes.com or its sibling publishers. Eligibility is not truth or
independence. See SOURCE_POLICY_2026-11-30.md; earlier eight-source statements
above describe the historical slice.

POST /api/evidence/search additionally accepts provider=newsdata using the
existing NEWSDATA_API_KEY and NewsData v2 /api/2/news. At most two first-page
requests, ten articles each; no country restriction, automatic fallback,
pagination, publisher fetch or new database write. Search is broad, then each
returned original URL is independently filtered against all ten approved Sites.
NewsData queries are capped at 100 characters (Free/Basic-compatible), with
no truncation. Overlong deterministic or model queries return query_too_long.

Prompt v3 and code reject a second/context anchor made only of generic action/
time words even when the subject is specific. Existing grounding, two retained
roles, budgets and uncertainty flags remain. Concrete numeric/date context is
not rejected merely for containing no alphabetic terms; role quality still
depends on the model, not a named-entity recognizer.

Success responses add coverage_note: NewsAPI free Developer articles have a
24-hour delay; NewsData Free has a 12-hour delay. These are conditional plan
facts, not an assertion that a particular request is on that plan or that a
specific page is indexed. The User confirmed NewsAPI Developer/free; NewsData
plan was not inspected. Index coverage, freshness and bounded first-page
filtering can still yield no_candidates. That is not a Verdict.

See EVIDENCE_COVERAGE_SPEC.md and its dated validation record. No actual native
backend live result is claimed from offline fixtures or the assistant's web
search. The new live self-check creates no Claims and does not judge them.

## Weak-plan diagnostics correction - 2026-11-30

The User's NewsData/LLM request stopped with planner_weak_query. No search was
made; empty queries/diagnostics are not a successful no_candidates result.
The old response hid which validation rule failed, so it does not establish
that generic context caused this particular failure. Do not infer the raw plan.

Weak-plan errors now include planner_issue with a fixed rule label and the
zero-based query_index (0 first, 1 second). No raw model reply, spans or rejected
expressions are returned or logged. Existing reason/HTTP status are unchanged.

| rule | Meaning |
| --- | --- |
| anchor_too_many_tokens | An anchor contains more than three tokens |
| too_few_distinct_anchors | A query has fewer than two distinct anchors |
| generic_query | The query lacks a non-generic alphabetic term |
| generic_context | The second anchor contains only generic words |
| broader_query_drops_roles_or_adds_anchors | The broader query adds anchors, fails to be a proper subset, or loses a required role |

Example error detail (schema example, not the User's observed model plan):
`"planner_issue": {"rule": "generic_context", "query_index": 0}`.

The validators, prompt, one-Groq-call budget, provider limits and no-fallback
policy are unchanged. Successful responses omit planner_issue. Invalid spans,
malformed replies and service failures retain their existing reasons and omit
this quality detail. The exact live wedding Claim with curly apostrophes passes
offline with short grounded name/event anchors. This does not prove the live
model selects those anchors, or that NewsData returns a relevant page.

Do not advise deterministic NewsData for this long Claim: its current baseline
exceeds the 100-character budget. Next live check: install this patch, restart
the local backend, repeat the same request once and inspect planner_issue.
No new key, table, dependency, glossary meaning or endpoint is introduced.

## Current extension: bounded event prefix - 2026-12-02

Prompt v4 and code now allow the second context anchor in a broader query to
retain its exact prefix while removing only a trailing lowercase ` took place`,
` occurred` or ` happened`. The identifying first anchor stays unchanged;
remaining anchors must be unchanged optional anchors from the focused query.
All grounding, token boundaries, generic-context checks, lengths and two-query
budgets remain. Existing proper subsets and equivalent-query dedup still work.
The broader_query_drops_roles_or_adds_anchors diagnostic also covers invalid
shortening attempts. See QUERY_EVENT_BROADENING_2026-12-02.md for the observed
origin-only live result, exact contract, HTTP proof and remaining live limits.
This section supersedes older whole-anchor-only subset wording above. It does
not authorize arbitrary subspans, Claim rewriting, extra calls or fallback.


## Execution of NewsData plans - 2026-12-02

Planning schema, prompt v4 and validation are unchanged by Source targeting.
NewsData executes only the last/broader validated query in two five-domain
batches, at most ten results each. A one-query plan uses its one query twice.
The response queries list contains the executed expression once; two diagnostics
point to index0 and disclose different source_domains. This is not two model
calls or automatic retry. Other providers retain their existing query execution.
Earlier one-diagnostic-per-query statements are historical for NewsData: its
diagnostic now describes each executed query/filter request. No unexecuted
focused query is presented as searched. See EVIDENCE_SEARCH.md.


## Google execution option - 2026-12-02

The same grounded planner/deterministic baseline now supports provider=google_news.
Prompt v4 is unchanged. Google rendering uses space-separated quoted exact
anchors, with a local500character limit. The last/broader validated expression
is executed once; one Groq call at most, no repair/retry/fallback. Feed and link
resolution do not call an LLM. Existing planner input/role/word/span checks and
default409/explicit warning acknowledgement remain unchanged. Google is only
discovery; fetched eligible publisher text supplies Evidence. No truth label.


## Numbered phrase choices — current v5 contract, 2026-12-02

Supersedes the historical free-offset proposal format above. Existing public
search/retrieve inputs and returned queries are unchanged. Python enumerates
up to765 exact contiguous 1–3-token phrases, each <=80characters with no ASCII
quotes, backslash or Unicode control/format characters. The untrusted user JSON
contains claim_text and phrases:[{id,text}]; positions remain local to Python.
The model selects integer IDs in queries:[{anchors:[id,...]}], never positions
or replacement prose. These IDs exist only for this request, not saved Claim IDs.
Unknown/negative/non-integer IDs, legacy offset objects and extra fields fail
as planner_invalid_response before any provider call. No silent translation of
legacy model output exists in the application. Long phrases are not offered;
the old anchor_too_many_tokens label remains a defensive validator label, not
the expected diagnosis for an unknown choice in v5. Other weak-query labels,
roles, broader-query rules, dedup and rendered-provider limits remain unchanged.

Input4000characters/256tokens, one Groq call,2048completion tokens,64KiB reply,
existing deadlines/capacity remain. The menu can enlarge outgoing prompt size;
no assertion of reduced latency/cost or reliable model choices. No semantic
ranking, alias expansion, retry/repair/fallback, storage rewrite or added provider.
See PLANNER_PHRASE_CHOICES_2026-12-02.md for actual red/green/full proof and
installed Google results that motivated this change. A valid plan does not
prove relevance, independence or truth; live usefulness remains a separate check.


## Google single-query alignment — current v6, 2026-12-02

Google already executes one broad query. Its model instructions and advertised
JSON schema now require exactly one query too. The general phrase-selection,
grounding, meaningful subject/context, distinct-anchor, byte and provider-length
checks remain. Python independently rejects any Google plan with another count
as planner_invalid_response before discovery; it never discards or salvages an
unexpected second query. No unvalidated query or automatic retry is used.

Other providers retain their one-or-two-query schema and focused/broader rules,
including the existing permitted event-prefix shortening. Their query execution
and request ceilings are unchanged. The phrase menu and model response still
use request-local integer IDs introduced in v5. No HTTP caller, saved record or
configuration migration is needed. Google still makes at most one planning call,
one RSS query, three Google page reads and one resolution batch, then the existing
bounded publisher capture/passage path. See GOOGLE_SINGLE_QUERY_2026-12-02.md.
