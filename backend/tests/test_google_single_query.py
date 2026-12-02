"""Existing single-query Google budget through the public search HTTP seam."""
import json

import pytest

from test_evidence_query_quality import plan_for
from test_evidence_query_planner import planner
from test_evidence_search import saved_text, search
from test_google_evidence import google


@pytest.mark.asyncio
@pytest.mark.parametrize("queries", [
    [["Riverford", "bridge", "2024"], ["Riverford", "bridge"]],
    [["Riverford", "bridge"], ["Riverford", "bridge"]],
    [["Riverford", "bridge", "2024"], ["2024", "bridge"]],
])
async def test_two_query_google_model_plan_is_rejected_before_discovery(google, queries):
    text = "Riverford bridge opened in 2024."
    request = await saved_text(google, text)
    google["plan"] = plan_for(text, queries)
    response = await search({**request, "provider": "google_news", "query_strategy": "llm"})
    assert response.status_code == 502
    assert response.json()["reason"] == "planner_invalid_response"
    assert response.json()["queries"] == [] and response.json()["candidates"] == []
    assert len(google["plans"]) == 1 and not google["google_calls"]


@pytest.mark.asyncio
async def test_single_broad_google_query_has_matching_model_schema_and_real_candidates(google):
    text = "Riverford bridge opened in 2024."
    request = await saved_text(google, text)
    google["plan"] = plan_for(text, [["Riverford", "bridge"]])
    response = await search({**request, "provider": "google_news", "query_strategy": "llm"})
    assert response.status_code == 200
    data = response.json()
    assert data["queries"] == ['"Riverford" "bridge"']
    assert data["claim"]["claim_text"] == text
    assert data["candidates"][0]["url"] == "https://www.hindustantimes.com/india-news/fixture"
    outgoing = json.loads(google["plans"][0].content)
    schema = json.loads(outgoing["messages"][0]["content"].split("\nJSON schema: ", 1)[1])
    assert schema["properties"]["queries"]["minItems"] == 1
    assert schema["properties"]["queries"]["maxItems"] == 1
    assert len(google["plans"]) == 1 and len(google["google_calls"]) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("provider", ["newsapi", "newsdata", "wikipedia"])
async def test_other_providers_keep_the_existing_two_query_planning_contract(google, provider):
    text = "Riverford bridge opened in 2024."
    request = await saved_text(google, text)
    google["plan"] = plan_for(text, [["Riverford", "bridge", "2024"], ["Riverford", "bridge"]])
    response = await search({**request, "provider": provider, "query_strategy": "llm"})
    assert response.status_code == 200 and response.json()["claim"]["claim_text"] == text
    outgoing = json.loads(google["plans"][0].content)
    schema = json.loads(outgoing["messages"][0]["content"].split("\nJSON schema: ", 1)[1])
    assert schema["properties"]["queries"]["maxItems"] == 2
    assert len(google["plans"]) == 1 and not google["google_calls"]
