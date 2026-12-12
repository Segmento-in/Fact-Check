# Frontend/backend contract

## Implemented live workflow

1. POST /api/content/extract with Article URL obtains real cleaned text/final URL.
2. POST /api/claims/extract with exact text and UUID-v4 Idempotency-Key saves Claims.
   Retry after uncertain save retains identical text/key; deliberate new extraction
   gets a new key. Browser Claim ceiling is 280 seconds; AI-work ceiling 180 seconds.
3. Selecting one warning-free saved Claim starts one POST /api/evidence/retrieve
   using saved Content/Claim IDs, existing provider/query strategy and known origin.
4. Up to three distinct returned publisher URLs are checked sequentially with
   POST /api/evidence/classify. Each call recaptures its page and returns at most
   three exact passages with request-local tags and four per-quote Stances.

No mount-effect acquisition, implicit retry, provider fallback or all-Claim loop.
At most one retrieval plus three comparisons per attempt; one current search-query
call plus at most three Judge calls. Busy controls and in-flight guard prevent
identity/settings overlap. Returning from chooser or editing advanced options makes
no call; Check again explicitly starts another bounded attempt. Leaving stops later
calls; an already-running backend request may complete. Each existing retrieval/
classification browser timeout is 70 seconds. Technical/invalid comparison failure
stops later sources and retains earlier valid results.

## Validation and review

Accept matching saved identity, one genuinely recaptured requested URL, known unique
tags with complete coverage, four allowed Stances, exact Unicode quote/offset
containment, bounded quotes, HTTPS links without credentials and real timestamps.
Use fresh final URLs/Publisher identity after redirects. Replace earlier page quotes;
never join fresh request-local tags onto old captures. No raw HTML rendering.
Malformed/HTTP/technical/empty results never manufacture says_nothing. A valid
says_nothing is a real per-quote relationship, not an error substitute.

needs_review=true pauses for Discovery Acknowledgement and still never permits
judging. Sensitive Domain alone does not require acknowledgement. Saved text,
proposal provenance and warnings remain unchanged. Missing Evidence is not a false
Claim. Different domains are not proof of independence; exact Copy Groups remain
conservative. No final Verdict, Confidence, report ID, history or editor workflow.
Sample reports remain separate. Browser retry/selection state is in memory.

## Hosting boundary

Saved-Claim and evidence routes enforce loopback client plus localhost hostname.
Frontend HTTPS URL/CORS/backend feature flags do not change that policy. Full hosted
live operation needs a separate authenticated-ownership/access contract. See root
DEPLOYMENT.md. Provider/Appwrite keys are server-only; no NEXT_PUBLIC_ secret.
