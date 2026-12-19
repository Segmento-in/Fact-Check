"""Whole-request headroom at the public Claim Extraction HTTP seam."""
import asyncio
import json
import httpx
import pytest
from app.main import app


def reply(article_text):
    return httpx.Response(200, json={'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps({
        'items': [{'kind': 'claim', 'source_sentence': article_text, 'claim_text': article_text,
                   'sensitive_domain': None, 'search_queries': [article_text[:200]]}]})}}]})


async def extract(text):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://testserver') as client:
        return await client.post('/api/claims/extract', json={'text': text})


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'offline-test-key')
    monkeypatch.setenv('GROQ_CLAIM_MODEL', 'openai/gpt-oss-120b')


@pytest.mark.asyncio
async def test_retry_waits_when_prompt_plus_reply_exceeds_remaining_headroom(monkeypatch):
    loop = asyncio.get_running_loop()
    fake_now = [0.0]
    orig_sleep = asyncio.sleep
    waits = []
    monkeypatch.setattr(loop, 'time', lambda: fake_now[0])

    async def fake_sleep(seconds, result=None):
        waits.append(seconds)
        fake_now[0] += seconds
        await orig_sleep(0)
        return result

    monkeypatch.setattr(asyncio, 'sleep', fake_sleep)
    calls, first_reply_at = [], []

    async def handle(request):
        article = json.loads(json.loads(request.content)['messages'][1]['content'])['article_text']
        calls.append(article)
        if len(calls) == 1:
            first_reply_at.append(loop.time())
            result = httpx.Response(200, json={'choices': [{'finish_reason': 'length', 'message': {'content': 'private incomplete draft'}}]})
            result.headers.update({'x-ratelimit-limit-tokens': '8000', 'x-ratelimit-remaining-tokens': '4597', 'x-ratelimit-reset-tokens': '0.1s'})
            return result
        if len(calls) == 2 and loop.time() - first_reply_at[0] < 0.1 - 1e-9:
            return httpx.Response(429, headers={'Retry-After': '0.04'}, text='private account details')
        return reply(article)

    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, 'handle_async_request', transport.handle_async_request)
    response = await extract('Delhi is in India.')
    assert response.status_code == 200
    assert response.json()['claims'][0]['claim_text'] == 'Delhi is in India.'
    assert len(calls) == 2
    assert len(waits) == 1 and abs(waits[0] - 0.1) < 1e-9


@pytest.mark.asyncio
async def test_full_reported_allowance_does_not_wait_for_an_unnecessarily_large_byte_estimate(monkeypatch):
    calls = []

    async def handle(request):
        article = json.loads(json.loads(request.content)['messages'][1]['content'])['article_text']
        calls.append(article)
        if len(calls) == 1:
            result = httpx.Response(200, json={'choices': [{'finish_reason': 'stop', 'message': {'content': '{}'}}]})
            result.headers.update({'x-ratelimit-limit-tokens': '8000', 'x-ratelimit-remaining-tokens': '8000', 'x-ratelimit-reset-tokens': '3600s'})
            return result
        return reply(article)

    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, 'handle_async_request', transport.handle_async_request)
    response = await extract('A' * 2000 + '.\n' + 'B' * 2000 + '.')
    assert response.status_code == 200 and len(calls) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize('bad', ['x-ratelimit-limit-tokens', 'x-ratelimit-remaining-tokens', 'x-ratelimit-reset-tokens'])
async def test_malformed_hint_does_not_invent_a_wait_or_crash(monkeypatch, bad):
    calls = []

    async def handle(request):
        article = json.loads(json.loads(request.content)['messages'][1]['content'])['article_text']
        calls.append(article)
        if len(calls) == 1:
            result = httpx.Response(200, json={'choices': [{'finish_reason': 'stop', 'message': {'content': '{}'}}]})
            result.headers.update({'x-ratelimit-limit-tokens': '8000', 'x-ratelimit-remaining-tokens': '4597', 'x-ratelimit-reset-tokens': '3600s', bad: 'invalid'})
            return result
        return reply(article)

    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, 'handle_async_request', transport.handle_async_request)
    response = await extract('A' * 2000 + '.\n' + 'B' * 2000 + '.')
    assert response.status_code == 200 and len(calls) == 2


@pytest.mark.asyncio
async def test_whole_request_wait_past_deadline_returns_no_accepted_prefix(monkeypatch):
    monkeypatch.setenv('CLAIM_TIMEOUT_SECONDS', '1')
    calls = []

    async def handle(request):
        article = json.loads(json.loads(request.content)['messages'][1]['content'])['article_text']
        calls.append(article)
        result = httpx.Response(200, json={'choices': [{'finish_reason': 'stop', 'message': {'content': '{}'}}]})
        result.headers.update({'x-ratelimit-limit-tokens': '8000', 'x-ratelimit-remaining-tokens': '4597', 'x-ratelimit-reset-tokens': '60s'})
        return result

    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, 'handle_async_request', transport.handle_async_request)
    response = await extract('A' * 2000 + '.\n' + 'B' * 2000 + '.')
    assert response.status_code == 503 and len(calls) == 1
    assert response.json()['reason'] == 'provider_rate_limited'
    assert response.json()['claims'] == response.json()['skipped_statements'] == []
