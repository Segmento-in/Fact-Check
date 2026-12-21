"""Legacy schema-2 review flag validation and committed replay regressions."""
import importlib
import json

import pytest

import app.main as main

from test_claim_storage import get, post, seed_v2_claim, storage


@pytest.mark.asyncio
async def test_committed_extraction_replay_returns_identical_note_only_claims(storage):
    text = "Delhi is in India."
    saved = seed_v2_claim(storage, text, claims=[{
        "claim_text": text, "original_sentence": text, "place_in_content": 0,
        "previous_sentence": "", "start": 0, "end": len(text),
        "sentence_start": 0, "sentence_end": len(text), "sensitive_domain": None,
        "needs_review": False, "review_reasons": ["unsupported_normalisation"],
        "proposal_spans": [{"quote": text, "start": 0, "end": len(text),
                            "kind": "claim", "sensitive_domain": None}],
    }])

    fresh_app = importlib.reload(main).app
    replay = await post(text, saved["key"], application=fresh_app)
    assert replay.status_code == 200
    assert replay.json()["claims"] == saved["claims"]
    assert storage.groq_calls == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("reasons,needs_review,expected_status", [
    (["unresolved_reference"], False, 502),
    ([], True, 502),
    (["unsupported_normalisation"], True, 200),
    (["unsupported_normalisation"], False, 200),
])
async def test_validate_saved_grounding_handles_blocking_empty_legacy_and_note_only_flags(
    storage, reasons, needs_review, expected_status
):
    text = "Delhi is in India."
    created = seed_v2_claim(storage, text, claims=[{
        "claim_text": text, "original_sentence": text, "place_in_content": 0,
        "previous_sentence": "", "start": 0, "end": len(text),
        "sentence_start": 0, "sentence_end": len(text), "sensitive_domain": None,
        "needs_review": False, "review_reasons": [],
        "proposal_spans": [{"quote": text, "start": 0, "end": len(text),
                            "kind": "claim", "sensitive_domain": None}],
    }])
    content_id = created["content_id"]

    def rewrite_flags(table, row):
        if table == "fact_checker_claims":
            record = json.loads(row["record_json"])
            record["review_reasons"] = reasons
            record["needs_review"] = needs_review
            row["record_json"] = json.dumps(record)
        return row

    storage.corrupt = rewrite_flags
    read = await get(content_id)
    assert read.status_code == expected_status
    if expected_status == 502:
        assert read.json()["reason"] == "storage_invalid_response"
    else:
        assert read.json()["claims"][0]["review_reasons"] == reasons
        assert read.json()["claims"][0]["needs_review"] is needs_review
        replay = await post(text, created["key"])
        assert replay.status_code == 200
        assert replay.json()["claims"] == read.json()["claims"]
