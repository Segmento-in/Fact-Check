# Save and reload Claim Records — local/dev

This opt-in slice reuses the existing Pulse Appwrite project/database through
TablesDB REST. It uses existing HTTPX; no new dependency or project is needed.
It does not import Pulse code or its article/category routing.

## Prepare existing Appwrite database

Use the Appwrite Console for the existing Pulse project and database. Check
remaining shared capacity before enabling repeated development writes. Do not
modify existing Pulse tables or their permissions.

Create two NEW tables with the exact IDs below. On BOTH tables, enable Row
Security and leave all table permissions empty. Do not grant Any, Users or Team
access. Rows created by this backend have empty permissions. Runtime rejects
tables with permissions or disabled Row Security.

All custom columns below are required, single values, with no default.
Appwrite supplies `$id`, timestamps and `$permissions`; do not add those columns.

### `fact_checker_content`

| Column | Type | Meaning |
| --- | --- | --- |
| `text` | Mediumtext | Exact original Article Text; app limit 20,000 code points |
| `result_json` | Mediumtext | Extraction status/message, Content ID and skipped statements |
| `claim_count` | Integer, min 0, max 99 | Expected number of saved Claims |
| `model_name` | Varchar, size 200 | Groq model used for this extraction |
| `schema_version` | Integer, min 1, max 1 | Storage/grounding contract version |

No custom index is needed; reads use the built-in row ID.

### `fact_checker_claims`

| Column | Type | Meaning |
| --- | --- | --- |
| `content_id` | Varchar, size 32 | Owning Content row ID |
| `position` | Integer, min 0, max 98 | Claim order within saved extraction |
| `record_json` | Mediumtext | Complete canonical Claim Record, including offsets and review flags |

Add a **Key** index named `by_content` on `content_id`. Wait for all columns and
the index to become available before enabling storage. Mediumtext is intentional:
ordinary Text columns are too small for the full allowed input/context. There is
no vector column, relationship cascade, LLM-generated field or Evidence table.

Create a separate backend API key for Fact Checker in this same project.
Runtime needs table metadata read and row read/write; select corresponding
`tables.read`, `rows.read`, `rows.write` scopes. Verify transaction access in the
smoke test. Do not add schema, keys, users, storage or unrelated admin scopes.
Keep the key server-side. Appwrite API keys use scopes and bypass user-level
permissions: these table names/checks are safeguards, not hard credential
isolation from other Pulse project data.

### Verified setup — 2026-11-29

The Appwrite connection created BOTH tables above in the existing **SegmentoPulse
backend** project, project ID `6968b8e300371c58c21a`, database ID `segmento_db`
(Segmento Pulse Database). All eight columns and the `by_content` index were
read back as Available. Both tables have empty permissions and Row Security
enabled. Existing nine Pulse tables' metadata was verified unchanged. No rows
were created, no existing rows were read, and no API key was created or read.

For this database, table creation is DONE; skip the creation steps above. They
remain the schema reference. The user subsequently verified real save/read, restart persistence and same-key
replay; see the live validation record below. This happy-path check does not
establish every failure mode or production readiness.

Public backend configuration values for this setup:

```dotenv
APPWRITE_ENDPOINT=https://nyc.cloud.appwrite.io/v1
APPWRITE_PROJECT_ID=6968b8e300371c58c21a
APPWRITE_DATABASE_ID=segmento_db
```

Supply `APPWRITE_API_KEY` privately in backend configuration. Do not paste it into
chat. Enable `CLAIM_STORAGE_ENABLED=true` only after installing this storage slice
and configuring the server key. Keep existing Groq settings.

## Configure privately

Use the names in `CLAIM_STORAGE.env.example`. Keep existing Groq configuration.
Set `CLAIM_STORAGE_ENABLED=true` only after the two tables are ready. Use the
existing Pulse project's public Appwrite HTTPS endpoint, project ID and database
ID, and the separate Fact Checker backend key. Never paste the key or actual
environment file into chat.

This slice accepts Appwrite Cloud endpoints only:
`https://cloud.appwrite.io/v1` or `https://<region>.cloud.appwrite.io/v1`.
No custom hosts, credentials in URLs, query strings, ports, paths or redirects.
HTTPX environment proxies are disabled and TLS verification stays enabled.

Disabled (default): existing extraction remains stateless, using `claim-1` etc.
No success response claims persistence. Saved-read endpoint returns
`storage_disabled`. Enabling storage changes extraction success to require a
confirmed save. Missing/broken configuration never silently falls back.

Start backend bound to loopback, with proxy-header trust disabled:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --no-proxy-headers
```

Only loopback peers with localhost/loopback Host may use persistence. Use
`http://127.0.0.1:8000/docs`. Do not enable this configuration on public Render.
Authentication/ownership is a separate Ticket before public access.

## Public API

`POST /api/claims/extract` still consumes only `{"text":"..."}`. In enabled
mode, send a UUID v4 `Idempotency-Key` header. Generate it once per intended
extraction; reuse it for retries. Success adds `content_id`; each Claim Record
`id` is now durable. The key's UUID becomes Content ID in 32-character hex form.
Claim IDs are UUID v5 values scoped to that Content and Claim order.

`GET /api/content/{content_id}/claims` returns original `text`, original
`model_name`, `schema_version`, and the saved extraction fields. It verifies
record count, ownership, ordering, IDs, schema, exact source spans, context and
review flags again. All API responses use `Cache-Control: no-store`.

Committed same-key/same-text retries return the saved result without a Groq call,
even after restart or a model configuration change. Use a new key for a fresh
extraction. Reusing a key with different text returns 409; it never overwrites.
Two initial concurrent requests may both call Groq; database uniqueness and an
atomic transaction protect the saved records. A lost response may mean commit
succeeded: retry the SAME key, never assume nothing was saved.

## Failures and deliberate bounds

| HTTP | Reason | Meaning/action |
| --- | --- | --- |
| 403 | `local_only` | Persistence is restricted to local development |
| 422 | `invalid_idempotency_key` | Send UUID v4 Idempotency-Key |
| 409 | `idempotency_conflict` | Key already belongs to different exact text |
| 409 | `storage_conflict` | Concurrent commit could not yet be reconciled; retry same key |
| 404 | `content_not_found` | No committed Content with this ID |
| 413 | `storage_limit` | Over 99 Claims or over 1 MiB serialized operations; no truncation/save |
| 503 | `storage_disabled` | Persistence has not been enabled |
| 503 | `storage_not_configured` | Missing config or unsupported endpoint/IDs |
| 503 | `storage_not_private` | Dedicated tables are not private with Row Security enabled |
| 503 | `storage_unavailable` | Appwrite failed; privately check endpoint, IDs, schema, scopes and shared quota |
| 503 | `storage_unconfirmed` | Appwrite did not confirm committed state; retry same key |
| 504 | `storage_timeout` | Read/save phase exceeded total storage deadline; retry same key |
| 502 | `storage_invalid_response` | Oversized/compressed/malformed reply, unsupported schema or corrupt/incomplete records |

Existing extraction failures and five-request `busy` limit remain. Slots now
cover the whole Claims/read request, including storage. Each storage phase has
a total 10-second deadline by default (positive, max 30), in addition to HTTP
timeouts; Groq retains its existing total deadline. Appwrite transaction TTL is
60 seconds. Uncommitted operations are never treated as saved results.

One Free-plan transaction permits 100 operations: 1 Content + up to 99 Claims.
Serialized operations are limited to 1 MiB; each Appwrite reply to 2 MiB, streamed
before decoding. No automatic batching across commits. Claim Records are stored
as bounded JSON for retrieval by Content/ID, not arbitrary database analytics.
Revisit triggers are tracked in the debt ledger. No automatic retention/delete.

## Run offline checks

From backend:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_claim_storage.py tests/test_claim_extraction.py -q
.\.venv\Scripts\python.exe -m pytest -q
```

Tests force storage off globally; the storage suite explicitly uses dummy
credentials and external HTTP fixtures. No real Groq/Appwrite requests.

## Real local/dev smoke test — passed 2026-11-29

After installing/configuring and starting backend, use a second PowerShell:

```powershell
$claimRequestKey = [guid]::NewGuid().ToString()
$claimHeaders = @{ 'Idempotency-Key' = $claimRequestKey }
$claimBody = @{ text = 'The Moon orbits Earth. Earth orbits the Sun.' } | ConvertTo-Json
$savedClaims = Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/api/claims/extract' -ContentType 'application/json' -Headers $claimHeaders -Body $claimBody
$savedClaims | Select-Object status, content_id, @{Name='ClaimCount';Expression={$_.claims.Count}}
$readClaims = Invoke-RestMethod -Uri ('http://127.0.0.1:8000/api/content/' + $savedClaims.content_id + '/claims')
$readClaims | Select-Object status, content_id, text, @{Name='ClaimCount';Expression={$_.claims.Count}}
```

This is illustrative Content, not Evidence. Keep this PowerShell window open.
Restart backend, then run the GET again and repeat the POST with the SAME
headers/body. Confirm Content/Claim IDs and records match. Share status, counts
and failure reason if any; no credentials or environment contents. This real
smoke test was completed successfully for one Claim, as recorded below.

## Primary references checked 2026-11-29

- https://appwrite.io/docs/products/databases/tablesdb/transactions
- https://appwrite.io/docs/products/databases/tablesdb/tables
- https://appwrite.io/docs/products/databases/tablesdb/permissions
- https://appwrite.io/docs/advanced/platform/api-keys
- https://appwrite.io/docs/references/cloud/server-rest/tablesDB
- https://appwrite.io/docs/references/cloud/models/table
- https://appwrite.io/docs/references/cloud/models/transaction

## Recorded live validation

Native user suite: 234 passed in 27.78s. The user saved one Claim, read exact
original text, restarted the backend, read it before retrying POST, and retained
the same Content/Claim IDs. Appwrite metadata queries independently found one
Content row and one linked Claim row for this extraction. Detailed output and
limits: CLAIM_STORAGE_VALIDATION_2026-11-29.md. Local/dev storage Ticket complete;
Evidence Retrieval and public deployment remain outside this slice.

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
