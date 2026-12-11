"""Missing-reference regressions through the existing public Claims API."""
import importlib
import json
from uuid import UUID, uuid4, uuid5

import pytest

import app.main as main

from test_claim_extraction import groq, item, post_text, proposals
from test_claim_storage import get, post, storage
from test_evidence_search import discovery, search


@pytest.mark.asyncio
async def test_first_person_family_reference_retains_source_and_requires_review(groq):
    text = '\"My brother\u2019s entire family is gone.'
    replies, _ = groq
    replies.append(proposals([item(text)]))

    response = await post_text(text)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert claim["needs_review"] is True
    assert claim["review_reasons"] == ["unresolved_reference"]
    assert claim["claim_text"] == text
    assert claim["original_sentence"] == text
    assert (claim["start"], claim["end"]) == (0, len(text))


@pytest.mark.asyncio
@pytest.mark.parametrize("text", [
    "Myrna opened a clinic in Pune.",
    "The theme park opened in Pune.",
    "Himanshu opened a clinic in Pune.",
    "The US clinic opened in Pune.",
    "The mine opened in Pune.",
])
async def test_reference_substrings_and_unambiguous_controls_do_not_gain_flags(groq, text):
    replies, _ = groq
    replies.append(proposals([item(text)]))

    response = await post_text(text)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert claim["needs_review"] is False
    assert claim["review_reasons"] == []


@pytest.mark.asyncio
async def test_new_reference_warning_survives_reload_and_committed_retry(storage):
    first_sentence = "Pankaj Kumar spoke."
    quote = '\"My brother\u2019s entire family is gone.'
    text = first_sentence + " " + quote
    storage.proposal = proposals([item(first_sentence)], [item(quote)])
    key = str(uuid4())

    created = await post(text, key)

    assert created.status_code == 200
    saved = created.json()
    claim = saved["claims"][1]
    assert claim["needs_review"] is True
    assert claim["review_reasons"] == ["unresolved_reference"]
    assert claim["previous_sentence"] == first_sentence
    assert claim["start"] == 20
    assert text[claim["start"]:claim["end"]] == quote

    fresh_app = importlib.reload(main).app
    read = await get(saved["content_id"], application=fresh_app)
    assert read.status_code == 200
    assert read.json()["schema_version"] == 2
    assert read.json()["text"] == text
    assert read.json()["claims"] == saved["claims"]
    replay = await post(text, key, application=fresh_app)
    assert replay.status_code == 200
    assert replay.json() == saved
    assert storage.groq_calls == 1


@pytest.mark.asyncio
async def test_legacy_schema_one_reference_flags_are_read_and_replayed_unchanged(storage):
    # Seed external Appwrite HTTP fixtures, not application state or live rows.
    key = "00000000-0000-4000-8000-000000000001"
    content_id = UUID(key).hex
    claim_id = uuid5(UUID(key), "0").hex
    text = "My colleague opened a clinic."
    claim = {"id": claim_id, "claim_text": text, "original_sentence": text,
             "place_in_content": 0, "previous_sentence": "", "start": 0,
             "end": len(text), "sentence_start": 0, "sentence_end": len(text),
             "sensitive_domain": None, "needs_review": False, "review_reasons": []}
    metadata = {"status": "ok", "reason": None,
                "message": "Claims extracted. They have not been fact-checked.",
                "content_id": content_id, "skipped_statements": []}
    storage.rows["fact_checker_content", content_id] = {
        "$id": content_id, "$permissions": [], "text": text,
        "result_json": json.dumps(metadata), "claim_count": 1,
        "model_name": "legacy-fixture", "schema_version": 1,
    }
    storage.rows["fact_checker_claims", claim_id] = {
        "$id": claim_id, "$permissions": [], "content_id": content_id,
        "position": 0, "record_json": json.dumps(claim),
    }

    read = await get(content_id)
    replay = await post(text, key)

    assert read.status_code == replay.status_code == 200
    assert read.json()["schema_version"] == 1
    assert read.json()["claims"] == replay.json()["claims"] == [claim]
    assert storage.groq_calls == 0


@pytest.mark.asyncio
async def test_new_reference_warning_blocks_search_before_planning_or_provider(discovery):
    text = "Rescue teams used equipment to pull them out."
    database = discovery["database"]
    database.proposal = proposals([item(text, domain="safety")])
    created = await post(text, str(uuid4()))
    assert created.status_code == 200
    saved = created.json()
    [claim] = saved["claims"]
    assert claim["review_reasons"] == ["unresolved_reference"]

    response = await search({"content_id": saved["content_id"], "claim_id": claim["id"],
                             "provider": "newsapi", "query_strategy": "llm"})

    assert response.status_code == 409
    assert response.json()["reason"] == "claim_needs_review"
    assert response.json()["claim"] == claim
    assert discovery["calls"] == []
    assert database.groq_calls == 1
    assert claim["original_sentence"] == text
    assert (claim["start"], claim["end"]) == (0, len(text))


@pytest.mark.asyncio
@pytest.mark.parametrize("text", [
    "Rescue teams deployed JCB machines and other equipment to pull them out, an official said.",
    "The team thanked him.",
    "The notebooks are theirs.",
    "The notebook is hers.",
])
async def test_object_and_independent_possessive_references_require_review(groq, text):
    replies, _ = groq
    replies.append(proposals([item(text)]))

    response = await post_text(text)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert claim["needs_review"] is True
    assert claim["review_reasons"] == ["unresolved_reference"]
    assert claim["claim_text"] == text
