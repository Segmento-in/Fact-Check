"""Legacy schema-2 Sensitive Domain retention through saved reload and committed replay."""
import importlib

import pytest

import app.main as main

from test_claim_storage import get, post, seed_v2_claim, storage


@pytest.mark.asyncio
async def test_merged_available_domain_survives_saved_reload_and_committed_replay(storage):
    text = "Mira inspected the bridge and reported 3 cracks."
    saved = seed_v2_claim(storage, text, claims=[{
        "claim_text": text, "original_sentence": text, "place_in_content": 0,
        "previous_sentence": "", "start": 0, "end": len(text),
        "sentence_start": 0, "sentence_end": len(text), "sensitive_domain": "safety",
        "needs_review": True, "review_reasons": ["context_restored", "unclassified_text"],
        "proposal_spans": [
            {"quote": "inspected the bridge", "start": 5, "end": 25, "kind": "claim", "sensitive_domain": None},
            {"quote": "3 cracks.", "start": 39, "end": 48, "kind": "claim", "sensitive_domain": "safety"},
        ],
    }])
    [claim] = saved["claims"]
    fresh_app = importlib.reload(main).app
    read = await get(saved["content_id"], application=fresh_app)
    assert read.status_code == 200
    assert read.json()["claims"] == [claim]
    assert read.json()["schema_version"] == 2
    replay = await post(text, saved["key"], application=fresh_app)
    assert replay.status_code == 200
    assert replay.json()["claims"] == [claim]
    assert storage.groq_calls == 0
