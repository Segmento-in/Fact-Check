"""Public Claim Extraction behavior under bounded external provider limits."""
import asyncio
import json
import time

import httpx
import pytest

from app.main import app


@pytest.fixture(autouse=True)
def offline_config(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'offline-test-key')
    monkeypatch.setenv('GROQ_CLAIM_MODEL', 'openai/gpt-oss-120b')
    monkeypatch.setenv('CLAIM_STORAGE_ENABLED', 'false')


async def extract(text):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://testserver') as client:
        return await client.post('/api/claims/extract', json={'text': text})


def grounded_reply(article_text):
    return httpx.Response(200, json={'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps({
        'items': [{'kind': 'claim', 'source_sentence': article_text, 'claim_text': article_text,
                   'sensitive_domain': None, 'search_queries': [article_text[:200]]}]})}}]})


def provider(monkeypatch, handler):
    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, 'handle_async_request', transport.handle_async_request)


@pytest.mark.asyncio
async def test_provider_directed_rate_wait_recovers_without_a_client_retry(monkeypatch):
    arrived = []

    async def handler(request):
        arrived.append(time.monotonic())
        if len(arrived) == 1:
            return httpx.Response(429, headers={'Retry-After': '0.03'}, text='private quota/account details')
        return grounded_reply(json.loads(json.loads(request.content)['messages'][1]['content'])['article_text'])

    provider(monkeypatch, handler)
    response = await extract('Delhi is in India.')
    assert response.status_code == 200
    assert response.json()['claims'][0]['claim_text'] == 'Delhi is in India.'
    assert len(arrived) == 2
    assert arrived[1] - arrived[0] >= 0.03


@pytest.mark.asyncio
async def test_low_token_headroom_waits_for_reset_before_retry_call(monkeypatch):
    arrived = []

    async def handler(request):
        arrived.append(time.monotonic())
        article = json.loads(json.loads(request.content)['messages'][1]['content'])['article_text']
        if len(arrived) == 1:
            response = httpx.Response(200, json={'choices': [{'finish_reason': 'stop', 'message': {'content': '{}'}}]})
            response.headers.update({'x-ratelimit-remaining-tokens': '0', 'x-ratelimit-reset-tokens': '0.03s'})
            return response
        if arrived[1] - arrived[0] < 0.03:
            return httpx.Response(429, text='private token bucket detail')
        return grounded_reply(article)

    provider(monkeypatch, handler)
    response = await extract('Delhi is in India.')
    assert response.status_code == 200
    assert len(response.json()['claims']) == 1
    assert len(arrived) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize('model,effort', [('openai/gpt-oss-120b', 'low'), ('openai/gpt-oss-20b', 'low'), ('other-configured-model', None)])
async def test_current_configured_model_uses_only_its_supported_reasoning_control(monkeypatch, model, effort):
    monkeypatch.setenv('GROQ_CLAIM_MODEL', model)
    seen = []

    async def handler(request):
        body = json.loads(request.content)
        seen.append(body)
        return grounded_reply(json.loads(body['messages'][1]['content'])['article_text'])

    provider(monkeypatch, handler)
    response = await extract('Delhi is in India.')
    assert response.status_code == 200
    assert seen[0]['model'] == model
    assert seen[0].get('reasoning_effort') == effort


@pytest.mark.asyncio
@pytest.mark.parametrize('hint', [None, '-1', 'nan', 'inf', '3601', 'not-a-delay', 'Wed, 21 Oct 2015 07:28:00 GMT'])
async def test_bad_retry_hints_do_not_trigger_a_guessed_wait_or_expose_provider_errors(monkeypatch, caplog, hint):
    calls = []

    async def handler(request):
        calls.append(request)
        return httpx.Response(429, headers={} if hint is None else {'Retry-After': hint}, text='PRIVATE_KEY PRIVATE_DRAFT PRIVATE_ACCOUNT')

    provider(monkeypatch, handler)
    response = await extract('Delhi is in India.')
    assert response.status_code == 503
    assert response.json()['reason'] == 'provider_rate_limited'
    assert response.json()['claim_issue']['rule'] == 'rate_limited'
    assert response.json()['claim_issue']['provider_status'] == 429
    assert response.json()['claims'] == response.json()['skipped_statements'] == []
    assert len(calls) == 1
    assert 'Retry-After' not in response.headers
    assert 'PRIVATE_' not in response.text + caplog.text


@pytest.mark.asyncio
async def test_repeated_429_retries_only_once_and_returns_safe_wait_hint(monkeypatch):
    calls = []

    async def handler(request):
        calls.append(request)
        return httpx.Response(429, headers={'Retry-After': '0.01'}, text='private')

    provider(monkeypatch, handler)
    response = await extract('Delhi is in India.')
    assert response.status_code == 503
    assert len(calls) == 2
    assert response.headers['Retry-After'] == '1'
    assert response.json()['retry_after_seconds'] == 0.01


@pytest.mark.asyncio
async def test_wait_longer_than_deadline_fails_without_sleep_or_second_call(monkeypatch):
    monkeypatch.setenv('CLAIM_TIMEOUT_SECONDS', '1')
    calls = []

    async def handler(request):
        calls.append(request)
        return httpx.Response(429, headers={'Retry-After': '60'})

    provider(monkeypatch, handler)
    response = await extract('Delhi is in India.')
    assert response.status_code == 503
    assert response.json()['retry_after_seconds'] > 59
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_truncation_then_rate_limit_keeps_both_safe_failure_causes(monkeypatch):
    calls = []

    async def handler(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(200, json={'choices': [{'finish_reason': 'length', 'message': {'content': 'private draft'}}]})
        return httpx.Response(429, text='private account')

    provider(monkeypatch, handler)
    response = await extract('Delhi is in India.')
    assert response.status_code == 503
    assert response.json()['claim_issue'] == {'rule': 'rate_limited', 'provider_status': 429, 'previous_reply_rule': 'truncated_reply'}
    assert len(calls) == 2
