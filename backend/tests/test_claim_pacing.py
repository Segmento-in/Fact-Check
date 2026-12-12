"""Whole-request headroom at the public Claim Extraction HTTP seam."""
import json
import time
import httpx
import pytest
from app.main import app


def reply(rows):
    return httpx.Response(200, json={'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps({
        'sentences': [{'sentence_id': row['sentence_id'], 'items': [{'kind': 'claim', 'quote': row['text'],
            'claim_text': row['text'], 'sensitive_domain': None}]} for row in rows]})}}]})


async def extract(text):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://testserver') as client:
        return await client.post('/api/claims/extract', json={'text': text})


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'offline-test-key')
    monkeypatch.setenv('GROQ_CLAIM_MODEL', 'openai/gpt-oss-120b')


@pytest.mark.asyncio
async def test_fourth_call_waits_when_prompt_plus_reply_exceeds_remaining_headroom(monkeypatch):
    # Measured rejection: 8000 allowance - 3403 used = 4597 left; request needed 5345.
    # A prior grouped length reply uses a call, so a late 429 cannot be retried.
    originals = ['A' * 1800 + '.', 'B' * 1800 + '.', 'C' * 2000 + '.']
    calls, third_reply_at = [], []

    async def handle(request):
        body = json.loads(request.content)
        rows = json.loads(body['messages'][1]['content'])['sentences']
        calls.append([row['sentence_id'] for row in rows])
        if len(calls) == 1:
            return httpx.Response(200, json={'choices': [{'finish_reason': 'length', 'message': {'content': 'private incomplete draft'}}]})
        if len(calls) == 3:
            third_reply_at.append(time.monotonic())
            result = reply(rows)
            result.headers.update({'x-ratelimit-limit-tokens': '8000', 'x-ratelimit-remaining-tokens': '4597', 'x-ratelimit-reset-tokens': '0.04s'})
            return result
        if len(calls) == 4 and time.monotonic() - third_reply_at[0] < 0.04:
            return httpx.Response(429, headers={'Retry-After': '0.04'}, text='private account details')
        return reply(rows)

    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, 'handle_async_request', transport.handle_async_request)
    response = await extract('\n'.join(originals))
    assert response.status_code == 200
    data = response.json()
    assert [row['claim_text'] for row in data['claims']] == originals
    assert [row['start'] for row in data['claims']] == [0, 1802, 3604]
    assert [row['previous_sentence'] for row in data['claims']] == ['', originals[0], originals[1]]
    assert calls == [[0, 1], [0], [1], [2]]


@pytest.mark.asyncio
async def test_full_reported_allowance_does_not_wait_for_an_unnecessarily_large_byte_estimate(monkeypatch):
    calls = []

    async def handle(request):
        rows = json.loads(json.loads(request.content)['messages'][1]['content'])['sentences']
        calls.append(rows)
        result = reply(rows)
        result.headers.update({'x-ratelimit-limit-tokens': '8000', 'x-ratelimit-remaining-tokens': '8000', 'x-ratelimit-reset-tokens': '3600s'})
        return result

    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, 'handle_async_request', transport.handle_async_request)
    response = await extract('A' * 2000 + '.\n' + 'B' * 2000 + '.')
    assert response.status_code == 200 and len(calls) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize('bad', ['x-ratelimit-limit-tokens', 'x-ratelimit-remaining-tokens', 'x-ratelimit-reset-tokens'])
async def test_malformed_hint_does_not_invent_a_wait_or_crash(monkeypatch, bad):
    calls = []

    async def handle(request):
        rows = json.loads(json.loads(request.content)['messages'][1]['content'])['sentences']
        calls.append(rows)
        result = reply(rows)
        result.headers.update({'x-ratelimit-limit-tokens': '8000', 'x-ratelimit-remaining-tokens': '4597', 'x-ratelimit-reset-tokens': '3600s', bad: 'invalid'})
        return result

    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, 'handle_async_request', transport.handle_async_request)
    response = await extract('A' * 2000 + '.\n' + 'B' * 2000 + '.')
    assert response.status_code == 200 and len(calls) == 2


@pytest.mark.asyncio
async def test_whole_request_wait_past_deadline_returns_no_accepted_prefix(monkeypatch):
    monkeypatch.setenv('CLAIM_TIMEOUT_SECONDS', '1')
    calls = []

    async def handle(request):
        rows = json.loads(json.loads(request.content)['messages'][1]['content'])['sentences']
        calls.append(rows)
        result = reply(rows)
        result.headers.update({'x-ratelimit-limit-tokens': '8000', 'x-ratelimit-remaining-tokens': '4597', 'x-ratelimit-reset-tokens': '60s'})
        return result

    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, 'handle_async_request', transport.handle_async_request)
    response = await extract('A' * 2000 + '.\n' + 'B' * 2000 + '.')
    assert response.status_code == 503 and len(calls) == 1
    assert response.json()['reason'] == 'provider_rate_limited'
    assert response.json()['claims'] == response.json()['skipped_statements'] == []
