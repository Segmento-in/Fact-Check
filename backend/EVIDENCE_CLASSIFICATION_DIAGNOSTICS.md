# Classification rejection diagnostics

## HTTP contract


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


The existing pilot keeps one Judge call, no repair/retry/fallback, 2048 output tokens,
30-second Judge/60-second total ceilings and all-or-none labels. A diagnostic is
a technical failure fact, not a Stance or truth certificate.
