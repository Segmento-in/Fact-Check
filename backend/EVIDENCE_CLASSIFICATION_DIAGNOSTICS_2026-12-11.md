# D4.1: safe classification rejection diagnostics - 11 December 2026

## Why this change

The User's native 701 tests passed. One approved live classification request
captured a real 485-word HT page and three exact passages but returned generic
502/judge_invalid_response. Saved records were unchanged. The actual failed
validation rule and provider tokens were unavailable; no specific live cause
was established. The one-attempt live budget is exhausted.

User approved resolving this observability gap, with embeddings and provider
changes put aside. This slice adds diagnostic facts only. It does not fix or
loosen the existing fence, including its separately reproduced apostrophe-style
false rejection. No new live request is made by this work.

## Additive HTTP contract

POST /api/evidence/classify retains its inputs, reasons/statuses, whole-call
failure semantics and no-store header. Only judge_invalid_response adds:

```json
{"judge_issue":{"rule":"quote_not_found","tag":"[E1]"}}
```

This is an illustrative diagnostic, not the prior live rejection's missing fact.
Rule is a code-owned fixed enum. Tag is null unless a real validated request-local
passage is identified. Unknown/duplicate model tags are never echoed. Successful
classification, empty passage selection, eligibility gates, capture failures,
configuration/provider/timeout failures omit judge_issue.

| Rule | Observed rejection |
| --- | --- |
| unexpected_status | Unexpected non-error upstream HTTP status |
| unsupported_encoding | Unsupported upstream response encoding |
| reply_too_large | Reply exceeded the existing 64 KiB cap |
| invalid_json | Malformed/undecodable JSON or duplicate JSON fields |
| invalid_envelope | Invalid choices/message structure, content type or role |
| reply_truncated | Provider finish_reason was length |
| incomplete_reply | Other non-final finish reason |
| refused_reply | Provider message contained a refusal |
| unexpected_tool_call | Message attempted a tool/function call |
| invalid_schema | Inner JSON failed the strict JudgeReply schema |
| tag_coverage | Wrong count, missing, unknown or duplicate passage tags |
| quote_not_found | Proposed quote was not exact passage text |
| quote_ambiguous | Proposed quote had more than one location in the passage |
| quote_boundary | Quote did not retain full source sentence boundaries |
| support_numbers_mismatch | Full-support quote missed existing numeric cues |
| support_names_mismatch | Full-support quote missed existing capitalized name cues |
| support_qualifiers_mismatch | Full-support qualifier cues differed |
| context_qualifier_omitted | Quote omitted existing qualifying passage context |
| invalid_response | A caught failure did not identify a more specific rule |

Only the first observed rejection is reported. No missing name/number, model
quote, raw field/error value, provider body, prompt, draft or exception text is
added to diagnostics/logs. These are technical facts, not Stances, truth labels,
review resolution or semantic correctness certificates. Any invalid item still
rejects the whole call and returns zero accepted classifications.

## Preserved behavior

Same model/prompt/schema request, one Judge call, 2048 output tokens, 12k input
characters, 64 KiB reply, 30s Judge/60s total ceiling; no repair/retry/fallback.
Same saved Claim eligibility, source policy, exact original text, capture,
selection, offsets, dates/null metadata, local access and request capacity.
No dependency, table, frontend code, Source/provider, report or deployment work.

The original detail comparison and outgoing prompt/payload are checked unchanged
using AST comparisons. The equivalent support-detail loop reports which existing
check first rejects rather than one generic exception. The existing apostrophe
case still fails, now with support_names_mismatch; that does not establish it
caused the earlier unknown live result.

## Verification and next step

Public HTTP red-to-green tests use external Groq/Appwrite/publisher HTTP and DNS
fixtures only. They cover wire/schema/tag/quote/detail diagnostics, private-value
exclusion, stream bounds, whole-call rejection, saved reads and field omission.
Actual commands/results and separate reviews are recorded in the dated validation
note and delivery proof. No live quota used. Canonical Desktop receives CheckOnly
only; User installation/native tests/restart remain separate.

After installation and native checks, another explicit single live budget is
needed to observe the actual rejection rule. Do not infer the old cause, loosen
prompts, expand tokens or retry automatically. Six stages remain unchanged.
