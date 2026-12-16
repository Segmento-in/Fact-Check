# Discovery provider evaluation - 2026-11-30

## DuckDuckGo HTML: parked

User-run https://html.duckduckgo.com/robots.txt returned User-agent:* / Allow:/.
The root domain's /html and /lite disallow rules do not apply automatically to
this subdomain. Robots access was established for that host at the observed time.

The transparent public probe then returned:

```text
HTTP status: 202
Characters received: 15146
Probe outcome: challenge detected. Not an empty search. No bypass attempted.
```

Saved HTML inspection confirmed challenge-form and anomaly.js, zero result__a
anchors, and bot/selection challenge text. No challenge tokens/raw body are copied
here. HTTP 202 alone is not the classification rule; challenge markup confirms it.

Do not ship an adapter that calls this successful no_candidates, or one whose
only success evidence is synthetic HTML. No CAPTCHA bypass, stealth browser,
proxy rotation or hidden-endpoint fallback attempted. One query does not prove
permanent unavailability across every runtime. Revisit after repeatable ordinary
access or a supported integration becomes available.

The agent's direct HTML/Wikipedia probes could not resolve those hosts. These
environment failures are separate from the User's actual DuckDuckGo challenge.

## Wikipedia: next approved adapter

The User chose trusted publisher URLs linked from matching Wikipedia pages,
keeping Wikipedia outside the Evidence trust list. Official Search, Info and
Extlinks APIs document this no-key route; Extlinks returns all outbound links,
not citations alone. The implementation is offline-tested separately from live
compatibility, coverage and real publisher access. See WIKIPEDIA_DISCOVERY.md
and its dated validation record. No new provider account or paid action.

## NewsAPI: limited existing live proof

The saved Moon Claim search returned status=ok/outcome=no_candidates in 5.88s.
That verifies its empty-result route, not useful Candidate Page recall. No fresh
native full-suite output or successful useful Candidate Page result for recent
news has been supplied. Do not turn historical passing tests into new proof.
