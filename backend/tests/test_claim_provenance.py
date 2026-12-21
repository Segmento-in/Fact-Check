"""Legacy schema-2 proposal provenance read/replay/validation at the Claims HTTP boundary."""
import importlib
import json
from uuid import uuid4

import pytest

import app.main as main

from test_claim_storage import get, post, seed_v2_claim, storage


def _v2_provenance_fixture(storage):
    text = "Mira inspected the bridge and reported 3 cracks."
    claims = [{
        "claim_text": text,
        "original_sentence": text,
        "place_in_content": 0,
        "previous_sentence": "",
        "start": 0,
        "end": len(text),
        "sentence_start": 0,
        "sentence_end": len(text),
        "sensitive_domain": "safety",
        "needs_review": True,
        "review_reasons": ["context_restored", "unclassified_text"],
        "proposal_spans": [
            {"quote": "inspected the bridge", "start": 5, "end": 25, "kind": "claim", "sensitive_domain": None},
            {"quote": "3 cracks.", "start": 39, "end": 48, "kind": "claim", "sensitive_domain": "safety"},
        ],
    }]
    return text, seed_v2_claim(storage, text, claims=claims)


@pytest.mark.asyncio
async def test_provenance_schema_two_survives_saved_reload_and_exact_retry(storage):
    text, seeded = _v2_provenance_fixture(storage)

    fresh_app = importlib.reload(main).app
    read = await get(seeded["content_id"], application=fresh_app)
    assert read.status_code == 200
    assert read.json()["schema_version"] == 2
    assert read.json()["claims"] == seeded["claims"]
    retry = await post(text, seeded["key"], application=fresh_app)
    assert retry.status_code == 200
    assert retry.json()["schema_version"] == 2
    assert retry.json()["claims"] == seeded["claims"]
    assert storage.groq_calls == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("damage", ["invented_quote", "wrong_offset", "overlap", "missing_spans"])
async def test_corrupt_saved_proposal_provenance_is_rejected_through_read_api(storage, damage):
    _, seeded = _v2_provenance_fixture(storage)

    def corrupt(table, row):
        if table == "fact_checker_claims":
            record = json.loads(row["record_json"])
            if damage == "invented_quote":
                record["proposal_spans"][0]["quote"] = "invented bridge"
            elif damage == "wrong_offset":
                record["proposal_spans"][0]["start"] = 0
            elif damage == "overlap":
                record["proposal_spans"].append(record["proposal_spans"][0])
            else:
                record.pop("proposal_spans")
            row["record_json"] = json.dumps(record)
        return row

    storage.corrupt = corrupt
    read = await get(seeded["content_id"])
    assert read.status_code == 502
    assert read.json()["reason"] == "storage_invalid_response"
