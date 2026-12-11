# Evidence discovery publication status - 2026-12-01

This record summarizes the code being published to dev after Claim storage
commit 80df1ab478722ea1df714050e4cc8382719d3e20. It supersedes historical
provider counts and installation-status statements in the dated slice records;
those records retain their original observations and TDD proof.

## Implemented

- POST /api/evidence/search loads an existing saved Content/Claim pair.
- Explicit provider selection: newsapi, wikipedia or newsdata. Wikipedia is
  background discovery of original publisher links; its text is not Evidence.
- Deterministic queries by default; optional llm strategy uses one bounded Groq
  call proposing exact Claim-text spans. Python validates and renders queries.
- At most two queries; short-anchor, context, retained-role and broader-subset
  checks. NewsData has a conservative 100-character expression budget.
- Ten eligible Sources, including the exact TOI and HT hosts approved by the
  User. Publisher membership does not establish truth or independent support.
- Bounded first pages, HTTPS destination checks, exact URL deduplication, explicit
  failure/empty outcomes, filtering counts and provider coverage notes.
- planner_weak_query failures include fixed planner_issue.rule/query_index;
  no raw model draft or extra retry. Search remains opt-in and local/dev only.
- Shared glossary sections match; architecture notes preserve all six stages.

## Actual verification for publication

Fresh isolated snapshot of installed source, combined with unchanged remote
baseline files, tested on 2026-12-01:

```text
python run_offline_tests.py -q
444 passed in 19.56s
```

Tests use external HTTP/DNS/parser fixtures, no live API quota. The sandbox-only
runner changes socket-based event-loop wakeup support, not production code or
test assertions. It is not installed or part of this commit. This run is not a
new native test run on the User's backend.

Installed Python code matches the previously validated diagnostics delivery.
Existing backend/tests/test_ingestion.py differs locally from remote and is
unrelated to this slice; publication preserves its existing remote blob, leaves
the local file untouched, and validates with that remote version.

## Known limitations and next work

- Live successful empty searches were observed. Useful retained Candidate Page
  retrieval for the tested news Claims has not yet been demonstrated.
- The User's planner_weak_query response did not expose the failed rule. The
  diagnostic patch makes the next failure inspectable; it does not prove live
  model query quality or publisher/index availability.
- needs_review Claims still return 409 before model/provider calls. No review
  approval endpoint or client override is implemented. Do not clear saved flags
  manually to make searches pass.
- The User's Satna extraction sample shows over-conservative partial/restored
  sentence flags, context-dependent text escaping those checks, and retained
  page-poll text becoming Claims. The next scoped correction must evaluate
  extraction/context quality and review policy; none is fixed by this commit.
- NewsData's deterministic baseline can exceed its budget on long Claims.
  Empty results, rate/freshness limits and technical failures are not Verdicts.
- DuckDuckGo's ordinary HTML probe hit a challenge. No bypass or adapter is
  shipped. No automatic provider/model fallback or paid upgrade is added.
- Candidate Pages have not been fetched or accepted as Evidence. Passage
  capture, Copy Groups, ranking, Stances, Judge, Verdicts, reports and frontend
  integration remain separate work. Claim storage is not report history.

Correctness, security/privacy, bounded resources and unnecessary complexity were
reviewed. All 23 backend ponytail markers name revisit triggers. No new
dependency, hosting setup or database schema change. Source code graph refreshed
in the isolated snapshot; no PDF/doc semantic re-extraction is claimed. Generated
graph outputs remain local artifacts, outside this scoped source publication.

Actual secret environment files, backups, references, unrelated work and local
Git metadata are excluded. Publishing to dev does not establish a Render
deployment. main is not merged or updated by this publication.
