"""Legacy schema-1 and schema-2 restored-claim read, replay, and search-gate regressions."""
import json
from uuid import UUID, uuid5

import pytest

from test_claim_storage import get, post, seed_v2_claim, storage
from test_evidence_search import discovery, search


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
    saved = seed_v2_claim(database, text, claims=[{
        "claim_text": text, "original_sentence": text, "place_in_content": 0,
        "previous_sentence": "", "start": 0, "end": len(text),
        "sentence_start": 0, "sentence_end": len(text), "sensitive_domain": None,
        "needs_review": True, "review_reasons": ["context_restored"],
        "proposal_spans": [{"quote": "Mira opened a clinic", "start": 0, "end": 20,
                            "kind": "claim", "sensitive_domain": None}],
    }])
    [claim] = saved["claims"]

    response = await search({"content_id": saved["content_id"], "claim_id": claim["id"],
                             "provider": "newsapi", "query_strategy": "llm"})

    assert response.status_code == 409
    assert response.json()["reason"] == "claim_needs_review"
    assert response.json()["claim"] == claim
    assert discovery["calls"] == []
    assert database.groq_calls == 0
