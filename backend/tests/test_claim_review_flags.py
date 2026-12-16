"""Narrowed Claim review flag regressions through public HTTP boundaries."""
import importlib
import json
from uuid import uuid4

import pytest

import app.main as main

from test_claim_extraction import groq, item, post_text, proposals
from test_claim_storage import get, post, storage
from test_evidence_capture import PAGE_URL
from test_evidence_classification import judge_http, reply
from test_evidence_passages import evidence, retrieval_http, saved_claim


@pytest.mark.asyncio
async def test_unsupported_normalisation_alone_is_note_only_and_does_not_block(storage):
    text = "Delhi is the capital of India."
    storage.proposal = proposals([item(text, claim_text="New Delhi is India's capital.")])

    response = await post(text, str(uuid4()))

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert claim["claim_text"] == text
    assert claim["needs_review"] is False
    assert claim["review_reasons"] == ["unsupported_normalisation"]


@pytest.mark.asyncio
async def test_unsupported_normalisation_plus_standalone_pronoun_blocks_and_lists_both(groq):
    text = "He opened the clinic in Pune."
    replies, _ = groq
    replies.append(proposals([item(text, claim_text="Priya opened the clinic in Pune.")]))

    response = await post_text(text)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert claim["needs_review"] is True
    assert set(claim["review_reasons"]) == {"unsupported_normalisation", "unresolved_reference"}


@pytest.mark.asyncio
@pytest.mark.parametrize("quote,expected_flagged", [
    ("He\u2019s a terrific person.", True),
    ("Trump praised him.", False),
    ("with Burnham using his acceptance remarks", False),
    ("...renewed Moscow\u2019s claim that Ukraine is run by...", False),
    ("Turning to artificial intelligence, which he referred to as X, he added", True),
    ("We have to harness it.", True),
    ("Drawing on King Charles III\u2019s talks, Burnham proposed reforms, he noted.", False),
])
async def test_unresolved_reference_proper_name_and_stopword_rules(groq, quote, expected_flagged):
    replies, _ = groq
    replies.append(proposals([item(quote)]))

    response = await post_text(quote)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert ("unresolved_reference" in claim["review_reasons"]) is expected_flagged
    assert claim["needs_review"] is expected_flagged


@pytest.mark.asyncio
@pytest.mark.parametrize("quote", [
    "Officials reviewed his report.",
    "The clinic published her findings.",
    "The court delayed its ruling.",
    "Engineers checked their equipment.",
    "Officials stated that funding stopped.",
    "My colleague opened a clinic.",
    "The notebook is hers.",
    "The notebooks are theirs.",
])
async def test_removed_possessives_and_that_alone_never_flag_unresolved_reference(groq, quote):
    replies, _ = groq
    replies.append(proposals([item(quote)]))

    response = await post_text(quote)

    assert response.status_code == 200
    [claim] = response.json()["claims"]
    assert "unresolved_reference" not in claim["review_reasons"]
    assert claim["needs_review"] is False


@pytest.mark.asyncio
async def test_classify_gate_accepts_note_only_claim_and_blocks_unresolved_reference(judge_http):
    text = "Delhi is in India."
    judge_http["database"].proposal = proposals([item(text, claim_text="New Delhi is in India.")])
    created = await post(text, str(uuid4()))
    assert created.status_code == 200
    note_only = created.json()["claims"][0]
    assert note_only["needs_review"] is False
    assert note_only["review_reasons"] == ["unsupported_normalisation"]

    allowed = await evidence("classify", {
        "content_id": created.json()["content_id"],
        "claim_id": note_only["id"],
        "url": PAGE_URL,
    })
    assert allowed.status_code == 200
    assert allowed.json()["outcome"] == "classified"

    blocked_ids, blocked_claim = await saved_claim(judge_http, "It has 20 labs.")
    assert blocked_claim["needs_review"] is True
    assert blocked_claim["review_reasons"] == ["unresolved_reference"]
    blocked = await evidence("classify", {**blocked_ids, "url": PAGE_URL})
    assert blocked.status_code == 409
    assert blocked.json()["reason"] == "claim_needs_review"


@pytest.mark.asyncio
async def test_committed_extraction_replay_returns_identical_note_only_claims(storage):
    text = "Delhi is in India."
    storage.proposal = proposals([item(text, claim_text="New Delhi is in India.")])
    key = str(uuid4())

    created = await post(text, key)
    assert created.status_code == 200
    saved = created.json()
    assert saved["claims"][0]["needs_review"] is False
    assert saved["claims"][0]["review_reasons"] == ["unsupported_normalisation"]

    fresh_app = importlib.reload(main).app
    replay = await post(text, key, application=fresh_app)
    assert replay.status_code == 200
    assert replay.json() == saved
    assert storage.groq_calls == 1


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
    storage.proposal = proposals([item(text)])
    key = str(uuid4())
    created = await post(text, key)
    assert created.status_code == 200
    content_id = created.json()["content_id"]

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
        replay = await post(text, key)
        assert replay.status_code == 200
        assert replay.json()["claims"] == read.json()["claims"]

