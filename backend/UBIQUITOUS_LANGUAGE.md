# Ubiquitous Language — Fact Checker (Backend)

Status: **v3.4** (2026-12-17). Split from the single v1 file and rebuilt from the 6-stage architecture ("factcheck architecture_v1.drawio"). This file holds the **pipeline terms**. Screen terms live in the frontend file.

- **Shared terms** (first section) are word-for-word identical in both files. Change one, change both.
- Terms marked *(open)* are not decided yet.
- Coding Agent: read both files before touching code. Update your own side when understanding changes. Never rename a term in code without updating this file.
- Backend work is active for the currently authorized Ticket. The six-stage design remains the guide; implemented stages must be distinguished from planned stages.

## Shared terms (identical in both files)

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Content** | Any text, post, article or link that enters the system to be checked, either submitted by a User or delivered by a Feed. | News, post, info, AI content |
| **Content Kind** | What sort of Content the User says they are giving: Claim or text, Article link, Social post, or Headline. A hint that helps the pipeline. It never changes a Verdict, and the pipeline still checks the Content itself. | Tab, Mode, Tool, Type |
| **Claim** | One single, checkable statement about the world, pulled out of Content. | Fact, news, statement, info |
| **Claim Record** | A saved Claim with its Source Sentence, its place and offsets in the Content, the sentence before it, its Sensitive Domain tag and its Search Queries. | Claim row, claim object |
| **Source Sentence** | The exact ORIGINAL span of the Content that a Claim was taken from (not the model's string). Code finds it in the Content and keeps its start and end offsets. | Quote (for a Claim), Proposal Span |
| **Source Sentence Check** | The one code check on a Claim: its Source Sentence must occur in the Content. A Claim that fails is a Removed Claim. | Claim Fence |
| **Removed Claim** | A Claim the model returned that code dropped because its Source Sentence was not found, or it was a duplicate, or it went over the limit. The User sees only a count. | Rejected claim, failed claim, skipped claim |
| **Skipped Statement** | An opinion, joke, plan or other statement the model marked as not checkable. The User sees only a count. | Removed Claim |
| **Search Queries** | Up to three short keyword queries the model writes for one Claim in the same call that writes the Claim. They are search words only, never a Claim rewrite and never Evidence. | Keywords, Search Plan, Search Anchors, phrases |
| **Article Cap** | The longest Article Text the Claim step accepts. | Text limit |
| **Content ID** | The durable identifier of one saved Content and its extracted Claim Records; never a Verification Report ID. | Report ID, article ID |
| **Source** | A site on the Trusted Source List that can give Evidence. | Blogs, news, website |
| **Trusted Source List** | The reviewed list of 13 Sources eligible to supply Evidence; membership alone does not establish truth or independence. | Whitelist, allowlist, source pool |
| **Discovery Page** | A background page used to find links to original Sources; its text is not Evidence. | Evidence page, proof |
| **Search Anchor** | A short exact span of a saved Claim used in a Search Query; never an added fact or Evidence. | Added keyword, proof |
| **Search Plan** | Up to two code-validated Search Queries proposed for one saved Claim; never a Claim rewrite or Evidence. | Research result, proof, Verdict |
| **Candidate Page** | A page URL the Fallback Provider returned, kept under the public-HTTPS rule (or, in legacy discovery endpoints, the Trusted Source policy); its text must be captured by our own page reader before it can become Evidence. | Evidence, proof, search snippet |
| **Evidence** | A Passage taken from a real web page, either a snippet the Search Provider returned or text our own page reader captured. It is kept with its link, its explicit page date or null, and its UTC retrieval time. It is never written by hand, never seeded, and never recalled from LLM memory. | Source (for the passage), proof |
| **Search Provider** | The outside service that returns web results and short snippets for a Search Query. Tavily today. It can be replaced. | Search engine, API |
| **Fallback Provider** | Google News RSS plus our own page reader (under the public-HTTPS rule and Safe Fetcher protections), used only when the Search Provider returns too little or fails. | Backup search |
| **Relevance Floor** | The lowest Search Provider score a result may have to be used. | Score cutoff, quality threshold |
| **Social Skip** | Results from social-media hosts are not used and are counted. | Social filter, social ban |
| **Copy Group** | Passages with identical text, a shared run of 100 or more characters, or the same page, merged so they count once. | Duplicate group |
| **Stance** | How one piece of Evidence relates to a Claim: supports, opposes, supports only part, or says nothing. | Side, direction, refutes, neutral |
| **Judge** | The LLM that gives each Passage one Stance and an exact quote, in one call per Claim. It never gives a Verdict. | Classifier, grader |
| **Quote Check** | The one code check on a Judge answer: its quote must occur in its Passage. A Passage that fails is a Removed Passage. | Code Fence |
| **Removed Passage** | A Passage whose Judge answer was missing, had an invalid Stance, a too-short quote, or a quote not found in the Passage. The User sees only a count. | Dropped result |
| **Evidence Check** | One check of one saved Claim: web search, passage selection, one Judge call, and the Verdict rules. The result lives on screen only. | Automatic Check, Source Comparison, retrieval |
| **Verdict** | The final label on a Claim, set by our code from the Stances. Four kinds: Supported, Refuted, Mixed, Not Enough Evidence. The User sees plain words, never these names. | Result, answer, fact-or-hype |
| **Confidence** | How sure we are about a Verdict, shown in words only: Very sure, Fairly sure, Not very sure. | Accuracy, certainty, sureness, percent, Low/Medium/High, "highly sure" |
| **Verification Report** | The result for one Content: its Claims, each with a Verdict, a Confidence and its proof. | Output, result page, analysis |
| **Warning Sign** | A pattern found by code (urgency, SHOUTING, a big number with no source, clickbait). It is not a Verdict. | Red flag, risk score, manipulation score |
| **Sensitive Domain** | A subject area (health, elections, money, safety) where a wrong Verdict can cause serious harm. | Sensitive area, risky topic |
| **Feed** | A stream of Articles delivered by Hacker News, Medium, Google News, NewsData.io or NewsAPI; it never supplies Evidence merely by delivering an Article. | News platform, RSS, API |
| **Article** | One item that arrives from a Feed. It is a kind of Content. | News, story, post |
| **Publisher** | The organisation that published an Article, kept separate from the Feed that delivered it. | Source, outlet, aggregator |
| **Triage** | An internal priority (High, Medium, Low) that sorts the editor queue. The User never sees it. | Risk score, severity |
| **Editor** | A person who reviews risky Claims. After they confirm or change one, the User sees "checked by a person". | Admin, moderator |
| **Could Not Finish** | A check that stopped. The User sees a plain reason and a Try again button. Never a Verdict. | Error, failed verdict |
| **Proposal Span** | An original exact model proposal with absolute text offsets, kind and proposed Sensitive Domain; provenance only, not a certified complete assertion. | Normalised fact, approved Claim |
| **Captured Page** | The cleaned text our own page reader took from a Candidate Page, with requested/final URLs, explicit publication date or null, and UTC fetch time; no truth or independence judgment. | Search snippet, generated Evidence |
| **Discovery Acknowledgement** | Explicit request-local acceptance of unresolved review warnings for discovery and retrieval; it changes no saved Claim and grants no approval for judging or a Verdict. | Review resolution, truth approval |
| **Source Comparison** | A request-local comparison of one saved Claim with quotes from one freshly captured eligible page, showing per-quote Stances and no Claim Verdict. | Truth result, Publisher verdict, report |

## The six stages (Verification Pipeline)

| Stage | Name | What it does |
| --- | --- | --- |
| 1 | **Content comes in and gets cleaned** | Takes pasted text, a link, or a Feed Article. Fetches, cleans, cuts into Chunks. |
| 2 | **Find the Claims** | The LLM proposes Claims. Code checks them. Opinions are skipped. |
| 3 | **Find the Evidence** | Discovers pages, then keeps the best 2 or 3 passages per Claim only from the Trusted Source List. |
| 4 | **Judge, then Code Fence** | The Judge gives a Stance and quote per passage. Code checks every answer. |
| 5 | **Verdict and report** | Code sets the Verdict and Confidence. The Verification Report is built. |
| 6 | **Human review and saved history** | Risky Claims go to an Editor. Everything is saved. |

## Stage 1: Content in and cleaned

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Claimant** | The person or account that made the Claim (for example an X user). | Source, author, poster |
| **Origin** | The first place the Claim appeared (for example one X post). | Source, origin source |
| **Ingestion** | The step that pulls new Articles from a Feed. | Fetching, scraping |
| **Safe Fetcher** | The code that opens a link: it checks the address, then every redirect, and refuses private addresses and unsafe links. Used for Content links and the Fallback Provider's Candidate Pages (public HTTPS only; its address and redirect protections are unchanged), as well as legacy capture endpoints. | Scraper, downloader, crawler |
| **Article Text** | The clean main text of a page: headline, writer, date and story, without ads, menus, cookie notices or "related stories". | Body, content, description |
| **Chunk** | One or two sentences holding one fact, with its place in the Content and the sentence before it. Cut by code, never by an LLM. | Paragraph, snippet, segment |

## Stage 2: Finding Claims

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Claim Extraction** | The step where the LLM proposes Claims from Chunks: one fact, one Claim. | Extract the info, parsing |
| **Claim Normalisation** | Rewriting a vague Claim so it can be checked (for example "she" becomes the person's name). | Cleaning, rephrasing |
| **Claim Fence** | Code that checks the rewrite: every name, number, date and "not" of the original sentence must still be in the Claim. If not, we keep the original words and send the Claim for review. | Claim validator |
| **Check-worthiness Filter** | The step that drops opinions, jokes and plans. They are counted as skipped. | Claim filter, relevance gate (a Pulse term) |
| **Seen Before** | An exact-match check that shows editors the old report of an identical Claim. An old Verdict is never reused before a fresh check. | Duplicate detection, cache hit |

## Stage 3: Finding Evidence

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Evidence Retrieval** | The stage that finds Evidence for one Claim, only from the Trusted Source List. | Search, crawling |
| **Search Query** | A provider expression built by code from a saved Claim, using deterministic words or validated exact-text anchors; at most two forms per request, with live usefulness under evaluation. | Evidence, LLM answer |
| **Query Planner** | The LLM step that proposes short Claim-text anchors for focused and broader searches; code checks grounding, retained roles and generic context, never truth or semantic entity identity. | Judge, autonomous researcher |
| **Wikidata Helper** | Adds extra names and spellings to a Search Query. Adds nothing when unsure. Never Evidence. *(try and compare)* | Knowledge source |
| **Lookalike Site** | A fake address that imitates a Source (for example `apnews.com.fake-site.com`). Thrown out. | Spoof, mirror |
| **Independent Source** | A Source whose Evidence is not a copy of another's. Ten copies of one wire story count as one. | Separate site, different outlet |
| **Passage** | A short stretch of page text that may become Evidence. Code keeps the best 2 or 3 per Claim, with link and date. Ranking compared against BM25. *(try and compare)* | Snippet |
| **Evidence Record** | One Passage kept as Evidence on the wire: tag, quote, Stance, link, host, site name, title, page date or null, retrieval time, provider, preferred flag, Copy Group id. | Evidence row |
| **No Proof Found** | The case with no passage. The answer is Not Enough Evidence, and the Judge is skipped. | Empty result |

## Stage 4: Judging and the Code Fence

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Question Build** | Making the same question every time: the Claim, the sentence before it, and the passages tagged [E1], [E2]. Page text is data, never orders. | Prompt engineering |
| **Code Fence** | Code that checks the Judge's reply: right form; the quote is inside the passage word for word; the [E] tag is real and the passage belongs to the stated link and an allowed Source; every Evidence has a passage, link and date; unknown Stances and ungrounded quotes are rejected; invalid pilot output is Could Not Finish, never manufactured says nothing; later Verdict consistency is checked separately. | Validator, guardrail, LLM check |
| **Details Check** | Looks for the Claim's names, numbers and dates in the passage. If the Judge ignored details that are there, the Claim is flagged "unclear" for an Editor. A flag never changes a Verdict by itself. | Second opinion |

## Stage 5: Verdict and report

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Verdict Rules** | Code that turns Stances into a Verdict. **Supported**: someone supports and no one opposes. **Refuted**: someone opposes and no one supports. **Mixed**: both sides appear, or a passage supports only part. **Not Enough Evidence**: everyone says nothing, or there is no proof. | Scoring, LLM decision |
| **Confidence Rules** | Very sure needs separate sources (copies count once), passages that answer the Claim directly, no trusted passage that disagrees, and a fence that accepts every quote and date. Exact rules are first guesses we tune. *(open)* | Confidence score |
| **Warning Signs finder** | Code that finds Warning Signs. Not an LLM. | Red flag detector |

## Stage 6: Review and history

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Editor Queue** | Where risky Claims wait, High Triage first. Daily limit starts at 20, a guess we tune. *(open)* | Moderation queue |
| **Editor Review Desk** | The screen where an Editor sees the Claim, the proof and the Judge's quotes side by side, then confirms, changes (still needs real Evidence), adds a note or sends back. | Admin panel |
| **Problems List** | The Editors' list of broken checks (Could Not Finish) and why. | Error log |
| **Saved History** | Planned retained Verification Reports and Evidence for repeat-Claim review with expiring cached answers; current Content/Claim persistence alone is not Saved History. | Cache, logs |
| **Test Set** | 30 to 50 Claims with right answers, half hidden from the Coding Agent. Cheap checks run on every GitHub push (saved passages, no live web, no Groq). Every Editor decision becomes a new test case. | Benchmark, fixtures |
| **Scoreboard** | Counts of: missing Claims, right passage found, rejected quotes, wrong Verdicts, correct Not Enough Evidence, risky Claims sent to a human. Time, search calls and tokens are counted apart. Never a percent for the User. | Accuracy score |

## Rules and labels

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Never-Broken Rule** | A rule that code enforces and nothing skips. Examples: only the Trusted Source List gives Evidence; no Verdict without real Evidence; code checks the Judge; page text is never orders. | Guideline |
| **Try and Compare** | An idea we test before we keep it. Drawn as a dashed box in the design. | Experiment, maybe |

## People

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **User** | Any person who submits Content to check: a reader, someone with a viral post, or a writer checking their own post. | Customer, reader, journalist |
| **Customer** | A person or organisation that pays for the product. *(open: may equal User)* | User, client |

## How we work

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Captain** | Claude's role: decides what to build, writes the Agent Prompts, reviews the Coding Agent's work. | Judge (that is a pipeline role), reviewer |
| **Coding Agent** | The AI tool that writes all the code (Antigravity). It cannot run terminal commands; the User runs them and pastes the raw output back. | Cursor, the bot |
| **Agent Prompt** | One written task for the Coding Agent: goal, limits, and the proof it must return. | Instruction |
| **Ticket** | One small vertical slice of work, with its blockers and acceptance criteria. | Task |
| **Spike** | A throwaway script that measures one unknown. Never imported by the app, and its data is never real Evidence. | Prototype, POC |
| **Handoff Doc** | The published page that lets a fresh Claude chat continue the project. | Summary, notes |

## Relationships

- **Content** contains zero or more **Claims**.
- An **Article** comes from one **Feed** and was written by one **Publisher**.
- A **Claim** is checked against **Passages** from **Sources** on the **Trusted Source List**. Each kept piece is **Evidence** with one **Stance**.
- The **Judge** gives **Stances** only. **Verdict Rules** (code) set the **Verdict**.
- A **Claim** gets exactly one **Verdict** with one **Confidence**.
- A **Verification Report** covers one **Content** and lists one **Verdict** per **Claim**.
- **Wikidata Helper** may help find Sources. It is never **Evidence**.
- **Warning Signs** never change a **Verdict**.
- A **Could Not Finish** check ends with no **Verdict**.

## Example dialogue

> **Dev:** "The **Judge** says a passage supports the **Claim**, but the quote is not in the passage. What now?"
> **Domain expert:** "The **Code Fence** rejects the pilot reply as Could Not Finish. Invalid output is never a says-nothing classification. The **Judge** only proposes."
> **Dev:** "Two **Passages** support it, but both are copies of one wire story."
> **Domain expert:** "They share a **Copy Group**, so they count as one **Independent Source**. That limits the **Confidence**."
> **Dev:** "Can the **Wikidata Helper** add a link as **Evidence**?"
> **Domain expert:** "Never. It only adds names to the **Search Query**. **Evidence** comes only from the **Trusted Source List**."
> **Dev:** "If Groq times out twice?"
> **Domain expert:** "**Could Not Finish**. The User sees a plain reason and Try again. No **Verdict**. Editors see it in the **Problems List**."

## Flagged ambiguities

- **"source"** was used for where a Claim came from and where Evidence comes from. Use **Claimant** and **Origin** for the first, **Source** for the second.
- **"news"** was used for Content, Claim and Evidence. Use the precise term each time.
- **"fact or hype"**: decided. Four Verdicts. Exaggerated goes to Mixed, wrong goes to Refuted, unproven goes to Not Enough Evidence.
- **"percent"** / **"factuality score"**: dropped. The User sees a Verdict plus a Confidence in words. No number.
- **"AI content"**: the product checks **Claims**, not who wrote the text. Say **Content**.
- **Judge** *(changed from v1)*: v1 said "never say LLM judge" and used Judge for Claude's role. The architecture now has **the Judge**: a Groq LLM step that only gives Stances and quotes. Code sets the Verdict. Claude's role is **Captain**.
- **Stance values** *(changed from v1)*: v1 had supports / refutes / neutral. Now: supports, opposes, supports only part, says nothing.
- **Confidence words** *(changed from v1)*: v1 had Low / Medium / High. Now: Very sure / Fairly sure / Not very sure.
- **Stance Model (DeBERTa)**: parked. Do not write it into code or docs until the User asks.
- **Main input path** *(resolved)*: two routes. The **Feed** (platform submits, automatic, User cannot control) and the **Check** (User submits text or a link). Pasted text skips the Safe Fetcher.
- **"validation" (Pulse) vs "verification"**: in Pulse, validation means data-quality gates. Here the fact work is the **Verification Pipeline**. Never name Fact Checker code "validation". Do not copy Pulse's `data_validation.py`.
- **Article (Pulse) vs Article (Fact Checker)**: Pulse's Article is a database row with a category. Ours is one item from a Feed. Same word, no shared code.
- **Publisher vs Source**: one organisation can be both. As a **Publisher** its Articles are checked. As a **Source** it gives Evidence about someone else's Claim. Always say which role.
- **Scripted verdicts (AI Studio prototype)**: that app showed Verdicts and "Evidence" that were hard-coded or written by an LLM with no search. That is not Evidence. Its screens and data shapes are reusable, its answers are not. Never ship a Verdict whose Evidence was not retrieved.
- **Google News** has two uses: a Feed and discovery for Evidence. Feed ingestion keeps the supplied Google News story URL and the Publisher from the RSS source element. It never substitutes a Publisher homepage or calls an RSS description Article Text or Evidence. Resolving the real story URL for full-text extraction remains open; Google News is not added to the Trusted Source List.
- **Self-published Sources**: `github.com` and `arxiv.org` are on the list, but anyone can publish there. A random README or preprint is weak Evidence. *(open: primary-source-only, or a lower Confidence cap)*
- **Hacker News is not news**: many items are blogs, opinions and "Show HN" launches. Many Articles will have no check-worthy Claim. That is normal, not a bug.
- **Repeat Claims**: only an exact match counts. A word-overlap hint may come later. *(try and compare)*

## Feed quantity and delivery

- Ingestion uses all enabled Feeds in parallel by default (`DEFAULT_FEED=all`). Feeds requiring a key are skipped without a request when their key is empty. An explicit Feed filter still selects one enabled provider.
- The default total is 60 Articles, capped at 100. Available Articles are interleaved and duplicate URLs count once; one healthy Feed can fill unused places. Quantity depends on provider availability.
- Hacker News preserves its ranking and scans past skipped stories and duplicate URLs, within `HN_MAX_LIMIT`.
- Medium uses Pulse's topic tags (artificial-intelligence, technology, data-science, programming, cloud-computing, law) plus cybersecurity. Topics are interleaved with bounded concurrent requests. RSS content supplies Cover Images.
- `extract_text=false` returns Feed Card metadata without fetching Article Text. Its extraction status is `not_requested`, never `fetch_failed`. Text extraction remains enabled by default for existing callers. Cache entries separate both request types. Articles remain Not checked yet.

## Feed configuration and availability

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Enabled Feed** | A Feed selected in backend configuration, which may also require a non-empty provider key before it can be called. | Trusted Source, evidence provider |
| **Feed Cooldown** | A temporary pause in requests to a Feed after its host reports a rate limit. | Failed Verdict, verification failure |

- Canonical request filters are `hackernews`, `medium`, `google_news`, `newsdata`, `newsapi` and `all`; the default remains a total of 60 Articles, capped at 100. Results interleave and duplicate URLs count once.
- Google News uses RSS without a key. NewsData.io and NewsAPI require `NEWSDATA_API_KEY` and `NEWSAPI_API_KEY`, respectively. Secrets are stored as masked settings and never returned in Articles.
- New providers reuse Pulse request and mapping patterns while preserving Fact Checker's Feed/Publisher distinction. New metadata carries stable IDs, nullable dates and HTTPS Cover Images; missing data is not invented.
- One provider's error does not stop healthy Feeds. Rate-limit cooldowns persist through the process's cached Ingestion Service; they reset when the backend restarts. The existing response cache avoids repeated calls within its TTL.
- Each new provider makes at most one provider request per uncached Feed call; cursor pagination is not automatic. Query, language, region and supported page sizes are configurable.

## Submitted Article links: extraction slice

- A User may submit an Article link to `POST /api/content/extract`. This returns
  cleaned Article Text, its actual word count, and the final public URL.
- A Content link is not restricted to the Trusted Source List. Fetching it never
  makes it Evidence and never creates a Claim, Verdict, Confidence or report.
- The Safe Fetcher validates each address and redirect, refuses non-public
  destinations, pins the checked public IP, preserves TLS verification, and
  bounds redirects, download size, total time and concurrent extraction.
- Cleaning uses code and Trafilatura, not an LLM. It preserves wording, numbers,
  dates and negation. Submitted-link parsing includes tables and excludes comments.
- Oversized downloads and overlong Article Text are explicit failures; no partial
  article is silently treated as complete.
- This slice does not include Chunks, structured author/date/image metadata, or
  Check Page wiring. Those remain separate work. Existing Feed parsing remains
  compatible. Implementation is complete; all 148 backend tests passed on
  2026-11-28. A live publisher smoke test remains to be recorded.

- A response timeout does not free capacity while its DNS or parsing work is still
  running. Expired DNS work never starts a new HTTP fetch; capacity becomes
  available when the worker actually finishes.
- Application extraction logs omit full URLs and exception messages. HTTPX INFO
  request logging is disabled to keep private query values out of backend logs.

## Supplied Article Text: Claim Extraction slice

- `POST /api/claims/extract` consumes already extracted text, without fetching a
  link. Python creates sentence-sized Chunks and source locations; Groq proposes
  Claims and classifications; the Claim Fence validates all proposals.
- Claim Records keep exact source wording, the full original sentence, previous
  sentence, zero-based place in Content, and half-open Unicode code-point
  offsets. IDs are request-local with storage disabled; committed local/dev
  storage returns durable Claim IDs and a Content ID, never report IDs.
- Claim Normalisation is conservative in this slice: changed wording is rejected
  and the original wording is flagged for review. Exact clause splits retain
  full context and a review flag. Lost known polarity/condition cues or arbitrary
  clipping restore the whole sentence. This is not semantic entailment checking.
- Opinions, jokes, plans and other clearly non-checkable statements are returned
  separately with reasons. Uncertain proposals and unclassified source words are
  preserved for review. A failed provider call is Could Not Finish, never a
  successful empty Claims list. An opinion-only input can legitimately succeed
  with no Claims.
- Sensitive Domain tags and check-worthiness are model proposals, not complete
  risk detection or proof. No Evidence, Verdict, Confidence, Verification Report
  or full Saved History is produced. See `CLAIM_EXTRACTION.md` for contract and limits.

## Claim persistence boundary — 2026-11-29

Local/dev storage is an opt-in backend capability using dedicated Fact Checker
tables in the existing Pulse Appwrite database. Successful saved extraction
commits exact Content, Claim Records and skipped statements together. Claims
remain unverified; review flags are preserved. A Content ID is not a report ID.
The existing stateless mode remains available with storage disabled. No
Evidence Retrieval, Verdict, frontend integration or full Saved History is
delivered by this storage slice. See backend/CLAIM_STORAGE.md for setup and
bounds. The native user suite and one-Claim Appwrite save/read/restart/retry
smoke passed on 2026-11-29; the backend validation record preserves the proof.
This confirms local/dev Claim persistence, not truth or a Verification Report.

## Candidate Page search boundary - 2026-11-29

The opt-in local/dev backend can search a saved Claim with NewsAPI. Results
are Candidate Pages, never Evidence or Verification Reports. Claims needing
review remain flagged and search pauses. A successful empty bounded search
does not establish No Proof Found. Page capture, passages and frontend
integration remain pending. See backend/EVIDENCE_SEARCH.md.

## Wikipedia discovery boundary - 2026-11-30

Wikipedia is a background Discovery Page provider, not an Evidence Source.
Its official API can find matching pages and outbound URLs. Only original
URLs on the Trusted Sources (eight originally, expanded to 10 on 2026-11-30 and
13 on 2026-12-16) become Candidate Pages; outward links
are not all citations. Unknown publisher titles stay null. Discovery Page
identity/title/URL is kept separately. No page capture or second Claim
Extraction pass is delivered. DuckDuckGo HTML is parked after a real bot
challenge; it is never treated as successful empty discovery.


## Claim-reference warning boundary - 2026-12-01

New Claim Extraction also checks the exact personal-reference cues `my`, `him`,
`them`, `hers` and `theirs`. A match adds `unresolved_reference`; wording and
context stay exact. This lexical warning is not a truth judgment or certified
coreference resolution. Unflagged text is not guaranteed self-contained.
Existing saved schema-1 Claim Records retain original flags on read/replay;
the search readiness gate is unchanged. Shared term definitions are unchanged.
(Superseded on 2026-12-16 by "Review flags narrowed - 2026-12-16" below.)

## Claim restoration warning meanings - 2026-12-01

For new Claim Records, `partial_sentence_context` describes a returned partial
source span; `context_restored` records expansion to the full original sentence.
`unclassified_text` describes words not classified by the original model
proposals, even if retained by restoration. These meanings do not certify
context sufficiency or remove review blocking. Historical schema-1 records keep
their original reasons on read/replay. Shared definitions remain unchanged.

Exact same-span merging retains an available non-null Sensitive Domain when
the previous tag was empty. Conflicting non-null tags remain a separate decision
before automated triage; no new priority or multi-tag representation is assumed.

## Approved retrieval boundary - 2026-12-01

Shared terminology above covers Proposal Spans, Captured Pages and request-local
Discovery Acknowledgement. Frontend integration remains pending. No Stances,
Verdicts, Confidence, reports, editor actions or history are delivered by these
backend contracts. Architecture stages and Source eligibility remain unchanged.

New successful extraction/storage uses schema 2 with exact original proposal
spans. Schema-1 reads and committed retries retain their historical shape and
warnings; no backfill. Classification fallback has an explicit empty span list.
The 409 gate remains the default. Explicit acknowledgement permits this request's
discovery/passages/retrieval and returns all saved warnings unchanged.

Capture uses approved HTTPS policy before every DNS/redirect, existing held
workers and bounds. Publication/canonical metadata are declarations, not proof;
canonical links are not followed. A measured interactive TOI poll DOM component
is pruned while reported poll prose/numbers remain.

Passages are exact one/two-sentence windows with cleaned-page offsets, at most
three overall. English lexical ranking is a baseline, not semantic entailment
or measured relevance. Copy Groups currently use only identical cleaned text or
identical final URLs; other copying and all independence remain unproven.
Known origin URLs and identical saved Content are excluded; unknown origin is
explicit. Retrieval captures up to three readable pages from at most five
attempts serially within 60 seconds (see the 2026-12-16 update below), retains
completed pages on partial failure and makes no Evidence database writes.
See EVIDENCE_RETRIEVAL.md and the dated validation record for current delivery
versus native/live verification status. Earlier pending notes are historical.

## Article Text component boundary - 2026-12-01

The author's separate biography component is excluded from Article Text; it is
distinct from an article byline or a reported first-person account. A measured
standalone related-link promotion is excluded while ordinary/reporting links
remain. This implements the existing Article Text meaning without changing any
shared definition. Fresh Captured Pages use the same boundary; saved Content
and historical Claims are not rewritten. Passage offsets refer to the actual
newly cleaned page, never a cached offset from a previous capture.

## Query Planner boundary update - 2026-12-02

The broader second Search Query may shorten its event/context anchor by dropping
only one of three trailing occurrence phrases; the identifying anchor remains
unchanged. These are exact grounded Search Anchors, never a Claim Normalisation.
Discovery Acknowledgement still does not approve judging. Shared definitions
are unchanged and must match the frontend glossary.


## Source-targeted discovery boundary - 2026-12-02

NewsData uses one executed broader Search Query across two approved-domain
groups. source_domains describes the requested Source filter, not an indexed
Source guarantee, Candidate Page, Evidence or independent corroboration. Existing
shared definitions are unchanged; discovery acknowledgement never permits judging.


## Discovery failure distinction - 2026-12-02

A failed Query Planner is separate from a provider failure. NewsData's safe
failure detail describes observed technical facts, never Evidence, Claim truth
or judging approval. Shared domain definitions are unchanged.


## Google discovery boundary - 2026-12-02

Google News is a discovery provider as well as an existing Feed; it is not added
to the Trusted Source List. A resolved Candidate Page has a real approved
publisher URL; its optional discovery_url records the Google page read. Publisher
homepage hints/headlines are not Evidence. Shared term definitions are unchanged.


## Numbered Search Anchor selection boundary — 2026-12-02

A Search Anchor retains its existing meaning: a short exact saved-Claim span.
Request-local phrase IDs let the Query Planner choose prevalidated spans without
inventing offsets. They are never durable Claim IDs or Evidence IDs. The Search
Plan remains code-validated discovery only. Shared definitions are unchanged.


## Google Search Plan cardinality — 2026-12-02

A Google Search Plan contains one broad Search Query, matching the existing
single RSS-query budget. Other providers may still propose up to two queries.
Exact Search Anchors, saved Claim Records, discovery acknowledgement and all
shared definitions retain their existing meanings. No judging approval is added.


## Local Stage 4 classification pilot - 2026-12-11

The approved pilot accepts one saved Claim only when needs_review=false. This
means no current warning, not certified truth/context sufficiency. Discovery
Acknowledgement remains discovery-only; the new classification request has no
review override. Saved Claims and Evidence are never edited by classification.

POST /api/evidence/classify receives saved Content/Claim IDs, one eligible URL
and optional known origin. The server recaptures that page, selects up to three
exact passages and uses at most one Judge call. Earlier displayed captures are
not reused as trusted caller data. Tags and results remain request-local.

Four pilot wire keys map directly to the existing four Stances: supports,
opposes, supports_only_part, says_nothing. Legacy report types remain unchanged.
Missing/unknown/duplicate tags, malformed output, invented/clipped quotes and
unsupported full-support detail cues cause whole-call technical failure. No
repair/retry/downgrade. Numeric/name/qualifier checks are conservative English
lexical cues, not semantic entailment; detail warnings remain explicit.
No passages skips Judge. Failure never creates a Verdict or successful empty
classification. No live Stance quality/independence claim, report, UI or history.


## Stage 4 rejection diagnostics - 2026-12-11

A fixed classification rejection rule and optional real request-local passage
tag describe technical failure only. They create no Stance, Verdict, review
resolution or source independence. Unknown model tags/private draft values are
never echoed. Existing saved Claim wording, warnings, Source/quote fences,
call budgets and shared definitions remain unchanged. The first observed rule
is not a semantic quality certificate or a diagnosis of earlier unobserved output.


## Bounded Claim Extraction - 2026-12-12

Claim Extraction may process smaller groups of complete Chunks under one finite
request budget. A group is scheduling only: it does not change a Claim, its
original location, proposal provenance or review notes. Code validates all
groups before one atomic save. A rate, size, deadline or invalid-reply failure
is Could Not Finish, never partial success, Evidence or a truth judgment.
Committed retries retain the same saved IDs and avoid new AI work. Shared
definitions and the six architecture stages remain unchanged.


## Claim request pacing correction - 2026-12-12

Scheduling includes the prompt and reply allowance before the next Claim request.
The byte-based estimate is not an exact tokenizer or a guarantee of available
account quota. User-approved waits are 180 seconds for model work and 280 seconds
in the browser. The four-call/token ceiling, Claim Fence, exact source context,
provenance, review flags and all-or-nothing save/replay keep their meanings.

## Focused source comparison - 2026-12-12

The live Check Page selects one saved Claim and focuses the view on its exact
text and Publisher cards. Change claim returns to the saved list; Back to sources
preserves the current comparison without a new request. Choosing another Claim
clears previous passages, labels and acknowledgement. Context and acquisition
details remain expandable. Source finding and explicit one-page comparison are
separate actions. Each accepted fresh quote has its own plain-language Stance,
never a Publisher/Claim Verdict or Confidence. Review-required Claims remain
blocked from comparison after discovery acknowledgement. Sample reports stay
separate. Current 180/280-second Claim pacing and retry identity are unchanged.


## Automatic selected-Claim checking - 2026-12-12

This supersedes the manual source-finding/comparison controls in the earlier
focused-view note. Choosing one warning-free saved Claim starts an Automatic
Check: one search, then up to three unique source URLs checked sequentially.
Progress is visible; no provider choice or per-source click is required normally.
Returning from Change claim makes no call. Advanced-option edits make no call;
Check again explicitly starts another bounded attempt after the previous ends.
A technical comparison failure stops later sources; valid earlier labels remain.
Empty search/fresh capture makes no manufactured label. Exact fresh quote/identity
fences, review flags, 180/280-second Claim timing and sample/live separation remain.
Flagged Claims still require discovery acknowledgement. Claims with a blocking review reason can never be judged; note-only reasons do not block. No whole-Claim Verdict, Confidence, report or new persistence.

| Term | Definition |
| --- | --- |
| **Automatic Check** | One bounded source search for one selected saved Claim, followed by up to three sequential source-page comparisons; no automatic retry or final Claim Verdict. |


## Review flags narrowed - 2026-12-16

- `unsupported_normalisation` is a note only: saved text is the original sentence, so it does not block the Judge.
- `unresolved_reference` flags only a standalone pronoun (`he`, `she`, `it`, `they`, `him`, `them`, `this`, `these`, `those`) with no proper-name candidate before it in the same quote; `his`, `her`, `its`, `their`, `my`, `hers`, `theirs` and `that` never flag by themselves. English lexical rule, not coreference resolution.
- Claims with a blocking review reason can never be judged; note-only reasons do not block.
- Old saved Claims keep old flags; re-extract to get new flags.


## Evidence retrieval skips unreadable pages - 2026-12-16

- `/api/evidence/retrieve` tries eligible candidates in order and stops when 3 pages are readable or after 5 attempts, within the existing 60-second total deadline (completed pages are kept on timeout).
- A failed page capture never stops the loop; the next eligible candidate is tried.
- `candidate_limit_reached` is true whenever eligible candidates remain untried.
- When no page is readable and none of the problem reasons is `retrieval_timeout`, `timeout`, or `busy`, `/retrieve` returns HTTP 200 with `status` `"ok"`, `outcome` `"no_usable_passages"`, `reason` `null`, `pages` `[]`, keeping `problems` and `excluded_pages`, and an honest message that does not call the Claim false.
- When no page is readable and any problem reason is `retrieval_timeout`, `timeout`, or `busy`, `/retrieve` still returns `could_not_finish` (504/503). Mixed readable and failing pages still return `"partial"` (200). `/passages` and `/classify` remain unchanged.
- Planner and Judge send `reasoning_effort` `"low"` on `gpt-oss` models.


## Google site scope and trusted list - 2026-12-16

- `GOOGLE_NEWS_SITE_SCOPE` defaults to `False` (safer option kept after Gate G2: scoped yielded 0 readable pages vs 1 unscoped across 4 saved Claims, with Claim `ae768af0` dropping from 1 to 0).
- When `GOOGLE_NEWS_SITE_SCOPE` is `True`, code appends `" (site:d1 OR site:d2 ...)"` built directly from `TRUSTED_SOURCES`; the Query Planner LLM never writes the `site:` clause.
- When the first Google News discovery query keeps 0 usable candidates, code makes one fallback Google call with double quotes removed (retaining the `site:` clause when enabled), with zero extra Groq calls, recorded as `queries[1]` and `diagnostics[1]` (`query_index: 1`). Maximum 2 Google discovery queries per request; no fallback when the first query keeps at least 1 candidate.
- Google wrapper link resolution cap increased from 3 to 5 (`GoogleProviderIssue.request_index` bounded `0..6`).
- Added `bbc.com`, `bbc.co.uk`, and `thehindu.com` after all three passed Gate G1 live `/api/evidence/passages` capture (`13` Trusted Sources total). NewsAPI and NewsData remain bounded to the original first 10 domains.


## Judge omission rule and Reuters skip - 2026-12-16

- Step 0 Gate B confirmed `[E3]` (`supports_only_part`) omitted `not` (along with `said`) and `[E2]` (`says_nothing`) omitted `said` and `would`. The Code Fence was right to reject; the Code Fence rules in `evidence_classification.py` remain unchanged.
- `FETCH_BLOCKED_DOMAINS` (`reuters.com`) skips Reuters and its subdomains in Google News discovery before they count toward the 5-link resolution cap (counted in `filtered_urls`), while `reuters.com` stays in `TRUSTED_SOURCES`.
- Step 3 scope A/B repeat on two G20 Claims (`051f3420`, `51ba2835`) yielded 3 readable pages unscoped (`1 + 2`) vs 0 scoped (`0 + 0`); `GOOGLE_NEWS_SITE_SCOPE` stays `False` (safer option kept).


## Separate evidence Groq key - 2026-12-16

- `GROQ_EVIDENCE_API_KEY` is an optional secret setting (same `SecretStr` style as `GROQ_API_KEY`, defaulting to empty/unset) for splitting Groq quota between Claim Extraction and Evidence steps.
- One shared helper (`evidence_groq_key`) resolves and strips the key for both the Search Planner and the Judge with no duplicate logic.
- The Search Planner and the Judge use `GROQ_EVIDENCE_API_KEY` whenever it is set and non-blank, returning the existing `planner_not_configured` / `judge_not_configured` (HTTP 503) errors when no key is available.
- Claim Extraction always uses `GROQ_API_KEY` only and never reads `GROQ_EVIDENCE_API_KEY`.
- Key values never appear in logs, responses, diagnostics, exception text, or test output.
- If `GROQ_EVIDENCE_API_KEY` is unset or blank, the Search Planner and the Judge fall back to `GROQ_API_KEY` so existing setups continue working unchanged.
