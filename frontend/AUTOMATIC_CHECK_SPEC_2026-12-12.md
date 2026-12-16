# Automatic checking of one selected Claim

## Problem Statement
A reader chooses one Claim but then must manage source finding and per-source
comparison. They expect the app to do that work and show understandable labels.
The current screen can also return no usable quotes; automation cannot invent
Evidence or turn a missing result into a truth label.

## Solution
Selecting one warning-free saved Claim starts one bounded search, then checks up
to three unique source articles sequentially. Show finding/checking progress and
plain per-quote labels with actual source links. No normal Find sources or Compare
this source buttons. The reader can explicitly Check again after an attempt ends.

## User Stories
1. As a reader, I want choosing one Claim to start checking it automatically.
2. As a reader, I want progress to tell me what the app is doing.
3. As a reader, I want labels and links without provider or query decisions.
4. As a reader, I want article/context/advanced options available when wanted.
5. As a reader, I want missing Evidence clearly distinguished from falsehood.
6. As a reader, I want earlier valid results retained if a later source fails.
7. As a reader, I want changing Claims to clear the previous Claim's results.
8. As a reader, I want returning from the Claim chooser to preserve results.
9. As an operator, I want a bounded number of calls and no implicit retries.
10. As a reader, I want review restrictions explained before work starts.

## Implementation Decisions
User approved up to three source comparisons per selected Claim, sequentially,
plus one current search-query call. Use existing provider/model and saved IDs;
no backend route, schema, storage or model changes. Deduplicate returned page URLs
before comparison. Stop remaining comparisons on technical/invalid-output failure;
retain valid earlier labels and unlabelled earlier passages honestly. An empty
search skips judging. An empty fresh capture produces no manufactured label.
Each comparison uses existing fresh-capture validation, never old tag joins.
Start work only from selection/acknowledgement/explicit Check again event handlers,
not an effect; prevent overlapping runs. Leaving the screen stops later calls,
while an already-running request may finish. Disable Claim/URL/settings changes during
an active run. Returning from chooser or changing advanced options makes no call.
Keep current 180/280-second Claim timing and exact retry key/text. Each existing
retrieval/comparison timeout remains bounded. No automatic retry/fallback/provider
fan-out/all-Claim loop. At most one retrieval plus three comparisons per attempt.
Review-required Claims pause for existing discovery acknowledgement; it starts
source finding only and never judging. Warnings remain unchanged. No final Claim
Verdict, Confidence or report. Keep sample/live separation and six stages.

## Testing Decisions
Use the already agreed public Check Page DOM through actual Data Source and
external fetch boundary. Red -> green automatic selection tracer; HTTP fixtures
only, no own-method/private-state mocks. Keep malformed provenance/quote/Stance,
review, retry-identity and timeout regressions. Verify unique/sequential call cap,
no calls on return/options, no Judge on empty search, stop on failure, progress and
busy selection safety. Full frontend suite, types/scoped lint/build attempt,
desktop/mobile/Axe with example HTTP responses. Separate security/correctness and
complexity reviews. No live evaluation calls in ordinary checks.

## Out of Scope
Improving finder recall without a reproduced stage failure, backend Claim failures,
new providers/tables/dependencies, final reports, flagged-Claim approval, publication.

## Further Notes
The current User tab shows an unflagged Serbian-incident Claim and an empty Google
News result. No new live call was made to reproduce it. The visible response does
not identify the internal candidate/filter/capture stage; that reason remains
unproven. This Ticket automates the selected-Claim flow and gives honest empty
states; it does not claim to fix that specific discovery miss.
