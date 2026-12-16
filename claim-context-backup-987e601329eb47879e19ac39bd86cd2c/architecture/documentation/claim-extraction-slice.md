# Stage 2 implementation boundary: supplied Article Text to Claims

The working six-stage architecture remains unchanged. This note records the
implemented slice alongside the existing working diagram; it does not present
later stages as delivered.

| Boundary | Current implementation |
| --- | --- |
| Article URL to Article Text | Existing `POST /api/content/extract`; unchanged |
| Supplied Article Text to sentence-sized Chunks | Deterministic Python segmentation inside the Claims endpoint, preserving exact input offsets and preceding-sentence context |
| Chunks to proposed Claims | Groq JSON proposals via existing HTTPX dependency; Article Text is untrusted data |
| Claim Fence and Check-worthiness Filter | Strict structure and grounding; exact source wording; opinions/jokes/plans returned with reasons; ambiguous/partial/unclassified text retained for review |
| Output | Request-local Claim Records, skipped statements, review flags, or explicit Could Not Finish |

The API is `POST /api/claims/extract` with `{text}`. It does not fetch a link again
and does not extend the Data Source/report navigation contract. Claim Records
retain the glossary's id, Claim wording, original sentence, place in Content,
previous sentence and Sensitive Domain tag, plus machine-checked source spans.

Normalisation remains extractive. Free rewrites and uncertain pronoun resolution
are not accepted. Exact clause splits are review candidates with their full
source context. This conservative implementation is a documented limit within
the Claim Fence, not a replacement six-stage design.

Seen Before, Evidence Retrieval, the Judge/Code Fence, Verdict/Confidence rules,
Verification Reports, Editor queues and Postgres history remain outside this
Ticket. A review flag is only output data; no editor workflow is implemented.
The primary API/debt documents are `backend/CLAIM_EXTRACTION.md` and
`backend/PONYTAIL_DEBT.md`. Frontend integration remains pending.
