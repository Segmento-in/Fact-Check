# Ubiquitous Language — Fact Checker

Status: **v1** (2026-11-08, handoff 1). Terms marked *(open)* are not decided yet. Maintained across the whole project; update on every change in understanding. At the end of the project, split into a frontend part and a backend part so the Coding Agent can update each repo's own file.

## What gets checked

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Content** | Any text, post, article, or link that enters the system to be checked, either submitted by a User or delivered by a Feed. | News, post, info, AI content |
| **Claim** | One single, checkable statement about the world, pulled out of Content. | Fact, news, statement, info |
| **Claim Extraction** | The step that turns Content into one or more Claims. | Extract the info, parsing |
| **Claim Normalisation** | Rewriting a vague or malformed Claim into a form that can be checked. | Cleaning, rephrasing |
| **Sensitive Domain** | A subject area (health, elections, finance, safety) where a wrong Verdict can cause serious harm. | Sensitive area, risky topic |

## Where things come from

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Claimant** | The person or account that made the Claim (for example, an X user). | Source, author, poster, reputed person |
| **Origin** | The first place the Claim appeared (for example, one X post). | Source, origin source |
| **Feed** | A stream of new Articles that the platform watches, from an aggregator such as Hacker News or Google News (an API or RSS). Target Feed chosen in Q7: Google News, US topics. The POC starts with Hacker News, because Pulse already has a working Hacker News ingestion to reuse. | News platform, RSS, API |
| **Article** | One item that arrives from a Feed. It is a kind of Content. | News, story, post |
| **Publisher** | The organisation that wrote and published the Article's page, meaning the site the link points to (for example, a tech blog or Reuters). It is not the Feed. | Source, news platform, outlet, aggregator |
| **Source** | A publisher or record that provides Evidence (a news outlet, blog, or official record). | Blogs, news, website |
| **Source Credibility** | How much trust a Source or Claimant has earned, kept separate from Evidence. *(open: how it is measured)* | Reputation, authority, trust score |

## Checking

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Evidence** | A piece of material from a Source that bears on a Claim. It must be fetched from a real page on the Trusted Source List, with its link and the date we fetched it. Never hand-written, seeded, or recalled from an LLM's memory. | Proof, data, reference, snippet from memory |
| **Prior Fact-Check** | A published verdict on the same or similar Claim by a fact-checking organisation. | Existing check, ClaimReview (that is a format) |
| **Stance** | How one piece of Evidence relates to a Claim: supports, refutes, or neutral. | Side, direction |
| **Verification Pipeline** | The ordered stages that turn an Article into Verdicts: Ingestion, Article Text Extraction, Claim Extraction, Check-worthiness Filter, Evidence Retrieval, Stance, Judging. | Flow, method, process, validation |

## Output

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Verdict** | The final label on a Claim. Four kinds: Supported, Refuted, Mixed, Not Enough Evidence. The User sees them in plain everyday words (see the next table), never these jargon names. | Result, answer, fact-or-hype |
| **Confidence** | How sure the system is about its Verdict, shown in words: Low, Medium, or High. Decided in Q3. | Accuracy, certainty, percent |
| ~~**Factuality Score**~~ | Dropped in Q3. We do not show a percent number to the User. | Truth percent, fact level |
| **Verification Report** | The page a User sees: Claim, Verdict, Confidence, and the Evidence behind them. | Output, result page |

## What the User sees for each Verdict (decided in Q5)

| Verdict (internal name) | Color | Label shown to the User |
| --- | --- | --- |
| **Supported** | Green | Verified with evidence |
| **Refuted** | Red | Evidence says this is false |
| **Mixed** | Yellow | Evidence shows only part of this is true |
| **Not Enough Evidence** | Grey | Not enough evidence yet |

Rule: say "false", never "fake". "Fake" claims someone lied on purpose, and we can only know a Claim is wrong.

## People

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **User** | An everyday person who submits Content to be checked. First target decided in Q2. | Customer, reader, journalist |
| **Customer** | A person or organisation that pays for the product. *(open: may equal User)* | User, client |

## Pipeline stages and POC terms

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Ingestion** | The stage that pulls new Articles from a Feed. The POC reuses the idea of Pulse's Hacker News provider. | Fetching, scraping |
| **Article Text** | The readable main text of the page an Article links to. A Hacker News item only gives a title and a link, so we must fetch this ourselves. | Body, content, description |
| **Check-worthiness Filter** | The stage that drops Claims that cannot be checked: opinions, jokes, plans, "Show HN" launches. | Claim filter, relevance gate (that is a Pulse term) |
| **Evidence Retrieval** | The stage that finds Evidence for one Claim, only from the Trusted Source List. | Search, crawling |
| **Trusted Source List** | The hand-picked list of Sources allowed to give Evidence. Decided in Q8. For Hacker News it must cover tech: official docs, company posts, code repositories, research papers, major tech press, and existing fact-checkers. | Whitelist, allowlist, source pool |
| **Independent Source** | A Source whose Evidence is not a copy of another Source's. Ten copies of one wire story count as one. | Separate site, different outlet |
| **Stance Model** | A small pretrained model that reads one Claim and one piece of Evidence and says supports, refutes, or neutral. It only compares text we hand it, so it cannot invent Evidence. It does not find Claims or search. | Judge model, LLM, checker |
| **Judging** | The stage that reads a Claim with its Evidence and Stances and gives a Verdict and a Confidence. | Validation, verification (too broad), scoring |
| **Baseline Run** | Running the open-source tool Loki on the same Articles, only to compare its answers with ours. | Benchmark, competitor test |
| **POC** | The first small proof of concept: a UI plus a backend that fact-checks Hacker News Articles. Not production. | MVP, prototype |

## How we work

| Term | Definition | Aliases to avoid |
| --- | --- | --- |
| **Coding Agent** | The AI tool that writes all the code for this project (Antigravity CLI). It stays with the project from start to end. | Cursor, the bot, Copilot |
| **Judge** | Claude's role: decide what to build, write the Agent Prompts, and review the Coding Agent's work with real evidence. | Captain, reviewer |
| **Spike** | A throwaway experiment script that measures one unknown on the user's own PC (for example the Stance Model spike). It lives in `backend/scripts/`, is never imported by `app/`, and its test data is never real Evidence. | Prototype, POC (a POC is the whole first version) |
| **Handoff Doc** | The published page that lets a fresh Claude chat continue the project: progress, method, open items, files to read. Pairs with this file and a kickoff prompt. | Summary, notes |
| **Agent Prompt** | One written task for the Coding Agent, with its goal, limits, and the proof it must return. | Instruction, ticket (a ticket is a smaller slice of work) |

## Relationships

- **Content** contains zero or more **Claims**
- An **Article** comes from one **Feed** and was written by one **Publisher**. For a Claim inside an Article, the **Claimant** is the **Publisher** (or its author)
- A **Claim** has exactly one **Claimant** and one **Origin**
- A **Claim** is checked against many pieces of **Evidence**; each piece comes from one **Source** and has one **Stance**
- A **Claim** receives exactly one **Verdict** with one **Confidence**
- A **Verification Report** covers one **Content** and lists one **Verdict** per **Claim**
- **Source Credibility** weighs **Evidence**; it is never **Evidence** itself

## Example dialogue

> **Dev:** "A reputed person posts that Trump won the midterms. Is that one **Claim**?"
> **Domain expert:** "Not yet. The post is **Content**. **Claim Extraction** finds the statement, then **Claim Normalisation** rewrites it, because a president is not on a midterm ballot and the original cannot be checked as worded."
> **Dev:** "Does the **Claimant** being reputed raise the **Verdict**?"
> **Domain expert:** "No. **Claimant** reputation is not **Evidence**. We retrieve **Evidence** from **Sources** and give each piece a **Stance**."
> **Dev:** "And if two **Sources** refute it and one supports it?"
> **Domain expert:** "The **Verdict** reflects the weighed **Evidence**, and **Confidence** shows how sure we are. The **Verification Report** shows all three **Stances**."

## Flagged ambiguities

- **"source"** was used for both where the Claim came from and where Evidence comes from. Use **Claimant** and **Origin** for the first, **Source** for the second.
- **"news"** was used for Content, Claim, and Evidence. Use the precise term each time.
- **"fact or hype"**: "hype" could mean false, exaggerated, or unproven. **Decided (Q4):** four Verdicts. Exaggerated goes into Mixed, wrong goes into Refuted, unproven goes into Not Enough Evidence. Plain-word wording decided in Q5.
- **"predict how much fact"** mixed up a label, a sureness level, and a number. **Decided (Q3):** the User sees a **Verdict** (label) plus a **Confidence** (Low, Medium, High). No number. Never say "factuality score" or "percent true".
- **"AI content" vs "fake content"**: AI-written does not mean false, and human-written does not mean true. **Decided (Q1):** the product checks **Claims**, not authorship. Never say "AI content"; say **Content**.
- **"users or real customers"**: **User** submits, **Customer** pays. May be the same person; decide later.
- **"validation" (Pulse) vs "verification" (Fact Checker)**: in Pulse, validation means data-quality gates (title, URL, date, category keywords). In Fact Checker the fact work is **Judging** inside the **Verification Pipeline**. Never name Fact Checker code "validation". Do not copy Pulse's `data_validation.py`.
- **Article (Pulse) vs Article (Fact Checker)**: Pulse's `Article` is a database row with a category. Ours is one item from a **Feed**, with its link, title, time, and Feed score. Different class, same word, no shared code.
- **Publisher vs Source**: one organisation can be both. As a **Publisher**, its Feed is watched and its Articles are checked. As a **Source**, it gives **Evidence** about someone else's Claim. Always say which role. Also: many outlets repeat one wire story, so ten copies of it count as one piece of Evidence, not ten. *(open: how to count independent Sources)*
- **Scripted verdicts (AI Studio prototype)**: that app shows Verdicts and "Evidence" that were hard-coded or written by an LLM with no search. That is not **Evidence** and not **Judging**. Its screens and data shapes are reusable; its answers are not. Never ship a Verdict whose Evidence was not retrieved.
- **Judge vs Judging vs judge model**: **Judge** is Claude's role in this project. **Judging** is a pipeline stage. There is no "judge model": the model in that stage is the **Stance Model**, and the final Verdict comes from rules over the Stances. Never say "LLM judge".
- **Google News has two uses**: as a **Feed** (it gives Articles to check; Q7 target) and as a search for **Evidence** (the retrieval spike). Both need the real Publisher link, but Google News RSS links point to Google redirect pages. *(open: GDELT, link decoding, or both; waiting for spike numbers)*
- **Self-published Sources**: `github.com` and `arxiv.org` are on the **Trusted Source List**, but anyone can publish there. A random README or preprint is weak Evidence. Wire services, `fec.gov`, `nist.gov`, and fact-check groups are strong. *(open: how to treat self-published Sources, for example primary-source-only or a lower Confidence cap)*
- **Hacker News is not news**: it is a list of links, many of them tech blogs, opinions, and "Show HN" launches. Expect many Articles to have no check-worthy Claim. That is normal, not a bug.
- **Main input path**: Q6 said the User pastes a link or text. The new Feed idea means the platform fetches Content by itself. *(open: how these two fit together)*
