# Tickets: measured HT Article Text boundary correction

Approved by the User's request to complete the promised correction after saving
the actual HTML. Existing public HTTP contracts remain; no new endpoint/decision.
No remote issues, publication or deployment. Work one tracer at a time.

## H1-A. Exclude the measured author biography component

**What to build:** Content extraction and eligible page capture retain the
reported article while excluding the publisher's separate author biography.
**Blocked by:** None; actual supplied HTML is readable.

- [x] Existing HTTP capture/content seams reproduce the biography leak.
- [x] Native parsing boundary uses measured semantic HTML, no text blacklist.
- [x] Preserve title, attribution, quotes, names, dates, numbers, negation and tables.
- [x] Focused checks and separate correctness/security and complexity review.

## H1-B. Exclude the measured related-link promotion

**What to build:** The inline related-link UI component is removed while genuine
article links and surrounding reported text remain intact.
**Blocked by:** None technically; sequenced after H1-A to keep one correction active.

- [x] Demonstrate the related-link leak through public HTTP before its change.
- [x] Target only the measured component; do not drop its article-body parent.
- [x] Retain normal links and reported mentions with similar wording.
- [x] Recheck exact passage grounding against cleaned text using saved-ID HTTP.
- [x] Focused/full checks, reviews, glossary/debt/graph/architecture notes and guarded delivery.

## Separate work

- Passage relevance/window context: observed weak E2 needs its own held-out
  behavior contract/evaluation before changing ranking; not blocked by H1.
- Automated discovery: NewsAPI returned zero reported matches; the manual HT
  URL does not establish automated discovery usefulness. No blind retries.
- User-native full suite/new live capture after installation remain closure;
  existing saved Content/Claims are not silently rewritten.

Public seams (already agreed): POST /api/content/extract and
POST /api/evidence/capture; POST /api/evidence/passages for composition/grounding.
Only external HTTP/DNS/Groq/Appwrite/third-party boundaries are controlled in tests.

Implementation/reviews complete in isolated delivery. User-run installation, native tests and fresh live capture remain pending; later ranking/discovery work is not marked complete.
