# F1: safe publisher page capture

Approved seam: POST /api/evidence/capture, URL only; no DB write or fabricated ID.
Local/dev access, explicit opt-in and no-store responses. Output is captured page
data, not accepted Evidence, a Stance or a Verdict.

Reuse the existing Safe Fetcher and Content Extraction worker lifecycle. Add a
URL policy callback with the existing Article policy as the default. Capture
uses the existing trusted HTTPS page policy before initial DNS and at every
redirect; public-IP pinning, real-host TLS, deadlines and raw-byte bounds remain.

Return actual cleaned text/word count, requested/final URLs, UTC fetched_at,
nullable publisher-declared publication date and nullable declared canonical
URL. A canonical link is metadata only: validate its destination, do not follow
it or claim that it proves copying/independence. No inferred date from a URL,
modified date or model memory; absent/conflicting explicit metadata stays null.

Use existing trafilatura for text and stdlib HTMLParser for bounded explicit
publication/canonical metadata. Parse metadata in the same held worker as text;
metadata parsing failure must not discard valid text. Ordinary Article/feed
extraction defaults remain compatible and do not gain extra parser work.

HTTP behavior tests: valid capture/provenance, untrusted destinations and redirect
chains (rejected before DNS), SSRF/mixed DNS, TLS/pinning, HTTP/parse failures,
size/deadline/worker retention, metadata unknown/conflict and privacy. Mock only
external HTTP/DNS/third-party boundaries. No live publisher/model request in tests.


## Usage

EVIDENCE_CAPTURE_ENABLED defaults to false. Enable only in local/dev private
configuration, preserving existing keys. POST /api/evidence/capture with
{"url":"https://apnews.com/article/example"}. Returned text is actual page text;
requested_url/final_url, page_date (ISO calendar date or null), canonical_url
(eligible declared link or null) and fetched_at (UTC) are explicit.

Publication accepts bounded explicit meta published/datePublished/pubdate and
current-page Article/NewsArticle JSON-LD datePublished. Modified dates, related
articles, URL/date guesses and conflicts do not supply a date. JSON-LD bound is
64 KiB/100 objects. Missing/malformed metadata does not discard valid page text.
Canonical declarations are neither fetched nor accepted as copying proof.
Errors have fixed reasons/no-store responses; no fetched text/time is fabricated.

## Measured HT text boundary correction - 2026-12-01

Fresh captures exclude the measured author biography and standalone related-link
promotion via the shared native parser. Real article text and ordinary links
remain; metadata is read separately from the unchanged original HTML. URL-only
contract, Source policy, SSRF/TLS/DNS, worker/size/deadline bounds and default
opt-in behavior are unchanged. Existing saved Claims and warnings stay intact.
Exact passage offsets continue to reference the newly cleaned returned page.
Passage ranking and the observed NewsAPI discovery miss remain separate work.
This is not a new live capture or a relevance/independence guarantee.
