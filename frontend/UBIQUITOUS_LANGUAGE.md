# Ubiquitous Language — Fact Checker (Frontend)

Status: **v3.7** (2026-12-17). Split from the single v1 file. This file holds the **screens and what the User sees**. Pipeline terms live in the backend file.

- **Shared terms** (first section) are word-for-word identical in both files. Change one, change both.
- Terms marked *(open)* are not decided yet.
- Coding Agent: read both files before touching code. Update your own side when understanding changes. Never rename a term in code without updating this file.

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

## Screens (routes)

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Content Kind Selector** | The group of four options above the Check Box where the User picks a Content Kind. Not tabs: every kind uses the same pipeline and shows the same Report. | Tabs, Tool picker |
| **Check Page** | The `/` screen: a Content Kind Selector, one box for text or a link, the "I wrote this" switch and one button. | Home, chatbot, analyzer |
| **Report Dashboard** | The `/report/[id]` screen that shows one Verification Report. Its own route, never shown below the Check Box. Try again re-loads the report. | Result page, results panel |
| **Live Feed Page** | The `/feed` screen: Articles the platform checks by itself. The User only reads and cannot control it. | News page, ticker |
| **Feed Card** | One Article on the Live Feed Page: a Cover Image or Cover Tile, a Feed Pill and date, a headline, a Feed Card State area pinned at the bottom, and a byline with Publisher and Feed Score when available. Cards in a row have equal height. | Article tile, news card |
| **Feed Score** | The Feed's own popularity number for an Article, shown only for a Feed that has one. It says nothing about truth. | Score (alone), truth score, rank |
| **Cover Image** | The decorative image at the top of a Feed Card. Live image links use HTTPS only. It is never Evidence. | Thumbnail, proof image |
| **Cover Tile** | The icon-only replacement for a missing or broken Cover Image. It has no text and is hidden from assistive technology. | Placeholder image |
| **Feed Pill** | The pill on a Feed Card that shows the Feed name. It is not the Publisher and not a category. | Publisher badge, category tag |
| **Claim Tally** | On a Feed Card: how many Claims got each Verdict, shown as small Verdict Chips with counts. Never one Verdict for the whole Article. | Article verdict, overall verdict, score |
| **Check Box** | The one input on the Check Page. It takes pasted text or a link, as the Content Kind says. | Chat box, textarea, search bar |
| **"I wrote this" Switch** | Tells the app the User wrote the Content, so the Report adds a Fix List. | Author mode |
| **Locked Kind** | A Content Kind shown in the Content Kind Selector but not usable yet: greyed, with a lock icon and the words "Coming soon". It never submits and never changes the Check Box. | Disabled tab, greyed option, hidden mode |
| **Fix List** | In a Report on the User's own writing: the places where the writing disagrees with Evidence. | Corrections, suggestions |

## Report parts

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Count Tiles** | The top row of the Report Dashboard: the number of Claims per Verdict, plus skipped. | Stats, metrics, KPIs |
| **Claim List** | The left column: one row per Claim with its Verdict Chip. | Claims table, fact check points |
| **Selected Claim** | The Claim open in the centre column, with its Verdict Chip, Confidence Line and Proof Cards. | Active claim |
| **Verdict Chip** | A small label showing one Verdict as an icon plus words, shown on the Report Dashboard and the live Check Page under the picked Claim. Never colour alone. | Badge, tag, status pill |
| **Confidence Line** | The words Very sure / Fairly sure / Not very sure shown beside a Verdict Chip on the Report Dashboard and the live Check Page. | Confidence bar, sureness tag, percent |
| **Proof Card** | One Passage on screen: site name, exact quote, link, page date or missing-date label, retrieval date, and its Stance sentence. | Evidence card, source card, snippet |
| **Proof Groups** | The two groups of Proof Cards: Supports (supports and supports only part) and Challenges (opposes). Says-nothing Passages are only a count. | Pros and cons, credibility factors |
| **Next Steps** | The "what to do next" text in a Report. | Recommendation |
| **How We Checked** | One line saying how the check was done. | Methodology, analysis |
| **Checked by a Person** | A label shown after an Editor confirms or changes a Claim. | Verified by human, moderated |
| **Skipped Claims** | Opinions, jokes and plans the filter dropped, shown only as a count. | Ignored, filtered out |
| **Removed Count** | The plain line that says how many Claims, Passages, or social-media posts were removed or skipped. | Error count |

## Screen states

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Loading Skeleton** | Grey shapes in the final layout's shape, shown while a check or the Feed loads. | Spinner |
| **Empty State** | A screen with nothing yet, with a clear next action. | Blank page, no data |
| **Could-Not-Finish Screen** | The screen for a Could Not Finish: a plain reason and a Try again button. | Error page |
| **Feed Card State** | What a Feed Card says about its check: Not checked yet, Checking, a Claim Tally, No checkable claims, or Could Not Finish. A Feed Card State other than a Claim Tally uses a neutral label, never a Verdict Chip. | Status |

## What the User sees for each Verdict

| Verdict (internal name) | Label shown to the User | Colour | Icon (lucide-react) |
| --- | --- | --- | --- |
| **Supported** | Verified with evidence | Green (added to the palette) | CircleCheck |
| **Refuted** | Evidence says this is false | Ruby `#ea2261` | CircleX |
| **Mixed** | Evidence shows only part of this is true | Lemon `#9b6829` | TriangleAlert |
| **Not Enough Evidence** | Not enough evidence yet | Ink-mute grey `#64748d` | CircleHelp |

Rules: say "false", never "fake". Colour is never the only signal: always icon plus words. Verdict colours are used only on Verdict Chips.

## Data in the UI

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Sample Data** | Hand-made reports and Feed Articles used while the backend is aside. Marked as sample in code, never presented as real Evidence. | Mock, fake, seeded evidence |
| **Data Source** | The one seam through which screens get Reports and Feed Articles: Sample Data now, the real API later. A single setting picks Sample Data (default) or live. No button on screen and no silent fallback. Live mode now works for the Feed (connecting to the backend Articles endpoint). Submit and Report in live mode remain pending the backend Verification Pipeline. | API layer, service |

## Look

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Palette** | The light colours of the Stripi-style design file: indigo `#533afd`, navy ink `#0d253d`, white and soft grey canvas, hairline `#e3e8ee`. | Theme, colour scheme |
| **Mesh** | The soft pastel gradient behind the Check Box. Used on the Check Page only. | Hero gradient, background |

## How we work

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Captain** | Claude's role: decides what to build, writes the Agent Prompts, reviews the Coding Agent's work. | Judge (that is a pipeline role), reviewer |
| **Coding Agent** | The AI tool that writes all the code (Antigravity). It cannot run terminal commands; the User runs them and pastes the raw output back. | Cursor, the bot |
| **Agent Prompt** | One written task for the Coding Agent: goal, limits, and the proof it must return. | Instruction |
| **Ticket** | One small vertical slice of work, with its blockers and acceptance criteria. | Task |

## Relationships

- The app has two routes for getting Content in: the **Check Page** (the User submits) and the **Live Feed Page** (the platform submits).
- The Check Page sends a Content Kind with the Content. The Content Kind is a hint, never a Verdict.
- A **Report Dashboard** shows exactly one **Verification Report**.
- A **Verification Report** lists one **Verdict** per **Claim**, never one per Article.
- A **Claim** shows one **Verdict Chip**, one **Confidence Line** and zero or more **Proof Cards**, in two **Proof Groups**.
- A **Feed Card** opens the same **Report Dashboard** that the Check Page opens.
- A **Feed Card** shows a **Claim Tally**, never one **Verdict** for the **Article**.
- **Warning Signs** are shown beside a Report. They never change a **Verdict**.
- **Triage** is never shown to the User.

## Example dialogue

> **Dev:** "The User pastes a link on the **Check Page**. Where does the result appear?"
> **Domain expert:** "On the **Report Dashboard**, its own route. Never under the **Check Box**."
> **Dev:** "The article has three **Claims**. Which **Verdict Chip** do I show at the top?"
> **Domain expert:** "None. The **Count Tiles** show how many **Claims** got each **Verdict**, and the **Claim List** shows one **Verdict Chip** per **Claim**."
> **Dev:** "On a **Feed Card** I see 'Score 642'. Is that how true it is?"
> **Domain expert:** "No. That is the **Feed Score**, how popular the **Article** is. It says nothing about truth. Keep it away from the **Verdict Chip**."
> **Dev:** "And while the backend is aside?"
> **Domain expert:** "We read **Sample Data** through the **Data Source**. Every sample is marked, so nobody mistakes it for real **Evidence**."

## Flagged ambiguities

- Feed Pill is the Feed name, not the Publisher and not a category.
- **Locked Kind vs "disabled tab"**: say **Locked Kind**, never "disabled tab".

- **Content Kind Selector vs tabs**: the old "five tabs" idea is replaced by the Content Kind Selector with four kinds; AI Text Detector and Compare Stories stay dropped (opinions without Evidence).
- **"Article link" vs Article**: "Article link" is a Content Kind label for a link to a news page. The Content is not an Article (an Article is a Feed item).
- **"result page" / "results"**: use **Verification Report** for the content and **Report Dashboard** for the screen.
- **"Score"**: the Hacker News number on a Feed Card is the **Feed Score**. Never call it a truth score, never put it next to a Verdict as if related. The old prototype printed "Score 642 (Rank 0.006)" beside the Verdict; that confusion is why.
- **"sureness" / "highly sure"** (old prototype): use **Confidence** with Very sure / Fairly sure / Not very sure.
- **Metrics from the TruthLens inspiration** (percent confidence, manipulation 1/10, virality risk, severity, bias indicators, motive, target audience, logical fallacies, alternative perspectives): dropped. They are LLM opinions with no Evidence. **Warning Signs** found by code replace the useful part.
- **"fake"**: say "false". "Fake" claims someone lied on purpose; we only know a Claim is wrong.
- **"proof"**: allowed in words the User reads (Proof Card, "show the proof"). In code and data, say **Evidence**.
- **Feed vs Live Feed Page**: **Feed** is the stream (backend). **Live Feed Page** is the screen.
- **Judge**: in v1 this meant Claude's role. Now **Judge** is the Groq LLM step. Claude's role is **Captain**.
- **Verdict on a Feed Card**: decided 2026-11-20. A Verdict belongs to a Claim, so a Feed Card shows a **Claim Tally**.
- **Claim Record** and **Content ID** are shared terms above. **Evidence Record / Copy Group** remain defined in the backend UL; the live passage view and per-quote **Source Comparison** are connected, while full **Verification Reports** (**Verdicts**, **Confidence** and live `/report/[id]`) remain pending.
- **Icon library** *(decided: `lucide-react`)*: one family only.
- **Publisher Card** *(retired)*: replaced by **Proof Card** inside **Proof Groups** (`Supports` and `Challenges`) with `site_name`.
- **Comparison Label** *(retired)*: replaced by the **Proof Card** Stance sentence alongside the **Verdict Chip** and **Confidence Line**.
- **Focused Results View** *(retired)*: replaced by the live **Evidence Check** result view under the selected **Claim**.
- **Advanced Options** *(retired)*: provider and query-strategy selector removed from the live **Check Page**.

## Live Feed quantity

- Live mode requests up to 60 Articles with `source=all` and `extract_text=false`, so all configured Feeds are requested even when the backend default selects one.
- Feed Cards retain the current Cover Image or Cover Tile, Feed Pill, Publisher, date, Feed Score and Feed Card State. An Article awaiting verification stays Not checked yet.
- The request timeout is 30 seconds. Sample Data stays at eight Articles; use `NEXT_PUBLIC_DATA_SOURCE=live` to load real Articles.

## Additional Feeds

- Google News, NewsData.io and NewsAPI use the same Feed Cards as Hacker News and Medium. `source` remains the Feed name; optional `publisher` holds the Publisher label. The frontend prefers that label and retains its existing domain fallback.
- Only Hacker News has a Feed Score. Publisher popularity, provider rankings, sentiment and API-generated summaries never become Verdicts, Confidence or Evidence.
- The frontend environment file contains public Data Source and API URL settings only. Provider credentials belong only in the backend environment file.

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

## Approved retrieval boundary - 2026-12-01

Shared terminology above covers Proposal Spans, Captured Pages and request-local
Discovery Acknowledgement. Frontend integration remains pending. No Stances,
Verdicts, Confidence, reports, editor actions or history are delivered by these
backend contracts. Architecture stages and Source eligibility remain unchanged.


## Live selected-Claim evidence view — 2026-12-02

In live mode the Check Page accepts an Article URL, displays saved Claims and
lets the User select exactly one Claim for explicit evidence finding. Original
sentence, preceding context, proposal text and review notes remain visible.
Discovery Acknowledgement is request-local and never clears warnings or approves
judging. A warning-free Claim is still unverified. Sensitive Domain alone does
not require acknowledgement.

The evidence finding result displays real captured passages, publisher links,
an explicit publication date or missing-date label, and fetch time. Partial,
empty and failed searches are distinct. It is separate from a Verification
Report; no Stance, Verdict, Confidence, report ID or independent-source tally is
created. Sample Data remains illustrative and separate from the live view.

New intended Claim Extraction gets a new UUID v4 request key. Deliberate retry
after an uncertain save keeps the exact text/key and does not fetch the Article
again. Source finding uses only returned saved Content/Claim IDs. Screen state
is in memory; stored Claims remain durable after a screen refresh, but a resume
screen is a separate Ticket. Shared definitions above remain unchanged.


## Local Stage 4 classification pilot - 2026-12-11

The approved pilot accepts one saved Claim only when needs_review=false. This
means no blocking review reason (a Claim can be needs_review=false and still carry
a note-only reason such as unsupported_normalisation), not certified truth/context
sufficiency. Discovery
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

## Focused source comparison - 2026-12-12 (superseded in T5)

Historical note: **Focused results view**, **Publisher card**, and **Comparison label** from this 2026-12-12 slice were retired in T5 and replaced by the live **Evidence Check** result view (**Verdict Chip**, **Confidence Line**, **Proof Groups**, and **Proof Cards**). **Advanced Options** was also retired.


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
Flagged Claims still require discovery acknowledgement. Claims with a blocking
review reason can never be judged; note-only reasons (unsupported_normalisation)
do not block. No whole-Claim Verdict, Confidence, report or new persistence.

| Term | Definition |
| --- | --- |
| **Automatic Check** | One bounded source search for one selected saved Claim, followed by up to three sequential source-page comparisons; no automatic retry or final Claim Verdict. |

## Live Check Page look - 2026-12-15

In live mode, the Check Page top block matches the Sample-mode Check Page layout: it shows the Content Kind Selector with Article link open and three Locked Kinds, the "I wrote this" Switch shown as locked, and the Mesh covering the top band only. There is no behaviour change, and Sample mode remains unchanged.


## Live evidence defaults, 13-Source cards and unreadable-page handling - 2026-12-16

- In live mode on the Check Page, **Automatic Check** defaults to `Google News (experimental)` (`google_news`) and `Short AI query` (`llm`) under Advanced options, keeping `NewsAPI`, `NewsData`, `Wikipedia (background discovery)` and `Exact keyword query` selectable for subsequent checks.
- **Publisher cards** map all 13 Trusted Sources to plain Publisher names (`bbc.com` and `bbc.co.uk` as `BBC`, and `thehindu.com` as `The Hindu`, alongside the earlier 10 Sources), keeping the domain subtitle and source link (`rel="noopener noreferrer"`, `referrerPolicy="no-referrer"`).
- When backend retrieval reaches only unreadable pages and returns `status: "ok"` with `outcome: "no_usable_passages"`, the Check Page displays **No usable evidence found** (`"We could not find usable quotes for this claim in this search. No label was generated."`) along with **Pages that could not be used**, without calling the Claim false or generating a Verdict.
- Consistent with the narrowed backend review rules, `unsupported_normalisation` remains note-only (`needs_review=false` skips Discovery Acknowledgement and proceeds to Source Comparison), while blocking review reasons (including the narrowed `unresolved_reference` rule) continue to require Discovery Acknowledgement for search and keep Source Comparison blocked (`Waiting for claim review`).
- All Groq and search-provider credentials remain backend-only; backend key splitting (`GROQ_EVIDENCE_API_KEY` vs `GROQ_API_KEY`) adds no frontend environment variables.
