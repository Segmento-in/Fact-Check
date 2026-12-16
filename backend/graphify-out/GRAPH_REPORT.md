# Graph Report - backend  (2026-12-12)

## Corpus Check
- 74 files · ~48,378 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1397 nodes · 2785 edges · 95 communities (77 shown, 18 thin omitted)
- Extraction: 66% EXTRACTED · 34% INFERRED · 0% AMBIGUOUS · INFERRED: 938 edges (avg confidence: 0.69)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_Community 0|Community 0]]
- [[_COMMUNITY_Community 1|Community 1]]
- [[_COMMUNITY_Community 2|Community 2]]
- [[_COMMUNITY_Community 3|Community 3]]
- [[_COMMUNITY_Community 4|Community 4]]
- [[_COMMUNITY_Community 5|Community 5]]
- [[_COMMUNITY_Community 6|Community 6]]
- [[_COMMUNITY_Community 7|Community 7]]
- [[_COMMUNITY_Community 8|Community 8]]
- [[_COMMUNITY_Community 9|Community 9]]
- [[_COMMUNITY_Community 10|Community 10]]
- [[_COMMUNITY_Community 11|Community 11]]
- [[_COMMUNITY_Community 12|Community 12]]
- [[_COMMUNITY_Community 13|Community 13]]
- [[_COMMUNITY_Community 14|Community 14]]
- [[_COMMUNITY_Community 17|Community 17]]
- [[_COMMUNITY_Community 18|Community 18]]
- [[_COMMUNITY_Community 19|Community 19]]
- [[_COMMUNITY_Community 20|Community 20]]
- [[_COMMUNITY_Community 21|Community 21]]
- [[_COMMUNITY_Community 22|Community 22]]
- [[_COMMUNITY_Community 23|Community 23]]
- [[_COMMUNITY_Community 24|Community 24]]
- [[_COMMUNITY_Community 25|Community 25]]
- [[_COMMUNITY_Community 26|Community 26]]
- [[_COMMUNITY_Community 27|Community 27]]
- [[_COMMUNITY_Community 28|Community 28]]
- [[_COMMUNITY_Community 29|Community 29]]
- [[_COMMUNITY_Community 30|Community 30]]
- [[_COMMUNITY_Community 31|Community 31]]
- [[_COMMUNITY_Community 32|Community 32]]
- [[_COMMUNITY_Community 33|Community 33]]
- [[_COMMUNITY_Community 34|Community 34]]
- [[_COMMUNITY_Community 35|Community 35]]
- [[_COMMUNITY_Community 38|Community 38]]
- [[_COMMUNITY_Community 39|Community 39]]
- [[_COMMUNITY_Community 40|Community 40]]
- [[_COMMUNITY_Community 41|Community 41]]
- [[_COMMUNITY_Community 42|Community 42]]
- [[_COMMUNITY_Community 43|Community 43]]
- [[_COMMUNITY_Community 44|Community 44]]
- [[_COMMUNITY_Community 45|Community 45]]
- [[_COMMUNITY_Community 46|Community 46]]
- [[_COMMUNITY_Community 47|Community 47]]
- [[_COMMUNITY_Community 48|Community 48]]
- [[_COMMUNITY_Community 49|Community 49]]
- [[_COMMUNITY_Community 50|Community 50]]
- [[_COMMUNITY_Community 51|Community 51]]
- [[_COMMUNITY_Community 52|Community 52]]
- [[_COMMUNITY_Community 53|Community 53]]
- [[_COMMUNITY_Community 54|Community 54]]
- [[_COMMUNITY_Community 55|Community 55]]
- [[_COMMUNITY_Community 56|Community 56]]
- [[_COMMUNITY_Community 57|Community 57]]
- [[_COMMUNITY_Community 58|Community 58]]
- [[_COMMUNITY_Community 59|Community 59]]
- [[_COMMUNITY_Community 60|Community 60]]
- [[_COMMUNITY_Community 61|Community 61]]
- [[_COMMUNITY_Community 62|Community 62]]
- [[_COMMUNITY_Community 63|Community 63]]
- [[_COMMUNITY_Community 64|Community 64]]
- [[_COMMUNITY_Community 65|Community 65]]
- [[_COMMUNITY_Community 66|Community 66]]
- [[_COMMUNITY_Community 67|Community 67]]
- [[_COMMUNITY_Community 68|Community 68]]
- [[_COMMUNITY_Community 69|Community 69]]
- [[_COMMUNITY_Community 70|Community 70]]
- [[_COMMUNITY_Community 71|Community 71]]
- [[_COMMUNITY_Community 72|Community 72]]
- [[_COMMUNITY_Community 73|Community 73]]
- [[_COMMUNITY_Community 74|Community 74]]
- [[_COMMUNITY_Community 76|Community 76]]
- [[_COMMUNITY_Community 77|Community 77]]
- [[_COMMUNITY_Community 78|Community 78]]
- [[_COMMUNITY_Community 79|Community 79]]
- [[_COMMUNITY_Community 80|Community 80]]
- [[_COMMUNITY_Community 81|Community 81]]
- [[_COMMUNITY_Community 82|Community 82]]
- [[_COMMUNITY_Community 83|Community 83]]
- [[_COMMUNITY_Community 84|Community 84]]
- [[_COMMUNITY_Community 85|Community 85]]
- [[_COMMUNITY_Community 86|Community 86]]
- [[_COMMUNITY_Community 87|Community 87]]
- [[_COMMUNITY_Community 88|Community 88]]
- [[_COMMUNITY_Community 89|Community 89]]
- [[_COMMUNITY_Community 90|Community 90]]
- [[_COMMUNITY_Community 91|Community 91]]
- [[_COMMUNITY_Community 92|Community 92]]
- [[_COMMUNITY_Community 93|Community 93]]
- [[_COMMUNITY_Community 94|Community 94]]

## God Nodes (most connected - your core abstractions)
1. `search()` - 132 edges
2. `Settings` - 91 edges
3. `saved_text()` - 85 edges
4. `saved_claim()` - 58 edges
5. `ContentExtractionService` - 49 edges
6. `StrictModel` - 48 edges
7. `post_text()` - 46 edges
8. `post()` - 44 edges
9. `get()` - 44 edges
10. `item()` - 42 edges

## Surprising Connections (you probably didn't know these)
- `test_articles_medium_client_failure_does_not_crash_endpoint()` --calls--> `IngestionService`  [INFERRED]
  tests/test_contract_and_api.py → app/ingestion/service.py
- `test_identical_saved_content_cannot_be_used_as_its_own_corroboration()` --calls--> `sentences()`  [INFERRED]
  tests/test_evidence_passages.py → app/claim_extraction.py
- `FakeSource` --uses--> `Settings`  [INFERRED]
  tests/test_ingestion.py → app/config.py
- `test_fixture_page_returns_ok_and_contains_known_sentence()` --calls--> `Settings`  [INFERRED]
  tests/test_article_text.py → app/config.py
- `test_nav_menu_and_cookie_banner_are_not_in_extracted_text()` --calls--> `Settings`  [INFERRED]
  tests/test_article_text.py → app/config.py

## Communities (95 total, 18 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.06
Nodes (34): A-focused, A-full, A-green, A-red, Actual commands and results, Approved scope, B-focused, B-full (+26 more)

### Community 1 - "Community 1"
Cohesion: 0.08
Nodes (30): HackerNewsFeed, Hacker News feed ingestion module. Maintained for backward compatibility. Re-exp, Feed that reads stories from the Hacker News API and converts them into Articles, Fetch top stories from Hacker News.          Args:             limit: Maximum nu, Test 4: A job item and a comment item are skipped., Test 1: Story with a URL becomes an Article with the right fields., Test 5: A null item (raw JSON null), a deleted item, and a dead item are skipped, Test 6: A URL not starting with http is skipped. (+22 more)

### Community 2 - "Community 2"
Cohesion: 0.11
Nodes (29): NewsAPIIngestionSource, Adapted from Pulse's NewsAPIProvider request and field mapping., extract(), provider(), Public Claim Extraction behavior under bounded external provider limits., test_bad_retry_hints_do_not_trigger_a_guessed_wait_or_expose_provider_errors(), test_complete_article_survives_provider_work_limit_without_losing_global_locations(), test_current_configured_model_uses_only_its_supported_reasoning_control() (+21 more)

### Community 3 - "Community 3"
Cohesion: 0.08
Nodes (24): neutral, refutes, supports, load_time_seconds, max_latency_ms, mean_latency_ms, model_arg, model_name (+16 more)

### Community 4 - "Community 4"
Cohesion: 0.12
Nodes (21): is_trusted_domain(), Trusted sources list and domain verification utilities., Check if a host matches a trusted source domain or is a valid subdomain of one., Check if a host matches a trusted source domain or is a valid subdomain of one., Check if a host matches a trusted source domain or is a valid subdomain of one., build_gdelt_query(), build_google_news_query(), fetch_hn_queries() (+13 more)

### Community 5 - "Community 5"
Cohesion: 0.07
Nodes (28): details, gdelt, google_news, candidate, errors, errors_count, extractions_ok, mean_latency_ms (+20 more)

### Community 6 - "Community 6"
Cohesion: 0.05
Nodes (130): APIRoute, checked_saved(), ClaimExtractionRequest, ClaimExtractionResponse, ClaimIssue, ClaimRecord, ClaimsRoute, extract_claims() (+122 more)

### Community 7 - "Community 7"
Cohesion: 0.27
Nodes (4): PageMetadata, Explicit publisher metadata only; no URL/date guessing or script execution., read_page_metadata(), HTMLParser

### Community 8 - "Community 8"
Cohesion: 0.52
Nodes (6): get_process_ram_mb(), load_deberta(), load_minicheck(), main(), predict_deberta(), predict_minicheck()

### Community 17 - "Community 17"
Cohesion: 0.14
Nodes (18): FakeSource, source=None calls both Feeds and interleaves their Articles., source='medium' calls only the Medium fake., source='hackernews' returns only Hacker News even with a mixed default., DEFAULT_FEED set to 'medium' via settings makes source=None call Medium only., Test that MediumIngestionSource parses XML, extracts images, and cleans URLs., Test that MediumIngestionSource parses XML, extracts images, and cleans URLs., Test that HTTP 429 returns empty list without raising exception. (+10 more)

### Community 24 - "Community 24"
Cohesion: 0.06
Nodes (37): ExtractionResult, Result of extracting readable article text from a web page., Result of extracting readable article text from a web page., Result of extracting readable article text from a web page., ArticleTextExtractor, Extracts readable article text from web pages using trafilatura., Fetch web page and extract its main article text.          Never raises an excep, Reuse main-text parsing after HTML has already been fetched safely. (+29 more)

### Community 25 - "Community 25"
Cohesion: 0.07
Nodes (27): Approved retrieval boundary - 2026-12-01, Article Text component boundary - 2026-12-01, Candidate Page search boundary - 2026-11-29, Claim persistence boundary — 2026-11-29, Claim-reference warning boundary - 2026-12-01, Claim restoration warning meanings - 2026-12-01, Example dialogue, Feed configuration and availability (+19 more)

### Community 26 - "Community 26"
Cohesion: 0.14
Nodes (12): block_real_network(), network_leaks(), Network guard v2: patches getaddrinfo, records blocked hosts, and asserts no lea, Fixture providing the list of blocked hosts attempted during a test., Fixture providing the list of blocked hosts attempted during a test., Fixture providing the list of blocked hosts attempted during a test., Fixture providing the list of blocked hosts attempted during a test., Network guard v2: patches getaddrinfo, records blocked hosts, and asserts no lea (+4 more)

### Community 27 - "Community 27"
Cohesion: 0.08
Nodes (55): clean_article_text(), ContentExtractionResponse, ContentExtractionService, extract_content(), get_content_extraction_service(), Stage 1 API: a submitted Article link becomes cleaned Article Text., Normalize whitespace, preserving wording, numbers, punctuation and Unicode., Normalize whitespace, preserving wording, numbers, punctuation and Unicode. (+47 more)

### Community 28 - "Community 28"
Cohesion: 0.09
Nodes (57): item(), post_text(), proposals(), Public Claims API behavior. Provider HTTP is replaced, never application logic., test_arbitrary_clipped_attribution_keeps_the_original_sentence(), test_busy_claim_workers_are_bounded_and_recover(), test_clipping_a_negation_cannot_create_an_affirmative_claim(), test_conflicting_duplicate_classifications_are_not_accepted() (+49 more)

### Community 29 - "Community 29"
Cohesion: 0.12
Nodes (10): Article, Article model representing an ingested news article., FakeIngestionService, test_api_articles_returns_reports_in_order_with_checked_false(), test_articles_medium_client_failure_does_not_crash_endpoint(), test_articles_source_medium_returns_articles_checked_false(), test_extraction_concurrency_cap_is_enforced(), test_failed_extraction_statuses_passed_through_and_article_preserved() (+2 more)

### Community 30 - "Community 30"
Cohesion: 0.12
Nodes (17): Backend deliberate limits, Backend extraction debt, Bounded Query Planner slice, Bounded retrieval review - 2026-12-01, C1.2 debt review and corrections - 2026-12-01, Candidate Page search slice, Claim Extraction slice, Claim persistence slice (+9 more)

### Community 31 - "Community 31"
Cohesion: 0.12
Nodes (15): API, code:json ({"url": "https://publisher.example/article"}), code:json ({), code:powershell (.\.venv\Scripts\python.exe -m pytest tests/test_content_extr), code:powershell (graphify update .), code:powershell (Invoke-RestMethod -Method Post -Uri 'http://localhost:8000/a), Existing configuration, Implementation (+7 more)

### Community 32 - "Community 32"
Cohesion: 0.14
Nodes (13): API, Article Text to grounded Claims, code:json ({"text":"Delhi is the capital of India. Mumbai is in Maharas), code:powershell (.\.venv\Scripts\python.exe -m pytest tests/test_claim_extrac), Configuration, Failures and bounds, Method and Claim Fence, Missing-reference correction - 2026-12-01 (+5 more)

### Community 33 - "Community 33"
Cohesion: 0.14
Nodes (13): Evidence discovery through the public API; external HTTP boundaries only., test_empty_newsdata_is_honest_and_does_not_fall_back_to_another_provider(), test_malformed_newsdata_v2_reply_is_not_a_successful_empty_result(), test_missing_newsdata_key_stops_before_planning_or_search(), test_newsdata_failures_do_not_leak_query_authentication_or_private_body(), test_newsdata_overlong_query_is_rejected_intact_before_search(), test_newsdata_searches_with_existing_key_and_keeps_only_approved_original_urls(), test_newsdata_second_query_failure_discards_partial_candidates() (+5 more)

### Community 34 - "Community 34"
Cohesion: 0.33
Nodes (5): Additional Feed providers, Agreed behavior, code:dotenv (NEXT_PUBLIC_DATA_SOURCE=live), Environment files, Provider documentation checked

### Community 40 - "Community 40"
Cohesion: 0.11
Nodes (18): Approved schema-2 provenance extension - 2026-12-01, code:dotenv (APPWRITE_ENDPOINT=https://nyc.cloud.appwrite.io/v1), code:powershell (.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload ), code:powershell (.\.venv\Scripts\python.exe -m pytest tests/test_claim_storag), code:powershell ($claimRequestKey = [guid]::NewGuid().ToString()), Configure privately, `fact_checker_claims`, `fact_checker_content` (+10 more)

### Community 41 - "Community 41"
Cohesion: 0.2
Nodes (9): Approved schema-2 provenance extension - 2026-12-01, Claim persistence: local/dev specification, Further Notes, Implementation Decisions, Out of Scope, Problem Statement, Solution, Testing Decisions (+1 more)

### Community 42 - "Community 42"
Cohesion: 0.1
Nodes (28): plan_for(), Query-shape regression through public HTTP; external services mocked only., Proposed external model reply. Expected API expressions stay literal., test_a_broader_query_cannot_be_one_relative_time_phrase(), test_broader_search_cannot_replace_or_add_to_focused_anchors(), test_broader_subset_cannot_drop_declared_subject_or_context(), test_equivalent_reordered_queries_spend_one_search_only(), test_generic_actions_and_time_terms_alone_do_not_spend_search_quota() (+20 more)

### Community 43 - "Community 43"
Cohesion: 0.22
Nodes (8): Further Notes, Implementation Decisions, Out of Scope, Problem Statement, Solution, Testing Decisions, Ticket 2a: Wikipedia background discovery of trusted publisher URLs, User Stories

### Community 44 - "Community 44"
Cohesion: 0.33
Nodes (5): code:text (HTTP status: 202), Discovery provider evaluation - 2026-11-30, DuckDuckGo HTML: parked, NewsAPI: limited existing live proof, Wikipedia: next approved adapter

### Community 45 - "Community 45"
Cohesion: 0.33
Nodes (5): Contract, Important limits, Requests and limits, Verification, Wikipedia outbound-link discovery - local/dev

### Community 46 - "Community 46"
Cohesion: 0.1
Nodes (34): choice_fixture(), Public search behavior. Replace external Appwrite, Groq and search HTTP only., External fixture intent is literal text; model wire replies contain IDs only., test_article_instructions_stay_in_data_and_cannot_change_research_policy(), test_candidate_limit_is_visible_in_wikipedia_filter_counts(), test_default_claim_model_is_reused_when_query_override_is_absent(), test_default_deterministic_search_spends_no_planner_quota(), test_duplicate_model_queries_are_searched_once() (+26 more)

### Community 47 - "Community 47"
Cohesion: 0.12
Nodes (15): Approved coverage repair - 2026-11-30, Approved Query Planner extension - 2026-11-30, Approved request-local discovery acknowledgement - 2026-12-01, code:dotenv (EVIDENCE_SEARCH_ENABLED=true), code:powershell (.\.venv\Scripts\python.exe -m pytest -q), Configuration, Failure contract, LLM query-quality correction (+7 more)

### Community 48 - "Community 48"
Cohesion: 0.33
Nodes (5): code:text (python run_offline_tests.py -q tests/test_wikipedia_discover), code:text (python run_offline_tests.py -q), Fresh offline proof, Live evidence and outstanding checks, Wikipedia discovery validation - 2026-11-30

### Community 49 - "Community 49"
Cohesion: 0.25
Nodes (4): get_article_extractor(), get_hn_feed(), get_ingestion_service(), test_ingestion_dependency_keeps_one_service_for_provider_cooldowns()

### Community 50 - "Community 50"
Cohesion: 0.22
Nodes (8): Claim storage live validation — 2026-11-29, code:text (.\.venv\Scripts\python.exe -m pytest -q), code:text (Status        : ok), code:text (ReadAfterRestart   : ok), Completion and limits, Independent Appwrite metadata check, Native user test and installation proof, Real endpoint smoke proof

### Community 51 - "Community 51"
Cohesion: 0.17
Nodes (11): Approved coverage repair - 2026-11-30, Approved extension - 2026-11-30, Approved Query Planner extension - 2026-11-30, Further Notes, Implementation Decisions, Out of Scope, Problem Statement, Solution (+3 more)

### Community 52 - "Community 52"
Cohesion: 0.22
Nodes (9): health_check(), Basic health check endpoint., Basic health check endpoint., Basic health check endpoint., Basic health check endpoint., Basic health check endpoint., Basic health check endpoint., Basic health check endpoint. (+1 more)

### Community 53 - "Community 53"
Cohesion: 0.06
Nodes (63): Safe rejection facts through HTTP; no live provider requests., test_exact_quote_location_rejections_identify_the_real_passage(), test_existing_detail_rejections_are_observable_without_loosening_fence(), test_later_invalid_entry_discards_all_labels_and_identifies_its_tag(), test_omitted_qualifying_context_identifies_existing_fence_rule(), test_other_outcomes_do_not_claim_a_judge_validation_issue(), test_rejected_quote_identifies_fixed_rule_and_real_tag_without_echoing_draft(), test_unexpected_client_value_failure_has_only_generic_safe_diagnostic() (+55 more)

### Community 54 - "Community 54"
Cohesion: 0.33
Nodes (5): Candidate Page search validation - 2026-11-29, code:text (python run_offline_tests.py -q tests/test_evidence_search.py), code:text (python run_offline_tests.py -q), Still required, Verified now

### Community 55 - "Community 55"
Cohesion: 0.22
Nodes (8): Further Notes, Implementation Decisions, Out of Scope, Problem Statement, Solution, Testing Decisions, Ticket 2b.1: short Search Queries with retained context, User Stories

### Community 56 - "Community 56"
Cohesion: 0.4
Nodes (4): code:text (python run_record.py baseline -q), Fresh actual command output, Live evidence and limits, Query-quality validation - 2026-11-30 (Asia/Kolkata)

### Community 57 - "Community 57"
Cohesion: 0.14
Nodes (24): capture(), Capture public HTTP behavior; only network/DNS boundaries are replaced., test_approved_redirect_keeps_requested_and_final_urls(), test_capture_failures_do_not_create_page_text(), test_capture_requires_explicit_opt_in(), test_capture_returns_real_text_and_explicit_publication_provenance(), test_current_page_jsonld_publication_is_used_without_modified_date(), test_ineligible_destination_is_blocked_before_dns() (+16 more)

### Community 58 - "Community 58"
Cohesion: 0.15
Nodes (12): Approved coverage repair - 2026-11-30, Bounded Query Planner - 2026-11-30, code:json ({), Current extension: bounded event prefix - 2026-12-02, Explicit planning failures, Limits and configuration, Planning and grounding, Query-quality extension - 2026-11-30 (+4 more)

### Community 59 - "Community 59"
Cohesion: 0.18
Nodes (10): Approved coverage repair - 2026-11-30, Approved query-quality correction, Further Notes, Implementation Decisions, Out of Scope, Problem Statement, Solution, Testing Decisions (+2 more)

### Community 60 - "Community 60"
Cohesion: 0.5
Nodes (3): Development case (already used for the correction), Query quality: live evaluation protocol, Small held-out trial

### Community 61 - "Community 61"
Cohesion: 0.33
Nodes (5): code:text (python run_record.py baseline -q), Fresh results, Live evidence, kept separate, Query Planner validation - 2026-11-30 (Asia/Kolkata), What the tests establish

### Community 62 - "Community 62"
Cohesion: 0.21
Nodes (7): MediumIngestionSource, Ingestion source that pulls articles from Medium RSS feeds by topic tags.     Mi, Ingestion source that pulls articles from Medium RSS feeds by topic tags.     Mi, Fetch articles across configured Medium tags concurrently.          Args:, Fetch articles across configured Medium tags concurrently.          Args:, test_medium_concurrency_is_bounded_and_one_failed_tag_keeps_other_topics(), test_medium_topics_interleave_and_deduplicate_tracking_urls()

### Community 63 - "Community 63"
Cohesion: 0.19
Nodes (25): Search through the public HTTP API; replace external HTTP only., saved(), search(), test_ambiguous_claim_stays_flagged_and_does_not_spend_search_quota(), test_disabled_or_unconfigured_search_spends_no_provider_quota(), test_discovery_rejects_lookalikes_unsafe_and_wrapper_urls_and_merges_duplicates(), test_excess_search_is_busy_without_queueing_or_spending_provider_quota(), test_invalid_request_does_not_echo_supplied_text_or_override_saved_claim() (+17 more)

### Community 65 - "Community 65"
Cohesion: 0.25
Nodes (3): ABC, BaseIngestionSource, Abstract base class for all news and claim ingestion sources.

### Community 66 - "Community 66"
Cohesion: 0.22
Nodes (8): Further Notes, Implementation Decisions, Out of Scope, Problem Statement, Solution, Testing Decisions, Ticket 2c: approved-source coverage and NewsData discovery, User Stories

### Community 67 - "Community 67"
Cohesion: 0.22
Nodes (8): Further Notes, HT Article Text boundaries - approved correction, 2026-12-01, Implementation Decisions, Out of Scope, Problem Statement, Solution, Testing Decisions, User Stories

### Community 68 - "Community 68"
Cohesion: 0.08
Nodes (45): Proposal provenance at the public Claims HTTP boundary., test_corrupt_saved_proposal_provenance_is_rejected_through_read_api(), test_provenance_schema_two_survives_saved_reload_and_exact_retry(), test_legacy_schema_one_reference_flags_are_read_and_replayed_unchanged(), AppwriteHTTP, get(), post(), Public API behavior; only external Groq and Appwrite HTTP are replaced. (+37 more)

### Community 69 - "Community 69"
Cohesion: 0.17
Nodes (21): Public API behavior; replace external Appwrite/Groq/Wikipedia HTTP only., saved(), test_ambiguous_claim_cannot_use_wikipedia_to_bypass_review(), test_claim_search_syntax_is_quoted_as_data_not_an_extra_api_parameter(), test_concurrent_wikipedia_search_returns_busy_without_parallel_api_calls(), test_control_characters_in_discovery_titles_are_not_accepted_as_page_metadata(), test_duplicate_original_url_keeps_both_discovery_pages_without_claiming_independence(), test_failed_second_query_discards_partial_wikipedia_candidates() (+13 more)

### Community 70 - "Community 70"
Cohesion: 0.33
Nodes (5): Actual diagnosis, code:text (python run_record.py baseline -q), Evidence coverage validation - 2026-11-30 (Asia/Kolkata), Fresh actual command output, Live access limitation

### Community 71 - "Community 71"
Cohesion: 0.38
Nodes (4): HackerNewsIngestionSource, Ingestion source that pulls stories from the Hacker News API into Articles., Fetch top stories from Hacker News bounded by settings limits., test_hackernews_backfills_deleted_self_posts_and_duplicate_urls_in_rank_order()

### Community 72 - "Community 72"
Cohesion: 0.2
Nodes (9): Actual isolated checks, Approved narrow contract, Baseline provenance, Claim-reference correction: contract and validation - 2026-12-01, code:powershell (& '<repo>\backend\.venv\Scripts\python.exe' -B '<WORK>\run_o), code:text (.\.venv\Scripts\python.exe -m pytest -q), Delivery limits, Separate reviews (+1 more)

### Community 74 - "Community 74"
Cohesion: 0.22
Nodes (8): Actual commands and results, Baseline and scope, code:powershell ($w = 'C:\Users\Dell\Documents\ChatGPT\Fact checking app\ht-b), code:powershell (& 'C:\Program Files\Python312\python.exe' -B "$w\refresh_gra), HT Article Text boundaries: proof and review - 2026-12-01, Limits and closure, Separate reviews, Structural graph refresh

### Community 76 - "Community 76"
Cohesion: 0.22
Nodes (8): code:powershell ($w = 'C:\Users\Dell\Documents\ChatGPT\Fact checking app\evid), Commands and actual output, Evidence Retrieval continuation: actual proof and limits - 2026-12-01, Existing Appwrite version-column migration receipt, Graph and glossary/debt artifacts, Native baseline versus current delivery, Remaining closure and limits, Security/correctness and separate complexity review

### Community 77 - "Community 77"
Cohesion: 0.17
Nodes (14): google_reply(), Experimental Google discovery through public HTTP; external fixtures only., resolution_reply(), rss_items(), test_each_google_response_has_an_explicit_byte_ceiling(), test_global_discovery_deadline_reports_unknown_subrequest_and_releases_capacity(), test_google_budget_caps_feed_items_page_reads_and_batch_calls(), test_google_failures_stop_without_retry_fallback_or_fake_empty_result() (+6 more)

### Community 78 - "Community 78"
Cohesion: 0.25
Nodes (8): get_trusted_sources(), Return the list of trusted sources for fact-checking., Return the list of trusted sources for fact-checking., Return the list of trusted sources for fact-checking., Return the list of trusted sources for fact-checking., Basic health check endpoint., Return the list of trusted sources for fact-checking., Return the list of trusted sources for fact-checking.

### Community 79 - "Community 79"
Cohesion: 0.4
Nodes (4): Approved bounded passages, Copy Groups and retrieval, code:json ({"content_id":"<saved Content ID>","claim_id":"<saved Claim ), code:json ({"content_id":"<saved Content ID>","claim_id":"<saved Claim ), Request examples

### Community 80 - "Community 80"
Cohesion: 0.5
Nodes (3): F1: safe publisher page capture, Measured HT text boundary correction - 2026-12-01, Usage

### Community 81 - "Community 81"
Cohesion: 0.19
Nodes (10): IngestionService, Global Ingestion Orchestrator.     Manages and coordinates multiple claim/articl, Global Ingestion Orchestrator.     Manages and coordinates multiple claim/articl, Fetch articles from one or all registered ingestion sources.          Args:, Fetch articles from one or all registered ingestion sources.          Args:, feed_handler(), medium_xml(), test_healthy_provider_fills_mixed_feed_when_other_provider_fails() (+2 more)

### Community 82 - "Community 82"
Cohesion: 0.4
Nodes (5): API response model for GET /api/trusted-sources., API response model for GET /api/trusted-sources., API response model for GET /api/trusted-sources., API response model for GET /api/trusted-sources., TrustedSourcesResponse

### Community 83 - "Community 83"
Cohesion: 0.29
Nodes (6): Bounded event-query broadening, Contract and implementation, Delivery guard validation, Observed problem, Separate reviews and limits, Verification

### Community 84 - "Community 84"
Cohesion: 0.29
Nodes (6): Contracts and budgets, Existing state and evidence, First working version: one selected Claim, Out of scope, Stop rule and remaining decisions, User behavior

### Community 86 - "Community 86"
Cohesion: 0.1
Nodes (22): get_articles(), Fetch Articles across configured Feeds with extracted text status.      Returns, Fetch Articles across configured Feeds with extracted text status.      Returns, Fetch Articles across configured Feeds with extracted text status.      Returns, Fetch Articles across configured Feeds with extracted text status.      Returns, Fetch Articles across configured Feeds with extracted text status.      Returns, Fetch Articles across configured Feeds with extracted text status.      Returns, Fetch Articles across configured Feeds with extracted text status.      Returns (+14 more)

### Community 87 - "Community 87"
Cohesion: 0.29
Nodes (6): Safe provider failure facts through public HTTP, never raw upstream details., test_groq_rate_limit_is_not_reported_as_a_newsdata_failure(), test_newsdata_rejection_reports_upstream_status_and_failed_scope_without_private_body(), test_provider_diagnostic_distinguishes_observed_failure_facts_without_retry(), test_second_batch_failure_reports_second_scope_without_partial_discovery(), test_success_does_not_report_a_provider_issue()

### Community 88 - "Community 88"
Cohesion: 0.33
Nodes (5): Safe planning failure diagnostics at the existing public search endpoint., test_each_shape_failure_identifies_rule_and_query_without_search(), test_exact_live_claim_accepts_grounded_name_and_event_with_curly_apostrophes(), test_generic_context_reports_rule_without_exposing_rejected_plan(), test_malformed_span_does_not_become_a_quality_diagnostic_or_leak_raw_model_text()

### Community 89 - "Community 89"
Cohesion: 0.11
Nodes (15): BaseIngestionSource, GoogleNewsIngestionSource, Adapted from Pulse's GoogleNewsRSSProvider and RSSParser image fallback order., HttpIngestionSource, article_url(), clean_text(), _fetch(), HttpIngestionSource (+7 more)

### Community 90 - "Community 90"
Cohesion: 0.29
Nodes (5): ArticlesResponse, API response model for GET /api/articles., API response model for GET /api/articles., API response model for GET /api/articles., API response model for GET /api/articles.

### Community 91 - "Community 91"
Cohesion: 0.4
Nodes (5): ClaimCheck, Ensure fetched_at is timezone-aware UTC., A factual claim extracted from an article and its verification verdict., A factual claim extracted from an article and its verification verdict., A factual claim extracted from an article and its verification verdict.

### Community 92 - "Community 92"
Cohesion: 0.4
Nodes (5): Evidence, A single piece of evidence retrieved from a source to verify a claim., A single piece of evidence retrieved from a source to verify a claim., A single piece of evidence retrieved from a source to verify a claim., A single piece of evidence retrieved from a source to verify a claim.

### Community 93 - "Community 93"
Cohesion: 0.4
Nodes (5): A verified, trusted source domain for factual corroboration., A verified, trusted source domain for factual corroboration., A verified, trusted source domain for factual corroboration., A verified, trusted source domain for factual corroboration., TrustedSource

### Community 94 - "Community 94"
Cohesion: 0.33
Nodes (6): extract(), Whole-request headroom at the public Claim Extraction HTTP seam., test_fourth_call_waits_when_prompt_plus_reply_exceeds_remaining_headroom(), test_full_reported_allowance_does_not_wait_for_an_unnecessarily_large_byte_estimate(), test_malformed_hint_does_not_invent_a_wait_or_crash(), test_whole_request_wait_past_deadline_returns_no_accepted_prefix()

## Knowledge Gaps
- **481 isolated node(s):** `Stage 2: propose Claims from supplied Article Text, without judging truth.`, `Appwrite TablesDB storage for grounded Claim Records; no Pulse routing.`, `Application settings loaded from environment or .env with safe defaults.`, `Stage 1 API: a submitted Article link becomes cleaned Article Text.`, `Normalize whitespace, preserving wording, numbers, punctuation and Unicode.` (+476 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **18 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Settings` connect `Community 6` to `Community 65`, `Community 1`, `Community 71`, `Community 81`, `Community 17`, `Community 24`, `Community 27`, `Community 62`?**
  _High betweenness centrality (0.160) - this node is a cross-community bridge._
- **Why does `retrieval_http()` connect `Community 27` to `Community 68`, `Community 53`?**
  _High betweenness centrality (0.138) - this node is a cross-community bridge._
- **Why does `ContentExtractionService` connect `Community 27` to `Community 24`, `Community 6`?**
  _High betweenness centrality (0.129) - this node is a cross-community bridge._
- **Are the 109 inferred relationships involving `search()` (e.g. with `test_new_reference_warning_blocks_search_before_planning_or_provider()` and `test_explicit_acknowledgement_allows_discovery_without_changing_saved_claim()`) actually correct?**
  _`search()` has 109 INFERRED edges - model-reasoned connections that need verification._
- **Are the 87 inferred relationships involving `Settings` (e.g. with `ClaimsRoute` and `StrictModel`) actually correct?**
  _`Settings` has 87 INFERRED edges - model-reasoned connections that need verification._
- **Are the 81 inferred relationships involving `saved_text()` (e.g. with `test_observed_generic_context_is_rejected_even_with_specific_names()` and `test_user_approved_regional_publishers_are_eligible_candidate_pages()`) actually correct?**
  _`saved_text()` has 81 INFERRED edges - model-reasoned connections that need verification._
- **Are the 48 inferred relationships involving `saved_claim()` (e.g. with `test_rejected_quote_identifies_fixed_rule_and_real_tag_without_echoing_draft()` and `test_wire_rejections_have_fixed_rules_without_private_payloads()`) actually correct?**
  _`saved_claim()` has 48 INFERRED edges - model-reasoned connections that need verification._
## Whole-request Claim pacing - 2026-12-12

Structural refresh for prompt-plus-reply pacing and approved 180/280 deadlines.
All original nodes preserved. Existing semantic/PDF knowledge is retained;
no semantic re-extraction or live AI check. See CLAIM_PACING_VALIDATION_2026-12-12.md.
