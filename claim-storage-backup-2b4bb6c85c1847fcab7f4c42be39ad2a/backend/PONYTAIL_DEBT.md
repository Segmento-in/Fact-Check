# Backend extraction debt

Recorded: 2026-11-28. Paths are relative to backend/.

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
| app/claim_extraction.py: endpoint input | One model call over up to 100 sentence-sized Chunks; no batching | Representative Articles exceed the bound: add bounded batching without truncation |

Markers: 7. Markers without a revisit trigger: 0.

Classification quality is a separate evaluation limit: offline boundary fixtures
do not establish live model precision/recall, correct opinion filtering, complete
Sensitive Domain tagging, or resistance to prompt injection. Before unattended
checking, evaluate a held-out publisher corpus and preserve uncertainty for review.

Separate existing scope limit: the legacy GET /api/articles fetch path has not
been migrated to SafeFetcher. It requires its own Feed extraction hardening work.
