# Query Planner validation - 2026-11-30 (Asia/Kolkata)

Canonical source was read from the User's Desktop repository, not resumed from
an earlier temporary copy. Actual secret env files and Git were not copied.
The Desktop repository is read-only to the agent. Tests ran in a new writable
validation copy; the guarded installer is the User's native installation step.

## Fresh results

Actual commands from the delivery workspace:

```text
python run_record.py baseline -q
324 passed in 64.73s (0:01:04)

python run_record.py focused -q tests/test_evidence_query_planner.py tests/test_evidence_search.py tests/test_wikipedia_discovery.py tests/test_claim_storage.py tests/test_claim_extraction.py
240 passed in 43.57s

python run_record.py full -q
388 passed in 57.13s

graphify update .
[graphify watch] Rebuilt: 716 nodes, 1359 edges, 51 communities
```

The full suite comprises 324 existing tests plus 64 Query Planner/diagnostic
cases. Raw pytest output, including failed behavior assertions, is in delivery
proof/. Nine observed red/green cycles are described in TDD_PROOF.md. Additional
cases were green verification; they are not all claimed as red-first work.

The sandbox cannot use normal Windows loopback sockets for pytest's asyncio
loop. The isolated runner uses a socket-free selector loop and the existing
installed packages, with unchanged production application/test source and no
real network transport. This runner is not installed into the backend. The
User's native command remains .\.venv\Scripts\python.exe -m pytest -q.

The code-only validation graph is a separate artifact. It is not substituted
for the User's canonical graph, which reported 801 nodes, 1431 edges and 55
communities at inspection. Native installation refreshes that graph in place.
Semantic doc/PDF/image extraction was not rerun; the new architecture note and
glossaries are the authoritative textual boundary update.

## What the tests establish

- Optional explicit LLM planning; unchanged deterministic default and no extra
  model quota for default requests.
- Shorter grounded queries, immutable original Claim/context and existing
  saved-ID/review/local-only gates.
- Strict schema, complete token spans, signed numbers, dates, negation and
  Unicode code-point offsets; no unsupported model-provided text or URLs.
- One model request, bounded input/output/deadlines, duplicate query merging,
  no repair/fallback, controlled service/JSON/type/refusal/truncation failures.
- Provider-specific query syntax and original eight-site filtering.
- Diagnostics distinguish reported matches, examined URLs, filtering,
  duplicates and newly retained Candidate Pages, including the Wiki cap.
- Cancellation/deadline recovery and no sensitive upstream body/key logging.

Native PowerShell 5.1 delivery checks passed against disposable workspace
targets: exact payload install, safe repeat, unrelated file preservation,
unexpected edits rejected before writes, and tampered payload rejected before
writes. The smoke helper parsed without executing a live request. A read-only
canonical -CheckOnly preflight passed with 15 pending files. It did not install
anything into the Desktop repository. Archive payload/hash checks also passed.

## Live evidence, kept separate

The User supplied successful empty Wikipedia and NewsAPI responses for saved
Content 517931d991794357a0bccd024b0b3be7 / Claim
54df3fb0a2565c49919cbebd0d6db62f (the wedding Claim). These are successful bounded
empty-search paths, not useful retrieval proof. The older response did not
include filtering diagnostics, so its empty stage cannot be identified from
that response alone. No new live result is fabricated here.

No actual Groq, Appwrite, NewsAPI or Wikipedia call, key read, paid action,
commit, push, merge or deployment was performed for this Ticket. Native suite,
live model JSON/span compatibility, latency and Candidate Page usefulness remain
pending User verification after installation. Empty results may still occur.
