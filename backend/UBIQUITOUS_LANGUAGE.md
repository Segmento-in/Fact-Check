# Ubiquitous Language — Fact Checker (Backend)

Status: **v3.5** (2026-12-22). Split from the single v1 file and updated to the post-T5e glossary and simplified pipeline (the spec and amendments supersede outdated details in `factcheck architecture_v1.drawio`). This file holds the **pipeline terms**. Screen terms live in the frontend file.

- **Shared terms** (first section) are word-for-word identical in both files. Change one, change both.
- Terms marked *(open)* are not decided yet.
- Coding Agent: read both files before touching code. Update your own side when understanding changes. Never rename a term in code without updating this file.
- Backend work is active for the currently authorized Ticket. The six-stage design remains the guide; implemented stages must be distinguished from planned stages.

## Shared terms (identical in both files)

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Content** | The article (or text) the User gave, saved with its Claims. | Document, input |
| **Article Text** | The cleaned text taken from the article link. | Body, page text |
| **Article Cap** | The longest Article Text, 8,500 characters, that the Claim step accepts. | Length limit, threshold |
| **Content Kind** | What sort of Content the User says they are giving: Claim or text, Article link, or Social post. A hint that helps the pipeline. It never changes a Verdict, and the pipeline still checks the Content itself. | Tab, Mode, Tool, Type |
| **Claim** | One checkable statement, rewritten as one sentence that makes sense alone. | Fact, assertion, proposal |
| **Claim Rewrite** | The model writes a Claim with names instead of pronouns while the Source Sentence stays beside it. | Normalisation |
| **Claim Record** | A saved Claim with its Source Sentence, offsets, place, sentence before, Sensitive Domain and Search Queries. | Claim row |
| **Source Sentence** | The exact span of the Article Text a Claim came from; always the original article text, never the model's string. | Quote (for a Claim), Proposal Span |
| **Source Sentence Check** | The one code check on a Claim: its Source Sentence must occur in the Article Text (after the Fold). | Claim Fence |
| **Fold** | The only tolerated rewrite when matching: U+2010 and U+2011 become "-", space-like characters become one plain space. | Normalisation, fuzzy match |
| **Removed Claim** | A Claim the model returned that code dropped (Source Sentence not found, duplicate, over the limit, invalid item); shown only as a count. | Rejected claim, failed claim |
| **Skipped Statement** | An opinion, joke, plan or other statement that cannot be checked; shown only as a count. | Removed Claim |
| **Sensitive Domain** | A tag on a Claim: health, elections, money, safety, or none. | Category, topic |
| **Search Queries** | Up to three short keyword queries the model writes with each Claim; search words only, never Evidence. | Keywords, Search Plan, anchors |
| **Content ID** | The durable identifier of one saved Content and its extracted Claim Records; never a Verification Report ID. | Report ID, article ID |
| **Source** | A web site that supplies a Passage. | Publisher, domain |
| **Preferred Source List** | The reviewed list of 13 Sources whose Passages rank first; it never excludes any other Source. | Trusted Source List, whitelist |
| **Search Provider** | The outside service that returns web results and snippets for a Search Query (Tavily today; replaceable). | Search engine |
| **Fallback Provider** | Google News RSS plus our own page reader, used only when the Search Provider fails or returns too little. | Backup search |
| **Social Skip** | Results from social-media sites are not used and are counted. | Blocklist |
| **Relevance Floor** | The lowest Search Provider score (0.3) a result may have to be used. | Cut-off |
| **Copy Group** | Passages that are identical, share a run of 100 or more characters, or come from the same page, merged so they count once. | Duplicate group |
| **Evidence** | A Passage from a real web page with its link, page date or null, and UTC retrieval time; never from model memory. | Proof (in code), source |
| **Independent Source** | A Source host counted once, however many Passages or copies it supplies. | Independent publisher |
| **Evidence Check** | One check of one saved Claim: search, selection, one Judge call and the Verdict rules; the result lives on screen only. | Retrieval, Automatic Check |
| **Judge** | The model that gives each Passage one Stance and an exact quote in one call per Claim; it never gives a Verdict. | Classifier, grader |
| **Stance** | A Passage's relation to the Claim: supports, opposes, supports only part, or says nothing. | Label, classification |
| **Quote Check** | The one code check on a Judge answer: its quote must occur in its Passage. | Code Fence |
| **Removed Passage** | A Passage whose Judge answer was missing, invalid, too short, or not found in the Passage; shown only as a count. | Dropped result |
| **Verdict** | The final tag, decided by code from the Stances: Verified with evidence (for Text Check, needs two or more different Sources that support and none that oppose), Evidence says this is false (needs two or more different Sources that oppose), Evidence shows only part of this is true, Not enough evidence yet. | Score, classification |
| **Confidence** | Very sure, Fairly sure or Not very sure, from site counts; never a number. | Percent, probability |
| **Verification Report** | The result for one Content: its Claims, each with a Verdict, a Confidence and its proof. | Output, result page, analysis |
| **Warning Sign** | A pattern found by code (urgency, SHOUTING, a big number with no source, clickbait). It is not a Verdict. | Red flag, risk score, manipulation score |
| **Feed** | The list of new articles the app brings in (Hacker News and others). | Timeline |
| **Feed Article** | One article on the Feed that the User can open in the Check Page. | Story |
| **Article** | One item that arrives from a Feed, distinct from submitted Content until opened on the Check Page. | News, story, post |
| **Publisher** | The organisation that published an Article, kept separate from the Feed that delivered it. | Source, outlet, aggregator |
| **Triage** | An internal priority (High, Medium, Low) that sorts the editor queue. The User never sees it. | Risk score, severity |
| **Editor** | A person who reviews risky Claims. After they confirm or change one, the User sees "checked by a person". | Admin, moderator |
| **Could Not Finish** | A broken step: a plain reason and Try again, never a Verdict. | Error state |
| **Text Check** | The path that starts from Typed Text. | |
| **Link Check** | The path that starts from an article link. | |
| **Typed Text** | Text the User types or pastes. It is not Article Text in the UL sense, though code stores it in the same place. | |
| **Input Kind** | `link` or `typed`, saved with typed Content. | |
| **Unclear Statement** | A Skipped Statement with no name or thing to search for. | |
| **Follow-up Question** | A question about who, what, where or when that the text does not say. | |
| **Extra details** | The User's answers, joined under their text and saved with it. | |

## The six stages (Verification Pipeline)

| Stage | Name | What it does |
| --- | --- | --- |
| 1 | **Content comes in and gets cleaned** | Takes pasted text, a link, or a Feed Article. Fetches and cleans Article Text. |
| 2 | **Find the Claims** | One LLM call proposes Claims and Search Queries from the whole Article Text. Source Sentence Check verifies each Claim. Opinions are skipped. |
| 3 | **Find the Evidence** | Searches via Search Provider (and Fallback Provider if needed), then keeps up to six Passages per Claim with the Preferred Source List ranked first. |
| 4 | **Judge, then Quote Check** | One Judge call gives a Stance and exact quote per Passage. Quote Check verifies every quote. |
| 5 | **Verdict and report** | Code sets the Verdict and Confidence. The Verification Report is planned; live Evidence Check returns them on screen. |
| 6 | **Human review and saved history** | Claim Records are saved in Appwrite; Saved History and Editor Review Desk remain planned. |

## Stage 1: Content in and cleaned

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Claimant** | The person or account that made the Claim (for example an X user). | Source, author, poster |
| **Origin** | The first place the Claim appeared (for example one X post). | Source, origin source |
| **Ingestion** | The step that pulls new Articles from a Feed. | Fetching, scraping |
| **Safe Fetcher** | The code that opens a link only after checking the address, every redirect and the size; never edited by evidence tickets. | Downloader |

- **Safe Fetcher scope:** serves submitted Content links (`POST /api/content/extract`) and the Fallback Provider's Candidate Pages under the public-HTTPS rule; all address, redirect, size, and timeout protections remain unchanged.

## Stage 2: Finding Claims

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Claim Extraction** | The step where one LLM call proposes Claims and Search Queries from the whole Article Text: one fact, one Claim. | Extract the info, parsing |
| **Check-worthiness Filter** | The step that drops opinions, jokes and plans. They are counted as Skipped Statements. | Claim filter, relevance gate (a Pulse term) |
| **Seen Before** | An exact-match check that shows editors the old report of an identical Claim. An old Verdict is never reused before a fresh check. | Duplicate detection, cache hit |

- **Extraction and persistence bounds (`POST /api/claims/extract`):**
  - Accepts up to **Article Cap** (8,500 Unicode code points; over-cap returns `422 invalid_request`, Groq `413` returns `413 text_too_long_for_provider`) in one Groq call (prompt asks for at most 15 Claims and 5 non-claims; code keeps up to 99). Opinion-only text legitimately succeeds with `claims: []`; failed provider calls return **Could Not Finish**.
  - **Claim Records** store exact **Source Sentence**, half-open Unicode code-point offsets, zero-based `place_in_content`, `previous_sentence` (nullable), **Sensitive Domain** (unknown tags become `null`), and up to three cleaned **Search Queries**. Schema 3 omits historical schema-2 flag fields; reads accept schemas 1, 2, and 3 (historical flags stay readable without blocking).
  - Token-headroom pacing waits for bucket reset (byte estimate capped at the key's 8,000 TPM limit) and retries once on HTTP `429` (`Retry-After`) within the 180 s backend deadline, bounded to 5 concurrent requests per process (`503 busy`).
  - With `CLAIM_STORAGE_ENABLED=true`, Appwrite TablesDB (`fact_checker_content`, `fact_checker_claims`) commits Content, Claim Records (up to 99 Claims, 1 MiB, 10 s timeout), `skipped_statements`, `removed_claims_count`, and `removed_claims_by_reason` in one atomic transaction; stateless mode remains available when disabled. A **Content ID** (UUID v4 `Idempotency-Key`) replays exact text without new AI calls (`409 idempotency_conflict` on text mismatch) and is never a Verification Report ID.

## Stage 3: Finding Evidence

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Evidence Retrieval** | The stage that finds Evidence for one Claim across public web sites, ranking the Preferred Source List first. | Search, crawling |
| **Wikidata Helper** | Adds extra names and spellings to Search Queries. Adds nothing when unsure. Never Evidence. *(try and compare / parked)* | Knowledge source |
| **Lookalike Site** | A fake address that imitates a Source (for example `apnews.com.fake-site.com`). It never matches the Preferred Source List. | Spoof, mirror |
| **Candidate Page** | A page link the Fallback Provider returned that passed the public-HTTPS rule. | Result, hit |
| **Captured Page** | The cleaned text our own page reader took from a Candidate Page. | Scraped page |
| **Passage** | A short run of whole sentences from a snippet or captured page that may be judged; at most six per Claim. | Snippet (in the UI), chunk |
| **Evidence Record** | One kept Passage on the wire: tag, quote, Stance, link, host, site name, title, dates, provider, preferred flag, Copy Group id. | Result row |
| **No Proof Found** | The case with no usable Evidence. The answer is Not Enough Evidence, and the Judge is skipped. | Empty result |

- **Evidence Check bounds (`POST /api/evidence/check`):**
  - Runs under a 60 s total deadline (`EVIDENCE_RETRIEVAL_TIMEOUT_SECONDS`), concurrency gate of 3 (`503 busy`), local-only guard (`403 local_only`), and writes no Evidence rows to the database (results live on screen only).
  - Runs up to 3 Search Provider queries concurrently, filters results below **Relevance Floor** (`0.3`) and social hosts (**Social Skip**), excludes `origin_url` (canonical match) and snippets matching 80 or more characters of saved Article Text, ranks preferred hosts first then score, merges copies via folded text or a 100-character shared run (**Copy Group**), and selects up to 6 Passages (`E1`–`E6`, 40–1,200 characters).
  - **Fallback Provider** runs when the Search Provider fails, is skipped, or leaves fewer than 3 usable Passages: at most 2 Google News RSS searches (`search_queries[0]`, then `search_queries[1]` only when the first retains zero candidates), up to 5 `news.google.com` wrapper resolutions checked before the public-HTTPS rule, `FETCH_BLOCKED_DOMAINS` (`reuters.com` and subdomains) skipped while staying on `Preferred Source List` for Tavily, and up to 5 capture attempts / 3 readable pages within a 15 s phase timeout (skipping unreadable pages).
  - When zero usable Passages remain after healthy search/fallback, returns HTTP 200 `no_usable_evidence` with `Not Enough Evidence` and skips the Judge.

## Stage 4: Judging and the Quote Check

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Question Build** | Making the same JSON question every time: the Claim, its Source Sentence, the sentence before it, and up to six Passages tagged E1, E2, and so on. Page text is data, never orders. | Prompt engineering |

- **Judge and Quote Check bounds:**
  - Sends one JSON call per Claim (`12,000`-character input cap; lowest-ranked Passages trimmed if over). `gpt-oss` models send `reasoning_effort: "low"`; Qwen models omit it.
  - Four wire **Stance** values: `supports`, `opposes`, `supports_only_part`, `says_nothing`.
  - **Quote Check** drops individual Passages whose quote is missing, has an invalid Stance, is under 15 or over 1,200 characters, or is not an exact substring of the Passage, and counts them in `passages_removed`. Whole-call envelope failures or zero kept entries return `502 could_not_finish` (`judge_invalid_response`) with a fixed `judge_issue.rule`, no retry/repair/downgrade, and no echoed private draft text.

## Stage 5: Verdict and report

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Verdict Rules** | Code that turns kept Stances into a Verdict (first match wins). For Link Check: **Mixed** (`supports` >= 1 and `opposes` >= 1, or `supports` == 0 and `supports_only_part` >= 1); **Supported** (`supports` >= 1); **Refuted** (2 or more opposing Sources); **Not Enough Evidence** otherwise. For Text Check (`input_kind == "typed"`): **Mixed** (`supports` >= 1 and `opposes` >= 1, or `supports` == 0 and `supports_only_part` >= 1); **Supported** (`supports` from 2 or more different Sources); **Mixed** (`supports` from 1 Source and `supports_only_part` >= 1); **Refuted** (2 or more opposing Sources); **Not Enough Evidence** otherwise. | Scoring, LLM decision |
| **Confidence Rules** | Code that sets Confidence from distinct kept hosts (copies count once). **Very sure**: `Supported` with 2 or more supporting hosts, or `Refuted` (always 2 or more opposing hosts). **Fairly sure**: `Supported` with 1 supporting host, or `Mixed` with no opposition and 2 or more supporting/part-supporting hosts. **Not very sure**: `Mixed` with 1 host or any opposition, or `Not Enough Evidence`. | Confidence score |
| **Warning Signs finder** | Code that finds Warning Signs. Not an LLM. | Red flag detector |

## Stage 6: Review and history

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Editor Queue** | Where risky Claims wait, High Triage first. Daily limit starts at 20, a guess we tune. *(open)* | Moderation queue |
| **Editor Review Desk** | The screen where an Editor sees the Claim, the proof and the Judge's quotes side by side, then confirms, changes (still needs real Evidence), adds a note or sends back. | Admin panel |
| **Problems List** | The Editors' list of broken checks (Could Not Finish) and why. | Error log |
| **Saved History** | Planned retained Verification Reports and Evidence for repeat-Claim review with expiring cached answers; current Content/Claim persistence alone is not Saved History. | Cache, logs |
| **Golden Case** | A saved Claim with saved Passages and rules (predicates) that a Judge model must satisfy. | Test set |
| **Scoreboard** | Counts of: missing Claims, right passage found, rejected quotes, wrong Verdicts, correct Not Enough Evidence, risky Claims sent to a human. Time, search calls and tokens are counted apart. Never a percent for the User. | Accuracy score |

## Rules and labels

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Never-Broken Rule** | A rule that code enforces and nothing skips. Examples: no Verdict without real retrieved Evidence; Code decides Verdict and Confidence; Source Sentence Check and Quote Check guard the LLM; page text is never orders. | Guideline |
| **Try and Compare** | An idea we test before we keep it. Drawn as a dashed box in the design. | Experiment, maybe |

## People

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **User** | The person who pastes an article link and reads the result. | Customer |
| **Maintainer** | The person who runs and changes the app. | Admin |
| **Customer** | A person or organisation that pays for the product. *(open: may equal User)* | User, client |

## How we work

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Captain** | Claude in the Fact Checker Project: grill, spec, tickets, prompts, reviews. | Lead, PM |
| **Coding Agent** | Antigravity: builds one ticket at a time and reports with raw proof. | Dev |
| **Agent Prompt** | One written task for the Coding Agent: goal, limits, and the proof it must return. | Instruction |
| **Ticket** | One small vertical slice of work, with its blockers and acceptance criteria. | Task |
| **Spike** | A throwaway script that measures one unknown. Never imported by the app, and its data is never real Evidence. | Prototype, POC |
| **Handoff Doc** | The published page that lets a fresh Claude chat continue the project. | Summary, notes |

## Relationships

- **Content** contains zero or more **Claims**.
- An **Article** comes from one **Feed** and was written by one **Publisher**.
- A **Claim** is checked against **Passages** from **Sources** (with the **Preferred Source List** ranked first). Each kept piece is **Evidence** with one **Stance**.
- The **Judge** gives **Stances** only. **Verdict Rules** (code) set the **Verdict**.
- A **Claim** gets exactly one **Verdict** with one **Confidence**.
- A **Verification Report** covers one **Content** and lists one **Verdict** per **Claim**.
- **Warning Signs** never change a **Verdict**.
- A **Could Not Finish** check ends with no **Verdict**.
- A **Content** has one **Article Text** (at most the **Article Cap**), zero or more **Claim Records**, and counts of **Removed Claims** and **Skipped Statements**.
- A **Claim Record** has exactly one **Source Sentence** and one to three **Search Queries**.
- An **Evidence Check** reads one **Claim Record**, sends its **Search Queries** to the **Search Provider**, and may use the **Fallback Provider**.
- An **Evidence Check** produces zero to six **Evidence Records**, one **Verdict** and one **Confidence**, all decided by code from the **Stances**.
- A **Removed Claim**, a **Skipped Statement** and a **Removed Passage** are never shown as cards; only as counts.
- **Refuted** needs two or more different **Sources** that oppose; one opposing **Source** gives Not enough evidence yet.

## Example dialogue

> **User:** I pasted a long article and the page only says "We only accept shorter articles for now". Why?
> **Maintainer:** The **Article Text** is over the **Article Cap**. The Claim step reads the whole text in one call, so it must fit the limit.
> **User:** On another article I got 12 Claims and "1 Claim removed". What was removed?
> **Maintainer:** The model returned 13. One had a **Source Sentence** that is not in your article. The **Source Sentence Check** removed it and only counted it.
> **User:** One card says "disagrees", but the Verdict is "Not enough evidence yet". Why not "false"?
> **Maintainer:** Only one **Source** opposes. "Evidence says this is false" needs two different **Sources**. Copies of one story count once.

## Flagged ambiguities

- **"source"** was used for where a Claim came from and where Evidence comes from. Use **Claimant** and **Origin** for the first, **Source** for the second.
- **"news"** was used for Content, Claim and Evidence. Use the precise term each time.
- **"fact or hype"**: decided. Four Verdicts. Exaggerated goes to Mixed, wrong goes to Refuted, unproven goes to Not Enough Evidence.
- **"percent"** / **"factuality score"**: dropped. The User sees a Verdict plus a Confidence in words. No number.
- **"AI content"**: the product checks **Claims**, not who wrote the text. Say **Content**.
- **Judge** *(changed from v1)*: v1 said "never say LLM judge" and used Judge for Claude's role. The architecture now has **the Judge**: a Groq model step that only gives Stances and quotes. Code sets the Verdict. Claude's role is **Captain**.
- **Stance values** *(changed from v1)*: v1 had supports / refutes / neutral. Now: supports, opposes, supports only part, says nothing.
- **Confidence words** *(changed from v1)*: v1 had Low / Medium / High. Now: Very sure / Fairly sure / Not very sure.
- **Stance Model (DeBERTa)**: parked. Do not write it into code or docs until the User asks.
- **Main input path** *(resolved)*: two routes. The **Feed** (platform submits, automatic, User cannot control) and the **Check** (User submits text or a link). Pasted text skips the Safe Fetcher.
- **"validation" (Pulse) vs "verification"**: in Pulse, validation means data-quality gates. Here the fact work is the **Verification Pipeline**. Never name Fact Checker code "validation". Do not copy Pulse's `data_validation.py`.
- **Article (Pulse) vs Article (Fact Checker)**: Pulse's Article is a database row with a category. Ours is one item from a Feed. Same word, no shared code.
- **Publisher vs Source**: one organisation can be both. As a **Publisher** its Articles are checked. As a **Source** it gives Evidence about someone else's Claim. Always say which role.
- **Scripted verdicts (AI Studio prototype)**: that app showed Verdicts and "Evidence" that were hard-coded or written by an LLM with no search. That is not Evidence. Its screens and data shapes are reusable, its answers are not. Never ship a Verdict whose Evidence was not retrieved.
- **Google News** has two uses: a Feed and the **Fallback Provider** for Evidence; it is not on the **Preferred Source List**. Feed ingestion keeps the supplied Google News story URL and the Publisher from the RSS source element. It never substitutes a Publisher homepage or calls an RSS description Article Text or Evidence. Resolving the real story URL for full-text Feed extraction remains open.
- **Self-published Sources**: `github.com` and `arxiv.org` are on the **Preferred Source List**, but anyone can publish there. A random README or preprint is weak Evidence. *(open: primary-source-only, or a lower Confidence cap)*
- **Hacker News is not news**: many items are blogs, opinions and "Show HN" launches. Many Articles will have no check-worthy Claim. That is normal, not a bug.
- **Repeat Claims**: only an exact match counts (`Seen Before` remains planned). A word-overlap hint may come later. *(try and compare)*
- **"Trusted Source List" vs Preferred Source List**: "Trusted Source List" is now **Preferred Source List**. It ranks; it does not exclude. Never say "trusted" in code or on screen.
- **Source vs Passage**: **Source** means a web site that supplies a Passage. Do not use it for the **Passage** itself.
- **Removed vs skipped vs removed passage**: a **Removed Claim** failed the Source Sentence Check (or is a duplicate, over the limit, invalid); a **Skipped Statement** is not checkable; a **Removed Passage** failed the Quote Check.
- **"Retrieved" vs fetched**: "Retrieved" is not "fetched by us": Evidence may come from the Search Provider's snippet; its time is the retrieval time.
- **Claim Fence and Code Fence**: "Claim Fence" and "Code Fence" are retired. The two checks are the **Source Sentence Check** and the **Quote Check**.
- **Source Sentence**: "Source Sentence" is the ORIGINAL article text, not the model's string; the model's string is only used to find it.
- **"Proof" vs Evidence**: "Proof" is a UI word (Proof Card, Proof Group). In code and prose say **Evidence** for the Passage and **Stance** for its relation to the Claim.
- **Refuted**: "Refuted" (wire) and "Evidence says this is false" (screen) are the same Verdict. It needs two Sources (C-31).
- **No provider names on screen**: never write Tavily, Groq, Google News or Judge in user-visible text.
- **Retired terms (do not use)** and their replacements:
  - **Trusted Source List** -> **Preferred Source List**
  - **Search Anchor**, **Search Plan**, **Query Planner** -> **Search Queries** (written inside the Claim Extraction call)
  - **Proposal Span** -> **Source Sentence**
  - **Claim Fence** -> **Source Sentence Check**
  - **Code Fence** -> **Quote Check**
  - **Details Check** -> retired (no replacement; Judge prompt carries quote-context instruction)
  - **Discovery Page** -> retired (no replacement)
  - **Discovery Acknowledgement** -> retired (no review gate)
  - **Source Comparison**, **Automatic Check**, **Focused Results View** -> **Evidence Check**
  - **Review Flag** and all flag names (`needs_review`, `unsupported_normalisation`, `unresolved_reference`, `partial_sentence_context`, `context_restored`, `unclassified_text`, `negation_or_condition_omitted`, `subject_or_object_omitted`) -> retired for schema 3 (old schema 1 and 2 records retain historical flags unread by checks)
  - **Publisher Card** -> **Proof Card**
  - **Comparison Label** -> **Stance** sentence on a **Proof Card**
  - **Advanced Options** -> retired (removed from the live Check Page)
  - **Chunk** -> retired (Claim Extraction reads the whole Article Text in one call)

## Feed quantity and delivery

- Ingestion uses all enabled Feeds in parallel by default (`DEFAULT_FEED=all`). Feeds requiring a key are skipped without a request when their key is empty. An explicit Feed filter still selects one enabled provider.
- The default total is 60 Articles, capped at 100. Available Articles are interleaved and duplicate URLs count once; one healthy Feed can fill unused places. Quantity depends on provider availability.
- Hacker News preserves its ranking and scans past skipped stories and duplicate URLs, within `HN_MAX_LIMIT`.
- Medium uses Pulse's topic tags (artificial-intelligence, technology, data-science, programming, cloud-computing, law) plus cybersecurity. Topics are interleaved with bounded concurrent requests. RSS content supplies Cover Images.
- `extract_text=false` returns Feed Card metadata without fetching Article Text. Its extraction status is `not_requested`, never `fetch_failed`. Text extraction remains enabled by default for existing callers. Cache entries separate both request types. Articles remain Not checked yet.

## Feed configuration and availability

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Enabled Feed** | A Feed selected in backend configuration, which may also require a non-empty provider key before it can be called. | Evidence provider |
| **Feed Cooldown** | A temporary pause in requests to a Feed after its host reports a rate limit. | Failed Verdict, verification failure |

- Canonical request filters are `hackernews`, `medium`, `google_news`, `newsdata`, `newsapi` and `all`; the default remains a total of 60 Articles, capped at 100. Results interleave and duplicate URLs count once.
- Google News uses RSS without a key. NewsData.io and NewsAPI require `NEWSDATA_API_KEY` and `NEWSAPI_API_KEY`, respectively. Secrets are stored as masked settings and never returned in Articles.
- New providers reuse Pulse request and mapping patterns while preserving Fact Checker's Feed/Publisher distinction. New metadata carries stable IDs, nullable dates and HTTPS Cover Images; missing data is not invented.
- One provider's error does not stop healthy Feeds. Rate-limit cooldowns persist through the process's cached Ingestion Service; they reset when the backend restarts. The existing response cache avoids repeated calls within its TTL.
- Each new provider makes at most one provider request per uncached Feed call; cursor pagination is not automatic. Query, language, region and supported page sizes are configurable.

## Submitted Article links: extraction slice

- A User may submit an Article link to `POST /api/content/extract`. This returns cleaned Article Text, its actual word count, and the final public URL.
- A Content link can be any public HTTPS web page and is not restricted to the **Preferred Source List**. Fetching it never makes it Evidence and never creates a Claim, Verdict, Confidence or report.
- The Safe Fetcher validates each address and redirect, refuses non-public destinations, pins the checked public IP, preserves TLS verification, and bounds redirects, download size, total time and concurrent extraction.
- Cleaning uses code and Trafilatura, not an LLM. It preserves wording, numbers, dates and negation. Submitted-link parsing includes tables and excludes comments.
- Oversized downloads and overlong Article Text are explicit failures; no partial article is silently treated as complete.
- A response timeout does not free capacity while its DNS or parsing work is still running. Expired DNS work never starts a new HTTP fetch; capacity becomes available when the worker actually finishes.
- Application extraction logs omit full URLs and exception messages. HTTPX INFO request logging is disabled to keep private query values out of backend logs.

## Article Text component boundary - 2026-12-01

The author's separate biography component is excluded from Article Text; it is distinct from an article byline or a reported first-person account. A measured standalone related-link promotion is excluded while ordinary/reporting links remain. This implements the existing Article Text meaning without changing any shared definition. Fresh Captured Pages use the same boundary; saved Content and historical Claims are not rewritten. Passage offsets refer to the actual newly cleaned page, never a cached offset from a previous capture.

## Separate evidence Groq key - 2026-12-16

- `GROQ_EVIDENCE_API_KEY` is an optional secret setting (same `SecretStr` style as `GROQ_API_KEY`, defaulting to empty/unset) for splitting Groq quota between Claim Extraction and the Judge.
- One shared helper (`evidence_groq_key`) resolves and strips the key for the Judge with no duplicate logic.
- The Judge uses `GROQ_EVIDENCE_API_KEY` whenever it is set and non-blank, returning `judge_not_configured` (HTTP 503) when no key is available.
- Claim Extraction always uses `GROQ_API_KEY` only and never reads `GROQ_EVIDENCE_API_KEY`.
- Key values never appear in logs, responses, diagnostics, exception text, or test output.
- If `GROQ_EVIDENCE_API_KEY` is unset or blank, the Judge falls back to `GROQ_API_KEY` so existing setups continue working unchanged.

## Text Check extraction (Ticket T1) - 2026-12-28

- `POST /api/claims/extract` accepts optional `input_kind`: `"link"` (default) or `"typed"`.
- For `typed` only, after the saved-replay check and before quota or Groq calls, code enforces the 2,000-code-point cap (`413 typed_text_too_long`) and the NFKC Latin-letter English check (`422 not_english`), appends the `TYPED TEXT MODE` block with the separate typed reply schema allowing `unclear` (**Unclear Statement**), saves `input_kind: "typed"` inside `result_json` (no new database column), and returns `409 idempotency_conflict` when replayed with a different **Input Kind**. Link rows omit `input_kind` and reject `unclear`.

## Text Check Evidence Check (Ticket T2) - 2026-12-28

- `POST /api/evidence/check` reads `input_kind` from the saved Content (`saved.get("input_kind") == "typed"`), never from the check request.
- For typed Content only: passes empty origin text (`""`) to `clean_and_select_passages` and `run_google_fallback` so passages matching saved Typed Text are kept, drops non-English passages using `is_english_typed_text` before ranking and selection (for both Tavily and fallback passages), and applies the six-row typed Verdict table (`Supported` requires `supports` from 2 or more different Sources). Link Check behavior is unchanged.

## Follow-up Questions (Ticket F2) - 2026-12-29

- In `typed` mode only, the prompt and typed schema allow up to 3 **Follow-up Questions** (`{about, text}`) on `unclear` items and accept `questions` (including `null`) on every item kind; badly formed questions are ignored without dropping the item.
- `POST /api/claims/extract` returns `follow_up_questions` (`{text, required}`, `"who"` is always required, `"what"` is required only if the submitted text matches the whole word `it`, `It`, `something` or `Something`, or if there is no `"who"` question, `"where"` and `"when"` are optional, `who`/`what` come first, prepending `"Who or what is this about?"` if no `who`/`what` question survives, capped at 3) only for `typed` input with zero Claims and at least one **Unclear Statement**, saved in `result_json` for replay and omitted otherwise. Link Check prompt, schema, and validation remain unchanged.
