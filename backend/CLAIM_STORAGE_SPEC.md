# Claim persistence: local/dev specification

Status: local/dev storage Ticket completed 2026-11-29. Native user tests and
real save/read/restart/retry smoke passed; Appwrite row metadata independently
confirmed the scoped extraction. See the dated validation record. Public
deployment and wider runtime failure testing remain outside this completion.

## Problem Statement

Claim Extraction currently returns request-local records. Later Evidence endpoints
need stable Claim identity and the exact original Content after backend restarts.

## Solution

Use dedicated Fact Checker tables in the existing Pulse Appwrite database. Save
successful extraction atomically, then reload through the backend API. This is
Claim persistence, not a Verification Report or completed Stage 6 history.

## User Stories

1. As a User, I want Claims saved on successful extraction, so later steps can resume.
2. As a User, I want original Article Text preserved exactly, so quotes remain auditable.
3. As a User, I want stable Content and Claim IDs, so separate endpoints refer to the same records.
4. As a User, I want retrying a committed request to reuse its result, so no duplicate records or model calls occur.
5. As a User, I want a reused key with different input rejected, so saved Content cannot be overwritten accidentally.
6. As a reviewer, I want offsets, context and review flags retained, so uncertainty stays visible.
7. As a User, I want opinion-only input saved with skipped reasons, so zero Claims is distinguishable from failure.
8. As a User, I want failed storage reported explicitly, so an unsaved result never appears durable.
9. As an operator, I want all records committed together, so partial results never become visible.
10. As an operator, I want explicit size and transaction limits, so Claims are never truncated silently.
11. As a Pulse operator, I want Fact Checker restricted to its dedicated table IDs, so its code cannot route writes into Feed or subscriber tables.
12. As an operator, I want local/dev access only, so public access waits for its own authorization design.
13. As a developer, I want storage disabled by default, so installing code preserves the existing stateless API until configured.

## Implementation Decisions

- Use Appwrite TablesDB, the same interface Pulse already uses; no new project,
  PostgreSQL service, SDK dependency, ingestion integration or hosting work.
- Two fixed table IDs: `fact_checker_content` and `fact_checker_claims`.
- Storage is an explicit local/dev opt-in. Disabled mode retains current extraction
  behavior and request-local IDs. It must not imply persistence.
- In enabled mode, `POST /api/claims/extract` requires a UUID v4
  `Idempotency-Key`. A new key means a new extraction. The same committed key and
  identical text returns the original saved result, including its original model.
  A changed model does not turn a retry into a new request; use a new key.
- Success adds `content_id`; Claim Record `id` values become durable. Read via
  `GET /api/content/{content_id}/claims`, including the exact input text.
- One short transaction starts after grounding succeeds. Content, extraction
  metadata, skipped statements and all Claims become visible together.
- Free-plan bound: one Content operation plus at most 99 Claim operations. Reject
  larger results or over-budget payloads explicitly, without splitting commits.
- Content stores original text and extraction metadata. Claim rows retain canonical
  Claim Records and their Content ID and order. No Verdict, Confidence or Evidence.
- Runtime requests use fixed tables, validated Appwrite Cloud endpoint and server-only
  credentials. Tables and rows remain private. Dedicated credentials do not provide
  hard table-level isolation from other project data; Appwrite server keys use scopes.
- Local-only access checks peer and Host; bind Uvicorn to loopback with proxy-header
  trust disabled. Public access, identity and ownership are a separate Ticket.
- Committed retries avoid model quota. Simultaneous first attempts or a crash before
  commit may repeat the model call; only one set of rows may commit.
- Do not copy Pulse category routing, Feed engagement fields, dedup cache, silent
  empty fallbacks, truncation or arbitrary exception logging.

## Testing Decisions

- Approved seam: public HTTP API, from extraction to saved read through a fresh app.
- Real application, models and grounding code; only external Groq/Appwrite HTTP
  replaced. Normal tests consume no provider quota or live database data.
- Demonstrate behavior failures before fixes, not collection or missing-module errors.
- Cover durable IDs and exact text, committed retry, key conflict, uncertainty,
  opinions, atomic failure, missing/corrupt rows, capacity, timeouts, privacy and
  local-only access. Keep original Claim Fence and extraction regressions.
- Offline HTTP fixtures verify adapter behavior, not actual Appwrite compatibility.
  A separate user-run local/dev smoke test must confirm the real tables/transaction.

## Out of Scope

Evidence search/fetch/ranking, Stances, Verdicts, Confidence, reports, full history,
authentication, frontend changes, public deployment, Pulse code/schema changes,
provisioning databases or projects, paid actions, and commit/push/merge.

## Further Notes

The eight Trusted Sources policy remains unchanged. Later APIs expose stages
with provider selection; providers are adapters, not one public endpoint per brand.
Wikipedia remains background; Hacker News/social are Content or discovery.
Search results and captured pages are not automatically Evidence. Comparison is
Stage 4; Verdict construction is Stage 5.

## Approved schema-2 provenance extension - 2026-12-01

New successful writes use schema_version=2 and preserve exact original proposal
spans in each Claim JSON. Original text, Content/Claim IDs, atomic one-transaction
commit, 99-Claim/1 MiB limit, private tables and idempotent exact replay remain.
Reads accept versions 1 and 2; schema 1 is never silently upgraded/backfilled.
Unsupported versions and corrupt provenance fail explicitly. See CLAIM_EXTRACTION.md.

The existing fact_checker_content.schema_version integer upper bound was widened
from 1 to 2 through the connected Appwrite tool after 480 isolated passing tests,
then read back as available. Minimum 1, required=true and default=null remain;
no rows, table permissions or other schema fields changed. No new table/setup.
Old code can still write 1. After version-2 rows exist, retain a schema-2 reader;
do not lower the version bound or blindly downgrade readers. Receipt and native
closure status: EVIDENCE_RETRIEVAL_VALIDATION_2026-12-01.md.
