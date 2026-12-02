# M1b: bounded NewsData Source targeting

Approved 2 December 2026 after the actual second saved-Claim live attempt.
User priority remains a working first iteration for one selected Claim. This
Ticket addresses discovery filtering; it does not add another provider or Judge.

## Problem and measured state

The installed event-query patch is active: the actual broader query uses
`"Kachnar turn" AND "accident" AND "National Highway-39"`. NewsData reported
81 matches for that expression, examined ten URLs and retained none. The first
expression retained only the original TOI URL, correctly excluded by retrieval.
HTTP200/no_usable_passages,8.138s; zero captures; saved Claim unchanged. Filter
counts combine URL/Source checks and missing titles, so do not claim that every
filtered page was a different publisher. No provider/capture failure was reported.

All nine non-graph files from the previous twelve-path delivery match canonical
hashes. Three graph artifacts were rebuilt on the User's machine (1242 nodes,
2309 edges,87 communities); this is not an application-source mismatch. The User
reports completing native suite/restart steps; new native stdout was not supplied.

## Approved contract

Use existing POST /api/evidence/search and /api/evidence/retrieve request shapes.
For NewsData, validate the existing plan/baseline normally, then execute only the
last/broader validated expression across the ten approved domains, split into
two disjoint groups of five using the documented V2 `source_url` parameter.
No model-generated domains or request-supplied policy override. A single-query
plan uses its one expression for both groups. At most two provider requests,
ten results each, one planner call for llm and none for deterministic. No extra
pagination, retry, repair, fallback or provider/model-budget increase.

Return only the executed expression in queries. Two per-request diagnostics
reference query_index=0 and each disclose source_domains (requested filter,
not proof of response compliance or indexing). Other providers omit this new
optional field and retain their behavior. Candidate query_indexes reference
the executed query. Per-query totals are provider counts, not independent pages.

All returned URLs/titles still pass local filtering and deduplication; upstream
Source targeting is not a security control. Keep default409/explicit warning
acknowledgement, unchanged saved Claims/schema1 reads, origin exclusion and
capture bounds. Provider failure in either batch is technical failure, with no
successfully-complete partial discovery or fallback. Refuse a future policy
outside 1..10 domains rather than silently truncating or making more requests.

## Validation and limits

Public HTTP behavior red/green, external Groq/Appwrite/NewsData HTTP fixtures only.
Assert useful approved Candidate Pages, literal requested groups/expression,
diagnostics, duplicate/unsafe/missing-title rejection, single-query plans,
deterministic mode, warning/read/replay preservation and batch failure behavior.
Exercise retrieval composition using external publisher HTTP/DNS fixtures.
Focused then full backend checks; separate correctness/security and complexity
reviews. Update existing contract/debt/glossary/architecture notes and structural
graph, preserving shared glossary definitions and six stages.

No dependency, database/table, persistence, authentication, frontend, Stance,
Verdict, Confidence, report or deployment change. Source targeting cannot create
unindexed pages; each batch still has a first-page limit. One explicit live check
after guarded installation/native testing; do not repeat blindly if empty.
Official documentation checked: https://newsdata.io/documentation/news-api,
source_url supports five domains on Free/Basic and ten on higher plans. Use five
without inspecting credentials or assuming the User's plan.
