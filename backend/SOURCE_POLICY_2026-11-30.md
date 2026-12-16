# Source eligibility decision - 2026-11-30

The User explicitly approved reviewing and adding The Times of India and
Hindustan Times for regional-news discovery. The list changes from eight to
TEN eligible Sources. Existing Sources remain unchanged. No arbitrary site,
parent-company domain or model-suggested URL becomes eligible automatically.

| Added publisher | Exact configured domain | Category |
| --- | --- | --- |
| The Times of India | timesofindia.indiatimes.com | News Reporting |
| Hindustan Times | hindustantimes.com | News Reporting |

Review evidence: public HTTPS publisher pages were found with matching story
text, publication metadata and TOI's named reporter. HT explicitly attributes
its reporting to TOI. This supports publisher identity and explains the
previous eligibility gap; it is not a factual verification of the family Claim,
a comprehensive credibility audit or proof of independent corroboration.

Public discovery references (not backend-fetched Evidence):

- https://timesofindia.indiatimes.com/city/meerut/you-needed-car-not-bahu-after-learning-brides-father-sold-ancestral-land-for-rs-40-lakh-grooms-demand-suv-get-toy-thar-instead/articleshow/136278678.cms
- https://www.hindustantimes.com/trending/grooms-family-demands-thar-as-dowry-bride-s-family-gives-them-toy-car-in-up-101796021981629.html

HTTPS/host/standard-port/page-path checks still apply. Approval of the TOI host
does not approve indiatimes.com or economictimes.indiatimes.com. Lookalikes and
plain HTTP remain rejected. NewsAPI receives the ten approved domains; broad
NewsData results are filtered locally, so outside sites remain ineligible.

Candidate URLs and counts are not Evidence or independence counts. An original
article cannot verify itself merely by reappearing in search. HT citing TOI must
not be treated as independent corroboration. Exact passages, attribution/date
capture and Copy Groups remain their own Stage 3 work; no new Copy Group
implementation is fabricated by this change. Later Judge/Code Fence/Verdict
decisions still require actual fetched Evidence and the existing architecture.

The working PDF's eight-site label is the earlier planning value. This approved
record and the two updated glossaries change that number to ten while preserving
all six stages. An editable diagram source was not found in the architecture
root; this change updates the architecture note rather than claiming to have
rewritten that PDF or its semantic graph.

## Addendum - 2026-12-16 (13 Trusted Sources)

Appended `bbc.com`, `bbc.co.uk`, and `thehindu.com` (all passed live static
capture under Gate G1), bringing the Trusted Source List to **13** domains.
Look-alike and plain-HTTP rejections remain unchanged. NewsAPI and NewsData
remain bounded to the original first 10 domains.
