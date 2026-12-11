# Approved bounded passages, Copy Groups and retrieval

POST /api/evidence/passages: saved content_id/claim_id + publisher URL,
acknowledge_review_warnings=false default, optional origin_url. It reads and
grounds the saved Claim, captures the actual page directly in Python and selects
up to 3 exact passages. Caller-supplied page text/passages are never accepted.

POST /api/evidence/retrieve: saved IDs/provider/query_strategy, the same warning
acknowledgement and optional origin_url. Compose existing saved-Claim discovery,
safe capture and selection services without self-HTTP. Attempt at most the first
3 non-origin Candidate Pages; capture at most 3 actual pages. No automatic
provider fallback, pagination, retry, model-based passage rewriting or DB writes.

Total request deadline: 60 seconds, covering reads/planning/provider/capture.
Existing phase deadlines, three discovery request slots and held capture-worker
capacity remain. At most 3 captures run serially to preserve bounded resources.
Partial progress is explicit. A total timeout may return already captured data
with a partial outcome; no data/progress means a technical failure. Capture
failures are not no-evidence conclusions. Successful bounded search with no
usable passages is not proof that Evidence is absent.

Selection uses existing deterministic sentence boundaries, not another Claim
Extraction call. Candidate passages are up to two consecutive sentences and
1200 Unicode characters, never cut mid-sentence. At most 400 sentence chunks per
page; over-limit selection fails explicitly instead of silently truncating. Rank
by exact case-folded non-function-word Claim token overlap, require at least
min(2, Claim-token-count) shared tokens, return top 3 non-overlapping windows.
This is an English lexical baseline, not semantic relevance or entailment;
paraphrases and conflicting numbers can be missed and need held-out evaluation.
No numeric relevance score is presented as Confidence.

Passage records: request-local [E1] tags, exact passage text/start/end within
the returned cleaned page text, page index, source URLs/domain, explicit page
date or null, UTC fetched_at and request-local Copy Group ID. Original Claim and
review flags are returned unchanged. These are fetched grounded passages, not
Stances or Verdicts. Acknowledgement never approves judging/report generation.

Copy Groups use connected components for identical final URLs or identical
cleaned text, preserving all pages/passages. Other groups carry independence
not_established. Declared canonical alone is not used to certify a copy or
independence. No semantic syndication detection claim or independent-source tally.

Known origin: exclude normalized requested/final URLs and matching declared
canonical URL. Also do not use page text identical to the saved full Content as
its own corroboration. Unknown origin remains explicit. No URL guessing or
model-added origin. Exclusions do not prove any remaining page independent.

Outcomes: passages_found; no_usable_passages; partial with explicit per-page
problems; could_not_finish for technical failure without progress. Retain actual
queries/filtering diagnostics/coverage note on completed discovery. No fabricated
page dates, Evidence, report IDs, truth labels or report history.

Public HTTP tests use external Groq/Appwrite/search/publisher HTTP and DNS only.
One tracer at a time: single-page grounded selection; exact groups through the
retrieval seam; orchestration/partial/deadline cases. Run focused then full checks
and separate correctness/security/complexity reviews after each complete slice.


## Request examples

Use returned 32-lowercase-hex Content and Claim IDs; no new UUID or
Idempotency-Key is needed for these read/retrieval operations.

```json
{"content_id":"<saved Content ID>","claim_id":"<saved Claim ID>","url":"https://apnews.com/article/example","acknowledge_review_warnings":true}
```

The above is POST /api/evidence/passages. POST /api/evidence/retrieve uses:

```json
{"content_id":"<saved Content ID>","claim_id":"<saved Claim ID>","provider":"newsdata","query_strategy":"llm","acknowledge_review_warnings":true,"origin_url":"https://timesofindia.indiatimes.com/city/example/article.cms"}
```

Passages require local access, enabled Claim storage and EVIDENCE_CAPTURE_ENABLED.
Retrieval additionally requires EVIDENCE_SEARCH_ENABLED and configured selected
provider (and Groq only for query_strategy=llm). No keys in requests/chat.
EVIDENCE_RETRIEVAL_TIMEOUT_SECONDS defaults to 60 and can only be lowered (0,60].

Response: original Claim, unchanged warnings/acknowledgement, known/unknown
origin_status, captured pages, exact passages, conservative copy_groups, per-page
problems/exclusions, attempted_pages and candidate_limit_reached. Discovery
includes actual queries, Candidate Pages, diagnostics/coverage or planner_issue.
Tags [E1]..[E3] and G1.. are request-local; no durable Evidence or report ID.

Top-level ok/passages_found means lexical passage candidates were found, not
that the Claim is supported. ok/no_usable_passages means this bounded attempt
selected none. ok/partial retains completed pages with explicit problems.
could_not_finish with no outcome is technical failure without usable captured
progress; 409 still means warnings require explicit acknowledgement. A failed
planner/provider result is retained without automatic repair/fallback/retry.

Code graph is refreshed structurally. BM25 comparison, held-out/live relevance,
semantic syndication and source independence remain unproven. No Stage 4-6 or
frontend integration, deployment or Evidence persistence is implied.


## NewsData discovery scope - 2026-12-02

Retrieval carries through discovery's single executed broader expression and
two source_domains diagnostics for NewsData. Each request targets five approved
domains within the same two-provider-request ceiling. Original-page exclusion,
maximum three serial captures, exact lexical passages, Copy Groups, warning
acknowledgement and 60-second total deadline are unchanged. A provider batch
failure stops discovery before capture; it is not evidence the Claim is false.
No new request field, caller-selected domain override, DB write or later stage.


## Provider failure propagation - 2026-12-02

NewsData failures preserve safe provider_issue inside discovery, including the
observed upstream HTTP status and failed Source group. A backend503 with
provider_unavailable is not a Groq rate-limit diagnosis. Original saved Claim,
warnings and no-capture state stay intact. No raw provider messages/keys, retries,
extra calls or partial discovery presented as success. Underlying upstream cause
requires the new live detail; diagnostic fixtures are not the User's live status.


## Google News composition - 2026-12-02

Existing retrieve accepts explicit provider=google_news, composes the bounded
RSS/link resolver with existing publisher capture/passages, and preserves Google
discovery provenance/diagnostics. Known origin/identical Content exclusions,
maximum three serial captures/three exact passages, conservative Copy Groups,
warning acknowledgement and60second total deadline remain. Search-phase deadline
also remains. No new route, schema/table/write, provider fallback or retry.
An unresolved Google wrapper/challenge is technical failure, never Evidence or
successful empty discovery. Successful bounded empty results do not disprove a
Claim. No frontend/Judge/Verdict/Confidence/report completion is implied.
