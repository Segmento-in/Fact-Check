"""Grounded event broadening through HTTP; external HTTP fixtures only."""
import importlib
from uuid import uuid4

import pytest

import app.main as main
from test_claim_storage import get, post, seed_v2_claim

from test_evidence_query_planner import planner
from test_evidence_query_quality import plan_for
from test_evidence_search import saved_text, search


@pytest.mark.asyncio
async def test_broader_newsdata_query_can_drop_occurrence_grammar_without_rewriting_claim(planner):
    text = "The accident took place near Kachnar turn on National Highway-39, under the jurisdiction of Nagod police station."
    request = await saved_text(planner, text)
    planner["plan"] = plan_for(text, [
        ["Kachnar turn", "accident took place", "National Highway-39"],
        ["Kachnar turn", "accident"],
    ])
    response = await search({**request, "provider": "newsdata", "query_strategy": "llm"})
    assert response.status_code == 200
    data = response.json()
    assert data["queries"] == ['"Kachnar turn" AND "accident"']
    assert [call.url.params["q"] for call in planner["newsdata_calls"]] == data["queries"] * 2
    assert data["claim"]["claim_text"] == text
    assert len(planner["plans"]) == 1 and len(planner["newsdata_calls"]) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("text,subject,event,shorter,expected", [
    ("An earthquake occurred near Lake Wren.", "Lake Wren", "earthquake occurred", "earthquake",
     ['"Lake Wren" AND "earthquake occurred"', '"Lake Wren" AND "earthquake"']),
    ("A collision happened near Cedar Point.", "Cedar Point", "collision happened", "collision",
     ['"Cedar Point" AND "collision happened"', '"Cedar Point" AND "collision"']),
    ("5 earthquakes occurred near Lake Wren.", "Lake Wren", "5 earthquakes occurred", "5 earthquakes",
     ['"Lake Wren" AND "5 earthquakes occurred"', '"Lake Wren" AND "5 earthquakes"']),
])
async def test_independent_events_can_broaden_without_dropping_retained_details(planner, text, subject, event, shorter, expected):
    request = await saved_text(planner, text)
    planner["plan"] = plan_for(text, [[subject, event], [subject, shorter]])
    response = await search({**request, "query_strategy": "llm"})
    assert response.status_code == 200
    assert response.json()["queries"] == expected
    assert response.json()["claim"]["claim_text"] == text
    assert len(planner["searches"]) == 2 and len(planner["plans"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("text,focused,broader", [
    ("Harbor Labs did not approve medicine.", ["Harbor Labs", "not approve medicine"], ["Harbor Labs", "approve medicine"]),
    ("Harbor Labs announced 12 clinic closures.", ["Harbor Labs", "12 clinic closures"], ["Harbor Labs", "clinic closures"]),
    ("Harbor Labs announced 2024 clinic closures.", ["Harbor Labs", "2024 clinic closures"], ["Harbor Labs", "clinic closures"]),
    ("Harbor Labs announced New York closures.", ["Harbor Labs", "New York closures"], ["Harbor Labs", "York closures"]),
    ("An earthquake occurred near Lake Wren.", ["Lake Wren", "earthquake occurred"], ["Wren", "earthquake"]),
    ("An earthquake occurred near Lake Wren causing injuries.", ["Lake Wren", "earthquake occurred"], ["Lake Wren", "earthquake", "injuries"]),
    ("Harbor Labs announced clinic closures.", ["Harbor Labs", "clinic closures"], ["Harbor Labs", "clinic"]),
    ("An event happened near Lake Wren.", ["Lake Wren", "event happened"], ["Lake Wren", "happened"]),
])
async def test_broadening_is_not_permission_for_arbitrary_anchor_edits(planner, text, focused, broader):
    request = await saved_text(planner, text)
    planner["plan"] = plan_for(text, [focused, broader])
    response = await search({**request, "query_strategy": "llm"})
    assert response.status_code == 502
    assert response.json()["reason"] == "planner_weak_query"
    assert not planner["searches"] and len(planner["plans"]) == 1


@pytest.mark.asyncio
async def test_broadening_preserves_saved_warnings_restart_reads_and_exact_replay(planner):
    text = "An earthquake occurred near Lake Wren."
    saved = seed_v2_claim(planner["database"], text, claims=[{
        "claim_text": text, "original_sentence": text, "place_in_content": 0,
        "previous_sentence": "", "start": 0, "end": len(text),
        "sentence_start": 0, "sentence_end": len(text), "sensitive_domain": "safety",
        "needs_review": True, "review_reasons": ["context_restored", "unclassified_text"],
        "proposal_spans": [{"quote": "earthquake", "start": 3, "end": 13, "kind": "claim", "sensitive_domain": "safety"}],
    }])
    claim = saved["claims"][0]
    assert claim["needs_review"] is True
    planner["plan"] = plan_for(text, [["Lake Wren", "earthquake occurred"], ["Lake Wren", "earthquake"]])
    request = {"content_id": saved["content_id"], "claim_id": claim["id"], "provider": "newsapi", "query_strategy": "llm"}
    blocked = await search(request)
    assert blocked.status_code == 409 and not planner["plans"] and not planner["searches"]
    response = await search({**request, "acknowledge_review_warnings": True})
    assert response.status_code == 200
    assert response.json()["claim"] == claim
    assert response.json()["review_warnings_acknowledged"] is True
    fresh_app = importlib.reload(main).app
    retrieved = await get(saved["content_id"], application=fresh_app)
    assert retrieved.status_code == 200 and retrieved.json()["claims"] == saved["claims"]
    replay = await post(text, saved["key"], application=fresh_app)
    assert replay.status_code == 200 and replay.json()["claims"] == saved["claims"]
    assert len(planner["plans"]) == 1 and len(planner["searches"]) == 2
