# Article Text to grounded Claims

This is the Stage 2 Claim Extraction slice. It consumes supplied Article Text;
it never fetches an Article URL, searches for Evidence, judges truth, sets a
Verdict or Confidence, or creates a report. Local/dev Claim persistence is now
an explicit opt-in extension, documented in `CLAIM_STORAGE.md`; full history
remains outside this slice. The existing
`ClaimCheck` type belongs to the older report envelope and is not reused here.

## API

`POST /api/claims/extract`, `Content-Type: application/json`

```json
{"text":"Delhi is the capital of India. Mumbai is in Maharashtra."}
```

The example is illustrative input, not fetched Evidence.

Success has `status: "ok"`, `reason: null`, a plain `message`, `claims` and
`skipped_statements`. It explicitly says the Claims have not been fact-checked.
Every Claim Record has:

| Field | Contract |
| --- | --- |
| `id` | Request-local `claim-1`, `claim-2` with storage disabled; durable UUID with storage enabled and committed; never a report ID |
| `content_id` (response-level) | Added only for committed storage; identifies saved original Content, never a report |
| `claim_text` | Exact wording from the submitted text, not an accepted free rewrite |
| `original_sentence` | Full code-segmented source sentence, including context outside a split assertion |
| `place_in_content` | Zero-based sentence/Chunk position |
| `previous_sentence` | Previous source sentence, or empty string for the first |
| `sensitive_domain` | LLM-proposed health/elections/money/safety tag or null; not a complete risk classifier |
| `start`, `end` | Half-open Python Unicode code-point offsets; `text[start:end] == claim_text` |
| `sentence_start`, `sentence_end` | Half-open offsets of `original_sentence` in the exact input |
| `needs_review`, `review_reasons` | Explicit uncertainty/context/fence flags; not a truth judgment |

Offsets refer to the input as received. No Unicode normalisation, trimming or
line-ending conversion is applied to the submitted text. They are not UTF-8
byte offsets or JavaScript UTF-16 indices. Repeated identical sentences remain
separate occurrences with different offsets. Quotes repeated ambiguously within
one sentence are rejected rather than assigned an invented location.

Skipped statements retain the same source location/context, their exact `text`,
and one reason: `opinion`, `joke`, `plan`, or `other`. A genuinely opinion-only
input can succeed with an empty Claims list and explicit skipped statements.
Ambiguous statements stay in Claims with `needs_review`, rather than being
silently skipped. Missing source words are retained as a whole-sentence review
record with `unclassified_text`.

## Method and Claim Fence

Python divides text into sentence-sized Chunks and computes their locations.
Contiguous groups of whole sentences share a four-call Groq budget. Each call
proposes classifications and exact quote spans; all groups must pass before save.
It receives a fixed system instruction and JSON-encoded, explicitly untrusted
sentence data. There are no tools, URL requests, or model-generated instructions
executed by this endpoint. Existing HTTPX and Pydantic dependencies are reused.

JSON Object Mode is locally validated with strict Pydantic models. All sentence
IDs must appear exactly once. Unknown fields, invalid types, invented quotes,
ambiguous repeated quotes, overlapping statements, duplicate JSON fields,
incomplete output and provider refusals are rejected. One invalid-output repair per group is allowed within the same four-call
ceiling and total deadline. A grouped 413 or proven length-truncated reply can
be split at a sentence boundary if enough calls remain for all queued groups.
One 429 retry is allowed only with a valid numeric provider Retry-After and enough
time/calls. Other upstream HTTP/network failures are not automatically retried. Raw provider errors, Article Text and credentials
are not written to application logs or included in failure messages.

Normalisation is intentionally conservative: if the proposed `claim_text`
differs from its source quote, the original wording is returned with
`unsupported_normalisation`. This rejects changed names, dates, numbers and
negation, as well as paraphrases whose meaning code cannot establish safely.
Pronouns/demonstratives are retained and flagged `unresolved_reference`.

Distinct exact clauses separated by semicolons, `and` or `but` can be returned
separately, with the full source sentence retained as context and
`partial_sentence_context` on each returned partial span. Arbitrary clipped
substrings, or splits that lose known polarity/condition cues, restore the
entire sentence with `context_restored` instead of a partial-span warning. Review candidates are not
certified self-contained Claims. A bounded cue list is not semantic entailment.

## Failures and bounds

| HTTP | `reason` | Meaning |
| --- | --- | --- |
| 422 | FastAPI validation detail | Empty/non-text, unsupported controls/Unicode, over 20,000 characters, extra fields or malformed JSON; input text is not echoed |
| 413 | `too_many_sentences` | More than 100 sentence-sized Chunks; no silent truncation |
| 503 | `not_configured` | Missing or blank Groq key |
| 503 | `busy` | All five per-process request slots are occupied |
| 413/503 | `call_budget_exceeded` | More than four initial groups (no AI call), or combined work/repair ceiling reached; no partial Claims |
| 503 | `provider_rate_limited` | Provider 429, or a required token-reset wait exceeds the deadline |
| 503 | `provider_request_too_large` | Provider 413 cannot be split further within the work budget |
| 503 | `provider_unavailable` | Other upstream HTTP, authentication/configuration or connection failure |
| 504 | `timeout` | Total deadline or provider timeout |
| 502 | `invalid_response` | Unusable proposal after one retry, or unsupported response encoding |
| 502 | `provider_reply_too_large` | Provider reply exceeds 131,072 bytes |

Extraction failures have `status: "could_not_finish"`, a fixed plain message,
and empty Claims/skipped lists. They cannot be confused with `status: "ok"` and
no Claims. API responses use `Cache-Control: no-store`.

The default model-work deadline is 180 seconds across all groups, waits and
repairs (hard maximum 180). At most four calls each reserve 4,096 completion
tokens: the same maximum 16,384 generation tokens as the previous two 8,192-token
attempts. More calls can add prompt overhead; actual provider usage varies.
Whole-sentence groups target 4,000 source code points, without clipping a long
single sentence. This is not an exact tokenizer calculation or a promise every
20,000-character input fits the four-call budget. GPT-OSS 120b/20b requests use
documented low reasoning effort; the configured model remains unchanged.
Provider token-headroom/reset hints can pace later calls, but do not coordinate
other processes or account users. At most 100 items per sentence and a streamed
128 KiB reply cap. Unsolicited compressed replies are rejected. HTTPS goes only
to the fixed Groq API host, with normal certificate validation, redirects and
environment proxies disabled. Cancellation closes the client and releases the
slot. This is a per-process bound, not a deployment-wide rate limit.

## Configuration

No new package is needed. `CLAIM_EXTRACTION.env.example` lists the new setting
names and non-secret defaults. Configure `GROQ_API_KEY` privately in the backend;
never provide its value in chat, commit it or put it in frontend settings.
The installer does not open or change actual environment files.

`GROQ_CLAIM_MODEL` defaults to `llama-3.3-70b-versatile`;
`CLAIM_TIMEOUT_SECONDS` defaults to `180` (positive, capped at 180). An existing
explicit private setting of 20 remains 20; set the process value to 180 when
starting the backend to use the longer budget. The installer never edits it.
Changing the model requires evaluation against representative labelled text.

## Verification and limits

From backend, in the normal local environment:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_claim_extraction.py -q
.\.venv\Scripts\python.exe -m pytest -q
```

Tests call the public API with a real ASGI transport and real application code.
Only external Groq HTTP responses are mocked. Tests force a dummy/empty key,
make no paid requests, and cover grounding, context, multiple/split Claims,
opinion-only input, names/numbers/dates/negation, schema failures, worker capacity,
timeouts, stream limits, Unicode and log privacy. No application methods or
private application state are replaced.

Agent validation uses a separate temporary socket-free asyncio runner because
the execution sandbox blocks Windows' event-loop socketpair. That runner is
not installed in the application or used in production. Its clock precision
was corrected after an initial deadline-regression failure; the existing 148
tests subsequently passed before the Claims additions were completed. See the
delivery proof for actual commands, red/green results and the final suite run.

These offline tests establish API/fence behavior, not the real model's semantic
accuracy. No live Groq quality evaluation or performance claim is made. The
sentence splitter is English-oriented; classification and Sensitive Domain tags
remain model proposals. Before unattended checking, use a held-out labelled
publisher corpus to evaluate missed Claims, incorrect skips, qualifiers and
prompt injection. Revisit triggers are in `PONYTAIL_DEBT.md`.

## Primary references

- https://console.groq.com/docs/api-reference
- https://console.groq.com/docs/structured-outputs

Structured shape does not establish semantic accuracy. Later stages still need
real Evidence and the architecture's own fences.

## Opt-in local/dev persistence

See `CLAIM_STORAGE.md` and `CLAIM_STORAGE_SPEC.md`. Enabled mode requires a
UUID v4 Idempotency-Key and confirmed atomic Appwrite storage for success.
Original text and records can be read after restart through
`GET /api/content/{content_id}/claims`. Disabled mode preserves stateless
extraction. Five request slots now cover extraction and storage/read work.
The user's working Groq model override is preserved; this Ticket does not
change the configured model or rebuild Claim Extraction.


## Missing-reference correction - 2026-12-01

New extractions additionally flag whole-word, case-insensitive `my`, `him`,
`them`, `hers` and `theirs` as `unresolved_reference`. This closes demonstrated
missing warnings for a quoted speaker's family and object/possessive references.
Exact Claim wording, offsets, preceding context and existing warnings remain.
This is a bounded lexical check, not complete coreference or a speaker resolver;
even an apparently local antecedent is not certified. Absence of a warning
does not establish context sufficiency. Other missing references, heading/poll
classification and restoration/coverage semantics remain separate work.

Saved schema-1 records and exact-key retries retain their historical flags;
no backfill, changed IDs, schema migration or implicit re-extraction occurs.
Newly flagged Claims keep the existing 409 search gate before planner/provider
calls. Sensitive Domain alone still does not cause that gate. Validation and
the approved narrow contract: CLAIM_REFERENCE_VALIDATION_2026-12-01.md.

## Precise restoration warnings and available tags - 2026-12-01

New extractions use `partial_sentence_context` only for returned spans shorter
than their original sentence. Whole-sentence restoration keeps `context_restored`
and all genuine uncertainty, rewrite, reference and classification-gap warnings.
Coverage measures the original model proposals, not all text retained through
restoration: copied-back words can remain `unclassified_text`. Restoration alone
does not invent a gap if the proposals classified all source words.

When exact same-span records merge, an empty Sensitive Domain can be filled by
an available non-null model tag. A later null cannot erase it. Conflicting
non-null tags retain the historical first non-null value; agree a conflict
representation before automated triage. No inferred tag or complete risk claim.

Saved schema-1 reads and committed retries retain historical flags/tags. No
backfill or silent re-extraction. The existing 409 search gate stays unchanged,
including when `context_restored` is the only warning. This correction does not
make the original Satna Claim ready for search. No new schema, dependency, model
call, provider, review override or later Evidence stage is introduced.
Contract and actual proof: CLAIM_CONTEXT_VALIDATION_2026-12-01.md.

## Proposal provenance, schema 2 - 2026-12-01

New successful extraction returns schema_version=2. Each Claim has
proposal_spans: original exact quote, absolute half-open Unicode start/end,
original claim/uncertain kind and proposed Sensitive Domain. A restored sentence
retains all contributing original spans. Unclassified fallback has an explicit
empty list; no model proposal is invented. Rejected model rewrites/raw drafts
are not returned. These spans preserve provenance, not certified atomic facts.

Saved reads validate every schema-2 span against immutable Content and the
returned Claim bounds, rejecting missing/changed/overlapping provenance.
Schema-1 records/retries stay unchanged with no proposal_spans field or rewrite.
Existing grounding, warning reasons, IDs, transaction and quota bounds remain.
Default search 409 remains; the later explicitly approved request-local warning
acknowledgement is documented in EVIDENCE_RETRIEVAL.md. It is not review approval.

## Bounded extraction and safe failure detail - 2026-12-12

Optional `claim_issue` contains only fixed rule names, upstream HTTP status and
an optional preceding invalid/truncated reply rule. Optional numeric
`retry_after_seconds` and a rounded-up `Retry-After` header describe a safe
provider wait; invalid/non-finite/negative/over-one-hour hints are omitted.
Raw provider errors, private draft text and account identifiers are not exposed.
Failures return empty Claims/skipped lists, not an accepted prefix. Success and
saved replay omit these diagnostic fields; stored successes carrying them fail
validation. Existing grounding, review flags, proposal spans, IDs and schema
versions are unchanged. Exactly one atomic transaction follows full validation.

See CLAIM_BUDGET_SPEC_2026-12-12.md and
CLAIM_BUDGET_VALIDATION_2026-12-12.md. Claim Extraction does not depend on
EVIDENCE_SEARCH_ENABLED. These checks do not establish live model accuracy.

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
