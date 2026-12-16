# Graph Report - frontend  (2026-12-12)

## Corpus Check
- 56 files · ~27,862 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 556 nodes · 799 edges · 38 communities (33 shown, 5 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_Community 0|Community 0]]
- [[_COMMUNITY_Community 1|Community 1]]
- [[_COMMUNITY_Community 2|Community 2]]
- [[_COMMUNITY_Community 3|Community 3]]
- [[_COMMUNITY_Community 4|Community 4]]
- [[_COMMUNITY_Community 5|Community 5]]
- [[_COMMUNITY_Community 6|Community 6]]
- [[_COMMUNITY_Community 7|Community 7]]
- [[_COMMUNITY_Community 8|Community 8]]
- [[_COMMUNITY_Community 9|Community 9]]
- [[_COMMUNITY_Community 10|Community 10]]
- [[_COMMUNITY_Community 11|Community 11]]
- [[_COMMUNITY_Community 12|Community 12]]
- [[_COMMUNITY_Community 13|Community 13]]
- [[_COMMUNITY_Community 17|Community 17]]
- [[_COMMUNITY_Community 18|Community 18]]
- [[_COMMUNITY_Community 19|Community 19]]
- [[_COMMUNITY_Community 20|Community 20]]
- [[_COMMUNITY_Community 21|Community 21]]
- [[_COMMUNITY_Community 22|Community 22]]
- [[_COMMUNITY_Community 23|Community 23]]
- [[_COMMUNITY_Community 24|Community 24]]
- [[_COMMUNITY_Community 25|Community 25]]
- [[_COMMUNITY_Community 26|Community 26]]
- [[_COMMUNITY_Community 27|Community 27]]
- [[_COMMUNITY_Community 28|Community 28]]
- [[_COMMUNITY_Community 29|Community 29]]
- [[_COMMUNITY_Community 30|Community 30]]
- [[_COMMUNITY_Community 31|Community 31]]
- [[_COMMUNITY_Community 32|Community 32]]
- [[_COMMUNITY_Community 33|Community 33]]
- [[_COMMUNITY_Community 34|Community 34]]
- [[_COMMUNITY_Community 35|Community 35]]
- [[_COMMUNITY_Community 36|Community 36]]
- [[_COMMUNITY_Community 37|Community 37]]

## God Nodes (most connected - your core abstractions)
1. `devDependencies` - 16 edges
2. `compilerOptions` - 16 edges
3. `Ubiquitous Language — Fact Checker (Frontend)` - 14 edges
4. `invalid()` - 12 edges
5. `hasEmoji()` - 10 edges
6. `claim()` - 10 edges
7. `hasPercent()` - 9 edges
8. `Article` - 8 edges
9. `evidence()` - 8 edges
10. `ReportView()` - 7 edges

## Surprising Connections (you probably didn't know these)
- `ProofCard()` --calls--> `formatDate()`  [EXTRACTED]
  src/components/ReportView.tsx → src/lib/format.ts
- `FeedCard()` --calls--> `formatDate()`  [EXTRACTED]
  src/app/feed/page.tsx → src/lib/format.ts
- `LiveFeedPage()` --calls--> `useLoad()`  [EXTRACTED]
  src/app/feed/page.tsx → src/lib/use-load.ts
- `createLiveDataSource()` --calls--> `createEvidenceWorkflow()`  [EXTRACTED]
  src/lib/data-source/live.ts → src/lib/data-source/evidence-live.ts
- `ReportView()` --calls--> `useLoad()`  [EXTRACTED]
  src/components/ReportView.tsx → src/lib/use-load.ts

## Communities (38 total, 5 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.1
Nodes (19): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+11 more)

### Community 1 - "Community 1"
Cohesion: 0.06
Nodes (31): dependencies, lucide-react, next, react, react-dom, devDependencies, @axe-core/playwright, eslint (+23 more)

### Community 2 - "Community 2"
Cohesion: 0.13
Nodes (14): Data in the UI, Example dialogue, Flagged ambiguities, How we work, Live Feed quantity, Look, Relationships, Report parts (+6 more)

### Community 3 - "Community 3"
Cohesion: 0.22
Nodes (7): geistMono, geistSans, metadata, NavBar(), allLinks, checkLink, feedLink

### Community 4 - "Community 4"
Cohesion: 0.15
Nodes (14): getContrastBetweenTokens(), getContrastRatio(), getRelativeLuminance(), loadCssTokens(), blended, meshLayers, ratio, parseHex() (+6 more)

### Community 5 - "Community 5"
Cohesion: 0.06
Nodes (52): ConfidenceLine(), ConfidenceLineProps, confidences, { container }, el, ProofCard(), ReportView(), checkedReports (+44 more)

### Community 6 - "Community 6"
Cohesion: 0.2
Nodes (9): code:block1 (Test timeout of 30000ms exceeded.), code:block2 (Error: locator.boundingBox: Test timeout of 30000ms exceeded), code:yaml (- generic [active] [ref=f3e1]:), code:ts (30  |     const selectedClaimSection = page.locator('[data-s), Error details, Instructions, Page snapshot, Test info (+1 more)

### Community 7 - "Community 7"
Cohesion: 0.4
Nodes (4): checkLink, feedLink, focusedElement, nav

### Community 12 - "Community 12"
Cohesion: 0.1
Nodes (19): articles, byline, chip, chips, { container }, dataSource, expected, headline (+11 more)

### Community 13 - "Community 13"
Cohesion: 0.17
Nodes (27): array(), claim(), comparison(), createEvidenceWorkflow(), domain(), evidence(), id(), integer() (+19 more)

### Community 17 - "Community 17"
Cohesion: 0.29
Nodes (6): brand, checkLink, feedLink, header, routes, style

### Community 18 - "Community 18"
Cohesion: 0.08
Nodes (25): allConfidences, allVerdicts, articleIds, articleStrings, copyGroupCounts, covered, ds, expected (+17 more)

### Community 19 - "Community 19"
Cohesion: 0.08
Nodes (30): getDataSource(), ds, createLiveDataSource(), parseArticlesResponse(), article, articles, fixture, invalidArticle (+22 more)

### Community 20 - "Community 20"
Cohesion: 0.06
Nodes (30): alert, articles, box, buttonFocus, cards, claimButtons, claimList, countTiles (+22 more)

### Community 21 - "Community 21"
Cohesion: 0.22
Nodes (8): code:block1 (Error: expect(locator).toHaveText(expected) failed), code:yaml (- generic [ref=e1]:), code:ts (1   | import { test, expect } from '@playwright/test';), Error details, Instructions, Page snapshot, Test info, Test source

### Community 22 - "Community 22"
Cohesion: 0.22
Nodes (8): code:block1 (Error: Accessibility violations found on /report/sample-all-), code:yaml (- generic [active] [ref=f1e1]:), code:ts (64  |     await expect(thirdCardLink).toBeVisible();), Error details, Instructions, Page snapshot, Test info, Test source

### Community 23 - "Community 23"
Cohesion: 0.22
Nodes (8): code:block1 (Error: expect(locator).toHaveCount(expected) failed), code:yaml (- generic [active] [ref=e1]:), code:ts (1   | import { test, expect } from '@playwright/test';), Error details, Instructions, Page snapshot, Test info, Test source

### Community 24 - "Community 24"
Cohesion: 0.25
Nodes (7): code:block1 (Error: expect(page).toHaveURL(expected) failed), code:yaml (- banner:), code:ts (1   | import { test, expect } from '@playwright/test';), Error details, Instructions, Test info, Test source

### Community 25 - "Community 25"
Cohesion: 0.25
Nodes (7): code:block1 (Error: expect(page).toHaveURL(expected) failed), code:yaml (- banner:), code:ts (6   |     page,), Error details, Instructions, Test info, Test source

### Community 26 - "Community 26"
Cohesion: 0.06
Nodes (34): button, { container }, fieldLabel, inkRatio, inkSecRatio, mockSubmit, primaryBorderRatio, pushMock (+26 more)

### Community 27 - "Community 27"
Cohesion: 0.33
Nodes (5): Ledger, Ponytail Debt Ledger — Frontend, `src/components/NavBar.tsx`, `src/lib/data-source/live.ts`, `src/lib/data-source/sample.ts`

### Community 28 - "Community 28"
Cohesion: 0.15
Nodes (11): cols, content, dataRows, foundMarkers, ledgerContent, ledgerPath, lines, PONYTAIL_PATTERN (+3 more)

### Community 29 - "Community 29"
Cohesion: 0.29
Nodes (6): code:block1 (Test timeout of 30000ms exceeded.), code:yaml (- generic [active] [ref=e1]:), Error details, Instructions, Page snapshot, Test info

### Community 30 - "Community 30"
Cohesion: 0.29
Nodes (6): code:block1 (Test timeout of 30000ms exceeded.), code:yaml (- generic [active] [ref=e1]:), Error details, Instructions, Page snapshot, Test info

### Community 32 - "Community 32"
Cohesion: 0.24
Nodes (14): captured, claim, contentId, extractAndChoose(), find, found, key, link (+6 more)

### Community 33 - "Community 33"
Cohesion: 0.2
Nodes (9): articleText, calls, claim, claims, contentId, headers, pageData, request (+1 more)

### Community 34 - "Community 34"
Cohesion: 0.24
Nodes (7): EvidenceCheck(), failureMessage(), notes, detailNotes, labels, publishers, SourceResults()

### Community 35 - "Community 35"
Cohesion: 0.18
Nodes (9): allFiles, classMatches, content, matches, nonTestFiles, rel, srcDir, vocabContent (+1 more)

### Community 36 - "Community 36"
Cohesion: 0.11
Nodes (17): base, calls, capture, claim, claims, contentId, first, headers (+9 more)

### Community 37 - "Community 37"
Cohesion: 0.12
Nodes (14): calls, claim, classified, contentId, finishes, flagged, found, options (+6 more)

## Knowledge Gaps
- **341 isolated node(s):** `geistSans`, `geistMono`, `metadata`, `pushMock`, `{ container }` (+336 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `hasEmoji()` connect `Community 5` to `Community 26`, `Community 18`, `Community 35`, `Community 12`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **Why does `hasPercent()` connect `Community 5` to `Community 18`, `Community 26`, `Community 12`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **Why does `getContrastBetweenTokens()` connect `Community 4` to `Community 26`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **What connects `geistSans`, `geistMono`, `metadata` to the rest of the system?**
  _341 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.06 - nodes in this community are weakly interconnected._
- **Should `Community 2` be split into smaller, more focused modules?**
  _Cohesion score 0.13 - nodes in this community are weakly interconnected._