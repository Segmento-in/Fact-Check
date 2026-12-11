# Stage 3 discovery boundary - 2026-11-29

The working six-stage architecture remains the design. This dated note adds
the first search boundary; it does not mark all Evidence Retrieval implemented.

| Boundary | This slice |
| --- | --- |
| Saved Content + Claim IDs | Reload original grounded Claim Record through existing private Appwrite tables |
| Claim needing review | Stop with context and flags retained, no provider quota spent |
| Ready Claim to Search Queries | Deterministic phrase/keyword baseline; preserve names, numeric signs, dates and negation |
| Discovery provider | NewsAPI trial adapter, selected through the stage endpoint |
| Candidate Pages | Fixed eight-domain filter plus independent URL checks, exact URL deduplication |
| Failure | Could Not Finish, distinct from a successful no_candidates search |
| Exposure | Opt-in local/dev, bounded requests/time/downloads, no new public ownership model |

Candidate Pages carry provider titles and URLs only. Search snippets are not
Evidence. No candidate page is fetched, DNS-resolved or passed to a Judge here.
Search ranking does not become evidential ranking, Confidence or a Verdict.
Wikipedia remains background; Hacker News/social remain Content/discovery.
GitHub/preprints remain subject to the existing open reliability decision.

Next capture Ticket must check original URL, every redirect and final URL,
reuse Safe Fetcher protections, preserve actual text/provenance and settle
missing-page-date handling. Passage selection and Copy Groups follow capture.
Later orchestration composes Python operations, not HTTP calls to this backend.

No additional table, LLM provider, dependency, queue, vector store or hosting.
Claim persistence remains Appwrite, not the PDF's earlier planned Postgres
history. Full Saved History and Stages 4-6 remain separate planned work.

Offline API proof and user-run live NewsAPI coverage are separate. Installation
and the live provider trial remain pending when this delivery is prepared.
