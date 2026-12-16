# Automatic selected-Claim check

User approved automatic search and up to three sequential source comparisons for
one selected Claim on 12 Dec 2026. This supersedes manual per-source actions for
the normal frontend flow. Existing Stage3/4 endpoints and fresh captured provenance
are reused. Six stages remain; Stage5/6 policy, Verdict/report/history remain out
of scope. No diagram modification, model/provider/table/dependency/backend change.

Selection event -> one retrieval -> up to three unique publisher URLs sequentially.
No mount effect, implicit retries, fallback or all-Claim processing. Stop remaining
comparisons on technical failure; show retained valid labels and honest unlabelled
passages. No Evidence means no Judge. Flagged Claims still pause for discovery
acknowledgement and cannot receive labels. Claim timing/retry identity preserved.

The public Check Page/fetch seam verifies the approved behavior and request budget
with synthetic external responses. No new live search or judging was performed.
The User's empty Serbian-incident search was observed read-only in Chrome; its
internal discovery/capture cause is not exposed by that screen and remains unknown.
Automation does not claim to repair recall, semantic quality or source independence.
