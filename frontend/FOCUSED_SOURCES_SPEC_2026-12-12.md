# Focus on one Claim and its source comparisons

## Problem Statement
Readers cannot tell how found passages relate to the selected Claim. The existing
technical finder and unused dashboard keep too much competing information visible.

## Solution
After a reader chooses one saved Claim, focus the screen on its exact text and
source cards. Change claim returns to the list; Back to sources preserves the
current result without another API call. Article/context/search details expand
only when wanted. Keep the established palette, readability and mobile order.

## User Stories
1. As a reader, I want to see the selected Claim beside the source-reading task.
2. As a reader, I want to change Claims without repeating article extraction.
3. As a reader, I want each source quote labelled in everyday language.
4. As a reader, I want an explicit comparison action and real source links.
5. As a reader, I want errors, unlabelled passages and review restrictions clear.
6. As a keyboard reader, I want focus to follow choosing and changing a Claim.
7. As a reader, I want longer quotes/context available without an overcrowded view.

## Implementation Decisions
Reuse the reviewed parked dashboard and existing one-URL classification contract.
The current Claim parser differs from its reviewed starting base only by the
approved timer; preserve 280 seconds, all retry text/key behavior and backend
180-second pacing. Reuse strict identity/tag/Unicode quote/link validation.
Classifications replace the page with validated fresh capture data; never join
request-local tags onto an older capture. Keep four approved plain-language labels.
No final Claim/Publisher Verdict, Confidence, report/history or automatic calls.
Flagged Claims remain blocked from comparing even after discovery acknowledgement.
Preserve sample/live separation, old data/flags, and all backend behavior.

## Testing Decisions
Agreed existing public seam: Check Page DOM through the actual Data Source and
external HTTP boundary. One tracer red -> green proves choose/find/compare/change/
return preserves selected identity, fresh quotes and explicit call budget. Only
external fetch/framework routing/time are mocked, never our own app methods.
Keep strict parser/failure/review/replay regressions. Focused/full frontend tests,
TypeScript/lint/build and bounded desktop/mobile/Axe inspection use example HTTP
fixtures, never product Evidence, quota or storage. Separate reviews and graph/
glossary/debt notes. Existing backend suite need not repeat for UI-only changes.

## Out of Scope
Fixing Claim Extraction, backend semantics, new providers/tables/dependencies,
live classification evaluation, account access, final reports and publication.

## Further Notes
User approved the existing example preview, focused layout and first Ticket.
Old dashboard installer predates current Claim fixes and must not be applied.
Use an exact-current-base, pinned, guarded local delivery while Desktop is read-only.
