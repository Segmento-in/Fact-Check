# HT Article Text boundaries - approved correction, 2026-12-01

## Problem Statement

The User's live capture includes a long author biography and an unrelated
inline related-story promotion. These contaminate Article Text and can supply
irrelevant material to later passage selection. The supplied actual HTML is
available locally; no guessed DOM or publisher bypass is required.

## Solution

Exclude only the measured UI components during existing parsing. Retain real
reported article text, normal links, attribution, quotes, dates, numbers and
negation. Apply the same correction to submitted Content and eligible capture.

## User Stories

1. As a User, I want the article without the author's separate biography.
2. As a User, I want related-story promotions excluded from the reported text.
3. As a User, I want genuine first-person reporting and normal links retained.
4. As a User, I want surrounding quoted statements/names/numbers preserved.
5. As a User, I want passages to quote exact cleaned page text with valid offsets.
6. As a User, I want existing saved Claims and warnings retained without rewrites.

## Implementation Decisions

Reuse existing native trafilatura prune_xpath, shared by extraction and capture.
The author component requires its specific section class token plus aria label.
The related UI paragraph requires content/backlink class tokens, Manual metadata,
one child anchor and exactly one non-empty direct text label, Also read:.
Additional child or trailing reporting prevents removal. No enclosing article
container removal, story-specific text/URL blacklist, dependency or custom parser.
No public request/response, configuration, storage or Source policy change.

## Testing Decisions

Existing agreed HTTP seams: Content extraction and eligible capture; saved-ID
passages/read for composition/grounding. Real services and parser; external
HTTP/DNS/Groq/Appwrite boundaries controlled. One HTTP red -> minimal change ->
green per component. Source-derived fixture plus independent preservation cases,
full supplied page verification and focused then full backend suite.
Separate security/correctness and complexity/debt reviews. Tests are isolated,
not proof of all future publisher HTML, native deployment or semantic relevance.

## Out of Scope

Ranking changes, automated discovery/provider changes, new Claim interpretation,
saved-row migrations, Judge/Code Fence, Verdict/Confidence/report, editor/history,
frontend, remote publication and deployment. No live model/provider calls in tests.

## Further Notes

The User's prior live search returned zero NewsAPI matches; manually supplied
HT capture/passages succeeded technically but had quality limits. The default
review gate and explicit request-local acknowledgement remain unchanged.
E2's weak relevance is a separate measured ranking limit, not fixed by this Ticket.
