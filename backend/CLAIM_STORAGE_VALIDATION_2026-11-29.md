# Claim storage live validation — 2026-11-29

Scope: approved local/dev Content + Claim persistence Ticket.

## Native user test and installation proof

Reported directly by the user; not an agent-run test:

```text
.\.venv\Scripts\python.exe -m pytest -q
234 passed in 27.78s

Install-ClaimStorage.ps1
Preflight passed. Files to update: 0
Claim storage changes are already applied.
```

## Real endpoint smoke proof

Illustrative input Content: `The Moon orbits Earth.` This is user-supplied
Content for exercising extraction/persistence, not fetched Evidence or a Verdict.

First POST /api/claims/extract, then GET /api/content/{content_id}/claims:

```text
Status        : ok
ContentId     : 526410e9b4a745f09c9504f9f1792dc5
ClaimCount    : 1
TextMatches   : True
ClaimIdsMatch : True
```

The user restarted the backend, kept the same PowerShell variables and key,
and performed GET before POST replay. GET failing would have stopped the script,
so replay could not recreate a missing record and hide failed persistence.

```text
ReadAfterRestart   : ok
TextMatches        : True
SavedIdsMatch      : True
RetrySameContentId : True
RetrySameClaimIds  : True
```

## Independent Appwrite metadata check

Read-only queries, ttl=0, restricted to the Content ID above, projecting IDs,
claim_count, schema_version, content_id and position. No source text, full Claim
JSON, credentials or unrelated Pulse rows were requested.

- Project: `6968b8e300371c58c21a`; database: `segmento_db`.
- `fact_checker_content`: exactly 1 matching row, claim_count=1, schema_version=1.
- `fact_checker_claims`: exactly 1 linked row, position=0.
- Claim ID: `77f65ab8955556d8ae830a46f475a6d8`.
- Both rows have empty permissions. No duplicate row for this scoped extraction.
- No writes, deletion or test-data cleanup was performed during this check.

## Completion and limits

Local/dev storage Ticket is complete. Original text and IDs survived restart;
same-key replay returned the same saved identity. Earlier agent offline suite
and behavior-level red/green proof remain separate evidence, not new runs here.

This single happy-path smoke does not prove semantic precision, every live
failure's atomicity, cancellation behavior, all quota/security boundaries, or
that Groq was not called on this real replay (that is covered by offline boundary
tests, not measured here). Evidence Retrieval, public authentication/deployment,
Verdicts, reports and full Saved History remain pending separate Tickets.

No application code, dependencies, secrets or MCP/memory settings changed.
Documentation-only closure is packaged because canonical Desktop writes are
restricted. Applying the guarded installer updates the repository status notes.
Shared glossary definitions stay identical; no new term or deliberate limit.
No tests rerun for these documentation changes. Code graph remains unchanged;
Markdown semantic graph refresh remains separate.
