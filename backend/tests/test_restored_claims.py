"""Restoration and merge behavior through the existing public HTTP APIs."""
import importlib
import json
from uuid import UUID, uuid4, uuid5

import pytest

import app.main as main

from test_claim_extraction import groq, item, post_text, proposals
from test_claim_storage import get, post, storage
from test_evidence_search import discovery, search


@pytest.mark.asyncio
async def test_restored_whole_sentence_has_restoration_and_classification_gap_warnings(groq):
    original = "Mira opened a clinic in Pune on Monday."
    replies, _ = groq
    replies.append(proposals([item("Mira opened a clinic")]))

    response = await post_text(original)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert claim["claim_text"] == claim["original_sentence"] == original
    assert (claim["start"], claim["end"]) == (0, len(original))
    assert set(claim["review_reasons"]) == {"context_restored", "unclassified_text"}
    assert claim["needs_review"] is True


@pytest.mark.asyncio
async def test_sample_casualty_sentence_keeps_all_details_and_genuine_coverage_warning(groq):
    original = ("SATNA: At least 26 passengers were killed and 12 injured after a bus collided with a dumper truck, "
                "which overturned onto the bus in Madhya Pradesh's Satna district on Monday, "
                "district collector Satish S confirmed.")
    replies, _ = groq
    replies.append(proposals([item("At least 26 passengers were killed and 12 injured", domain="safety")]))

    response = await post_text(original)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert claim["claim_text"] == original
    assert (claim["start"], claim["end"]) == (0, len(original))
    assert claim["sensitive_domain"] == "safety"
    assert set(claim["review_reasons"]) == {"context_restored", "unclassified_text"}
    assert claim["needs_review"] is True


@pytest.mark.asyncio
async def test_restoration_alone_does_not_invent_a_classification_gap(groq):
    original = "Mira opened a clinic in Pune on Monday."
    replies, _ = groq
    replies.append(proposals([item("Mira opened a clinic"), item("in Pune on Monday.", kind="other")]))

    response = await post_text(original)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert claim["claim_text"] == original
    assert claim["review_reasons"] == ["context_restored"]
    assert claim["needs_review"] is True
    assert response.json()["skipped_statements"][0]["text"] == "in Pune on Monday."


@pytest.mark.asyncio
@pytest.mark.parametrize("original,quote", [
    ("Acme did not sell 20 devices in 2024.", "sell 20 devices in 2024."),
    ("If funding arrives, Mira will open a clinic.", "Mira will open a clinic."),
])
async def test_lost_negation_or_condition_restores_full_text_and_still_requires_review(groq, original, quote):
    replies, _ = groq
    replies.append(proposals([item(quote)]))

    response = await post_text(original)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert claim["claim_text"] == original
    assert set(claim["review_reasons"]) == {"context_restored", "unclassified_text"}
    assert claim["needs_review"] is True


@pytest.mark.asyncio
async def test_restoration_does_not_clear_uncertainty_rewrite_or_reference_warnings(groq):
    original = "She did not open a clinic."
    replies, _ = groq
    replies.append(proposals([item("open a clinic.", kind="uncertain", claim_text="Priya opened a clinic.")]))

    response = await post_text(original)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert claim["claim_text"] == original
    assert set(claim["review_reasons"]) == {
        "context_restored", "unclassified_text", "ambiguous_statement",
        "unsupported_normalisation", "unresolved_reference",
    }


@pytest.mark.asyncio
async def test_new_restoration_warnings_survive_saved_reload_and_same_key_retry(storage):
    text = "Delhi has a clinic. Mira opened a clinic in Pune on Monday."
    storage.proposal = proposals([item("Delhi has a clinic.")], [item("Mira opened a clinic")])
    key = str(uuid4())

    response = await post(text, key)

    assert response.status_code == 200
    saved = response.json()
    claim = saved["claims"][1]
    assert set(claim["review_reasons"]) == {"context_restored", "unclassified_text"}
    assert claim["previous_sentence"] == "Delhi has a clinic."
    assert text[claim["start"]:claim["end"]] == "Mira opened a clinic in Pune on Monday."
    fresh_app = importlib.reload(main).app
    read = await get(saved["content_id"], application=fresh_app)
    assert read.status_code == 200
    assert read.json()["claims"] == saved["claims"]
    assert read.json()["text"] == text
    assert read.json()["schema_version"] == 2
    replay = await post(text, key, application=fresh_app)
    assert replay.status_code == 200
    assert replay.json() == saved
    assert storage.groq_calls == 1


@pytest.mark.asyncio
async def test_legacy_restored_schema_one_record_keeps_its_historical_partial_warning(storage):
    # Historical rows live only in the external HTTP fixture, never a real DB.
    key = "00000000-0000-4000-8000-000000000002"
    content_id = UUID(key).hex
    claim_id = uuid5(UUID(key), "0").hex
    text = "Mira opened a clinic in Pune on Monday."
    claim = {"id": claim_id, "claim_text": text, "original_sentence": text,
             "place_in_content": 0, "previous_sentence": "", "start": 0,
             "end": len(text), "sentence_start": 0, "sentence_end": len(text),
             "sensitive_domain": None, "needs_review": True,
             "review_reasons": ["partial_sentence_context", "context_restored", "unclassified_text"]}
    metadata = {"status": "ok", "reason": None,
                "message": "Claims extracted. They have not been fact-checked.",
                "content_id": content_id, "skipped_statements": []}
    storage.rows["fact_checker_content", content_id] = {
        "$id": content_id, "$permissions": [], "text": text, "result_json": json.dumps(metadata),
        "claim_count": 1, "model_name": "legacy-fixture", "schema_version": 1,
    }
    storage.rows["fact_checker_claims", claim_id] = {
        "$id": claim_id, "$permissions": [], "content_id": content_id,
        "position": 0, "record_json": json.dumps(claim),
    }

    read = await get(content_id)
    replay = await post(text, key)

    assert read.status_code == replay.status_code == 200
    assert read.json()["claims"] == replay.json()["claims"] == [claim]
    assert storage.groq_calls == 0


@pytest.mark.asyncio
async def test_restored_claim_still_blocks_search_even_when_every_word_was_classified(discovery):
    text = "Mira opened a clinic in Pune on Monday."
    database = discovery["database"]
    database.proposal = proposals([item("Mira opened a clinic"), item("in Pune on Monday.", kind="other")])
    created = await post(text, str(uuid4()))
    assert created.status_code == 200
    saved = created.json()
    [claim] = saved["claims"]
    assert claim["review_reasons"] == ["context_restored"]

    response = await search({"content_id": saved["content_id"], "claim_id": claim["id"],
                             "provider": "newsapi", "query_strategy": "llm"})

    assert response.status_code == 409
    assert response.json()["reason"] == "claim_needs_review"
    assert response.json()["claim"] == claim
    assert discovery["calls"] == []
    assert database.groq_calls == 1
