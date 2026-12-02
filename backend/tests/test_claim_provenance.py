"""Proposal provenance at the public Claims HTTP boundary."""
import importlib
from uuid import uuid4

import pytest

import app.main as main

from test_claim_extraction import groq, item, post_text, proposals
from test_claim_storage import get, post, storage


@pytest.mark.asyncio
async def test_restored_claim_retains_each_exact_original_proposal_span(groq):
    text = "Mira inspected the bridge and reported 3 cracks."
    replies, _ = groq
    replies.append(proposals([
        item("inspected the bridge"), item("3 cracks.", domain="safety"),
    ]))

    response = await post_text(text)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert claim["claim_text"] == text
    assert claim.get("proposal_spans") == [
        {"quote": "inspected the bridge", "start": 5, "end": 25,
         "kind": "claim", "sensitive_domain": None},
        {"quote": "3 cracks.", "start": 39, "end": 48,
         "kind": "claim", "sensitive_domain": "safety"},
    ]
    assert claim["needs_review"] is True


@pytest.mark.asyncio
async def test_provenance_schema_two_survives_saved_reload_and_exact_retry(storage):
    text = "Mira inspected the bridge and reported 3 cracks."
    storage.proposal = proposals([item("inspected the bridge"), item("3 cracks.", domain="safety")])
    key = str(uuid4())

    created = await post(text, key)
    assert created.status_code == 200
    assert created.json().get("schema_version") == 2
    saved = created.json()
    fresh_app = importlib.reload(main).app
    read = await get(saved["content_id"], application=fresh_app)
    assert read.status_code == 200
    assert read.json()["schema_version"] == 2
    assert read.json()["claims"] == saved["claims"]
    retry = await post(text, key, application=fresh_app)
    assert retry.status_code == 200
    assert retry.json() == saved
    assert storage.groq_calls == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("damage", ["invented_quote", "wrong_offset", "overlap", "missing_spans"])
async def test_corrupt_saved_proposal_provenance_is_rejected_through_read_api(storage, damage):
    import json

    text = "Mira inspected the bridge and reported 3 cracks."
    storage.proposal = proposals([item("inspected the bridge"), item("3 cracks.", domain="safety")])
    created = await post(text, str(uuid4()))
    assert created.status_code == 200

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
    read = await get(created.json()["content_id"])
    assert read.status_code == 502
    assert read.json()["reason"] == "storage_invalid_response"


@pytest.mark.asyncio
async def test_unclassified_fallback_does_not_invent_a_proposal_span(groq):
    text = "Alice opened a lab; Bob hired 3 staff."
    replies, _ = groq
    replies.append(proposals([item("Alice opened a lab")]))
    response = await post_text(text)
    assert response.status_code == 200
    partial, fallback = response.json()["claims"]
    assert partial["proposal_spans"][0]["quote"] == "Alice opened a lab"
    assert fallback["claim_text"] == text
    assert fallback["proposal_spans"] == []
    assert fallback["review_reasons"] == ["unclassified_text"]
