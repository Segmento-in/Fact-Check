"""Safe planning failure diagnostics at the existing public search endpoint."""
import pytest

from test_evidence_query_planner import planner
from test_evidence_query_quality import plan_for
from test_evidence_search import saved_text, search


CLAIM = (
    "The weddings of Shamsher’s sons, Mehtab and Faiz, to Babbar’s daughters, "
    "Rukiya and Muskan, had been arranged around five months ago."
)


@pytest.mark.asyncio
async def test_generic_context_reports_rule_without_exposing_rejected_plan(planner):
    request = await saved_text(planner, CLAIM)
    planner["plan"] = plan_for(CLAIM, [["Shamsher’s sons", "arranged around", "Babbar’s daughters"]])
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    body = response.json()
    assert response.status_code == 502 and body["reason"] == "planner_weak_query"
    assert body.get("planner_issue") == {"rule": "generic_context", "query_index": 0}
    assert body["queries"] == [] and body["diagnostics"] == [] and body["candidates"] == []
    assert "anchors" not in body and "raw_reply" not in body
    assert body["claim"]["claim_text"] == CLAIM
    assert len(planner["plans"]) == 1 and planner["newsdata_calls"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("queries,rule,index", [
    ([["Shamsher’s sons, Mehtab and Faiz", "weddings"]], None, None),
    ([["Mehtab", "Mehtab"]], "too_few_distinct_anchors", 0),
    ([["around", "five months ago"]], "generic_query", 0),
    ([["Mehtab", "weddings", "Faiz"], ["Mehtab", "Faiz"]],
     "broader_query_drops_roles_or_adds_anchors", 1),
    ([["Mehtab", "weddings", "Faiz"], ["Mehtab", "arranged around"]], "generic_context", 1),
])
async def test_each_shape_failure_identifies_rule_and_query_without_search(planner, queries, rule, index):
    request = await saved_text(planner, CLAIM)
    planner["plan"] = plan_for(CLAIM, queries)
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    assert response.status_code == 502
    if rule is None:
        # An overlong phrase is not offered; an unknown choice is malformed.
        assert response.json()["reason"] == "planner_invalid_response"
        assert "planner_issue" not in response.json()
    else:
        assert response.json()["planner_issue"] == {"rule": rule, "query_index": index}
    assert response.json()["status"] == "could_not_finish" and response.json()["queries"] == []
    assert response.headers["cache-control"] == "no-store"
    assert len(planner["plans"]) == 1 and planner["newsdata_calls"] == []


@pytest.mark.asyncio
async def test_exact_live_claim_accepts_grounded_name_and_event_with_curly_apostrophes(planner):
    request = await saved_text(planner, CLAIM)
    planner["plan"] = plan_for(CLAIM, [["Shamsher’s", "weddings", "Mehtab", "Faiz"], ["Shamsher’s", "weddings"]])
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    assert response.status_code == 200
    assert response.json()["queries"] == ['"Shamsher\u2019s" AND "weddings"']
    assert response.json()["claim"]["claim_text"] == CLAIM
    assert "planner_issue" not in response.json()
    assert len(planner["plans"]) == 1 and len(planner["newsdata_calls"]) == 2


@pytest.mark.asyncio
async def test_malformed_span_does_not_become_a_quality_diagnostic_or_leak_raw_model_text(planner):
    request = await saved_text(planner, CLAIM)
    planner["plan"] = {"queries": [{"anchors": [{"start": 1, "end": 3}, {"start": 4, "end": 6}]}]}
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    assert response.status_code == 502 and response.json()["reason"] == "planner_invalid_response"
    assert "planner_issue" not in response.json() and "raw_reply" not in response.json()
    assert planner["newsdata_calls"] == []
