"""Explicit request-local warning acknowledgement; never stored review approval."""
from uuid import uuid4

import pytest

from test_claim_storage import get, post
from test_evidence_search import discovery, search


@pytest.mark.asyncio
async def test_explicit_acknowledgement_allows_discovery_without_changing_saved_claim(discovery):
    created = await post("Delhi is in India. It has 20 labs. I like tea.", str(uuid4()))
    assert created.status_code == 200
    saved = created.json()
    claim = saved["claims"][1]
    assert claim["needs_review"] is True

    response = await search({"content_id": saved["content_id"], "claim_id": claim["id"],
                             "provider": "newsapi", "acknowledge_review_warnings": True})

    assert response.status_code == 200
    assert response.json()["claim"] == claim
    assert response.json()["review_warnings_acknowledged"] is True
    assert response.json()["outcome"] == "candidates_found"
    read = await get(saved["content_id"])
    assert read.status_code == 200
    assert read.json()["claims"] == saved["claims"]


@pytest.mark.asyncio
@pytest.mark.parametrize("ack", [None, False])
async def test_default_and_explicit_false_keep_the_review_gate_without_provider_work(discovery, ack):
    created = await post("Delhi is in India. It has 20 labs. I like tea.", str(uuid4()))
    saved = created.json()
    claim = saved["claims"][1]
    body = {"content_id": saved["content_id"], "claim_id": claim["id"], "provider": "newsapi"}
    if ack is not None:
        body["acknowledge_review_warnings"] = ack

    response = await search(body)

    assert response.status_code == 409
    assert response.json()["claim"] == claim
    assert discovery["calls"] == []
    assert discovery["database"].groq_calls == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("ack", ["true", "false", 1, 0, None])
async def test_acknowledgement_requires_a_real_boolean(discovery, ack):
    response = await search({"content_id": "0" * 32, "claim_id": "1" * 32,
                             "provider": "newsapi", "acknowledge_review_warnings": ack})
    assert response.status_code == 422
    assert discovery["calls"] == []
    assert discovery["database"].groq_calls == 0


@pytest.mark.asyncio
async def test_acknowledgement_cannot_supply_replacement_text_or_flags(discovery):
    response = await search({"content_id": "0" * 32, "claim_id": "1" * 32,
                             "provider": "newsapi", "acknowledge_review_warnings": True,
                             "needs_review": False, "claim_text": "Replacement text."})
    assert response.status_code == 422
    assert discovery["calls"] == []


@pytest.mark.asyncio
async def test_acknowledgement_is_request_local_and_does_not_resolve_review(discovery):
    created = await post("Delhi is in India. It has 20 labs. I like tea.", str(uuid4()))
    saved = created.json()
    body = {"content_id": saved["content_id"], "claim_id": saved["claims"][1]["id"], "provider": "newsapi"}
    acknowledged = await search({**body, "acknowledge_review_warnings": True})
    assert acknowledged.status_code == 200
    assert "not approval" in acknowledged.json()["message"]
    calls = len(discovery["calls"])

    retry_without_ack = await search(body)

    assert retry_without_ack.status_code == 409
    assert len(discovery["calls"]) == calls
    assert (await get(saved["content_id"])).json()["claims"] == saved["claims"]
