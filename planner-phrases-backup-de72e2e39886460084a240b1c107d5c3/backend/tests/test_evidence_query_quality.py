"""Query-shape regression through public HTTP; external services mocked only."""
import pytest
import httpx

from test_evidence_query_planner import planner
from test_evidence_search import saved_text, search


WEDDING_CLAIM = (
    "The weddings of Shamsher’s sons, Mehtab and Faiz, to Babbar’s daughters, "
    "Rukiya and Muskan, had been arranged around five months ago."
)


def plan_for(text, queries):
    """Proposed external model reply. Expected API expressions stay literal."""
    return {"queries": [{"anchors": [
        {"start": text.index(quote), "end": text.index(quote) + len(quote)} for quote in query
    ]} for query in queries]}


@pytest.mark.asyncio
async def test_observed_long_quoted_family_descriptions_are_not_sent_to_search(planner):
    request = await saved_text(planner, WEDDING_CLAIM)
    planner["plan"] = plan_for(WEDDING_CLAIM, [
        ["Shamsher’s sons, Mehtab and Faiz", "Babbar’s daughters, Rukiya and Muskan"],
        ["arranged around five months ago"],
    ])
    response = await search({**request, "query_strategy": "llm"})
    assert response.status_code == 502
    assert response.json()["reason"] == "planner_weak_query"
    assert response.json()["status"] == "could_not_finish"
    assert response.json()["queries"] == [] and response.json()["candidates"] == []
    assert len(planner["plans"]) == 1 and planner["searches"] == []


@pytest.mark.asyncio
async def test_a_broader_query_cannot_be_one_relative_time_phrase(planner):
    request = await saved_text(planner, WEDDING_CLAIM)
    planner["plan"] = plan_for(WEDDING_CLAIM, [
        ["Shamsher’s", "Babbar’s", "weddings"], ["five months ago"],
    ])
    response = await search({**request, "query_strategy": "llm"})
    assert response.status_code == 502 and response.json()["reason"] == "planner_weak_query"
    assert response.json()["candidates"] == [] and planner["searches"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("broader", [["Faiz", "Rukiya"],
    ["Shamsher’s", "weddings", "Faiz", "Rukiya", "Muskan"]])
async def test_broader_search_cannot_replace_or_add_to_focused_anchors(planner, broader):
    request = await saved_text(planner, WEDDING_CLAIM)
    planner["plan"] = plan_for(WEDDING_CLAIM, [
        ["Shamsher’s", "Babbar’s", "weddings", "Mehtab"], broader,
    ])
    response = await search({**request, "query_strategy": "llm"})
    assert response.status_code == 502 and response.json()["reason"] == "planner_weak_query"
    assert planner["searches"] == []


@pytest.mark.asyncio
async def test_equivalent_reordered_queries_spend_one_search_only(planner):
    request = await saved_text(planner, WEDDING_CLAIM)
    planner["plan"] = plan_for(WEDDING_CLAIM, [
        ["Shamsher’s", "weddings"], ["weddings", "Shamsher’s"],
    ])
    response = await search({**request, "query_strategy": "llm"})
    assert response.status_code == 200
    assert response.json()["queries"] == ['"Shamsher’s" AND "weddings"']
    assert len(planner["plans"]) == 1 and len(planner["searches"]) == 1


@pytest.mark.asyncio
async def test_short_focused_and_broader_subset_keep_names_and_event_without_claim_rewrite(planner):
    request = await saved_text(planner, WEDDING_CLAIM)
    planner["plan"] = plan_for(WEDDING_CLAIM, [
        ["Shamsher’s", "weddings", "Babbar’s", "Mehtab"], ["Shamsher’s", "weddings"],
    ])
    planner["search_reply"] = lambda _: httpx.Response(200, json={"status": "ok", "totalResults": 0, "articles": []})
    response = await search({**request, "query_strategy": "llm"})
    assert response.status_code == 200
    assert response.json()["queries"] == [
        '"Shamsher’s" AND "weddings" AND "Babbar’s" AND "Mehtab"', '"Shamsher’s" AND "weddings"',
    ]
    assert response.json()["claim"]["claim_text"] == WEDDING_CLAIM
    assert response.json()["outcome"] == "no_candidates"
    assert len(planner["searches"]) == 2 and len(planner["plans"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("text,anchors", [
    (WEDDING_CLAIM, ["arranged around", "five months ago"]),
    ("The project reported 5 incidents on 2024-03-01.", ["5", "2024-03-01"]),
    ("The company reported a result last year.", ["reported", "last year"]),
])
async def test_generic_actions_and_time_terms_alone_do_not_spend_search_quota(planner, text, anchors):
    request = await saved_text(planner, text)
    planner["plan"] = plan_for(text, [anchors])
    response = await search({**request, "query_strategy": "llm"})
    assert response.status_code == 502 and response.json()["reason"] == "planner_weak_query"
    assert planner["searches"] == [] and len(planner["plans"]) == 1


# Offline proposal fixtures, not live model outputs or factual evidence.
@pytest.mark.asyncio
@pytest.mark.parametrize("text,proposals,expected", [
    ("May opened a clinic in 2024.", [["May", "clinic", "2024"], ["May", "clinic"]],
     ['"May" AND "clinic" AND "2024"', '"May" AND "clinic"']),
    ("Water boils at 100 degrees Celsius.", [["Water", "boils", "100 degrees Celsius"], ["Water", "boils"]],
     ['"Water" AND "boils" AND "100 degrees Celsius"', '"Water" AND "boils"']),
    ("São Paulo opened 12 libraries in 2025.", [["São Paulo", "libraries", "12", "2025"], ["São Paulo", "libraries"]],
     ['"São Paulo" AND "libraries" AND "12" AND "2025"', '"São Paulo" AND "libraries"']),
    ("Acme reported -3.5% growth on 2024-03-01.", [["Acme", "growth", "-3.5%", "2024-03-01"], ["Acme", "growth"]],
     ['"Acme" AND "growth" AND "-3.5%" AND "2024-03-01"', '"Acme" AND "growth"']),
    ("Beta Corp did not ship 12 units in 2024.", [["Beta Corp", "did not ship", "12", "2024"], ["Beta Corp", "did not ship"]],
     ['"Beta Corp" AND "did not ship" AND "12" AND "2024"', '"Beta Corp" AND "did not ship"']),
    ("National Institute of Standards and Technology published standards in 2024.",
     [["National Institute", "Standards and Technology", "standards", "2024"], ["National Institute", "Standards and Technology", "standards"]],
     ['"National Institute" AND "Standards and Technology" AND "standards" AND "2024"',
      '"National Institute" AND "Standards and Technology" AND "standards"']),
])
async def test_other_claim_shapes_keep_short_specific_context_and_original_text(planner, text, proposals, expected):
    request = await saved_text(planner, text)
    planner["plan"] = plan_for(text, proposals)
    response = await search({**request, "query_strategy": "llm"})
    assert response.status_code == 200
    assert response.json()["queries"] == expected
    assert response.json()["claim"]["claim_text"] == text
    assert len(planner["plans"]) == 1 and len(planner["searches"]) == 2


@pytest.mark.asyncio
async def test_wikipedia_uses_the_same_short_anchor_and_broader_context_rules(planner):
    request = await saved_text(planner, WEDDING_CLAIM)
    planner["plan"] = plan_for(WEDDING_CLAIM, [["Shamsher’s", "weddings", "Mehtab"], ["Shamsher’s", "weddings"]])
    response = await search({**request, "provider": "wikipedia", "query_strategy": "llm"})
    assert response.status_code == 200
    assert response.json()["queries"] == ['"Shamsher’s" "weddings" "Mehtab"', '"Shamsher’s" "weddings"']
    assert len(planner["plans"]) == 1 and len(planner["wiki_calls"]) == 4


@pytest.mark.asyncio
async def test_repeated_one_anchor_cannot_fake_two_distinct_anchors(planner):
    request = await saved_text(planner, WEDDING_CLAIM)
    planner["plan"] = plan_for(WEDDING_CLAIM, [["Shamsher’s", "Shamsher’s"]])
    response = await search({**request, "query_strategy": "llm"})
    assert response.status_code == 502 and response.json()["reason"] == "planner_weak_query"
    assert planner["searches"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("broader", [["weddings", "Mehtab"], ["Shamsher’s", "Mehtab"]])
async def test_broader_subset_cannot_drop_declared_subject_or_context(planner, broader):
    request = await saved_text(planner, WEDDING_CLAIM)
    planner["plan"] = plan_for(WEDDING_CLAIM, [
        ["Shamsher’s", "weddings", "Babbar’s", "Mehtab"], broader,
    ])
    response = await search({**request, "query_strategy": "llm"})
    assert response.status_code == 502 and response.json()["reason"] == "planner_weak_query"
    assert planner["searches"] == []
