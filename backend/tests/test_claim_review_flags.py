"""Legacy schema-2 review flag validation, replay, and classify gate regressions."""
import importlib
import json
from uuid import uuid4

import pytest

import app.main as main

from test_claim_storage import get, post, seed_v2_claim, storage
from test_evidence_capture import PAGE_URL
from test_evidence_classification import judge_http
from test_evidence_passages import evidence, retrieval_http


@pytest.mark.asyncio
async def test_classify_gate_accepts_note_only_claim_and_blocks_unresolved_reference(judge_http):
    text = "Delhi is in India."
    created = seed_v2_claim(judge_http["database"], text, claims=[{
        "claim_text": text, "original_sentence": text, "place_in_content": 0,
        "previous_sentence": "", "start": 0, "end": len(text),
        "sentence_start": 0, "sentence_end": len(text), "sensitive_domain": None,
        "needs_review": False, "review_reasons": ["unsupported_normalisation"],
        "proposal_spans": [{"quote": text, "start": 0, "end": len(text),
                            "kind": "claim", "sensitive_domain": None}],
    }])
    note_only = created["claims"][0]

    allowed = await evidence("classify", {
        "content_id": created["content_id"],
        "claim_id": note_only["id"],
        "url": PAGE_URL,
    })
    assert allowed.status_code == 200
    assert allowed.json()["outcome"] == "classified"

    blocked_saved = seed_v2_claim(judge_http["database"], "It has 20 labs.")
    blocked = await evidence("classify", {
        "content_id": blocked_saved["content_id"],
        "claim_id": blocked_saved["claims"][0]["id"],
        "url": PAGE_URL,
    })
    assert blocked.status_code == 409
    assert blocked.json()["reason"] == "claim_needs_review"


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

