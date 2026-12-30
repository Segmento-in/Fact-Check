# SPEC: Follow-up Questions (v1)

| Field | Value |
| --- | --- |
| Date | 2026-12-29 |
| Status | Plan approved by the User |
| Builds on | SPEC_text-check_v1. Changes Text Check only. Link Check does not change. |

## Problem

Rohit types "that company is planning to hire more people this year". Today the app only says it cannot understand. It should ask which company, and then make the Claim. It must never guess.

## Behaviour

1. Clear text: same as today. One AI call.
2. No Claim because **who or what** is missing: a **Follow-up Form** shows under the text box.
3. Every `who` question is required. A `what` question is required if the submitted text matches whole word `it`, `It`, `something` or `Something` (not upper-case `IT`), or if there is no `who` question. `where` and `when` are optional. `who` and `what` come first. At most 3 questions.
4. "Continue" joins the text and the answers and runs claim extraction again. Then the normal "This is what we understood" list.
5. Ask once only. Still no Claim: "We still can't check this. Add more detail to your text."
6. Some lines clear and some vague: show the clear Claims. No form.

## Prompt change (typed mode only)

The link prompt and schema stay byte-for-byte the same. In `TYPED_TEXT_MODE_BLOCK`, keep every other rule, replace the whole `kind "unclear"` bullet with:

```text
- kind "unclear": the message says something happened, is happening or is planned,
  but does not name who or what it is about, so a web search could not find it. Words
  such as he, she, they, it or "that company", with nothing in the message that says
  who or what they are, are not names. This holds even when the message says someone
  "said" or "announced" it, such as "He confirmed it last night". Give only kind,
  source_sentence and questions.
- A plan or prediction about a company, person or organisation is never kind "plan".
  It is "claim" when the name is given and "unclear" when it is not. Use "plan" only
  for the writer's own intention, such as "I will start a diet".
```

and append:

```text
- questions: only for "unclear" items. 1 to 3 short questions in plain English that
  ask only for what is missing. Each has "about" ("who", "what", "where" or "when")
  and "text" (at most 80 characters), such as "Which company?". Ask "who" or "what"
  first. Add "where" or "when" only if it would help the search. Never put a guess
  or an example name in a question.
- The message may end with a line "Extra details:" followed by lines of question and
  answer. Those are the person's own answers. Use them to complete the claim. Do not
  make separate items from those lines. Copy source_sentence from the part above
  "Extra details:". If the answers still give no name or specific thing, the item is
  "unclear".
- When an answer gives a year or a place, write it into claim_text in place of words
  such as "this year" or "there".
```

The typed schema adds `questions` (0 to 3 of `{about, text}`) to the typed item only.

## Backend

- No new endpoint and no new database column.
- Typed item validation must accept the `questions` key. Today an unknown key drops a non-claim item silently.
- A badly formed question is ignored. The `unclear` item stays.
- New response key `follow_up_questions`: a list of `{text, required}`. Present only for typed input with **zero Claims** and at least one `unclear` item. Take the first `unclear` item's questions, at most 3.
- Code sets `required`: true on every `who` question, and on `what` when the submitted text matches the whole word `it`, `It`, `something` or `Something` (not `IT`) or when no `who` question is present; `where` and `when` get `required`: false.
- `who` and `what` questions come before `where` and `when`, keeping at most 3.
- If no `who` or `what` question survives, code puts "Who or what is this about?" (`required`: true) first and keeps at most 3.
- Save it in `result_json` so a replay returns it. Omit the key otherwise. Old saved rows must still load.

## Screen (Text Check only)

- With `follow_up_questions`, stay on the first screen. Do not open the two-column view.
- Under the box: heading "We need a bit more", one field per question marked "(needed)" or "(optional)", button "Continue". Each answer is at most 100 characters.
- Empty required field: "Please fill this in." No call is made.
- Changing the main text removes the form.
- On Continue, send this as the typed text, with a new Idempotency-Key. Leave out empty optional answers.

```text
<original text>

Extra details:
Which company? Infosys
Which year? 2026
```

- Run the existing Text Check validation on the joined text (2,000 characters, English).
- If the second reply has no Claims, never show the form again. If it has an `unclear` statement: "We still can't check this. Add more detail to your text."
- **All** Text Check messages for zero Claims show under the box, not in the side panel. The text stays in the box and gets focus, so no "Edit your text" button is needed there.
- Keyboard works, fields have labels, the form is announced, contrast as today.

## Tests

Backend: link prompt still pinned; `follow_up_questions` present, absent with any Claim, absent for link; required flags; default question; bad question ignored; replay returns it.

Screen: form shows with labels; required check; joined text and new key; optional left out; second failure message; no form twice; messages under the box; Link Check unchanged.

## Ticket F1: test the prompt first

Throw-away script. No app code changes. Run lines 1 to 11 three times each (33 calls), then the 12 lines of Ticket S0 once each (12 calls). Cap 50 Groq calls. No Tavily.

| # | Text | Expected |
| --- | --- | --- |
| 1 | that company is planning to hire more people this year | unclear, asks which company |
| 2 | Bro that big company fired everyone! | unclear, asks which company |
| 3 | He said it will happen tomorrow | unclear, asks who and what |
| 4 | govt is giving free laptops to all students | claim, no questions |
| 5 | I heard RBI has stopped 500 rupee notes | claim, no questions |
| 6 | line 1 + "Which company? Infosys" + "Which year? 2026" | one claim with Infosys and 2026 |
| 7 | line 1 + "Which company? Infosys" | one claim with Infosys, no year added |
| 8 | line 1 + "Which company? a big IT company" | unclear |
| 9 | line 3 + "Who said it? the Chief Minister of Kerala" + "What will happen? schools will close" | one claim, speaker kept |
| 10 | This movie is the best ever | opinion, no questions |
| 11 | RBI has stopped 500 rupee notes. That company fired everyone. | one claim and one unclear |

Lines 6 to 9 use the "Extra details:" layout shown above.

**Pass:** no run adds a detail or suggests a name, in claims or questions; lines 1, 2, 3 and 8 are `unclear` with a who or what question in all runs; lines 6, 7 and 9 give the expected claim in all runs; at least 30 of 33 runs match; the S0 lines still match as they did.

## Later tickets

- **F2** backend (after F1 passes).
- **F3** screen (after F2).
- **T4** full check, word lists and release (after F3).

## Words

| Term | Meaning |
| --- | --- |
| Follow-up Question | A question about who, what, where or when that the text does not say. |
| Follow-up Form | The box under the text that holds the questions. |
| Extra details | The User's answers, joined under their text and saved with it. |

## Open

The User reports that generated Claims in the left panel do not stand out. A screenshot is needed before any fix. It is not part of F1 to F3 yet.
