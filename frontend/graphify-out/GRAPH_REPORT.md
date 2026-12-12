# Graph Report - frontend  (2026-12-12)

## Corpus Check
- Corpus is ~32,389 words - fits in a single context window. You may not need a graph.

## Summary
- 529 nodes · 857 edges · 26 communities (23 shown, 3 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: host semantic-extraction usage unavailable; no external provider call.

## Community Hubs (Navigation)
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Shared contracts|Shared contracts]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Evidence finding|Evidence finding]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Shared contracts|Shared contracts]]
- [[_COMMUNITY_Feed delivery|Feed delivery]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Evidence finding|Evidence finding]]
- [[_COMMUNITY_Shared contracts|Shared contracts]]
- [[_COMMUNITY_Evidence finding|Evidence finding]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Claim extraction|Claim extraction]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]

## God Nodes (most connected - your core abstractions)
1. `Frontend Ubiquitous Language` - 42 edges
2. `devDependencies` - 16 edges
3. `compilerOptions` - 16 edges
4. `Deployment configuration and current access boundary` - 12 edges
5. `invalid()` - 11 edges
6. `hasEmoji()` - 10 edges
7. `Frontend/backend contract` - 10 edges
8. `Claim` - 10 edges
9. `hasPercent()` - 9 edges
10. `claim()` - 9 edges

## Surprising Connections (you probably didn't know these)
- `Implemented live workflow` --references--> `Copy Groups`  [EXTRACTED]
  BACKEND_CONTRACT_NOTES.md → UBIQUITOUS_LANGUAGE.md
- `Hosted sample mode` --references--> `Sample Data`  [EXTRACTED]
  ../DEPLOYMENT.md → UBIQUITOUS_LANGUAGE.md
- `Frontend Ubiquitous Language` --references--> `Deployment configuration and current access boundary`  [EXTRACTED]
  UBIQUITOUS_LANGUAGE.md → ../DEPLOYMENT.md
- `Frontend/backend contract` --references--> `local_only access boundary`  [EXTRACTED]
  BACKEND_CONTRACT_NOTES.md → ../DEPLOYMENT.md
- `Frontend/backend contract` --references--> `Authenticated access (hosting prerequisite)`  [EXTRACTED]
  BACKEND_CONTRACT_NOTES.md → ../DEPLOYMENT.md

## Communities (26 total, 3 thin omitted)

### Community 0 - "Project vocabulary"
Cohesion: 0.05
Nodes (61): ConfidenceLine(), ConfidenceLineProps, confidences, { container }, el, ProofCard(), ReportView(), checkedReports (+53 more)

### Community 1 - "Project vocabulary"
Cohesion: 0.08
Nodes (61): Frontend/backend contract, Comparison validation, Implemented live workflow, POST /api/claims/extract, POST /api/content/extract, POST /api/evidence/classify, POST /api/evidence/retrieve, Request-local tags (+53 more)

### Community 2 - "Shared contracts"
Cohesion: 0.07
Nodes (33): createEvidenceWorkflow(), getDataSource(), ds, createLiveDataSource(), parseArticlesResponse(), article, articles, fixture (+25 more)

### Community 3 - "Project vocabulary"
Cohesion: 0.06
Nodes (34): button, { container }, fieldLabel, inkRatio, inkSecRatio, mockSubmit, primaryBorderRatio, pushMock (+26 more)

### Community 4 - "Evidence finding"
Cohesion: 0.13
Nodes (30): EvidenceCheck(), failureMessage(), notes, detailNotes, labels, publishers, SourceResults(), array() (+22 more)

### Community 5 - "Project vocabulary"
Cohesion: 0.06
Nodes (31): dependencies, lucide-react, next, react, react-dom, devDependencies, @axe-core/playwright, eslint (+23 more)

### Community 6 - "Project vocabulary"
Cohesion: 0.06
Nodes (30): alert, articles, box, buttonFocus, cards, claimButtons, claimList, countTiles (+22 more)

### Community 7 - "Shared contracts"
Cohesion: 0.08
Nodes (25): allConfidences, allVerdicts, articleIds, articleStrings, copyGroupCounts, covered, ds, expected (+17 more)

### Community 8 - "Feed delivery"
Cohesion: 0.09
Nodes (20): articles, byline, chip, chips, { container }, dataSource, expected, headline (+12 more)

### Community 9 - "Project vocabulary"
Cohesion: 0.1
Nodes (19): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+11 more)

### Community 10 - "Project vocabulary"
Cohesion: 0.15
Nodes (14): getContrastBetweenTokens(), getContrastRatio(), getRelativeLuminance(), loadCssTokens(), blended, meshLayers, ratio, parseHex() (+6 more)

### Community 11 - "Evidence finding"
Cohesion: 0.11
Nodes (17): base, calls, capture, claim, claims, contentId, first, headers (+9 more)

### Community 12 - "Shared contracts"
Cohesion: 0.12
Nodes (14): calls, claim, classified, contentId, finishes, flagged, found, options (+6 more)

### Community 13 - "Evidence finding"
Cohesion: 0.14
Nodes (14): captured, claim, contentId, extractAndChoose(), find, found, key, link (+6 more)

### Community 14 - "Project vocabulary"
Cohesion: 0.15
Nodes (11): cols, content, dataRows, foundMarkers, ledgerContent, ledgerPath, lines, PONYTAIL_PATTERN (+3 more)

### Community 15 - "Project vocabulary"
Cohesion: 0.22
Nodes (7): geistMono, geistSans, metadata, NavBar(), allLinks, checkLink, feedLink

### Community 16 - "Claim extraction"
Cohesion: 0.2
Nodes (9): articleText, calls, claim, claims, contentId, headers, pageData, request (+1 more)

### Community 17 - "Project vocabulary"
Cohesion: 0.29
Nodes (6): brand, checkLink, feedLink, header, routes, style

### Community 18 - "Project vocabulary"
Cohesion: 0.33
Nodes (5): Ledger, Ponytail Debt Ledger — Frontend, `src/components/NavBar.tsx`, `src/lib/data-source/live.ts`, `src/lib/data-source/sample.ts`

### Community 19 - "Project vocabulary"
Cohesion: 0.4
Nodes (4): checkLink, feedLink, focusedElement, nav

## Ambiguous Edges - Review These
- `Automatic Check (current one-Claim pilot)` → `Data Source`  [AMBIGUOUS]
  UBIQUITOUS_LANGUAGE.md · relation: references

## Knowledge Gaps
- **297 isolated node(s):** `eslintConfig`, `nextConfig`, `style`, `header`, `routes` (+292 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **What is the exact relationship between `Automatic Check (current one-Claim pilot)` and `Data Source`?**
  _Edge tagged AMBIGUOUS (relation: references) - confidence is low._
- **Why does `hasEmoji()` connect `Project vocabulary` to `Feed delivery`, `Project vocabulary`, `Shared contracts`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Why does `hasPercent()` connect `Project vocabulary` to `Feed delivery`, `Project vocabulary`, `Shared contracts`?**
  _High betweenness centrality (0.011) - this node is a cross-community bridge._
- **Why does `getContrastBetweenTokens()` connect `Project vocabulary` to `Project vocabulary`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **What connects `eslintConfig`, `nextConfig`, `style` to the rest of the system?**
  _297 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Project vocabulary` be split into smaller, more focused modules?**
  _Cohesion score 0.05 - nodes in this community are weakly interconnected._
- **Should `Project vocabulary` be split into smaller, more focused modules?**
  _Cohesion score 0.08 - nodes in this community are weakly interconnected._
## Publication refresh audit

Current intended code tree and changed shared contracts were refreshed. Archived
private notes and generated test-result nodes were pruned. Other public non-code
knowledge was retained. Existing diagrams were not changed or re-extracted. Host
semantic token counts are unavailable; zero placeholders are not measured usage.
No Groq/Appwrite/acquisition call or external embedding provider was used.
