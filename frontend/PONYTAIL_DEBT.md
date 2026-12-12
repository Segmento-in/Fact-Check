# Ponytail Debt Ledger — Frontend

Tracked deferrals and intentional simplifications across `frontend/src`.

| File | Shortcut | Limit | Trigger |
| --- | --- | --- | --- |
| `src/components/NavBar.tsx` | Static pathname equality check | Only checks exact `"/"` and `"/feed"` paths | If nested `/feed/[id]` or query params are introduced |
| `src/lib/data-source/sample.ts` | Sample submit ignores input text and content kind | Selects between `sample-i-wrote-this` and `sample-all-verdicts` solely via `iWroteThis` switch | When the real API replaces it |
| `src/lib/data-source/live.ts` | Report-returning `submitCheck` remains unavailable | Live evidence uses the separate Data Source capability; no invented report ID | When real report generation exists |
| `src/lib/data-source/live.ts` | Live `getReport` has no real report service | No report lookup or fabricated report history | When saved Verification Reports exist |
| `src/app/feed/page.tsx` | Hotlinked Cover Images | The Publisher or Feed host sees the reader's IP | Before any public deploy: proxy or cache images |
| `src/components/EvidenceCheck.tsx` | Browser retry and selection state stays in memory | Reload loses screen state; saved backend Claims remain durable | When resuming a check after page refresh is scoped |
| `src/components/SourceResults.tsx` | Source labels reuse the current classification pilot | AI relationship labels have not passed held-out semantic quality checks; visible limitation remains | After held-out quality checks and before removing the AI limitation |


Automatic-check update (2026-12-12): seven markers/rows retained. The existing
in-memory resume and pilot-quality deferrals still apply. Selected-Claim attempts
are now bounded to one retrieval and three sequential unique-page comparisons;
no new retry framework, provider or persistent job store was introduced.
