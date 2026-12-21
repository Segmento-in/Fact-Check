"""Legacy schema-1 reference-warning read and replay regressions."""
import json
from uuid import UUID, uuid5

import pytest

from test_claim_storage import get, post, storage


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
