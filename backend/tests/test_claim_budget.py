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


def grounded_reply(sentences):
    return httpx.Response(200, json={'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps({
        'sentences': [{'sentence_id': sentence['sentence_id'], 'items': [{'kind': 'claim',
            'quote': sentence['text'], 'claim_text': sentence['text'], 'sensitive_domain': None}]}
            for sentence in sentences]})}}]})


def provider(monkeypatch, handler):
    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, 'handle_async_request', transport.handle_async_request)


@pytest.mark.asyncio
async def test_complete_article_survives_provider_work_limit_without_losing_global_locations(monkeypatch):
    # Fixed synthetic Unicode spans: 2001 code points each; starts 0, 2002, 4004.
    originals = ['🧭 ' + 'A' * 1998 + '.', 'B' * 2000 + '.', 'C' * 2000 + '.']
    seen = []

    async def handler(request):
        body = json.loads(request.content)
        rows = json.loads(body['messages'][1]['content'])['sentences']
        seen.extend(row['sentence_id'] for row in rows)
        if sum(len(row['text']) for row in rows) > 4000:
            return httpx.Response(413, text='private provider token limit detail')
        return grounded_reply(rows)

    provider(monkeypatch, handler)
    response = await extract('\n'.join(originals))
    assert response.status_code == 200
    data = response.json()
    assert [row['claim_text'] for row in data['claims']] == originals
    assert [row['start'] for row in data['claims']] == [0, 2002, 4004]
    assert [row['place_in_content'] for row in data['claims']] == [0, 1, 2]
    assert [row['previous_sentence'] for row in data['claims']] == ['', originals[0], originals[1]]
    assert seen == [0, 1, 2]
    assert all(not row['needs_review'] for row in data['claims'])


@pytest.mark.asyncio
async def test_provider_directed_rate_wait_recovers_without_a_client_retry(monkeypatch):
    arrived = []

    async def handler(request):
        arrived.append(time.monotonic())
        if len(arrived) == 1:
            return httpx.Response(429, headers={'Retry-After': '0.03'}, text='private quota/account details')
        return grounded_reply(json.loads(json.loads(request.content)['messages'][1]['content'])['sentences'])

    provider(monkeypatch, handler)
    response = await extract('Delhi is in India.')
    assert response.status_code == 200
    assert response.json()['claims'][0]['claim_text'] == 'Delhi is in India.'
    assert len(arrived) == 2
    assert arrived[1] - arrived[0] >= 0.03


@pytest.mark.asyncio
async def test_provider_rejected_group_splits_at_sentence_boundaries(monkeypatch):
    originals = ['A' * 1800 + '.', 'B' * 1800 + '.']
    seen = []

    async def handler(request):
        rows = json.loads(json.loads(request.content)['messages'][1]['content'])['sentences']
        seen.append([row['sentence_id'] for row in rows])
        if sum(len(row['text']) for row in rows) > 2000:
            return httpx.Response(413, text='private token/account detail')
        return grounded_reply(rows)

    provider(monkeypatch, handler)
    response = await extract('\n'.join(originals))
    assert response.status_code == 200
    assert [row['claim_text'] for row in response.json()['claims']] == originals
    assert [row['start'] for row in response.json()['claims']] == [0, 1802]
    assert seen == [[0, 1], [0], [1]]


@pytest.mark.asyncio
async def test_low_token_headroom_waits_for_reset_before_the_next_batch(monkeypatch):
    arrived = []

    async def handler(request):
        arrived.append(time.monotonic())
        rows = json.loads(json.loads(request.content)['messages'][1]['content'])['sentences']
        if len(arrived) > 1 and arrived[1] - arrived[0] < 0.03:
            return httpx.Response(429, text='private token bucket detail')
        response = grounded_reply(rows)
        response.headers.update({'x-ratelimit-remaining-tokens': '0', 'x-ratelimit-reset-tokens': '0.03s'})
        return response

    provider(monkeypatch, handler)
    response = await extract('A' * 2000 + '.\n' + 'B' * 2000 + '.')
    assert response.status_code == 200
    assert len(response.json()['claims']) == 2
    assert len(arrived) == 2


@pytest.mark.asyncio
async def test_proven_truncated_group_is_split_without_accepting_its_partial_json(monkeypatch):
    seen = []

    async def handler(request):
        rows = json.loads(json.loads(request.content)['messages'][1]['content'])['sentences']
        seen.append([row['sentence_id'] for row in rows])
        if len(rows) > 1:
            return httpx.Response(200, json={'choices': [{'finish_reason': 'length', 'message': {'content': '{private draft'}}]})
        return grounded_reply(rows)

    provider(monkeypatch, handler)
    response = await extract('Delhi is in India. Paris is in France.')
    assert response.status_code == 200
    assert [row['claim_text'] for row in response.json()['claims']] == ['Delhi is in India.', 'Paris is in France.']
    assert seen == [[0, 1], [0], [1]]


@pytest.mark.asyncio
@pytest.mark.parametrize('model,effort', [('openai/gpt-oss-120b', 'low'), ('openai/gpt-oss-20b', 'low'), ('other-configured-model', None)])
async def test_current_configured_model_uses_only_its_supported_reasoning_control(monkeypatch, model, effort):
    monkeypatch.setenv('GROQ_CLAIM_MODEL', model)
    seen = []

    async def handler(request):
        body = json.loads(request.content)
        seen.append(body)
        return grounded_reply(json.loads(body['messages'][1]['content'])['sentences'])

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
async def test_too_many_initial_groups_spends_no_provider_calls(monkeypatch):
    async def handler(request):
        pytest.fail('Unfinishable initial work must not consume provider quota')

    provider(monkeypatch, handler)
    response = await extract('\n'.join(chr(65 + i) * 3500 + '.' for i in range(5)))
    assert response.status_code == 413
    assert response.json()['reason'] == 'call_budget_exceeded'
    assert response.json()['claims'] == []


@pytest.mark.asyncio
async def test_repairs_share_total_call_ceiling_and_never_return_accepted_prefix(monkeypatch):
    calls = []

    async def handler(request):
        calls.append(json.loads(json.loads(request.content)['messages'][1]['content'])['sentences'])
        if len(calls) == 2:
            return httpx.Response(200, json={'choices': [{'finish_reason': 'stop', 'message': {'content': '{}'}}]})
        return grounded_reply(calls[-1])

    provider(monkeypatch, handler)
    response = await extract('\n'.join(chr(65 + i) * 2000 + '.' for i in range(4)))
    assert response.status_code == 503
    assert response.json()['reason'] == 'call_budget_exceeded'
    assert response.json()['claims'] == response.json()['skipped_statements'] == []
    assert len(calls) == 4


@pytest.mark.asyncio
async def test_one_oversized_sentence_is_not_clipped_or_retried(monkeypatch):
    calls = []
    original = 'A' * 5000 + '.'

    async def handler(request):
        calls.append(json.loads(json.loads(request.content)['messages'][1]['content'])['sentences'])
        return httpx.Response(413, text='private request size')

    provider(monkeypatch, handler)
    response = await extract(original)
    assert response.status_code == 503
    assert response.json()['reason'] == 'provider_request_too_large'
    assert response.json()['claim_issue']['provider_status'] == 413
    assert len(calls) == 1 and calls[0][0]['text'] == original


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
