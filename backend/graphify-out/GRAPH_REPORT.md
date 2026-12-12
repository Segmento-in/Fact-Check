# Graph Report - backend  (2026-12-12)

## Corpus Check
- 94 files · ~78,852 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1199 nodes · 2639 edges · 71 communities (55 shown, 16 thin omitted)
- Extraction: 64% EXTRACTED · 36% INFERRED · 0% AMBIGUOUS · INFERRED: 940 edges (avg confidence: 0.69)
- Token cost: host semantic-extraction usage unavailable; no external provider call.

## Community Hubs (Navigation)
- [[_COMMUNITY_Evidence finding|Evidence finding]]
- [[_COMMUNITY_Quote classification|Quote classification]]
- [[_COMMUNITY_Article capture|Article capture]]
- [[_COMMUNITY_Claim extraction|Claim extraction]]
- [[_COMMUNITY_Claim storage|Claim storage]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Claim extraction|Claim extraction]]
- [[_COMMUNITY_Search planning|Search planning]]
- [[_COMMUNITY_Feed delivery|Feed delivery]]
- [[_COMMUNITY_Search planning|Search planning]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Evidence finding|Evidence finding]]
- [[_COMMUNITY_Evidence finding|Evidence finding]]
- [[_COMMUNITY_Feed delivery|Feed delivery]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Shared contracts|Shared contracts]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Feed delivery|Feed delivery]]
- [[_COMMUNITY_Claim storage|Claim storage]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Article capture|Article capture]]
- [[_COMMUNITY_Evidence finding|Evidence finding]]
- [[_COMMUNITY_Evidence finding|Evidence finding]]
- [[_COMMUNITY_Article capture|Article capture]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Evidence finding|Evidence finding]]
- [[_COMMUNITY_Search planning|Search planning]]
- [[_COMMUNITY_Feed delivery|Feed delivery]]
- [[_COMMUNITY_Feed delivery|Feed delivery]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Claim extraction|Claim extraction]]
- [[_COMMUNITY_Feed delivery|Feed delivery]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Feed delivery|Feed delivery]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Search planning|Search planning]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Evidence finding|Evidence finding]]
- [[_COMMUNITY_Evidence finding|Evidence finding]]
- [[_COMMUNITY_Evidence finding|Evidence finding]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Feed delivery|Feed delivery]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Report contracts|Report contracts]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Feed delivery|Feed delivery]]
- [[_COMMUNITY_Feed delivery|Feed delivery]]
- [[_COMMUNITY_Feed delivery|Feed delivery]]
- [[_COMMUNITY_Feed delivery|Feed delivery]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]
- [[_COMMUNITY_Project vocabulary|Project vocabulary]]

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
- `Claim Fence` --semantically_similar_to--> `Exact sentence-preserving quote fence`  [INFERRED] [semantically similar]
  CLAIM_EXTRACTION.md → EVIDENCE_CLASSIFICATION.md
- `claim_issue failure diagnostics` --semantically_similar_to--> `judge_issue`  [INFERRED] [semantically similar]
  CLAIM_EXTRACTION.md → EVIDENCE_CLASSIFICATION_DIAGNOSTICS.md
- `test_identical_saved_content_cannot_be_used_as_its_own_corroboration()` --calls--> `sentences()`  [INFERRED]
  tests/test_evidence_passages.py → app/claim_extraction.py
- `FakeSource` --uses--> `Settings`  [INFERRED]
  tests/test_ingestion.py → app/config.py

## Hyperedges (group relationships)
- **Bounded selected-Claim flow with discovery-only acknowledgement and request-local comparisons** — ubiquitous_language_automatic_check, ubiquitous_language_claim_record, ubiquitous_language_discovery_acknowledgement, ubiquitous_language_source_comparison, ubiquitous_language_local_only_gate [EXTRACTED 1.00]
- **All groups validate before one atomic save; proposal provenance and warnings survive replay** — claim_extraction_claim_fence, claim_extraction_proposal_spans, claim_extraction_review_warnings, claim_extraction_atomic_storage, claim_extraction_bounded_model_work [EXTRACTED 1.00]

## Communities (71 total, 16 thin omitted)

### Community 0 - "Evidence finding"
Cohesion: 0.05
Nodes (129): APIRoute, checked_saved(), ClaimExtractionRequest, ClaimExtractionResponse, ClaimIssue, ClaimRecord, ClaimsRoute, extract_claims() (+121 more)

### Community 1 - "Quote classification"
Cohesion: 0.06
Nodes (63): Safe rejection facts through HTTP; no live provider requests., test_exact_quote_location_rejections_identify_the_real_passage(), test_existing_detail_rejections_are_observable_without_loosening_fence(), test_later_invalid_entry_discards_all_labels_and_identifies_its_tag(), test_omitted_qualifying_context_identifies_existing_fence_rule(), test_other_outcomes_do_not_claim_a_judge_validation_issue(), test_rejected_quote_identifies_fixed_rule_and_real_tag_without_echoing_draft(), test_unexpected_client_value_failure_has_only_generic_safe_diagnostic() (+55 more)

### Community 2 - "Article capture"
Cohesion: 0.08
Nodes (51): clean_article_text(), ContentExtractionResponse, ContentExtractionService, extract_content(), get_content_extraction_service(), Stage 1 API: a submitted Article link becomes cleaned Article Text., Normalize whitespace, preserving wording, numbers, punctuation and Unicode., Normalize whitespace, preserving wording, numbers, punctuation and Unicode. (+43 more)

### Community 3 - "Claim extraction"
Cohesion: 0.09
Nodes (57): item(), post_text(), proposals(), Public Claims API behavior. Provider HTTP is replaced, never application logic., test_arbitrary_clipped_attribution_keeps_the_original_sentence(), test_busy_claim_workers_are_bounded_and_recover(), test_clipping_a_negation_cannot_create_an_affirmative_claim(), test_conflicting_duplicate_classifications_are_not_accepted() (+49 more)

### Community 4 - "Claim storage"
Cohesion: 0.08
Nodes (46): Proposal provenance at the public Claims HTTP boundary., test_corrupt_saved_proposal_provenance_is_rejected_through_read_api(), test_provenance_schema_two_survives_saved_reload_and_exact_retry(), test_legacy_schema_one_reference_flags_are_read_and_replayed_unchanged(), AppwriteHTTP, get(), post(), Public API behavior; only external Groq and Appwrite HTTP are replaced. (+38 more)

### Community 5 - "Project vocabulary"
Cohesion: 0.06
Nodes (37): ExtractionResult, Result of extracting readable article text from a web page., Result of extracting readable article text from a web page., Result of extracting readable article text from a web page., ArticleTextExtractor, Extracts readable article text from web pages using trafilatura., Fetch web page and extract its main article text.          Never raises an excep, Reuse main-text parsing after HTML has already been fetched safely. (+29 more)

### Community 6 - "Project vocabulary"
Cohesion: 0.08
Nodes (42): Atomic opt-in Claim storage, Bounded extraction model work, Claim Extraction, Claim Fence, claim_issue failure diagnostics, Claim Extraction contract, Groq API reference, Groq structured outputs documentation (+34 more)

### Community 7 - "Claim extraction"
Cohesion: 0.11
Nodes (29): NewsAPIIngestionSource, Adapted from Pulse's NewsAPIProvider request and field mapping., extract(), provider(), Public Claim Extraction behavior under bounded external provider limits., test_bad_retry_hints_do_not_trigger_a_guessed_wait_or_expose_provider_errors(), test_complete_article_survives_provider_work_limit_without_losing_global_locations(), test_current_configured_model_uses_only_its_supported_reasoning_control() (+21 more)

### Community 8 - "Search planning"
Cohesion: 0.1
Nodes (34): choice_fixture(), Public search behavior. Replace external Appwrite, Groq and search HTTP only., External fixture intent is literal text; model wire replies contain IDs only., test_article_instructions_stay_in_data_and_cannot_change_research_policy(), test_candidate_limit_is_visible_in_wikipedia_filter_counts(), test_default_claim_model_is_reused_when_query_override_is_absent(), test_default_deterministic_search_spends_no_planner_quota(), test_duplicate_model_queries_are_searched_once() (+26 more)

### Community 9 - "Feed delivery"
Cohesion: 0.08
Nodes (30): HackerNewsFeed, Hacker News feed ingestion module. Maintained for backward compatibility. Re-exp, Feed that reads stories from the Hacker News API and converts them into Articles, Fetch top stories from Hacker News.          Args:             limit: Maximum nu, Test 4: A job item and a comment item are skipped., Test 1: Story with a URL becomes an Article with the right fields., Test 5: A null item (raw JSON null), a deleted item, and a dead item are skipped, Test 6: A URL not starting with http is skipped. (+22 more)

### Community 10 - "Search planning"
Cohesion: 0.1
Nodes (28): plan_for(), Query-shape regression through public HTTP; external services mocked only., Proposed external model reply. Expected API expressions stay literal., test_a_broader_query_cannot_be_one_relative_time_phrase(), test_broader_search_cannot_replace_or_add_to_focused_anchors(), test_broader_subset_cannot_drop_declared_subject_or_context(), test_equivalent_reordered_queries_spend_one_search_only(), test_generic_actions_and_time_terms_alone_do_not_spend_search_quota() (+20 more)

### Community 11 - "Project vocabulary"
Cohesion: 0.07
Nodes (28): details, gdelt, google_news, candidate, errors, errors_count, extractions_ok, mean_latency_ms (+20 more)

### Community 12 - "Evidence finding"
Cohesion: 0.19
Nodes (25): Search through the public HTTP API; replace external HTTP only., saved(), search(), test_ambiguous_claim_stays_flagged_and_does_not_spend_search_quota(), test_disabled_or_unconfigured_search_spends_no_provider_quota(), test_discovery_rejects_lookalikes_unsafe_and_wrapper_urls_and_merges_duplicates(), test_excess_search_is_busy_without_queueing_or_spending_provider_quota(), test_invalid_request_does_not_echo_supplied_text_or_override_saved_claim() (+17 more)

### Community 13 - "Evidence finding"
Cohesion: 0.14
Nodes (24): capture(), Capture public HTTP behavior; only network/DNS boundaries are replaced., test_approved_redirect_keeps_requested_and_final_urls(), test_capture_failures_do_not_create_page_text(), test_capture_requires_explicit_opt_in(), test_capture_returns_real_text_and_explicit_publication_provenance(), test_current_page_jsonld_publication_is_used_without_modified_date(), test_ineligible_destination_is_blocked_before_dns() (+16 more)

### Community 14 - "Feed delivery"
Cohesion: 0.11
Nodes (15): BaseIngestionSource, GoogleNewsIngestionSource, Adapted from Pulse's GoogleNewsRSSProvider and RSSParser image fallback order., HttpIngestionSource, article_url(), clean_text(), _fetch(), HttpIngestionSource (+7 more)

### Community 15 - "Project vocabulary"
Cohesion: 0.08
Nodes (24): neutral, refutes, supports, load_time_seconds, max_latency_ms, mean_latency_ms, model_arg, model_name (+16 more)

### Community 16 - "Shared contracts"
Cohesion: 0.12
Nodes (10): Article, Article model representing an ingested news article., FakeIngestionService, test_api_articles_returns_reports_in_order_with_checked_false(), test_articles_medium_client_failure_does_not_crash_endpoint(), test_articles_source_medium_returns_articles_checked_false(), test_extraction_concurrency_cap_is_enforced(), test_failed_extraction_statuses_passed_through_and_article_preserved() (+2 more)

### Community 17 - "Project vocabulary"
Cohesion: 0.12
Nodes (21): is_trusted_domain(), Trusted sources list and domain verification utilities., Check if a host matches a trusted source domain or is a valid subdomain of one., Check if a host matches a trusted source domain or is a valid subdomain of one., Check if a host matches a trusted source domain or is a valid subdomain of one., build_gdelt_query(), build_google_news_query(), fetch_hn_queries() (+13 more)

### Community 18 - "Project vocabulary"
Cohesion: 0.17
Nodes (21): Public API behavior; replace external Appwrite/Groq/Wikipedia HTTP only., saved(), test_ambiguous_claim_cannot_use_wikipedia_to_bypass_review(), test_claim_search_syntax_is_quoted_as_data_not_an_extra_api_parameter(), test_concurrent_wikipedia_search_returns_busy_without_parallel_api_calls(), test_control_characters_in_discovery_titles_are_not_accepted_as_page_metadata(), test_duplicate_original_url_keeps_both_discovery_pages_without_claiming_independence(), test_failed_second_query_discards_partial_wikipedia_candidates() (+13 more)

### Community 19 - "Project vocabulary"
Cohesion: 0.1
Nodes (22): get_articles(), Fetch Articles across configured Feeds with extracted text status.      Returns, Fetch Articles across configured Feeds with extracted text status.      Returns, Fetch Articles across configured Feeds with extracted text status.      Returns, Fetch Articles across configured Feeds with extracted text status.      Returns, Fetch Articles across configured Feeds with extracted text status.      Returns, Fetch Articles across configured Feeds with extracted text status.      Returns, Fetch Articles across configured Feeds with extracted text status.      Returns (+14 more)

### Community 20 - "Feed delivery"
Cohesion: 0.14
Nodes (18): FakeSource, source=None calls both Feeds and interleaves their Articles., source='medium' calls only the Medium fake., source='hackernews' returns only Hacker News even with a mixed default., DEFAULT_FEED set to 'medium' via settings makes source=None call Medium only., Test that MediumIngestionSource parses XML, extracts images, and cleans URLs., Test that MediumIngestionSource parses XML, extracts images, and cleans URLs., Test that HTTP 429 returns empty list without raising exception. (+10 more)

### Community 21 - "Claim storage"
Cohesion: 0.11
Nodes (18): Approved schema-2 provenance extension - 2026-12-01, code:dotenv (APPWRITE_ENDPOINT=https://nyc.cloud.appwrite.io/v1), code:powershell (.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload ), code:powershell (.\.venv\Scripts\python.exe -m pytest tests/test_claim_storag), code:powershell ($claimRequestKey = [guid]::NewGuid().ToString()), Configure privately, `fact_checker_claims`, `fact_checker_content` (+10 more)

### Community 22 - "Project vocabulary"
Cohesion: 0.12
Nodes (17): Backend deliberate limits, Backend extraction debt, Bounded Query Planner slice, Bounded retrieval review - 2026-12-01, C1.2 debt review and corrections - 2026-12-01, Candidate Page search slice, Claim Extraction slice, Claim persistence slice (+9 more)

### Community 23 - "Article capture"
Cohesion: 0.12
Nodes (15): API, code:json ({"url": "https://publisher.example/article"}), code:json ({), code:powershell (.\.venv\Scripts\python.exe -m pytest tests/test_content_extr), code:powershell (graphify update .), code:powershell (Invoke-RestMethod -Method Post -Uri 'http://localhost:8000/a), Existing configuration, Implementation (+7 more)

### Community 24 - "Evidence finding"
Cohesion: 0.12
Nodes (15): Approved coverage repair - 2026-11-30, Approved Query Planner extension - 2026-11-30, Approved request-local discovery acknowledgement - 2026-12-01, code:dotenv (EVIDENCE_SEARCH_ENABLED=true), code:powershell (.\.venv\Scripts\python.exe -m pytest -q), Configuration, Failure contract, LLM query-quality correction (+7 more)

### Community 25 - "Evidence finding"
Cohesion: 0.17
Nodes (14): google_reply(), Experimental Google discovery through public HTTP; external fixtures only., resolution_reply(), rss_items(), test_each_google_response_has_an_explicit_byte_ceiling(), test_global_discovery_deadline_reports_unknown_subrequest_and_releases_capacity(), test_google_budget_caps_feed_items_page_reads_and_batch_calls(), test_google_failures_stop_without_retry_fallback_or_fake_empty_result() (+6 more)

### Community 26 - "Article capture"
Cohesion: 0.19
Nodes (8): validate_link(), original_page(), PageMetadata, Explicit publisher metadata only; no URL/date guessing or script execution., read_page_metadata(), Validate syntax without resolving or opening the destination., validate_article_url(), HTMLParser

### Community 27 - "Project vocabulary"
Cohesion: 0.14
Nodes (12): block_real_network(), network_leaks(), Network guard v2: patches getaddrinfo, records blocked hosts, and asserts no lea, Fixture providing the list of blocked hosts attempted during a test., Fixture providing the list of blocked hosts attempted during a test., Fixture providing the list of blocked hosts attempted during a test., Fixture providing the list of blocked hosts attempted during a test., Network guard v2: patches getaddrinfo, records blocked hosts, and asserts no lea (+4 more)

### Community 28 - "Evidence finding"
Cohesion: 0.14
Nodes (13): Evidence discovery through the public API; external HTTP boundaries only., test_empty_newsdata_is_honest_and_does_not_fall_back_to_another_provider(), test_malformed_newsdata_v2_reply_is_not_a_successful_empty_result(), test_missing_newsdata_key_stops_before_planning_or_search(), test_newsdata_failures_do_not_leak_query_authentication_or_private_body(), test_newsdata_overlong_query_is_rejected_intact_before_search(), test_newsdata_searches_with_existing_key_and_keeps_only_approved_original_urls(), test_newsdata_second_query_failure_discards_partial_candidates() (+5 more)

### Community 29 - "Search planning"
Cohesion: 0.15
Nodes (12): Approved coverage repair - 2026-11-30, Bounded Query Planner - 2026-11-30, code:json ({), Current extension: bounded event prefix - 2026-12-02, Explicit planning failures, Limits and configuration, Planning and grounding, Query-quality extension - 2026-11-30 (+4 more)

### Community 30 - "Feed delivery"
Cohesion: 0.19
Nodes (10): IngestionService, Global Ingestion Orchestrator.     Manages and coordinates multiple claim/articl, Global Ingestion Orchestrator.     Manages and coordinates multiple claim/articl, Fetch articles from one or all registered ingestion sources.          Args:, Fetch articles from one or all registered ingestion sources.          Args:, feed_handler(), medium_xml(), test_healthy_provider_fills_mixed_feed_when_other_provider_fails() (+2 more)

### Community 31 - "Feed delivery"
Cohesion: 0.21
Nodes (7): MediumIngestionSource, Ingestion source that pulls articles from Medium RSS feeds by topic tags.     Mi, Ingestion source that pulls articles from Medium RSS feeds by topic tags.     Mi, Fetch articles across configured Medium tags concurrently.          Args:, Fetch articles across configured Medium tags concurrently.          Args:, test_medium_concurrency_is_bounded_and_one_failed_tag_keeps_other_topics(), test_medium_topics_interleave_and_deduplicate_tracking_urls()

### Community 32 - "Project vocabulary"
Cohesion: 0.22
Nodes (9): health_check(), Basic health check endpoint., Basic health check endpoint., Basic health check endpoint., Basic health check endpoint., Basic health check endpoint., Basic health check endpoint., Basic health check endpoint. (+1 more)

### Community 33 - "Claim extraction"
Cohesion: 0.33
Nodes (6): extract(), Whole-request headroom at the public Claim Extraction HTTP seam., test_fourth_call_waits_when_prompt_plus_reply_exceeds_remaining_headroom(), test_full_reported_allowance_does_not_wait_for_an_unnecessarily_large_byte_estimate(), test_malformed_hint_does_not_invent_a_wait_or_crash(), test_whole_request_wait_past_deadline_returns_no_accepted_prefix()

### Community 34 - "Feed delivery"
Cohesion: 0.25
Nodes (3): ABC, BaseIngestionSource, Abstract base class for all news and claim ingestion sources.

### Community 35 - "Project vocabulary"
Cohesion: 0.25
Nodes (8): get_trusted_sources(), Return the list of trusted sources for fact-checking., Return the list of trusted sources for fact-checking., Return the list of trusted sources for fact-checking., Return the list of trusted sources for fact-checking., Basic health check endpoint., Return the list of trusted sources for fact-checking., Return the list of trusted sources for fact-checking.

### Community 36 - "Project vocabulary"
Cohesion: 0.25
Nodes (4): get_article_extractor(), get_hn_feed(), get_ingestion_service(), test_ingestion_dependency_keeps_one_service_for_provider_cooldowns()

### Community 38 - "Project vocabulary"
Cohesion: 0.29
Nodes (5): ArticlesResponse, API response model for GET /api/articles., API response model for GET /api/articles., API response model for GET /api/articles., API response model for GET /api/articles.

### Community 39 - "Project vocabulary"
Cohesion: 0.52
Nodes (6): get_process_ram_mb(), load_deberta(), load_minicheck(), main(), predict_deberta(), predict_minicheck()

### Community 40 - "Project vocabulary"
Cohesion: 0.29
Nodes (6): Safe provider failure facts through public HTTP, never raw upstream details., test_groq_rate_limit_is_not_reported_as_a_newsdata_failure(), test_newsdata_rejection_reports_upstream_status_and_failed_scope_without_private_body(), test_provider_diagnostic_distinguishes_observed_failure_facts_without_retry(), test_second_batch_failure_reports_second_scope_without_partial_discovery(), test_success_does_not_report_a_provider_issue()

### Community 41 - "Feed delivery"
Cohesion: 0.38
Nodes (4): HackerNewsIngestionSource, Ingestion source that pulls stories from the Hacker News API into Articles., Fetch top stories from Hacker News bounded by settings limits., test_hackernews_backfills_deleted_self_posts_and_duplicate_urls_in_rank_order()

### Community 42 - "Project vocabulary"
Cohesion: 0.33
Nodes (5): Additional Feed providers, Agreed behavior, code:dotenv (NEXT_PUBLIC_DATA_SOURCE=live), Environment files, Provider documentation checked

### Community 43 - "Project vocabulary"
Cohesion: 0.33
Nodes (5): Contract, Important limits, Requests and limits, Verification, Wikipedia outbound-link discovery - local/dev

### Community 44 - "Search planning"
Cohesion: 0.33
Nodes (5): Safe planning failure diagnostics at the existing public search endpoint., test_each_shape_failure_identifies_rule_and_query_without_search(), test_exact_live_claim_accepts_grounded_name_and_event_with_curly_apostrophes(), test_generic_context_reports_rule_without_exposing_rejected_plan(), test_malformed_span_does_not_become_a_quality_diagnostic_or_leak_raw_model_text()

### Community 45 - "Project vocabulary"
Cohesion: 0.4
Nodes (5): API response model for GET /api/trusted-sources., API response model for GET /api/trusted-sources., API response model for GET /api/trusted-sources., API response model for GET /api/trusted-sources., TrustedSourcesResponse

### Community 46 - "Project vocabulary"
Cohesion: 0.4
Nodes (5): Evidence, A single piece of evidence retrieved from a source to verify a claim., A single piece of evidence retrieved from a source to verify a claim., A single piece of evidence retrieved from a source to verify a claim., A single piece of evidence retrieved from a source to verify a claim.

### Community 47 - "Project vocabulary"
Cohesion: 0.4
Nodes (5): ClaimCheck, Ensure fetched_at is timezone-aware UTC., A factual claim extracted from an article and its verification verdict., A factual claim extracted from an article and its verification verdict., A factual claim extracted from an article and its verification verdict.

### Community 48 - "Project vocabulary"
Cohesion: 0.4
Nodes (5): A verified, trusted source domain for factual corroboration., A verified, trusted source domain for factual corroboration., A verified, trusted source domain for factual corroboration., A verified, trusted source domain for factual corroboration., TrustedSource

### Community 49 - "Evidence finding"
Cohesion: 0.4
Nodes (4): Approved bounded passages, Copy Groups and retrieval, code:json ({"content_id":"<saved Content ID>","claim_id":"<saved Claim ), code:json ({"content_id":"<saved Content ID>","claim_id":"<saved Claim ), Request examples

### Community 50 - "Evidence finding"
Cohesion: 0.5
Nodes (3): F1: safe publisher page capture, Measured HT text boundary correction - 2026-12-01, Usage

## Knowledge Gaps
- **318 isolated node(s):** `Stage 2: propose Claims from supplied Article Text, without judging truth.`, `Appwrite TablesDB storage for grounded Claim Records; no Pulse routing.`, `Application settings loaded from environment or .env with safe defaults.`, `Stage 1 API: a submitted Article link becomes cleaned Article Text.`, `Normalize whitespace, preserving wording, numbers, punctuation and Unicode.` (+313 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **16 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Settings` connect `Evidence finding` to `Article capture`, `Feed delivery`, `Project vocabulary`, `Feed delivery`, `Feed delivery`, `Feed delivery`, `Feed delivery`, `Feed delivery`?**
  _High betweenness centrality (0.213) - this node is a cross-community bridge._
- **Why does `retrieval_http()` connect `Claim storage` to `Quote classification`, `Article capture`?**
  _High betweenness centrality (0.195) - this node is a cross-community bridge._
- **Why does `ContentExtractionService` connect `Article capture` to `Evidence finding`, `Claim storage`, `Project vocabulary`?**
  _High betweenness centrality (0.172) - this node is a cross-community bridge._
- **Are the 109 inferred relationships involving `search()` (e.g. with `test_new_reference_warning_blocks_search_before_planning_or_provider()` and `test_explicit_acknowledgement_allows_discovery_without_changing_saved_claim()`) actually correct?**
  _`search()` has 109 INFERRED edges - model-reasoned connections that need verification._
- **Are the 87 inferred relationships involving `Settings` (e.g. with `ClaimsRoute` and `StrictModel`) actually correct?**
  _`Settings` has 87 INFERRED edges - model-reasoned connections that need verification._
- **Are the 81 inferred relationships involving `saved_text()` (e.g. with `post()` and `test_observed_generic_context_is_rejected_even_with_specific_names()`) actually correct?**
  _`saved_text()` has 81 INFERRED edges - model-reasoned connections that need verification._
- **Are the 48 inferred relationships involving `saved_claim()` (e.g. with `post()` and `test_rejected_quote_identifies_fixed_rule_and_real_tag_without_echoing_draft()`) actually correct?**
  _`saved_claim()` has 48 INFERRED edges - model-reasoned connections that need verification._
## Publication refresh audit

Current intended code tree and changed shared contracts were refreshed. Archived
private notes and generated test-result nodes were pruned. Other public non-code
knowledge was retained. Existing diagrams were not changed or re-extracted. Host
semantic token counts are unavailable; zero placeholders are not measured usage.
No Groq/Appwrite/acquisition call or external embedding provider was used.
