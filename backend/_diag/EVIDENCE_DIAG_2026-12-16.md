# Evidence Bug Diagnostic Report (2026-12-16) — Read-Only

Scope: `C:\Users\Dell\Desktop\Segmento\fact-checker` (no repo files edited).

---

## 1. Call Summary Table (Part C + Part D)

| Call | HTTP Status | `reason` | `judge_issue.rule` | Note |
| --- | --- | --- | --- | --- |
| `B2_read_g20_saved_claims` | `200` | `null` | `null` | 26/26 G20 Claims have `needs_review=true`; 0 review-free |
| `C1_retrieve_ae768af0_llm` | `502` | `fetch_failed` | `null` | 29 RSS items, 27 filtered, 2 retained (`reuters.com` `fetch_failed`, `hindustantimes.com/videos/...` `too_short`), `pages=0` |
| `C1_retrieve_ae768af0_deterministic` | `200` | `null` | `null` | `outcome=no_usable_passages`; 48-word quoted query; 12 RSS items, 12 filtered, 0 retained |
| `C1_retrieve_658c8450_llm` | `200` | `null` | `null` | `outcome=no_usable_passages`; 1 RSS item, 1 filtered, 0 retained |
| `C1_retrieve_658c8450_deterministic` | `200` | `null` | `null` | `outcome=no_usable_passages`; 1 RSS item, 1 filtered, 0 retained |
| `C1_retrieve_a879d54b_llm` | `200` | `null` | `null` | `outcome=no_usable_passages`; 1 RSS item, 1 filtered, 0 retained |
| `C1_retrieve_a879d54b_deterministic` | `200` | `null` | `null` | `outcome=no_usable_passages`; 1 RSS item, 1 filtered, 0 retained |
| `C2_content_extract_bbc` | `200` | `null` | `null` | `status=ok`, `word_count=1219`, 8219 chars (`https://www.bbc.com/news/articles/cmge3ld1vvxdo`) |
| `C2_claims_extract_bbc` | `502` | `invalid_response` | `null` | `claim_issue={"rule":"invalid_response","provider_status":200,"previous_reply_rule":null}`; blocked C2 |
| `PartD_content_extract_bbc` | `200` | `null` | `null` | Browser live mode: `status=ok`, `word_count=1219` |
| `PartD_claims_extract_bbc_1` | `502` | `invalid_response` | `null` | Browser live mode: `claim_issue={"rule":"invalid_response","provider_status":200,"previous_reply_rule":null}` |
| `PartD_claims_extract_bbc_2_retry` | `503` | `provider_rate_limited` | `null` | Browser live mode ("Retry Claims"): `Retry-After: 1`, `claim_issue={"rule":"rate_limited","provider_status":429}` |

- **Part D final screen state:** Error banner (`role="alert"`): `"The AI service reached its request or token limit. Please wait before trying again."` + `"Retry Claims"` button. No Claims saved; no `/api/evidence/*` calls ran; 0 Source cards shown.
- **Part D screenshot:** `C:\Users\Dell\.gemini\antigravity\brain\aec8bd0b-2ebd-403b-aa49-9b959f7d05a9\.system_generated\steps\60\media_0.png`

---

## 2. Part A & Part B Code/Config Facts

### Part A — Config Facts
1. **`GROQ_*` and `EVIDENCE_*` set in `backend\.env`:**
   - `GROQ_API_KEY`: `***MASKED***` (`backend\.env:32`)
   - `GROQ_CLAIM_MODEL`: `"openai/gpt-oss-120b"` (`backend\.env:33`)
   - `EVIDENCE_SEARCH_ENABLED`: `true` (`backend\.env:40`)
   - `EVIDENCE_CAPTURE_ENABLED`: `true` (`backend\.env:41`)
   - `EVIDENCE_JUDGE_ENABLED`: `true` (`backend\.env:42`)
   - Unset in `.env`: `GROQ_QUERY_MODEL`, `GROQ_JUDGE_MODEL`, `EVIDENCE_JUDGE_TIMEOUT_SECONDS`, `EVIDENCE_QUERY_TIMEOUT_SECONDS`, `EVIDENCE_RETRIEVAL_TIMEOUT_SECONDS`, `EVIDENCE_SEARCH_TIMEOUT_SECONDS`.

2. **Defaults in `backend\app\config.py`:**
   - `GROQ_QUERY_MODEL`: `None` (`app\config.py:76`)
   - `GROQ_JUDGE_MODEL`: `None` (`app\config.py:81`)
   - `GROQ_CLAIM_MODEL`: `"llama-3.3-70b-versatile"` (`app\config.py:60`)
   - `EVIDENCE_JUDGE_TIMEOUT_SECONDS`: `30.0` (`gt=0, le=30`, `app\config.py:82`)
   - `EVIDENCE_QUERY_TIMEOUT_SECONDS`: `10.0` (`gt=0, le=30`, `app\config.py:77`)
   - `EVIDENCE_RETRIEVAL_TIMEOUT_SECONDS`: `60.0` (`gt=0, le=60`, `app\config.py:74`)
   - `EVIDENCE_JUDGE_ENABLED`: `False` (`app\config.py:80`)
   - `EVIDENCE_CAPTURE_ENABLED`: `False` (`app\config.py:73`)
   - `EVIDENCE_SEARCH_ENABLED`: `False` (`app\config.py:72`)

3. **Final model actually used by Planner & Judge:**
   - Planner (`app\evidence_query.py:83`): `model = (config.GROQ_QUERY_MODEL or config.GROQ_CLAIM_MODEL).strip()` -> **`openai/gpt-oss-120b`**
   - Judge (`app\evidence_classification.py:122`): `model = (config.GROQ_JUDGE_MODEL or config.GROQ_CLAIM_MODEL).strip()` -> **`openai/gpt-oss-120b`**
   - Note: `app\claim_extraction.py:404-405` sets `payload['reasoning_effort'] = 'low'` for `'openai/gpt-oss-120b'`; `app\evidence_query.py:108-118` and `app\evidence_classification.py:131-134` do not set `reasoning_effort` (leaving `max_completion_tokens=2048` shared with reasoning tokens).

### Part B — Code Facts

1. **`too_short` origin, min word count, and HTTP 502 mapping:**
   - Min word count: `ARTICLE_MIN_WORDS = 100` (`app\config.py:50`, `.env:27`).
   - Created in `app\extraction\article_text.py:132-145`:
     ```python
     word_count = len(text.split())
     if word_count < self.settings.ARTICLE_MIN_WORDS:
         ...
         return ExtractionResult(status="too_short", text=text, word_count=word_count, final_url=final_url)
     ```
     and recomputed after cleaning in `app\content_extraction.py:131-134`:
     ```python
     word_count = len(text.split())
     status = "ok" if word_count >= self.settings.ARTICLE_MIN_WORDS else "too_short"
     ```
   - `captured_page()` returns HTTP `422` (`HTTP_STATUSES["too_short"] = 422`, `app\content_extraction.py:36`, `app\evidence_capture.py:70`).
   - **Maps to HTTP 502 in `/api/evidence/retrieve`** (`app\evidence_retrieval.py:67-74`):
     ```python
     data.status = "ok" if data.pages else "could_not_finish"
     data.outcome = "partial" if data.pages else None
     data.reason = None if data.pages else data.problems[0].reason
     ...
     code = 200 if data.status == "ok" else {"retrieval_timeout": 504, "timeout": 504, "busy": 503}.get(data.reason, 502)
     ```
   - **Maps to HTTP 502 in `/api/evidence/classify`** (`app\evidence_classification.py:250-252`):
     ```python
     if data.problems:
         problem = data.problems[0]
         raise JudgeError(problem.reason, {"timeout": 504, "busy": 503}.get(problem.reason, 502))
     ```

2. **`unsupported_normalisation` & `unresolved_reference` (`app\claim_extraction.py`):**
   - `unsupported_normalisation` (`app\claim_extraction.py:310-313`):
     ```python
     if item.claim_text != item.quote:
         reasons.append("unsupported_normalisation")
     quote = item.quote
     ```
     Saved `ClaimRecord.claim_text` uses `quote` (`item.quote`, `line 291`), discarding `item.claim_text`. If the model puts the exact sentence in `item.quote` and rewrites/normalises anything in `item.claim_text`, saved `claim_text == original_sentence` still gets `review_reasons=["unsupported_normalisation"]`.
   - `unresolved_reference` (`app\claim_extraction.py:325-326`):
     ```python
     if re.search(r"\b(?:my|he|she|it|they|him|them|his|her|hers|its|their|theirs|this|that|these|those)\b", quote, re.I):
         reasons.append("unresolved_reference")
     ```
     Any occurrence of those 18 words in `quote` (including resolved same-sentence possessives like `"his"` or complementizer `"that"`) flags `unresolved_reference`.
   - **3 real saved G20 examples (`content_id = 0b04955a69864dd9839105f26c426a0e`, all `claim_text == original_sentence`):**
     1. `id = d2b06535b137563e839f4dfb37e120f7`: `"Closing out two days of discussions, Trump highlighted consensus around deregulation, private-sector growth, critical minerals, and harnessing superintelligence safely before passing the chairmanship to London."` -> `review_reasons: ["unsupported_normalisation"]` (model `item.claim_text != item.quote`).
     2. `id = ae768af0155f5e18b4dea051c564e27f`: `"US President Donald Trump formally handed over the G20 presidency to British Prime Minister Andy Burnham..."` -> `review_reasons: ["unresolved_reference"]` (contains `"his"` in `"with Burnham using his acceptance remarks"`).
     3. `id = 658c8450e7ad5c80b090c6dc25e9c87e`: `"Accepting the presidency, Burnham immediately took aim at Russian Foreign Minister Sergey Lavrov’s intervention earlier in the day, in which Lavrov had renewed Moscow’s claim that Ukraine is run by a “Nazi regime” during a sharp exchange with European leaders."` -> `review_reasons: ["unsupported_normalisation", "unresolved_reference"]` (`item.claim_text != item.quote` + `"that"` in `"claim that Ukraine"`).

3. **Trusted Source List (`app\trusted_sources.py:8-60`):**
   - **10** domains: `apnews.com`, `reuters.com`, `fec.gov`, `nist.gov`, `arxiv.org`, `github.com`, `arstechnica.com`, `factcheck.org`, `timesofindia.indiatimes.com`, `hindustantimes.com`.

4. **Google News discovery (`app\evidence_google_news.py`, `app\evidence_search.py`):**
   - Slices `items[:40]` (`evidence_google_news.py:167`).
   - Filters out items if: empty/`>2000` title (`170-172`), or `direct` URL is not trusted AND (`wrapper_id(link)` is `None` OR `<source>` missing OR `publisher_hint(source.get("url"))` is not an HTTPS root of one of the 10 `TRUSTED_SOURCES`) (`173-177`).
   - Caps retained/pending links at **3** (`len(candidates) + len(pending) >= 3`, `180-181`), resolving up to 3 Google wrapper links via link page scrape (`sg`, `ts`) + `POST /_/DotsSplashUi/data/batchexecute` (`190-203`).
   - **Does NOT use `site:`**: `evidence_search.py:338-341` and `evidence_google_news.py:142` send `params={"q": query, ...}` with space-joined quoted anchors (`evidence_query.py:172` / `evidence_search.py:327`). Planner spans cannot add `site:` (`evidence_query.py:159-167`).

5. **`EvidenceCheck.tsx` lines stopping comparison for `needsReview` Claim:**
   - `frontend\src\components\EvidenceCheck.tsx:89`:
     ```ts
     if (found.status !== 'ok' || found.passages.length === 0 || claim.needsReview) return;
     ```
   - Also enforced by `frontend\src\lib\data-source\evidence-live.ts:156` (`if (input.claim.needsReview) throw new Error(...)`) and `backend\app\evidence_classification.py:240-245` (`409` `"This Claim needs review before judging."`).

---

## 3. Groq Calls Used
- **Part C:** `5` actual Groq HTTP calls (`3` in C1 `llm` retrieve + `2` in C2 `claims/extract` initial + 1 retry; script budgeted `6`).
- **Part D:** `4` actual Groq HTTP calls (`2` in Attempt 1 `claims/extract` returning 502 `invalid_response`, `2` in Attempt 2 "Retry Claims" hitting 429 twice -> 503 `provider_rate_limited`).
- **Total:** **9 actual Groq HTTP calls** (under the 24-call limit).

---

## 4. Failure Class Causes (Proven vs Not Proven)

1. **(c) Claims flagged `needs_review` too often (blocks Judge): PROVEN**
   - **Single most likely cause:** `claim_extraction.py:310-312` flags `unsupported_normalisation` whenever `item.claim_text != item.quote` (even when `item.quote == original_sentence` and `item.claim_text` is discarded), combined with `claim_extraction.py:325` flagging common words like `"his"` and `"that"` via regex `unresolved_reference`.
   - **Evidence:** G20 saved content `0b04955a69864dd9839105f26c426a0e` has **26/26 (100%)** Claims with `needs_review=true`; `d2b06535b137563e839f4dfb37e120f7` has `claim_text == original_sentence` yet `review_reasons=["unsupported_normalisation"]`, and `658c8450e7ad5c80b090c6dc25e9c87e` has `["unsupported_normalisation", "unresolved_reference"]` from `"that"`.

2. **(b1) `/api/evidence/retrieve` `"no usable evidence"` (`no_usable_passages`): PROVEN**
   - **Single most likely cause:** Google News RSS discovery runs an unscoped `q=` search (no `site:` filter) and then discards all items outside the 10-domain `TRUSTED_SOURCES` list (`evidence_google_news.py:176-177`); deterministic queries also quote every non-filler word (`evidence_search.py:327`).
   - **Evidence:** 5/6 C1 calls returned `200 no_usable_passages` with `retained_urls: 0` (`ae768af0_deterministic`: 12 examined / 12 filtered; `658c8450_*` & `a879d54b_*`: 1 examined / 1 filtered).

3. **(b2) `/api/evidence/retrieve` `502`: PROVEN**
   - **Single most likely cause:** When all retained Candidate Pages fail static capture (`fetch_failed` / `too_short`) and `pages` is empty, `evidence_retrieval.py:67-74` returns `status="could_not_finish"` and maps any non-`timeout`/`busy` `problems[0].reason` to HTTP `502`.
   - **Evidence:** `C1_retrieve_ae768af0_llm` returned HTTP `502`, `reason="fetch_failed"`, `attempted_pages=2`, `pages=[]`, `problems=[reuters.com: fetch_failed, hindustantimes.com/videos/...: too_short]`.

4. **(b3) `/api/evidence/retrieve` `503`: NOT PROVEN**
   - No `/api/evidence/retrieve` call returned `503` in Part C.

5. **(a) `/api/evidence/classify` `502`: NOT PROVEN (blocked upstream)**
   - `/api/evidence/classify` never ran because `POST /api/claims/extract` on BBC (`https://www.bbc.com/news/articles/cmge3ld1vvxdo`) failed with **HTTP `502` `invalid_response`** (`provider_status: 200`) in both Part C2 and Part D Attempt 1, and **HTTP `503` `provider_rate_limited`** (`provider_status: 429`) in Part D Attempt 2.
   - Code-only observation (not live-proven): `evidence_classification.py:250-252` maps capture failures (including `too_short`) to HTTP `502`, and `190-220` maps Judge JSON/schema/quote-fence rejections to HTTP `502`, while `GROQ_JUDGE_MODEL=None` defaults Judge to `openai/gpt-oss-120b` (`line 122`) without `reasoning_effort="low"`.

---

## 5. Files Changed
- Added: `backend\_diag\EVIDENCE_DIAG_2026-12-16.md`
- Throwaway script `backend\_diag\run_diag.py` to be deleted by user command (terminal disabled for agent).

