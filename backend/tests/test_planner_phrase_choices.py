"""Saved-Claim HTTP behavior with external model-selected phrase fixtures."""
import json

import httpx
import pytest

from test_evidence_query_planner import planner
from test_evidence_search import saved_text, search


@pytest.mark.asyncio
async def test_short_phrase_choices_search_the_saved_claim_without_free_offsets(planner):
    text = "The accident took place near Kachnar turn on National Highway-39, under the jurisdiction of Nagod police station."
    request = await saved_text(planner, text)

    def choose(request):
        data = json.loads(json.loads(request.content)["messages"][-1]["content"])
        menu = {phrase["text"]: phrase["id"] for phrase in data.get("phrases", [])}
        anchors = [menu.get(quote, -1) for quote in ("Kachnar turn", "accident", "Highway-39")]
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {
            "content": json.dumps({"queries": [{"anchors": anchors}]})}}]})

    planner["reply"] = choose
    response = await search({**request, "query_strategy": "llm", "acknowledge_review_warnings": True})
    assert response.status_code == 200
    data = response.json()
    assert data["queries"] == ['"Kachnar turn" AND "accident" AND "Highway-39"']
    assert data["claim"]["claim_text"] == text
    assert len(planner["plans"]) == 1 and len(planner["searches"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("selection", [-1, 99999, "0", 0.0, True, None,
                                     {"start": 0, "end": 4}, {"id": 0}, "Invented NASA"])
async def test_invalid_phrase_choices_fail_before_any_provider_call(planner, selection, caplog):
    request = await saved_text(planner, "NIST released standards.")
    planner["reply"] = lambda _: httpx.Response(200, json={"choices": [{
        "finish_reason": "stop", "message": {"content": json.dumps({
            "queries": [{"anchors": [selection, 3]}]})}}]})
    response = await search({**request, "query_strategy": "llm"})
    assert response.status_code == 502
    assert response.json()["reason"] == "planner_invalid_response"
    assert response.json()["queries"] == [] and response.json()["candidates"] == []
    assert planner["searches"] == [] and len(planner["plans"]) == 1
    assert "Invented NASA" not in response.text + caplog.text


@pytest.mark.asyncio
async def test_maximum_token_claim_has_a_bounded_menu_and_keeps_original_text(planner):
    from test_claim_storage import seed_v2_claim
    text = "NIST " + "word " * 254 + "opened."
    seeded = seed_v2_claim(planner["database"], text, claims=[{
        "claim_text": text, "original_sentence": text, "place_in_content": 0,
        "previous_sentence": "", "start": 0, "end": len(text),
        "sentence_start": 0, "sentence_end": len(text), "sensitive_domain": None,
        "needs_review": False, "review_reasons": [],
        "proposal_spans": [{"quote": text, "start": 0, "end": len(text),
                            "kind": "claim", "sensitive_domain": None}],
    }])
    request = {"content_id": seeded["content_id"], "claim_id": seeded["claims"][0]["id"], "provider": "newsapi"}
    planner["plan"] = {"queries": [{"anchors": [0, 764]}]}
    response = await search({**request, "query_strategy": "llm"})
    assert response.status_code == 200
    assert response.json()["queries"] == ['"NIST" AND "opened"']
    assert response.json()["claim"]["claim_text"] == text
    data = json.loads(json.loads(planner["plans"][0].content)["messages"][-1]["content"])
    menu = data["phrases"]
    # 256 single tokens + 255 pairs + 254 triples, with no unsafe/long phrases.
    assert len(menu) == 765 and len({phrase["id"] for phrase in menu}) == 765
    assert menu[0] == {"id": 0, "text": "NIST"}
    assert menu[-1] == {"id": 764, "text": "opened"}
    assert not any(phrase["text"] == "word word word word" for phrase in menu)
    assert len(planner["plans"]) == 1 and len(planner["searches"]) == 1


@pytest.mark.asyncio
async def test_unsafe_and_overlong_phrases_are_not_offered_or_silently_shortened(planner):
    text = 'NASA reported "OR" growth with ' + 'x' * 81 + ' and a\u200bsecret.'
    request = await saved_text(planner, text)
    planner["plan"] = {"queries": [{"anchors": ["NASA", "growth"]}]}
    response = await search({**request, "query_strategy": "llm", "acknowledge_review_warnings": True})
    assert response.status_code == 200
    assert response.json()["queries"] == ['"NASA" AND "growth"']
    data = json.loads(json.loads(planner["plans"][0].content)["messages"][-1]["content"])
    texts = {phrase["text"] for phrase in data["phrases"]}
    assert {'reported "OR"', 'a\u200bsecret', 'x' * 81, 'x' * 80}.isdisjoint(texts)
    assert "reported" in texts and "growth" in texts
    assert response.json()["claim"]["claim_text"] == text
