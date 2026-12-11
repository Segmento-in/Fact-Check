# Ticket 2a: Wikipedia background discovery of trusted publisher URLs

## Problem Statement

NewsAPI is news-focused. We need a measured additional no-key discovery route
without promoting search engines, encyclopaedia text or snippets into Evidence.

## Solution

Extend the existing saved-Claim search endpoint with provider=wikipedia. Find
matching main-namespace pages, read their outbound-link metadata through the
official API, and retain original URLs on the same eight Trusted Sources.
Return where each link was discovered, without fetching or judging its page.

## User Stories

1. As a User, I want another discovery option using my existing saved Claim IDs.
2. As a User, I want no new account/key or database table for this slice.
3. As a User, I want the original Claim/context and review gate preserved.
4. As a User, I want Wikipedia to remain background, outside the Evidence list.
5. As a User, I want original publisher URLs and discovery provenance separated.
6. As a User, I want unknown publisher headlines left unknown.
7. As a User, I want empty results separated from blocked/failed/incomplete work.
8. As a developer, I want bounded serial requests and explicit service failures.
9. As a developer, I want external-only offline fixtures and unchanged NewsAPI behavior.

## Implementation Decisions

- Reuse POST /api/evidence/search and existing public HTTP test seam, confirmed
  for the stage endpoint. The User chose trusted-link discovery, not promotion
  of Wikipedia text into Evidence.
- Keep saved Content/Claim ownership, grounding, uncertainty and local/dev guards.
- Official fixed Action API only; formatversion=1, documented search/info/extlinks.
- Query-specific search forms retain factual details and quote token syntax.
- Two searches, three pages/search, one outbound batch/search with hits, 100 links
  per lookup and 40 unique retained URLs. No pagination, cache or fallback.
- One Wikipedia provider phase per process; normal shared request slots remain.
- Structured provider fields/counts/page identity/title/URL checks are mandatory.
- Preserve publisher title=null when unavailable. Add discovery_pages only when
  non-empty, maintaining existing NewsAPI candidate response shape.
- Extract only a shared bounded JSON HTTP operation. No generic provider framework,
  dependency, hosting change, new configuration, schema migration or model call.

## Testing Decisions

Test the real HTTP app and saved-Claim APIs. Replace only external Appwrite/Groq/
Wikipedia/NewsAPI HTTP. Never mock our application methods or mutate private state.
Observe meaningful failing behaviors before fixes; record verification-only cases
separately. Cover grounding/gating, provider data, URLs, provenance, quota/caps,
API/transport failures, partial work, timeout/cancellation and serial capacity.
Run focused and full backend suites. Live API/page usefulness needs a separate
user-run smoke test because this execution environment cannot resolve Wikipedia.

## Out of Scope

Wikipedia as Evidence; assuming every outbound link is a citation; DuckDuckGo
challenge bypass; other adapters; publisher capture; passage extraction/ranking;
another Claim Extraction pass; judging; Verdicts/Confidence; reports; frontend;
search persistence, database/history, automatic review resolution or deployment.

## Further Notes

The User's DuckDuckGo robots probe allowed this subdomain, but the subsequent
real search returned a challenge. That failed qualification, not zero results.
The User approved Wikipedia trusted-link discovery as the next small Ticket.
Current glossary/architecture terms continue to govern all later stages.
