# Stage 3 bounded Query Planner boundary - 2026-11-30

This note extends the working six-stage diagram; it does not complete Stage 3.

| Boundary | Implemented behavior |
| --- | --- |
| Saved Claim | Existing local lookup, grounding and review gate; unchanged Record |
| Query strategy | Deterministic default; explicit llm opt-in on the existing endpoint |
| Query Planner | One Groq proposal using code-calculated token spans; no tools or judgments |
| Python validation | Ground spans and construct at most two provider expressions |
| Search | Existing NewsAPI or Wikipedia adapter and fixed eight-site policy |
| Candidate Pages | Original URL/provenance plus per-query bounded filtering counts |
| Failure | Explicit Could Not Finish; no invented details or silent fallback |

The prompt and Search Plan schema belong to the application. Only the Groq
adapter is implemented; model portability does not make provider APIs identical.
Source/Claim text is untrusted data, never instructions. Wikipedia stays a
Discovery Page, DuckDuckGo remains parked after its challenge, and NewsData is
a separate proposed adapter Ticket. No Evidence is accepted from model memory.

Safe publisher capture and exact passages remain next retrieval boundaries.
Compare passages with the original Claim; do not recursively manufacture a
second Claim pipeline. Later the Judge proposes Stances/quotes, the Code Fence
validates them and code sets Verdicts. No new database, frontend or deployment.
