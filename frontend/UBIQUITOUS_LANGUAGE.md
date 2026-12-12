# Ubiquitous Language — Fact Checker (Frontend)

Status: **v3.4** (2026-12-12). Split from the single v1 file. This file holds the **screens and what the User sees**. Pipeline terms live in the backend file.

- **Shared terms** (first section) are word-for-word identical in both files. Change one, change both.
- Terms marked *(open)* are not decided yet.
- Coding Agent: read both files before touching code. Update your own side when understanding changes. Never rename a term in code without updating this file.

## Current implementation boundary

Stages 1-3 and a bounded Stage 4 pilot are implemented. Live mode takes an Article
URL, saves grounded Claims, and starts one Automatic Check after the User selects
one warning-free Claim: one retrieval then up to three unique source URLs checked
sequentially. Each comparison recaptures its own page and may replace older quotes.
Labels describe individual quotes, never a final Claim or Publisher Verdict.

Review-required Claims pause for Discovery Acknowledgement. It permits finding
sources only; it never permits judging or clears saved warnings. Empty retrieval
skips the Judge. Technical/invalid output stops later comparisons while retaining
earlier valid labels. Returning from the chooser or editing advanced options makes
no call; Check again explicitly starts another bounded attempt. Leaving the screen
stops later calls; an already-running backend request may complete.

Claim Extraction has at most four bounded model calls, a 180-second AI deadline,
280-second browser ceiling and all-or-nothing save/replay with identical retry
text/key. Estimates/pacing do not guarantee quota or usable model output. Google
News remains experimental. Search results/headlines are not Evidence, and ten
eligible domains do not establish independence. Current Copy Groups use exact
cleaned text or final-URL equality only. Request-local tags are not durable IDs.

Stage 5 Verdict/word-only Confidence/real report and Stage 6 human review/history
remain planned. Legacy report types and sample reports remain separate from live
Source Comparisons. Example UI fixtures do not prove live model quality or recall.
The six-stage tables below describe the full design, including these planned stages.

Saved Claim and evidence routes remain loopback-only. Environment variables cannot
enable hosted live access; authenticated ownership/access policy is separate work.
Current deployment settings are documented in the root DEPLOYMENT.md.

## Shared terms (identical in both files)

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Content** | Any text, post, article or link that enters the system to be checked, either submitted by a User or delivered by a Feed. | News, post, info, AI content |
| **Content Kind** | What sort of Content the User says they are giving: Claim or text, Article link, Social post, or Headline. A hint that helps the pipeline. It never changes a Verdict, and the pipeline still checks the Content itself. | Tab, Mode, Tool, Type |
| **Claim** | One single, checkable statement about the world, pulled out of Content. | Fact, news, statement, info |
| **Claim Record** | A Claim with its original sentence, location, preceding context, Sensitive Domain tag and review flags; its ID is durable only when Claim storage is enabled and committed. | Claim row, claim object |
| **Content ID** | The durable identifier of one saved Content and its extracted Claim Records; never a Verification Report ID. | Report ID, article ID |
| **Source** | A site on the Trusted Source List that can give Evidence. | Blogs, news, website |
| **Trusted Source List** | The reviewed list of 10 Sources eligible to supply Evidence; membership alone does not establish truth or independence. | Whitelist, allowlist, source pool |
| **Discovery Page** | A background page used to find links to original Sources; its text is not Evidence. | Evidence page, proof |
| **Search Anchor** | A short exact span of a saved Claim used in a Search Query; never an added fact or Evidence. | Added keyword, proof |
| **Search Plan** | Code-validated exact-Claim Search Queries: exactly one broader query for Google News; up to two for the other existing providers. Never a Claim rewrite or Evidence. | Research result, proof, Verdict |
| **Candidate Page** | A page URL returned by a discovery provider and retained under the Trusted Source policy; not fetched or accepted as Evidence yet. | Evidence, proof, search snippet |
| **Evidence** | A passage fetched from a real page of a Source, kept with its link, an explicit page date or null, and UTC fetch time. Never hand-written, seeded or recalled from an LLM's memory. | Proof (code and data), data, reference, snippet from memory |
| **Stance** | How one piece of Evidence relates to a Claim: supports, opposes, supports only part, or says nothing. | Side, direction, refutes, neutral |
| **Judge** | The Groq LLM step that gives a Stance and an exact quote for each passage. It never picks the Verdict. | LLM judge, verdict model, validator |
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
| **Captured Page** | Actual cleaned text fetched from an eligible Source, with requested/final URLs, explicit publication date or null, and UTC fetch time; no truth or independence judgment. | Search snippet, generated Evidence |
| **Discovery Acknowledgement** | Explicit request-local acceptance of unresolved review warnings for discovery and retrieval; it changes no saved Claim and grants no approval for judging or a Verdict. | Review resolution, truth approval |
| **Source Comparison** | A request-local comparison of one saved Claim with quotes from one freshly captured eligible page, showing per-quote Stances and no Claim Verdict. | Truth result, Publisher verdict, report |

| **Automatic Check** | One bounded source search for one selected saved Claim, followed by up to three sequential source-page comparisons; no automatic retry or final Claim Verdict. | Background job, report |

## Screens (routes)

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Content Kind Selector** | The group of four options above the Check Box where the User picks a Content Kind. Not tabs: every kind uses the same pipeline and shows the same Report. | Tabs, Tool picker |
| **Check Page** | The `/` screen. Live mode accepts an Article URL, saves Claims and automatically checks one selected Claim. Sample mode retains its separate illustrative report flow. | Report history, chatbot |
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
| **Fix List** | In a Report on the User's own writing: the places where the writing disagrees with Evidence. | Corrections, suggestions |

## Report parts

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Count Tiles** | The top row of the Report Dashboard: the number of Claims per Verdict, plus skipped. | Stats, metrics, KPIs |
| **Claim List** | The left column: one row per Claim with its Verdict Chip. | Claims table, fact check points |
| **Selected Claim** | The Claim open in the centre column, with its Verdict Chip, Confidence Line and Proof Cards. | Active claim |
| **Verdict Chip** | A small label showing one Verdict as an icon plus words. Never colour alone. | Badge, tag, status pill |
| **Confidence Line** | The words Very sure / Fairly sure / Not very sure shown beside a Verdict Chip. | Confidence bar, sureness tag, percent |
| **Proof Card** | One piece of Evidence on screen: exact quote, link, page date, Stance. | Evidence card, source card, snippet |
| **Proof Groups** | The two groups of Proof Cards: Supports (supports and supports only part) and Challenges (opposes). Says nothing is a count only. | Pros and cons, credibility factors |
| **Next Steps** | The "what to do next" text in a Report. | Recommendation |
| **How We Checked** | One line saying how the check was done. | Methodology, analysis |
| **Checked by a Person** | A label shown after an Editor confirms or changes a Claim. | Verified by human, moderated |
| **Skipped Claims** | Opinions, jokes and plans the filter dropped, shown only as a count. | Ignored, filtered out |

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
- **Claim Record** and **Content ID** are shared terms above. **Evidence Record / Copy Group** remain defined in the backend UL; the live passage view is connected, while judging and real reports remain pending.
- **Icon library** *(open, default lucide-react per the PRD)*: one family only.

## Live source result terms

| Screen term | Meaning |
| --- | --- |
| **Focused results view** | One selected Claim above source cards; Change claim returns to the saved list without repeating Article Extraction. |
| **Publisher card** | Captured page quotes grouped under their actual Publisher, with per-quote labels and source links. |
| **Comparison label** | Plain wording of one validated quote's Stance; not a truth stamp for the Claim or Publisher. |
| **Advanced options** | Optional existing provider/query controls; edits apply to the next explicit Check again attempt and never trigger a request. |

| Stance key | Reader wording |
| --- | --- |
| supports | This agrees with the claim. |
| opposes | This disagrees with the claim. |
| supports_only_part | This agrees with only part of the claim. |
| says_nothing | This doesn't tell us whether the claim is right. |
