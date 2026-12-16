# Stage 3 Wikipedia discovery boundary - 2026-11-30

The six-stage working diagram and existing boundaries remain. This extension
adds an intermediate background discovery route; it does not complete Stage 3.

| Boundary | Implemented behavior |
| --- | --- |
| Saved Claim | Existing Content/Claim lookup, grounding, local access and review gate |
| Search | Select newsapi or wikipedia through the same stage endpoint |
| Wikipedia Discovery Pages | Background page identity/URL metadata only, never Evidence |
| Outbound links | Only original HTTPS URLs on the same eight-site policy become Candidate Pages |
| Provenance | Retain the matching Wikipedia page IDs/titles/URLs separately; unknown publisher title=null |
| Bounds/failure | Serial limited API calls; explicit failure; no incomplete success or fallback |

Wikipedia outbound links are not all citations, and a linked trusted page is
not proof of relevance, support, independence or accessibility. No new Claims
are extracted from Evidence pages. The original saved Claim stays the subject.

Next: safe publisher capture with URL/DNS/redirect/final-destination checks and
real text/date/provenance; then exact passages and Copy Groups. Later the Judge
proposes Stances/quotes, the Code Fence checks them, and code sets Verdicts.
No later-stage behavior is delivered here. Wikidata query augmentation remains
separate. Appwrite Claim persistence does not become full Saved History.

DuckDuckGo HTML is parked following the User's HTTP-202 bot challenge. No bypass
or pretend empty result. No new table, dependency, key, hosting or frontend work.
Offline verification is recorded separately from the pending live Wiki trial.
