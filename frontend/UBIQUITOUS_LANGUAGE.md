# Ubiquitous Language — Fact Checker (Frontend)

Status: **v3.8** (2026-12-22). Split from the single v1 file and updated to the post-T5e glossary. This file holds the **screens and what the User sees**. Pipeline terms live in the backend file.

- **Shared terms** (first section) are word-for-word identical in both files. Change one, change both.
- Terms marked *(open)* are not decided yet.
- Coding Agent: read both files before touching code. Update your own side when understanding changes. Never rename a term in code without updating this file.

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

## Screens (routes)

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Content Kind Selector** | The group of three options above the Check Box: Claim or text and Article link are open, and Social post is a Locked Kind ("Coming soon"). | Tabs, Tool picker |
| **Check Page** | The `/` screen: a Content Kind Selector, the Check Box (Article URL or Your text), the locked "I wrote this" Switch and one submit button, followed by the extracted Claims and on-screen Evidence Check results. | Home, chatbot, analyzer |
| **Report Dashboard** | The planned `/report/[id]` screen for one saved Verification Report. Live reports remain pending; today `/report/[id]` shows only the Loading Skeleton and the not-found Empty State ("We could not find this report"). | Result page, results panel |
| **Live Feed Page** | The `/feed` screen: Articles from configured Feeds showing Not checked yet and a `Check this` link to the Check Page. | News page, ticker |
| **Feed Row** | One Article row on the Live Feed Page: a 16:9 Cover Image or Cover Tile, Feed name and date, headline, byline with Publisher and Feed Score when available, Not checked yet label, and a Check this link. | Article tile, news card, Feed Card |
| **Feed Score** | The Feed's own popularity number for an Article, shown only for a Feed that has one. It says nothing about truth. | Score (alone), truth score, rank |
| **Cover Image** | The decorative image in a Feed Row. Live image links use HTTPS only. It is never Evidence. | Thumbnail, proof image |
| **Cover Tile** | The icon-only replacement for a missing or broken Cover Image. It has no text and is hidden from assistive technology. | Placeholder image |
| **Check Box** | The one input on the Check Page. It takes an Article link or Typed Text; Social post is a Locked Kind ("Coming soon"). | Chat box, textarea, search bar |
| **Follow-up Form** | The box under the text on the Check Page that holds the Follow-up Questions. | |
| **"I wrote this" Switch** | Planned switch on the Check Page telling the app the User wrote the Content (for a Fix List). Shown locked ("Coming soon") today. | Author mode |
| **Locked Kind** | A Content Kind shown in the Content Kind Selector but not usable yet: greyed, with a lock icon and the words "Coming soon". It never submits and never changes the Check Box. | Disabled tab, greyed option, hidden mode |
| **Fix List** | Planned Report section for the User's own writing showing places where the writing disagrees with Evidence (not shown on screen today). | Corrections, suggestions |

## Report parts

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Claim List** | The list of extracted Claims on the Check Page, shown as selectable rows so the User can pick one to run an Evidence Check. | Claims table, fact check points |
| **Selected Claim** | The Claim picked from the Claim List, shown with its Verdict Chip, Confidence Line and Proof Rows. | Active claim |
| **Verdict Chip** | The icon and words that show the Verdict. | Badge, tag |
| **Confidence Line** | The Confidence in words beside the Verdict Chip. | Score line |
| **Proof Row** | One Passage row on screen: site name, Stance sentence, exact quote in CSS curly quotes, link, and dates. | Publisher Card, Source Card, Proof Card |
| **Proof Group** | Agrees, Agrees with only part, or Disagrees (empty group says "None found"); says-nothing Passages are only a count. | Publisher group |
| **Older page** | Red note shown above the publication date when a page was published more than 12 months before today (UTC dates only; no note if no date). | Old article, stale source |
| **Old News Line** | Text Check warning shown under the Verdict ("This looks like old news.") when more than half of dated agreeing Proof Rows (`supports` or `supports_only_part`) are Older pages. | Stale warning |
| **One-Site Line** | Text Check note shown under the Verdict when Verdict is Not enough evidence yet and exactly one Site agrees or disagrees ("Only one site agrees. We need two to be sure." or "Only one site disagrees. We need two to be sure."). | Single-source note |
| **Next Steps** | Planned "what to do next" text in a Report (not shown on screen today). | Recommendation |
| **How We Checked** | One line saying how the check was done. | Methodology, analysis |
| **Checked by a Person** | A planned label shown after an Editor confirms or changes a Claim (not shown on screen today). | Verified by human, moderated |
| **Skipped Claims** | Opinions, jokes and plans the filter dropped, shown only as a count. | Ignored, filtered out |
| **Removed Count** | The plain line that says how many Claims, Passages or social posts were removed or skipped. | Error count |

- On the live Check Page, each **Proof Row** shows the friendly site name (for the 13 preferred sites, such as `BBC` or `The Hindu`, or the host without `www.` for any other site), the Stance sentence, the exact quote in CSS curly quotes (with "Show full quote" over 280 characters), a `Read source article` link (`rel="noopener noreferrer"`, no referrer), the page date or missing-date label (with **Older page** above when published over 12 months earlier), and the retrieval date.

## Screen states

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Loading Skeleton** | Grey shapes in the final layout's shape, shown while a check or the Feed loads. | Spinner |
| **Empty State** | A screen with nothing yet, with a clear next action. | Blank page, no data |
| **Could-Not-Finish Screen** | The screen for a Could Not Finish: a plain reason and a Try again button. | Error page |
| **Feed Row State** | What a Feed Row says about its check: Not checked yet (neutral label, never a Verdict Chip). | Status, Feed Card State |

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
| **Data Source** | The one seam through which screens call the backend API for the Check Page and Live Feed. There is no mode switch; live `/report/[id]` reports remain pending, and opening a report link shows the not-found screen. | API layer, service |

- **Live Check Page persistence and caching:** Claim Extraction uses a UUID v4 `Idempotency-Key` (kept on retry with exact Article Text without re-fetching the link), commits Content, Claim Records, and Skipped Statements all at once under a durable **Content ID** (distinct from a Verification Report ID), and rejects texts over the 8,500-character **Article Cap** before calling Claim Extraction. Selecting any Claim starts an **Evidence Check** immediately; results live in React state in memory only (lost on refresh), switching back to an already-checked Claim reuses the cached result with zero requests, and `Check again` runs a fresh check. Client timeouts are 30 s for content extraction, 280 s for Claim Extraction, and 70 s for Evidence Check. Whole-call Judge envelope failures render **Could Not Finish** without echoing private model text, and empty searches show `Not enough evidence yet` rather than a fabricated label.

## Look

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Palette** | The light colours of the Stripi-style design file: indigo `#533afd`, navy ink `#0d253d`, white and soft grey canvas, hairline `#e3e8ee`. | Theme, colour scheme |
| **Mesh** | The soft pastel gradient behind the Check Box. Used on the Check Page only. | Hero gradient, background |

## People

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **User** | The person who pastes an article link and reads the result. | Customer |
| **Maintainer** | The person who runs and changes the app. | Admin |

## How we work

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Captain** | Claude in the Fact Checker Project: grill, spec, tickets, prompts, reviews. | Lead, PM |
| **Coding Agent** | Antigravity: builds one ticket at a time and reports with raw proof. | Dev |
| **Agent Prompt** | One written task for the Coding Agent: goal, limits, and the proof it must return. | Instruction |
| **Ticket** | One small vertical slice of work, with its blockers and acceptance criteria. | Task |

## Relationships

- The app has two routes for getting Content in: the **Check Page** (the User submits) and the **Live Feed Page** (the platform submits).
- The Check Page accepts an Article link (for Content Extraction) or Typed Text (under Claim or text); Social post is a Locked Kind.
- Saved **Verification Reports** on the **Report Dashboard** (`/report/[id]`) remain pending; today `/report/[id]` shows the not-found screen.
- A **Verification Report** lists one **Verdict** per **Claim**, never one per Article.
- On the Check Page, a checked **Claim** shows one **Verdict Chip**, one **Confidence Line** and zero or more **Proof Rows**, in three **Proof Groups** (Agrees, Agrees with only part, Disagrees).
- Live **Feed Rows** arrive with **Feed Row State** Not checked yet and link to the Check Page with `Check this` rather than opening a **Report Dashboard** today.
- **Warning Signs** never change a **Verdict** (Warning Signs UI is not shown on screen today).
- **Triage** is never shown to the User.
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

- **Feed name** is the Feed name, not the Publisher and not a category.
- **Locked Kind vs "disabled tab"**: say **Locked Kind**, never "disabled tab".
- **Content Kind Selector vs tabs**: the old "five tabs" idea is replaced by the Content Kind Selector with three kinds (Claim or text, Article link, Social post); AI Text Detector and Compare Stories stay dropped (opinions without Evidence).
- **"Article link" vs Article**: "Article link" is a Content Kind label for a link to a news page. The Content is not an Article (an Article is a Feed item).
- **"result page" / "results"**: use **Verification Report** for the content and **Report Dashboard** for the screen.
- **"Score"**: the Hacker News number on a Feed Card is the **Feed Score**. Never call it a truth score, never put it next to a Verdict as if related.
- **"sureness" / "highly sure"** (old prototype): use **Confidence** with Very sure / Fairly sure / Not very sure.
- **Metrics from the TruthLens inspiration** (percent confidence, manipulation 1/10, virality risk, severity, bias indicators, motive, target audience, logical fallacies, alternative perspectives): dropped. They are LLM opinions with no Evidence. **Warning Signs** found by code replace the useful part.
- **"fake"**: say "false". "Fake" claims someone lied on purpose; we only know a Claim is wrong.
- **"proof"**: allowed in words the User reads (Proof Row, Proof Group, "show the proof"). In code and prose say **Evidence** for the Passage and **Stance** for its relation to the Claim.
- **Feed vs Live Feed Page**: **Feed** is the stream (backend). **Live Feed Page** is the screen.
- **Judge**: in v1 this meant Claude's role. Now **Judge** is the Groq model step. Claude's role is **Captain**.
- **Verdict on a Feed Row**: decided 2026-11-20. A Verdict belongs to a Claim, so live Feed Rows show Not checked yet and never one Verdict for the Article.
- **Claim Record** and **Content ID**: live Evidence Check (**Verdict**, **Confidence**, **Proof Rows**) is connected on the Check Page, while full **Verification Reports** (live `/report/[id]`) remain pending.
- **Icon library** *(decided: `lucide-react`)*: one family only.
- **"Trusted Source List" vs Preferred Source List**: "Trusted Source List" is now **Preferred Source List**. It ranks; it does not exclude. Never say "trusted" in code or on screen.
- **Source vs Passage**: **Source** means a web site that supplies a Passage. Do not use it for the **Passage** itself.
- **Removed vs skipped vs removed passage**: a **Removed Claim** failed the Source Sentence Check (or is a duplicate, over the limit, invalid); a **Skipped Statement** is not checkable; a **Removed Passage** failed the Quote Check.
- **"Retrieved" vs fetched**: "Retrieved" is not "fetched by us": Evidence may come from the Search Provider's snippet; its time is the retrieval time.
- **Claim Fence and Code Fence**: "Claim Fence" and "Code Fence" are retired. The two checks are the **Source Sentence Check** and the **Quote Check**.
- **Source Sentence**: "Source Sentence" is the ORIGINAL article text, not the model's string; the model's string is only used to find it.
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
  - **Publisher Card**, **Proof Card** -> **Proof Row**
  - **Comparison Label** -> **Stance** sentence on a **Proof Card**
  - **Advanced Options** -> retired (removed from the Check Page)
  - **Feed Card**, **Feed Pill**, **Claim Tally** -> retired (Feed Rows show Feed name, Not checked yet, and Check this)

## Live Feed quantity

- The Live Feed Page requests up to 60 Articles with `source=all` and `extract_text=false`, so all configured Feeds are requested even when the backend default selects one.
- Feed Rows retain the current Cover Image or Cover Tile, Feed name, Publisher, date, Feed Score and Not checked yet status. An Article awaiting verification stays Not checked yet.
- The request timeout is 30 seconds.

## Additional Feeds

- Google News, NewsData.io and NewsAPI use the same Feed Rows as Hacker News and Medium. `source` remains the Feed name; optional `publisher` holds the Publisher label. The frontend prefers that label and retains its existing domain fallback.
- Only Hacker News has a Feed Score. Publisher popularity, provider rankings, sentiment and API-generated summaries never become Verdicts, Confidence or Evidence.
- The frontend environment file contains only the public backend API URL setting (`NEXT_PUBLIC_API_BASE_URL`). Provider credentials belong only in the backend environment file.

## Check Page top block - 2026-12-15

The Check Page top block shows the Content Kind Selector with Claim or text and Article link open and one Locked Kind (Social post), the "I wrote this" Switch shown as locked, and the Mesh covering the top band only.

## Text Check (Ticket T1) - 2026-12-28

- **Claim or text** is unlocked in the **Content Kind Selector** while **Article link** stays the default; **Social post** remains a **Locked Kind**.
- Choosing **Claim or text** shows the multi-line **Your text** box, **Find claims** button, and privacy help line; submitting a single link runs **Link Check**, while **Typed Text** runs **Text Check** (`input_kind: "typed"`), shows "This is what we understood", **Your text**, **Edit your text**, and empty-list messages (`unclear`, `removed_claims_count > 0`, or nothing checkable).

## Text Check (Ticket T3) - 2026-12-29

- On **Text Check** results only, **One-Site Line** and **Old News Line** appear under the **Verdict**; **Link Check** shows neither line.
