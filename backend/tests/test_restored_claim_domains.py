"""Sensitive Domain retention through restored Claims' public HTTP contracts."""
import importlib
from uuid import uuid4

import pytest

import app.main as main

from test_claim_extraction import groq, item, post_text, proposals
from test_claim_storage import get, post, storage


@pytest.mark.asyncio
async def test_later_non_null_domain_survives_merging_into_a_restored_record(groq):
    original = "Mira inspected the bridge and reported 3 cracks."
    replies, _ = groq
    replies.append(proposals([
        item("inspected the bridge"), item("3 cracks.", domain="safety"),
    ]))

    response = await post_text(original)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert claim["claim_text"] == original
    assert claim["sensitive_domain"] == "safety"
    assert set(claim["review_reasons"]) == {"context_restored", "unclassified_text"}
    assert claim["needs_review"] is True


@pytest.mark.asyncio
@pytest.mark.parametrize("first,last,expected", [
    ("safety", None, "safety"),
    (None, None, None),
    ("money", "money", "money"),
])
async def test_empty_or_equal_domain_merge_controls(groq, first, last, expected):
    original = "Mira inspected the bridge and reported 3 cracks."
    replies, _ = groq
    replies.append(proposals([
        item("inspected the bridge", domain=first), item("3 cracks.", domain=last),
    ]))

    response = await post_text(original)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert claim["sensitive_domain"] == expected
    assert claim["claim_text"] == original


@pytest.mark.asyncio
async def test_reversing_same_grounded_proposals_retains_the_available_domain(groq):
    original = "Mira inspected the bridge and reported 3 cracks."
    replies, _ = groq
    replies.append(proposals([
        item("3 cracks.", domain="safety"), item("inspected the bridge"),
    ]))

    response = await post_text(original)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert claim["sensitive_domain"] == "safety"
    assert set(claim["review_reasons"]) == {"context_restored", "unclassified_text"}


@pytest.mark.asyncio
async def test_equal_sentence_text_at_different_locations_does_not_merge_tags(groq):
    original = "Mira inspected the bridge and reported 3 cracks."
    replies, _ = groq
    replies.append(proposals(
        [item("inspected the bridge"), item("3 cracks.", domain="safety")],
        [item("inspected the bridge"), item("3 cracks.", domain="money")],
    ))

    response = await post_text(original + " " + original)

    assert response.status_code == 200
    first, second = response.json()["claims"]
    assert [first["sensitive_domain"], second["sensitive_domain"]] == ["safety", "money"]
    assert [first["start"], second["start"]] == [0, len(original) + 1]
    assert first["id"] != second["id"]
    assert first["previous_sentence"] == ""
    assert second["previous_sentence"] == original


@pytest.mark.asyncio
async def test_merged_available_domain_survives_saved_reload_and_committed_replay(storage):
    text = "Mira inspected the bridge and reported 3 cracks."
    storage.proposal = proposals([
        item("inspected the bridge"), item("3 cracks.", domain="safety"),
    ])
    key = str(uuid4())

    created = await post(text, key)

    assert created.status_code == 200
    saved = created.json()
    [claim] = saved["claims"]
    assert claim["sensitive_domain"] == "safety"
    fresh_app = importlib.reload(main).app
    read = await get(saved["content_id"], application=fresh_app)
    assert read.status_code == 200
    assert read.json()["claims"] == [claim]
    assert read.json()["schema_version"] == 2
    replay = await post(text, key, application=fresh_app)
    assert replay.status_code == 200
    assert replay.json() == saved
    assert storage.groq_calls == 1
