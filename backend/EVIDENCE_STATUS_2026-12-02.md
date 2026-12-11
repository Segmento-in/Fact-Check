# Selected-Claim evidence workflow: publication status

Date: 2 December 2026. This updates the current readiness summary; the prior
2026-12-01 status remains a historical record. Six architecture stages remain.

## What works in this iteration

- Article URL -> cleaned Article Text -> grounded, saved Claim Records.
- Corrected unresolved-reference and restored-span review semantics; retained
  original exact proposal spans in schema 2, with schema-1 reads preserved.
- Explicit discovery acknowledgement permits searching a flagged Claim without
  clearing its warnings, changing saved text or authorizing a truth judgment.
- Bounded saved-Claim discovery, safe publisher capture, exact lexical passage
  selection and retrieval composition. Requested/final/canonical links, nullable
  page date, fetch time and Unicode code-point locations accompany passages.
- Conservative identical-text/final-URL Copy Groups; independence is unproven.
- TOI poll-widget and HT biography/related-promotion extraction boundary fixes.
- Experimental Google News discovery, safe provider diagnostics and exact phrase
  choices for one optional planning call. Google requests one validated query;
  existing other-provider query budgets and Source eligibility remain unchanged.
- Live frontend: paste an Article URL, save Claims, select ONE, read context and
  warnings, acknowledge if required, then explicitly find real passages/links.
  Long Claim lists scroll. Exact failed-save retry reuses its key/text; a new
  intended extraction uses a new key. No automatic search, retry or fallback.

## Actual live proof, before publication

After the User's native backend 646-test run/restart, one saved-Claim Google
retrieval returned HTTP 200/passages_found in 10.007s. It excluded the known TOI
original, captured a 475-word Hindustan Times article and returned two exact
passages. Selected Claim unchanged; both code-point locations valid. The first
passage addresses the location; the second has weaker lexical relevance.

One real full UI run against the actual local backend then extracted 580 words,
saved 31 Claims and displayed two HT passages for the selected location Claim.
All three POST operations returned HTTP 200; warnings and Claim text stayed
unchanged, and passage locations matched captured text. This deliberately saved
one new extraction. No judging request occurred. A following long-list layout
correction was tested with external HTTP fixtures, without another live search.
This is first-flow development evidence, not general precision/recall proof.

## Exact publication candidate checks

Fresh allowlisted snapshot based on remote dev
`a8078f04020dfe8dd754c48fedee10be61f23688`; no secrets, Git metadata, backups,
reference trees, dependencies or build outputs are published. Unrelated local
ingestion-test and storage-validation-note differences are excluded; validation
uses their unchanged remote bytes. All selected installed files match their
reviewed guarded-delivery hashes. Existing ignored graph outputs stay local.

Actual commands, in that isolated intended-tree snapshot:

```text
python -m pytest -p pytest_asyncio.plugin -p no:cacheprovider -q
646 passed in 68.78s

node node_modules/vitest/vitest.mjs run
22 files / 231 tests passed in 85.49s

node node_modules/eslint/bin/eslint.js src vitest.setup.ts playwright.evidence.config.ts e2e-evidence
exit 0

node node_modules/next/dist/bin/next build
compiled successfully; TypeScript completed; 5/5 static pages generated; exit 0
```

The build explicitly used live mode and localhost:8000 as the public API URL.
Existing same-version writable dependencies were copied for this snapshot, with
environment files excluded; no installation or package change. An initially
denied dependency junction caused a missing-module setup failure, then the copy
allowed the actual checks above. No application workaround was introduced.

Earlier checks on the same reviewed frontend source: two desktop/mobile browser
cases including accessibility and 31-Claim usability passed in 17.8s; 21 existing
sample browser cases passed in 50.3s. Those browser suites use external HTTP
fixtures and were not repeated for this publication. Local live acceptance above
used real APIs. Automated tests do not establish live coverage or source truth.

## Separate reviews and limits

Correctness/security: checked installed provenance, exact saved identities and
warning preservation, passage grounding, safe rendering/links, immutable original
text, backward reads, provider budgets and public HTTP failure distinctions.
The underlying Safe Fetcher and Source fences still govern acquisition. No keys
enter the frontend. Local-only gates remain; this is not public-access readiness.

Complexity/debt: no new dependency, service or speculative later-stage feature.
Reviewed bytes match the existing slice reviews; no extra implementation added
for publication. Lean already. Ship. Net lines removable: 0. Debt harvest found
37 application markers, all with revisit triggers. Shared glossary definitions
match. Structural graphs were refreshed during their slices; no new semantic PDF
or editable-diagram revision is claimed by this publication.

NewsData's observed upstream 422 remains parked, not diagnosed as a Groq rate
limit. Google resolution is undocumented and experimental. Coverage, timeouts,
first-page limits, weaker lexical matches and semantic copies remain limits.
Empty retrieval never means a Claim is false. Stop finder tuning after the useful
bounded first flow; revisit on a measured acceptance failure.

Next: separately scope a small Stage 4 classification pilot, including flagged-
Claim readiness, public HTTP contract and call budget. Discovery acknowledgement
does not authorize judging. No new Judge, Stance, Verdict, Confidence, real
Verification Report/history, ownership/authentication or production exposure is
delivered here. Backend report-related prototypes/sample frontend reports are
not a real verification service. Screen state remains in memory; Claims persist.

User authorized this dev publication. No main merge or explicit deployment is
part of it; a branch update or CI status alone is not deployment proof. Canonical
source and local Git metadata remain untouched by the connector publication.
