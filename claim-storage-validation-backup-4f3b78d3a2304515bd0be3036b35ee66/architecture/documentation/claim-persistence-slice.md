# Stage 2 persistence boundary — 2026-11-29

This extends the existing Claim Extraction boundary note and the working
six-stage architecture. It does not replace the six stages or mark planned
Evidence/Judge/Report/Editor work complete.

| Boundary | Implementation in this slice |
| --- | --- |
| Supplied Article Text → grounded Claims | Existing Groq proposal + Python Claim Fence, retained |
| Successful extraction → durable records | Opt-in local/dev save to `fact_checker_content` and `fact_checker_claims` in the existing Pulse Appwrite database |
| Save atomicity | One transaction after grounding, one Content row and at most 99 Claim rows, no partial success |
| Identity | Content ID scoped by request's UUID v4 idempotency key; durable Claim IDs scoped to saved Content/order |
| Resume/review | Read exact text, Claim Records, skips and flags via the backend; no in-process result cache required |
| Exposure | Loopback peer and Host only, private Appwrite tables/rows, server-side credentials |

Disabled storage retains the existing stateless extraction behavior. Enabled
storage requires a confirmed commit before success. Committed retries return
the saved extraction, not a Verdict or Verification Report. Initial concurrent
attempts may duplicate model calls; saved rows remain unique and atomic.

The working PDF's Postgres history box is a prior planned implementation, not
deployed infrastructure. The approved storage decision for this slice is
Appwrite TablesDB, reusing Pulse's existing project/database with dedicated
tables. Full Saved History, report caching and any future database changes need
their own scope. No vector store is introduced. The PDF is retained as the
six-stage design; this dated note governs the new persistence boundary.

Stage 3 remains Evidence Retrieval from the current eight Trusted Sources.
Discovery tools do not confer trust. Wikipedia is background; Hacker News and
social are Content/discovery. Stage 4 compares passages through the Judge and
Code Fence. Stage 5 sets Verdicts and Confidence. All remain pending here.

No changes to Pulse application code, existing tables, ingestion, frontend,
Render deployment or secrets. Offline API verification and real Appwrite smoke
validation are separate; the latter remains pending user configuration.

## Verified database schema — 2026-11-29

Created the two dedicated tables through the authorized Appwrite connection in
project `6968b8e300371c58c21a` (SegmentoPulse backend), database `segmento_db`
(Segmento Pulse Database), region `nyc`. Both tables were read back with empty
permissions and Row Security enabled. Eight required columns and the Content
lookup index are Available, with the specified types and bounds. Existing nine
Pulse tables' metadata remained unchanged. No rows, keys or other resources were
created or inspected. This proves schema setup, not runtime key access, atomic
row commits or the backend restart/retry flow. Local installation/configuration
and that real smoke test remain pending.
