# Stage 3 query-quality correction - 2026-11-30

The working six-stage architecture remains. This corrects the Query Planner
inside Candidate Page discovery; it does not complete Evidence Retrieval.

| Boundary | Current behavior |
| --- | --- |
| Original Claim | Existing saved lookup, grounding and review flag; no rewrite |
| Prompt v2 | First short anchor identifies subject/topic; second event/context |
| Python checks | Exact spans, short-anchor limits, generic/time backstop |
| Broader query | Proper subset retaining both first distinct anchors |
| Search execution | One model call; up to two existing-provider queries |
| Failure | Weak plan stops before search quota; explicit Could Not Finish |
| Candidate Pages | Existing eight Sources and unchanged diagnostics/provenance |

Declared anchor roles are model choices, not code-certified entities/events.
Held-out live selection and retrieval quality remain unproven. No Wikipedia
Evidence, DuckDuckGo bypass, new provider, publisher fetching, Evidence passages,
Judge, Stances, Verdicts, database writes, frontend or deployment is added here.
