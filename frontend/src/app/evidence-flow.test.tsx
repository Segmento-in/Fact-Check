import { StrictMode } from 'react';
import '@testing-library/jest-dom/vitest';
import { render, screen, fireEvent, cleanup, act, within } from '@testing-library/react';
import { describe, afterEach, beforeEach, expect, it, vi } from 'vitest';
import CheckPage from './page';
import { createEvidenceWorkflow } from '@/lib/data-source/evidence-live';
import { STANCE_SENTENCE } from '@/components/LiveEvidenceResult';
import g20Fixture from './__fixtures__/g20.json';
import bbcFixture from './__fixtures__/bbc.json';
import feedDrugFixture from './__fixtures__/feed-drug.json';
import { CONTENT_KIND_LABEL, CONTENT_KIND_ORDER, LIVE_ARTICLE_LINK_HELP, LIVE_TYPED_TEXT_HELP } from '@/lib/vocabulary';
import { hasEmoji, hasPercent } from '@/test/text-rules';
import { getContrastBetweenTokens } from '@/lib/contrast';

let searchParams = new URLSearchParams();
vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: vi.fn() }),
  useSearchParams: () => searchParams,
}));

// Synthetic external HTTP fixtures, never runtime Evidence or saved report seeds.
const articleUrl = 'https://timesofindia.indiatimes.com/city/riverford/original';
const publisherUrl = 'https://www.hindustantimes.com/india-news/bridge-report';
const contentId = 'a'.repeat(32);
const claim = {
  id: 'b'.repeat(32), claim_text: 'Riverford bridge opened in 2024.',
  original_sentence: 'Riverford bridge opened in 2024.', previous_sentence: '',
  place_in_content: 0, sensitive_domain: 'safety', needs_review: true,
  review_reasons: ['context_restored'],
  proposal_spans: [{ quote: 'Riverford bridge', start: 0, end: 16, kind: 'claim', sensitive_domain: 'safety' }],
};
const saved = {
  status: 'ok', reason: null, message: 'Saved.', content_id: contentId,
  schema_version: 2, claims: [claim], skipped_statements: []
};
const quote = 'The Riverford bridge opened in 2024.';
const found = {
  status: 'ok',
  schema_version: 1,
  outcome: 'checked',
  message: 'Evidence found and compared. Read the sources before you rely on this.',
  claim_id: claim.id,
  verdict: 'supported',
  confidence: 'fairly_sure',
  proofs: [{
    tag: 'E1',
    stance: 'supports',
    quote,
    url: publisherUrl,
    host: 'hindustantimes.com',
    site_name: 'Hindustan Times',
    title: 'Bridge opens',
    published_date: null,
    fetched_at: '2026-12-02T11:40:03Z',
    provider: 'tavily',
    preferred: true,
    copy_group_id: 'G1',
  }],
  counts: {
    supports: 1,
    supports_only_part: 0,
    opposes: 0,
    says_nothing: 0,
    sites: { supports: 1, supports_only_part: 0, opposes: 0 },
  },
  passages_removed: 0,
  search_notes: {
    queries_run: 3,
    queries_failed: 0,
    results_skipped: 0,
    low_relevance_dropped: 0,
    social_skipped: 0,
    origin_excluded: 0,
    duplicates_merged: 0,
    passages_judged: 1,
    passages_trimmed: 0,
    fallback_used: false,
    fallback_issue: null,
    tavily_issue: null,
  },
};

const requests: { url: string; init: RequestInit }[] = [];
let claimsReply: () => unknown;
let evidenceReply: () => unknown;
let evidenceStatus: number;

beforeEach(() => {
  searchParams = new URLSearchParams();
  vi.stubEnv('NEXT_PUBLIC_API_BASE_URL', 'http://localhost:8000');
  requests.length = 0;
  claimsReply = () => structuredClone(saved);
  evidenceReply = () => structuredClone(found);
  evidenceStatus = 200;
  vi.stubGlobal('fetch', vi.fn(async (input: string, init: RequestInit) => {
    requests.push({ url: input, init });
    const data = input.endsWith('/api/content/extract')
      ? { status: 'ok', text: claim.claim_text, word_count: 5, final_url: articleUrl, message: 'Extracted.' }
      : input.endsWith('/api/claims/extract') ? claimsReply()
        : input.endsWith('/api/evidence/check') ? evidenceReply()
          : (() => { throw new Error('Unexpected external HTTP request'); })();
    return new Response(JSON.stringify(data), { status: input.endsWith('/api/evidence/check') ? evidenceStatus : 200, headers: { 'Content-Type': 'application/json' } });
  }));
});

afterEach(() => { cleanup(); vi.useRealTimers(); vi.unstubAllGlobals(); vi.unstubAllEnvs(); vi.restoreAllMocks(); });

function startArticle() {
  render(<CheckPage />);
  fireEvent.change(screen.getByLabelText('Article URL'), { target: { value: articleUrl } });
  fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));
}
async function extractAndChoose() {
  startArticle();
  fireEvent.click(await screen.findByRole('button', { name: claim.claim_text }));
}

it('sends UUID v4 Idempotency-Key on extraction and renders no report link in live mode', async () => {
  await extractAndChoose();
  expect(screen.queryByRole('button', { name: 'Find sources' })).not.toBeInTheDocument();
  expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
  expect(await screen.findByText(quote)).toBeInTheDocument();
  expect(requests).toHaveLength(3);
  expect(JSON.parse(requests[0].init.body as string)).toEqual({ url: articleUrl });
  expect(JSON.parse(requests[1].init.body as string)).toEqual({ text: claim.claim_text });
  const key = new Headers(requests[1].init.headers).get('Idempotency-Key');
  expect(key).toMatch(/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i);
  expect(document.querySelector('a[href^="/report/"]')).not.toBeInTheDocument();
});

it('retries an uncertain Claim save with the identical key/text and a new intended extraction gets a new key', async () => {
  let fail = true;
  claimsReply = () => { if (fail) { fail = false; throw new TypeError('connection lost'); } return structuredClone(saved); };
  startArticle();
  fireEvent.click(await screen.findByRole('button', { name: 'Retry Claims' }));
  await screen.findByRole('button', { name: claim.claim_text });
  expect(requests).toHaveLength(3);
  expect(requests[1].url).toBe(requests[2].url);
  expect(requests[1].init.body).toBe(requests[2].init.body);
  const key = new Headers(requests[1].init.headers).get('Idempotency-Key');
  expect(new Headers(requests[2].init.headers).get('Idempotency-Key')).toBe(key);
  fireEvent.click(screen.getByRole('button', { name: 'Check another article' }));
  fireEvent.change(screen.getByLabelText('Article URL'), { target: { value: articleUrl } });
  fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));
  await screen.findByRole('button', { name: claim.claim_text });
  expect(requests).toHaveLength(5);
  expect(new Headers(requests[4].init.headers).get('Idempotency-Key')).not.toBe(key);
});

it('shows expandable original sentence and preceding context', async () => {
  const second = { ...claim, id: 'c'.repeat(32), claim_text: 'The council approved the bridge.', original_sentence: 'The council approved the bridge.', previous_sentence: claim.claim_text };
  claimsReply = () => ({ ...saved, claims: [claim, second] });
  evidenceReply = () => ({ ...found, claim_id: second.id });
  startArticle();
  fireEvent.click(await screen.findByRole('button', { name: second.claim_text }));
  await screen.findByRole('button', { name: 'Check again' });
  fireEvent.click(screen.getByText('Read the claim in context'));
  expect(screen.getByText('Preceding context')).toBeVisible();
  expect(screen.getByText('Source sentence')).toBeVisible();
});

it('keeps unsaved extraction from becoming searchable', async () => {
  claimsReply = () => ({ ...saved, content_id: null });
  startArticle();
  const alert = await screen.findByRole('alert');
  expect(alert).toHaveTextContent('Claims were not saved. Please try again in a moment.');
  expect(alert.textContent).not.toMatch(/backend/i);
  expect(screen.queryByRole('button', { name: claim.claim_text })).not.toBeInTheDocument();
  expect(requests).toHaveLength(2);
});

it('shows no checkable Claims without a report or an evidence call', async () => {
  claimsReply = () => ({ ...saved, claims: [] });
  startArticle();
  expect(await screen.findByText('No checkable Claims were found. Try another article.')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Check another article' })).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Check again' })).not.toBeInTheDocument();
  expect(requests).toHaveLength(2);
});

it('bounds a stalled request and leaves retry explicit', async () => {
  startArticle();
  const claimBtn = await screen.findByRole('button', { name: claim.claim_text });
  vi.useFakeTimers();
  vi.mocked(fetch).mockImplementationOnce((input, init) => {
    requests.push({ url: String(input), init: init! });
    return new Promise((_, reject) => init?.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError'))));
  });
  fireEvent.click(claimBtn);
  expect(screen.getByRole('button', { name: claim.claim_text })).toBeDisabled();
  await act(async () => { await vi.advanceTimersByTimeAsync(70_000); });
  expect(screen.getByRole('alert')).toHaveTextContent('took too long');
  expect(screen.getByRole('button', { name: 'Try again' })).toBeEnabled();
  expect(requests).toHaveLength(3);
});

it('allows slower Claim extraction, bounds a stall and retries the same text and key', async () => {
  const normalFetch = vi.mocked(fetch).getMockImplementation()!;
  let stalled = true;
  vi.useFakeTimers();
  vi.mocked(fetch).mockImplementation((input, init) => {
    if (String(input).endsWith('/api/claims/extract') && stalled) {
      requests.push({ url: String(input), init: init! });
      return new Promise((_, reject) => init?.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError'))));
    }
    return normalFetch(input, init);
  });
  startArticle();
  await act(async () => { await vi.advanceTimersByTimeAsync(0); });
  expect(requests).toHaveLength(2);
  await act(async () => { await vi.advanceTimersByTimeAsync(240_000); });
  expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  expect(screen.getByLabelText('Article URL')).toBeDisabled();
  await act(async () => { await vi.advanceTimersByTimeAsync(40_000); });
  expect(screen.getByRole('alert')).toHaveTextContent('took too long');
  expect(requests).toHaveLength(2);
  stalled = false;
  fireEvent.click(screen.getByRole('button', { name: 'Retry Claims' }));
  await act(async () => { await vi.advanceTimersByTimeAsync(0); });
  expect(screen.getByRole('button', { name: claim.claim_text })).toBeInTheDocument();
  expect(requests).toHaveLength(3);
  expect(requests[2].init.body).toBe(requests[1].init.body);
  expect(new Headers(requests[2].init.headers).get('Idempotency-Key')).toBe(new Headers(requests[1].init.headers).get('Idempotency-Key'));
});

it('renders the Sample-style top block with Article link default, Claim or text open, one Locked Kind, and no Headline tab', () => {
  render(<CheckPage />);
  expect(screen.getByRole('heading', { level: 1, name: 'What do the sources say?' })).toBeInTheDocument();
  expect(screen.getByText('Choose one claim. We will find sources and check what they say about it.')).toBeInTheDocument();
  expect(screen.getByText('What are you checking?')).toBeInTheDocument();

  const radios = screen.getAllByRole('radio');
  expect(radios).toHaveLength(3);
  expect(screen.queryByText('Headline')).not.toBeInTheDocument();
  expect(screen.queryByDisplayValue('headline')).not.toBeInTheDocument();
  CONTENT_KIND_ORDER.forEach((kind, index) => {
    expect(radios[index]).toHaveAttribute('value', kind);
    if (kind === 'article_link') {
      expect(radios[index]).toBeChecked();
      expect(radios[index]).not.toHaveAttribute('aria-disabled', 'true');
    } else if (kind === 'claim_or_text') {
      expect(radios[index]).not.toBeChecked();
      expect(radios[index]).not.toHaveAttribute('aria-disabled', 'true');
    } else {
      expect(radios[index]).not.toBeChecked();
      expect(radios[index]).toHaveAttribute('aria-disabled', 'true');
    }
  });
});

it('shows exactly two "Coming soon" labels for the Locked Kind and locked switch', () => {
  render(<CheckPage />);
  expect(screen.getAllByText('Coming soon', { exact: true })).toHaveLength(2);
});

it('ignores clicks on Locked Kinds and their labels without calling fetch or changing input', () => {
  render(<CheckPage />);
  const urlInput = screen.getByLabelText('Article URL') as HTMLInputElement;
  fireEvent.change(urlInput, { target: { value: articleUrl } });

  for (const kind of ['social_post'] as const) {
    const radio = screen.getByDisplayValue(kind);
    fireEvent.click(radio);
    const label = radio.closest('div')?.querySelector('label');
    if (label) fireEvent.click(label);
    expect(screen.getByDisplayValue('article_link')).toBeChecked();
    expect(urlInput.value).toBe(articleUrl);
    expect(CONTENT_KIND_LABEL[kind]).toBeTruthy();
  }
  expect(requests).toHaveLength(0);
});

it('renders the "I wrote this" Switch as locked and non-interactive', () => {
  render(<CheckPage />);
  const authorSwitch = screen.getByRole('switch', { name: /I wrote this/ });
  expect(authorSwitch).toHaveAttribute('aria-disabled', 'true');
  expect(authorSwitch).toHaveAttribute('aria-checked', 'false');
  fireEvent.click(authorSwitch);
  expect(authorSwitch).toHaveAttribute('aria-checked', 'false');
  expect(requests).toHaveLength(0);
});

it('shows live help and footer copy with no percent sign or emoji on the whole page', () => {
  const { container } = render(<CheckPage />);
  expect(LIVE_ARTICLE_LINK_HELP).toBe('Starts with http:// or https://.');
  expect(document.getElementById('evidence-article-help')).toHaveTextContent('Starts with http:// or https://.');
  expect(screen.getByText('Evidence comes from public web pages. Sources that are on our preferred list are shown first.')).toBeInTheDocument();
  const mesh = container.querySelector('.mesh');
  const topText = mesh?.textContent ?? '';
  expect(hasPercent(topText)).toBe(false);
  expect(hasEmoji(topText)).toBe(false);
  const fullText = container.textContent ?? '';
  expect(hasPercent(fullText)).toBe(false);
  expect(hasEmoji(fullText)).toBe(false);
});

it('Article link plus text shows its message and calls fetch 0 times', () => {
  render(<CheckPage />);
  fireEvent.change(screen.getByLabelText('Article URL'), {
    target: { value: 'Not a link at all, just plain text here.' },
  });
  fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));

  expect(screen.getByRole('alert')).toHaveTextContent(
    'Paste a link that starts with http:// or https://.'
  );
  expect(requests).toHaveLength(0);
});

it('renders the live Check Page when NEXT_PUBLIC_DATA_SOURCE is unset', () => {
  const prev = process.env.NEXT_PUBLIC_DATA_SOURCE;
  delete process.env.NEXT_PUBLIC_DATA_SOURCE;
  try {
    render(<CheckPage />);
    expect(screen.getByRole('heading', { level: 1, name: 'What do the sources say?' })).toBeInTheDocument();
    expect(screen.getByLabelText('Article URL')).toBeInTheDocument();
  } finally {
    if (prev !== undefined) {
      process.env.NEXT_PUBLIC_DATA_SOURCE = prev;
    }
  }
});

it('applies the Mesh only to the top band and excludes the Claims list', async () => {
  const { container } = render(<CheckPage />);
  const mesh = container.querySelector('.mesh') as HTMLElement | null;
  expect(mesh).not.toBeNull();
  expect(within(mesh!).getByRole('heading', { level: 1, name: 'What do the sources say?' })).toBeInTheDocument();
  expect(within(mesh!).getByLabelText('Article URL')).toBeInTheDocument();

  fireEvent.change(screen.getByLabelText('Article URL'), { target: { value: articleUrl } });
  fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));
  const claimsHeading = await screen.findByRole('heading', { level: 2, name: 'Choose one claim' });
  expect(mesh!.contains(claimsHeading)).toBe(false);
});

it('verifies locked text contrast on canvas is at least 4.5:1', () => {
  const ratio = getContrastBetweenTokens('ink-mute', 'canvas');
  expect(ratio).toBeGreaterThanOrEqual(4.5);
});

it.each([
  { label: 'blocking reason with needs_review false', needs_review: false, review_reasons: ['unresolved_reference'] },
  { label: 'empty reasons with needs_review true', needs_review: true, review_reasons: [] as string[] },
])('rejects invalid review flag combination ($label)', async ({ needs_review, review_reasons }) => {
  const invalidClaim = { ...claim, needs_review, review_reasons };
  claimsReply = () => ({ ...saved, claims: [invalidClaim] });

  startArticle();

  expect(await screen.findByRole('alert')).toHaveTextContent('unexpected response');
  expect(screen.queryByRole('button', { name: invalidClaim.claim_text })).not.toBeInTheDocument();
  expect(requests).toHaveLength(2);
});

// T2 F1: schema 3 Claim list, no review UI, no checkbox, removed & skipped counts
it('F1: renders schema 3 Claim list with no flag text, no checkbox, and singular count lines when 1', async () => {
  claimsReply = () => structuredClone(g20Fixture);
  startArticle();

  expect(await screen.findByRole('button', { name: g20Fixture.claims[0].claim_text })).toBeInTheDocument();
  expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
  expect(screen.queryByText(/Review notes/i)).not.toBeInTheDocument();
  expect(screen.queryByText('Waiting for claim review')).not.toBeInTheDocument();

  const removedLine = screen.getByText('1 Claim removed');
  const skippedLine = screen.getByText('1 statement skipped');
  expect(removedLine).toBeInTheDocument();
  expect(skippedLine).toBeInTheDocument();
  expect(removedLine.closest('[role="alert"]')).toBeNull();
  expect(skippedLine.closest('[role="alert"]')).toBeNull();
});

it('F1: shows plural count lines when above 1 and hides both at zero', async () => {
  claimsReply = () => structuredClone(feedDrugFixture);
  startArticle();
  expect(await screen.findByText('2 Claims removed')).toBeInTheDocument();
  expect(screen.getByText('2 statements skipped')).toBeInTheDocument();

  claimsReply = () => structuredClone(bbcFixture);
  fireEvent.click(screen.getByRole('button', { name: 'Check another article' }));
  fireEvent.change(screen.getByLabelText('Article URL'), { target: { value: articleUrl } });
  fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));
  expect(await screen.findByRole('button', { name: bbcFixture.claims[0].claim_text })).toBeInTheDocument();
  expect(screen.queryByText(/removed/i)).not.toBeInTheDocument();
  expect(screen.queryByText(/skipped/i)).not.toBeInTheDocument();
});

// T2 F2: schema 1 & 2 with old flags start check immediately via POST /api/evidence/check
it.each([1, 2])('F2: schema %s Claim with old blocking flags can be selected and starts check immediately', async version => {
  const legacyFlagged = {
    ...claim,
    needs_review: true,
    review_reasons: ['context_restored', 'unresolved_reference'],
    proposal_spans: version === 1 ? undefined : claim.proposal_spans,
  };
  claimsReply = () => ({ ...saved, schema_version: version, claims: [legacyFlagged] });
  evidenceReply = () => structuredClone(found);

  await extractAndChoose();

  expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
  expect(screen.queryByText(/Review notes/i)).not.toBeInTheDocument();
  expect(screen.queryByText('Waiting for claim review')).not.toBeInTheDocument();
  await screen.findByRole('button', { name: 'Check again' });
  expect(requests).toHaveLength(3);
  expect(requests[2].url).toMatch(/\/api\/evidence\/check$/);
});

// T2 FA1, FA2, FA3: Article Cap 8,500 code points
it('FA1: article longer than 8,500 code points (counted with emoji) shows cap alert and makes no claims call or retry button', async () => {
  const overCapText = 'a'.repeat(8500) + '🚀';
  expect(overCapText.length).toBe(8502);
  expect(Array.from(overCapText).length).toBe(8501);

  const normalFetch = vi.mocked(fetch).getMockImplementation()!;
  vi.mocked(fetch).mockImplementation(async (input: string | URL | Request, init?: RequestInit) => {
    if (String(input).endsWith('/api/content/extract')) {
      requests.push({ url: String(input), init: init! });
      return new Response(
        JSON.stringify({ status: 'ok', text: overCapText, word_count: 1400, final_url: articleUrl, message: 'Extracted.' }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      );
    }
    return normalFetch(input, init);
  });

  startArticle();

  const alert = await screen.findByRole('alert');
  expect(alert).toHaveTextContent('We only accept shorter articles for now (about 1,300 words). Please try a link to a shorter article.');
  expect(requests).toHaveLength(1);
  expect(screen.queryByRole('button', { name: 'Retry Claims' })).not.toBeInTheDocument();
});

it('FA2: article of exactly 8,500 code points (with UTF-16 length > 8,500 due to emoji) proceeds to claims call', async () => {
  const exactCapText = 'a'.repeat(8499) + '🚀';
  expect(exactCapText.length).toBe(8501);
  expect(Array.from(exactCapText).length).toBe(8500);

  const normalFetch = vi.mocked(fetch).getMockImplementation()!;
  vi.mocked(fetch).mockImplementation(async (input: string | URL | Request, init?: RequestInit) => {
    if (String(input).endsWith('/api/content/extract')) {
      requests.push({ url: String(input), init: init! });
      return new Response(
        JSON.stringify({ status: 'ok', text: exactCapText, word_count: 1400, final_url: articleUrl, message: 'Extracted.' }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      );
    }
    return normalFetch(input, init);
  });
  claimsReply = () => structuredClone(bbcFixture);

  startArticle();

  expect(await screen.findByRole('button', { name: bbcFixture.claims[0].claim_text })).toBeInTheDocument();
  expect(requests).toHaveLength(2);
});

it('FA3: 413 text_too_long_for_provider from /api/claims/extract shows cap alert and no Retry Claims button', async () => {
  const normalFetch = vi.mocked(fetch).getMockImplementation()!;
  vi.mocked(fetch).mockImplementation(async (input: string | URL | Request, init?: RequestInit) => {
    if (String(input).endsWith('/api/claims/extract')) {
      requests.push({ url: String(input), init: init! });
      return new Response(
        JSON.stringify({
          status: 'could_not_finish',
          reason: 'text_too_long_for_provider',
          message: 'This article is too long for the current limit. Try a shorter one.',
          claims: [],
          skipped_statements: [],
        }),
        { status: 413, headers: { 'Content-Type': 'application/json' } }
      );
    }
    return normalFetch(input, init);
  });

  startArticle();

  const alert = await screen.findByRole('alert');
  expect(alert).toHaveTextContent('We only accept shorter articles for now (about 1,300 words). Please try a link to a shorter article.');
  expect(requests).toHaveLength(2);
  expect(screen.queryByRole('button', { name: 'Retry Claims' })).not.toBeInTheDocument();
});

// Hand-made schema 3 fixtures matching backend/app/claim_extraction.py (real GET /api/content/<id>/claims returned HTTP 503).
it.each([
  { name: 'G20', fixture: g20Fixture },
  { name: 'BBC', fixture: bbcFixture },
  { name: 'Feed drug', fixture: feedDrugFixture },
])('parses schema 3 $name fixture and renders its Claim list without review flags or search_queries on screen', async ({ fixture }) => {
  claimsReply = () => structuredClone(fixture);
  startArticle();

  const firstClaim = fixture.claims[0];
  expect(await screen.findByRole('button', { name: firstClaim.claim_text })).toBeInTheDocument();
  expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
  expect(screen.queryByText(/Review notes/i)).not.toBeInTheDocument();
  expect(screen.queryByText(firstClaim.search_queries[0])).not.toBeInTheDocument();
});

it.each([
  {
    label: 'missing claims',
    mutate: (data: Record<string, unknown>) => { delete data.claims; },
  },
  {
    label: 'claims wrong type',
    mutate: (data: Record<string, unknown>) => { data.claims = 'not-a-list'; },
  },
  {
    label: 'search_queries empty',
    mutate: (data: Record<string, unknown>) => {
      const claims = data.claims as Array<Record<string, unknown>>;
      claims[0].search_queries = [];
    },
  },
  {
    label: 'search_queries missing in schema 3',
    mutate: (data: Record<string, unknown>) => {
      const claims = data.claims as Array<Record<string, unknown>>;
      delete claims[0].search_queries;
    },
  },
  {
    label: 'search_queries over 3 items in schema 3',
    mutate: (data: Record<string, unknown>) => {
      const claims = data.claims as Array<Record<string, unknown>>;
      claims[0].search_queries = ['q1', 'q2', 'q3', 'q4'];
    },
  },
  {
    label: 'needs_review present in schema 3',
    mutate: (data: Record<string, unknown>) => {
      const claims = data.claims as Array<Record<string, unknown>>;
      claims[0].needs_review = false;
    },
  },
  {
    label: 'unsupported schema_version',
    mutate: (data: Record<string, unknown>) => { data.schema_version = 4; },
  },
])('rejects malformed schema 3 response ($label)', async ({ mutate }) => {
  const broken = structuredClone(bbcFixture) as unknown as Record<string, unknown>;
  mutate(broken);
  claimsReply = () => broken;

  startArticle();

  expect(await screen.findByRole('alert')).toHaveTextContent('unexpected response');
  expect(screen.queryByRole('button', { name: bbcFixture.claims[0].claim_text })).not.toBeInTheDocument();
});

// T5 Slice 1 (Red): checkEvidence contract, origin_url rule, and strict parser (F3, F10, FA5)
describe('T5 live evidence check', () => {
  const validProof = {
    tag: 'E1',
    stance: 'supports',
    quote: 'The Riverford bridge officially opened to traffic in May 2024.',
    url: publisherUrl,
    host: 'hindustantimes.com',
    site_name: 'Hindustan Times',
    title: 'Bridge opens',
    published_date: '2026-12-10',
    fetched_at: '2026-12-17T09:41:07Z',
    provider: 'tavily',
    preferred: true,
    copy_group_id: 'G1',
  };

  function makeCheckOk(overrides: Record<string, unknown> = {}) {
    return {
      status: 'ok',
      schema_version: 1,
      outcome: 'checked',
      message: 'Evidence found and compared. Read the sources before you rely on this.',
      claim_id: claim.id,
      verdict: 'supported',
      confidence: 'fairly_sure',
      proofs: [structuredClone(validProof)],
      counts: {
        supports: 1,
        supports_only_part: 0,
        opposes: 0,
        says_nothing: 0,
        sites: { supports: 1, supports_only_part: 0, opposes: 0 },
      },
      passages_removed: 0,
      search_notes: {
        queries_run: 3,
        queries_failed: 0,
        results_skipped: 0,
        low_relevance_dropped: 0,
        social_skipped: 0,
        origin_excluded: 0,
        duplicates_merged: 0,
        passages_judged: 1,
        passages_trimmed: 0,
        fallback_used: false,
        fallback_issue: null,
        tavily_issue: null,
      },
      ...overrides,
    };
  }

  let checkReply: (body: Record<string, unknown>) => unknown;
  let checkStatus: number;
  let extractFinalUrl: string;

  beforeEach(() => {
    checkReply = () => makeCheckOk();
    checkStatus = 200;
    extractFinalUrl = articleUrl;
    vi.stubGlobal('fetch', vi.fn(async (input: string, init: RequestInit) => {
      requests.push({ url: input, init });
      if (input.endsWith('/api/content/extract')) {
        return new Response(
          JSON.stringify({ status: 'ok', text: claim.claim_text, word_count: 5, final_url: extractFinalUrl, message: 'Extracted.' }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      if (input.endsWith('/api/claims/extract')) {
        return new Response(JSON.stringify(claimsReply()), { status: 200, headers: { 'Content-Type': 'application/json' } });
      }
      if (input.endsWith('/api/evidence/check')) {
        const reqBody = JSON.parse(init.body as string) as Record<string, unknown>;
        return new Response(JSON.stringify(checkReply(reqBody)), { status: checkStatus, headers: { 'Content-Type': 'application/json' } });
      }
      throw new Error(`Unexpected external HTTP request: ${input}`);
    }));
  });

  it('F3: sends one POST /api/evidence/check with exactly content_id, claim_id, and https origin_url', async () => {
    await extractAndChoose();

    await screen.findByText('Verified with evidence');
    const checkCalls = requests.filter(r => r.url.endsWith('/api/evidence/check'));
    expect(checkCalls).toHaveLength(1);
    const body = JSON.parse(checkCalls[0].init.body as string) as Record<string, unknown>;
    expect(Object.keys(body).sort()).toEqual(['claim_id', 'content_id', 'origin_url']);
    expect(body).toEqual({ content_id: contentId, claim_id: claim.id, origin_url: articleUrl });
  });

  it('sends origin_url: null when pasted URL is http even if final_url is https', async () => {
    const httpPastedUrl = 'http://timesofindia.indiatimes.com/city/riverford/original';
    extractFinalUrl = 'https://timesofindia.indiatimes.com/city/riverford/original';
    render(<CheckPage />);
    fireEvent.change(screen.getByLabelText('Article URL'), { target: { value: httpPastedUrl } });
    fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));
    fireEvent.click(await screen.findByRole('button', { name: claim.claim_text }));

    await screen.findByText('Verified with evidence');
    const checkCalls = requests.filter(r => r.url.endsWith('/api/evidence/check'));
    expect(checkCalls).toHaveLength(1);
    expect(JSON.parse(checkCalls[0].init.body as string)).toEqual({
      content_id: contentId,
      claim_id: claim.id,
      origin_url: null,
    });
  });

  it('sends origin_url: null in checkEvidence when originUrl exceeds 2000 characters', async () => {
    const workflow = createEvidenceWorkflow('http://localhost:8000');
    const over2000 = 'https://example.com/' + 'a'.repeat(1985);
    expect(over2000.length).toBe(2005);

    await workflow.checkEvidence({ contentId, claimId: claim.id, originUrl: over2000 });
    const checkCalls = requests.filter(r => r.url.endsWith('/api/evidence/check'));
    expect(checkCalls).toHaveLength(1);
    expect(JSON.parse(checkCalls[0].init.body as string)).toEqual({
      content_id: contentId,
      claim_id: claim.id,
      origin_url: null,
    });
  });

  it.each([
    {
      label: 'missing verdict',
      mutate: (data: Record<string, unknown>) => { delete data.verdict; },
    },
    {
      label: 'unknown verdict',
      mutate: (data: Record<string, unknown>) => { data.verdict = 'true'; },
    },
    {
      label: 'unknown stance',
      mutate: (data: Record<string, unknown>) => {
        (data.proofs as Array<Record<string, unknown>>)[0].stance = 'refutes';
      },
    },
    {
      label: 'missing search_notes.low_relevance_dropped (FA5)',
      mutate: (data: Record<string, unknown>) => {
        delete (data.search_notes as Record<string, unknown>).low_relevance_dropped;
      },
    },
    {
      label: 'missing search_notes.social_skipped (FA5)',
      mutate: (data: Record<string, unknown>) => {
        delete (data.search_notes as Record<string, unknown>).social_skipped;
      },
    },
    {
      label: 'counts do not match proofs',
      mutate: (data: Record<string, unknown>) => {
        (data.counts as Record<string, unknown>).supports = 2;
      },
    },
    {
      label: 'no_usable_evidence with a proof',
      mutate: (data: Record<string, unknown>) => {
        data.outcome = 'no_usable_evidence';
        data.verdict = 'not_enough_evidence';
        data.confidence = 'not_very_sure';
      },
    },
    {
      label: 'bad URL (http)',
      mutate: (data: Record<string, unknown>) => {
        (data.proofs as Array<Record<string, unknown>>)[0].url = 'http://hindustantimes.com/story';
      },
    },
    {
      label: 'bad published_date',
      mutate: (data: Record<string, unknown>) => {
        (data.proofs as Array<Record<string, unknown>>)[0].published_date = '2026-02-30';
      },
    },
  ])('F10 & FA5: rejects malformed check response ($label)', async ({ mutate }) => {
    checkReply = () => {
      const broken = makeCheckOk() as unknown as Record<string, unknown>;
      mutate(broken);
      return broken;
    };
    await extractAndChoose();

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('unexpected response');
    expect(document.querySelector('[data-verdict]')).toBeNull();
  });

  it('rejects non-OK HTTP response without status could_not_finish', async () => {
    checkStatus = 503;
    checkReply = () => ({ status: 'error', message: 'broken' });
    await extractAndChoose();

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('unexpected response');
    expect(document.querySelector('[data-verdict]')).toBeNull();
  });

  // T5 Slice 2 (Red): React-state caching per claim_id, progress status + skeleton, running lock, no storage/cookies
  it('F6: caches results per claim_id across switches, replaces on Check again, and makes no call on Change claim', async () => {
    const claimB = {
      ...claim,
      id: 'c'.repeat(32),
      claim_text: 'The council funded the bridge in 2023.',
      original_sentence: 'The council funded the bridge in 2023.',
    };
    claimsReply = () => ({ ...saved, claims: [claim, claimB] });
    checkReply = reqBody => {
      if (reqBody.claim_id === claimB.id) {
        return makeCheckOk({
          claim_id: claimB.id,
          verdict: 'refuted',
          confidence: 'very_sure',
          proofs: [{ ...validProof, stance: 'opposes', host: 'bbc.com', site_name: 'BBC' }],
          counts: {
            supports: 0,
            supports_only_part: 0,
            opposes: 1,
            says_nothing: 0,
            sites: { supports: 0, supports_only_part: 0, opposes: 1 },
          },
        });
      }
      return makeCheckOk();
    };

    render(<CheckPage />);
    fireEvent.change(screen.getByLabelText('Article URL'), { target: { value: articleUrl } });
    fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));

    // Select Claim A -> 1 call
    fireEvent.click(await screen.findByRole('button', { name: claim.claim_text }));
    expect(await screen.findByText('Verified with evidence')).toBeInTheDocument();
    expect(requests.filter(r => r.url.endsWith('/api/evidence/check'))).toHaveLength(1);

    // Change claim -> no call
    fireEvent.click(screen.getByRole('button', { name: 'Change claim' }));
    expect(requests.filter(r => r.url.endsWith('/api/evidence/check'))).toHaveLength(1);

    // Select Claim B -> 1 call
    fireEvent.click(screen.getByRole('button', { name: claimB.claim_text }));
    expect(await screen.findByText('Evidence says this is false')).toBeInTheDocument();
    expect(requests.filter(r => r.url.endsWith('/api/evidence/check'))).toHaveLength(2);

    // Change claim -> no call, select Claim A again -> cached, no call!
    fireEvent.click(screen.getByRole('button', { name: 'Change claim' }));
    fireEvent.click(screen.getByRole('button', { name: `${claim.claim_text} Checked` }));
    expect(await screen.findByText('Verified with evidence')).toBeInTheDocument();
    expect(requests.filter(r => r.url.endsWith('/api/evidence/check'))).toHaveLength(2);

    // Check again on A -> 1 new call replaces A's result
    fireEvent.click(screen.getByRole('button', { name: 'Check again' }));
    expect(await screen.findByText('Verified with evidence')).toBeInTheDocument();
    expect(requests.filter(r => r.url.endsWith('/api/evidence/check'))).toHaveLength(3);

    // Change claim -> no call
    fireEvent.click(screen.getByRole('button', { name: 'Change claim' }));
    expect(requests.filter(r => r.url.endsWith('/api/evidence/check'))).toHaveLength(3);
  });

  it('F4: shows progress status, loading skeleton without spinner, and disables switching while running', async () => {
    let resolveCheck!: (res: Response) => void;
    const baseFetch = vi.mocked(fetch).getMockImplementation()!;
    vi.mocked(fetch).mockImplementation((input, init) => {
      if (String(input).endsWith('/api/evidence/check')) {
        requests.push({ url: String(input), init: init! });
        return new Promise<Response>(resolve => { resolveCheck = resolve; });
      }
      return baseFetch(input, init);
    });

    await extractAndChoose();

    const status = await screen.findByRole('status');
    expect(status).toHaveTextContent('Finding evidence for this claim...');
    expect(status.textContent).not.toMatch(/Checking source \d+ of \d+/);
    const skeleton = document.querySelector('[data-loading-skeleton]') as HTMLElement | null;
    expect(skeleton).not.toBeNull();
    const evidenceSection = screen.getByRole('region', { name: 'Evidence for this claim' });
    const selectedClaimText = within(screen.getByRole('region', { name: 'Selected claim' })).getAllByText(claim.claim_text)[0];
    expect(evidenceSection.contains(status)).toBe(true);
    expect(selectedClaimText.compareDocumentPosition(status) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(status.compareDocumentPosition(skeleton!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(document.querySelector('.animate-spin')).toBeNull();
    expect(screen.getByRole('button', { name: 'Change claim' })).toBeDisabled();

    await act(async () => {
      resolveCheck(new Response(JSON.stringify(makeCheckOk()), { status: 200, headers: { 'Content-Type': 'application/json' } }));
    });
    expect(await screen.findByText('Verified with evidence')).toBeInTheDocument();
    expect(document.querySelector('[data-loading-skeleton]')).toBeNull();
    expect(screen.getByRole('button', { name: 'Change claim' })).toBeEnabled();
  });

  it('F11: never uses localStorage, sessionStorage, indexedDB, or document.cookie', async () => {
    const setItemSpy = vi.spyOn(Storage.prototype, 'setItem');
    const getItemSpy = vi.spyOn(Storage.prototype, 'getItem');
    const cookieDescriptor = Object.getOwnPropertyDescriptor(Document.prototype, 'cookie');
    const cookieSetSpy = vi.fn();
    Object.defineProperty(document, 'cookie', {
      configurable: true,
      get: () => '',
      set: cookieSetSpy,
    });
    const indexedDbOpenSpy = window.indexedDB ? vi.spyOn(window.indexedDB, 'open') : null;

    try {
      await extractAndChoose();
      await screen.findByText('Verified with evidence');
      expect(setItemSpy).not.toHaveBeenCalled();
      expect(getItemSpy).not.toHaveBeenCalled();
      expect(cookieSetSpy).not.toHaveBeenCalled();
      if (indexedDbOpenSpy) expect(indexedDbOpenSpy).not.toHaveBeenCalled();
    } finally {
      if (cookieDescriptor) {
        Object.defineProperty(document, 'cookie', cookieDescriptor);
      }
    }
  });

  // T5 Slice 3 (Red): Result view top-to-bottom, 4 verdicts, 3 confidences, groups, proof cards, notes, no_usable_evidence, F8
  it('F3: renders result view in exact top-to-bottom order with groups, dates, stance sentences, full quote toggle, and no percent', async () => {
    const longQuote =
      'This detailed reporting explains every stage of the Riverford bridge construction project, ' +
      'including the council funding vote in January, the independent structural safety inspection in March, ' +
      'the environmental clearance in April, and the official ribbon cutting ceremony attended by local officials and engineers in May 2024.';
    expect(Array.from(longQuote).length).toBeGreaterThan(280);

    checkReply = () =>
      makeCheckOk({
        verdict: 'mixed',
        confidence: 'not_very_sure',
        passages_removed: 1,
        proofs: [
          {
            ...validProof,
            tag: 'E1',
            stance: 'supports',
            quote: 'Riverford bridge opened to traffic in May 2024.',
            site_name: 'Hindustan Times',
            published_date: null,
          },
          {
            ...validProof,
            tag: 'E2',
            stance: 'supports_only_part',
            quote: longQuote,
            url: 'https://www.bbc.com/news/riverford-2',
            host: 'bbc.com',
            site_name: 'BBC',
            published_date: '2026-12-10',
          },
          {
            ...validProof,
            tag: 'E3',
            stance: 'opposes',
            quote: 'Bridge construction remained stalled through late 2024.',
            url: 'https://apnews.com/riverford-3',
            host: 'apnews.com',
            site_name: 'Associated Press',
            published_date: '2026-12-11',
          },
          {
            ...validProof,
            tag: 'E4',
            stance: 'says_nothing',
            quote: 'Riverford weather stayed mild throughout the spring.',
            url: 'https://example.org/riverford-4',
            host: 'example.org',
            site_name: 'example.org',
            published_date: null,
          },
        ],
        counts: {
          supports: 1,
          supports_only_part: 1,
          opposes: 1,
          says_nothing: 1,
          sites: { supports: 1, supports_only_part: 1, opposes: 1 },
        },
        search_notes: {
          queries_run: 3,
          queries_failed: 0,
          results_skipped: 0,
          low_relevance_dropped: 1,
          social_skipped: 1,
          origin_excluded: 1,
          duplicates_merged: 0,
          passages_judged: 4,
          passages_trimmed: 0,
          fallback_used: false,
          fallback_issue: null,
          tavily_issue: null,
        },
      });

    await extractAndChoose();

    const chip = await screen.findByText('Evidence shows only part of this is true');
    const confidence = screen.getByText('Not very sure');
    const evidenceSection = screen.getByRole('region', { name: 'Evidence for this claim' });
    const tallyBar = evidenceSection.querySelector('div[aria-hidden="true"]');
    expect(tallyBar).not.toBeNull();
    expect(tallyBar!.querySelectorAll('span')).toHaveLength(3);
    const tallyText = screen.getByText('3 passages: 1 agrees, 1 agrees with only part, 1 disagrees');
    const agreesHeading = screen.getByRole('heading', { name: 'Agrees (1)' });
    const partHeading = screen.getByRole('heading', { name: 'Agrees with only part (1)' });
    const disagreesHeading = screen.getByRole('heading', { name: 'Disagrees (1)' });
    const saysNothingLine = screen.getByText('1 passage says nothing about this claim.');
    const originNote = screen.getByText('The original article was excluded from these results.');
    const removedNote = screen.getByText('1 passage removed because the quote did not match the text.');
    const socialNote = screen.getByText('1 social-media post skipped.');
    const howWeChecked = screen.getByText('We searched the web with 3 short searches and read 4 passages.');
    const checkAgainBtn = screen.getByRole('button', { name: 'Check again' });
    const changeClaimBtn = screen.getByRole('button', { name: 'Change claim' });

    // Top-to-bottom DOM order
    const ordered = [
      chip,
      confidence,
      tallyText,
      agreesHeading,
      partHeading,
      disagreesHeading,
      saysNothingLine,
      originNote,
      removedNote,
      socialNote,
      howWeChecked,
      checkAgainBtn,
      changeClaimBtn,
    ];
    for (let i = 0; i < ordered.length - 1; i++) {
      expect(
        ordered[i].compareDocumentPosition(ordered[i + 1]) & Node.DOCUMENT_POSITION_FOLLOWING
      ).toBeTruthy();
    }

    expect(agreesHeading.parentElement).toHaveTextContent('Hindustan Times');
    expect(agreesHeading.parentElement).not.toHaveTextContent('BBC');
    expect(partHeading.parentElement).toHaveTextContent('BBC');
    expect(disagreesHeading.parentElement).toHaveTextContent('Associated Press');

    // Proof row details: site names, stance sentences, missing-date & date, links, no says_nothing row
    expect(screen.getByText('Hindustan Times')).toBeInTheDocument();
    expect(screen.getByText('BBC')).toBeInTheDocument();
    expect(screen.getByText('Associated Press')).toBeInTheDocument();
    expect(screen.queryByText('example.org')).not.toBeInTheDocument();
    expect(screen.queryByText('Riverford weather stayed mild throughout the spring.')).not.toBeInTheDocument();

    expect(screen.getByText('This agrees with the claim.')).toBeInTheDocument();
    expect(screen.getByText('This agrees with only part of the claim.')).toBeInTheDocument();
    expect(screen.getByText('This disagrees with the claim.')).toBeInTheDocument();
    expect(screen.getByText('Publication date not supplied')).toBeInTheDocument();
    expect(screen.getByText('Published: 10 Dec 2026')).toBeInTheDocument();
    expect(screen.getByText('Published: 11 Dec 2026')).toBeInTheDocument();
    expect(screen.getAllByText((_, el) => el?.tagName === 'SPAN' && el.textContent === 'Fetched: 17 Dec 2026')).toHaveLength(3);
    expect(checkAgainBtn).toBeEnabled();
    expect(changeClaimBtn).toBeEnabled();

    const links = screen.getAllByRole('link', { name: 'Read source article' });
    expect(links).toHaveLength(3);
    links.forEach(link => {
      expect(link).toHaveAttribute('target', '_blank');
      expect(link).toHaveAttribute('rel', 'noopener noreferrer');
      expect(link).toHaveAttribute('referrerpolicy', 'no-referrer');
    });

    // Long quote (>280 chars) toggle
    const expandBtn = screen.getByRole('button', { name: 'Show full quote' });
    expect(expandBtn).toHaveAttribute('aria-expanded', 'false');
    fireEvent.click(expandBtn);
    expect(screen.getByRole('button', { name: 'Show less' })).toHaveAttribute('aria-expanded', 'true');

    // No percent sign in rendered output
    expect(hasPercent(document.body.textContent ?? '')).toBe(false);
  });

  it.each([
    ['supported', 'Verified with evidence', 'very_sure', 'Very sure'],
    ['refuted', 'Evidence says this is false', 'fairly_sure', 'Fairly sure'],
    ['mixed', 'Evidence shows only part of this is true', 'not_very_sure', 'Not very sure'],
    ['not_enough_evidence', 'Not enough evidence yet', 'not_very_sure', 'Not very sure'],
  ] as const)(
    'F3: renders Verdict %s ("%s") with icon and Confidence %s ("%s")',
    async (verdict, verdictLabel, confidence, confidenceLabel) => {
      const stance =
        verdict === 'refuted'
          ? 'opposes'
          : verdict === 'mixed'
            ? 'supports_only_part'
            : verdict === 'not_enough_evidence'
              ? 'says_nothing'
              : 'supports';
      checkReply = () =>
        makeCheckOk({
          verdict,
          confidence,
          proofs: [{ ...validProof, stance }],
          counts: {
            supports: stance === 'supports' ? 1 : 0,
            supports_only_part: stance === 'supports_only_part' ? 1 : 0,
            opposes: stance === 'opposes' ? 1 : 0,
            says_nothing: stance === 'says_nothing' ? 1 : 0,
            sites: {
              supports: stance === 'supports' ? 1 : 0,
              supports_only_part: stance === 'supports_only_part' ? 1 : 0,
              opposes: stance === 'opposes' ? 1 : 0,
            },
          },
        });

      await extractAndChoose();

      const chipText = await screen.findByText(verdictLabel);
      const chip = chipText.closest('[data-verdict]') as HTMLElement | null;
      expect(chip).not.toBeNull();
      expect(chip).toHaveAttribute('data-verdict', verdict);
      const svg = chip!.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg).toHaveAttribute('aria-hidden', 'true');
      expect(screen.getByText(confidenceLabel)).toBeInTheDocument();

      const evidenceSection = screen.getByRole('region', { name: 'Evidence for this claim' });
      if (verdict === 'supported') {
        expect(screen.getByText('1 passage: 1 agrees')).toBeInTheDocument();
        expect(screen.getByRole('heading', { name: 'Agrees (1)' })).toBeInTheDocument();
        expect(screen.getByRole('heading', { name: 'Agrees with only part (0)' })).toBeInTheDocument();
        expect(screen.getByRole('heading', { name: 'Disagrees (0)' })).toBeInTheDocument();
        expect(screen.getAllByText('None found')).toHaveLength(2);
      } else if (verdict === 'refuted') {
        expect(screen.getByText('1 passage: 1 disagrees')).toBeInTheDocument();
        expect(screen.getByRole('heading', { name: 'Agrees (0)' })).toBeInTheDocument();
        expect(screen.getByRole('heading', { name: 'Agrees with only part (0)' })).toBeInTheDocument();
        expect(screen.getByRole('heading', { name: 'Disagrees (1)' })).toBeInTheDocument();
        expect(screen.getAllByText('None found')).toHaveLength(2);
      } else if (verdict === 'mixed') {
        expect(screen.getByText('1 passage: 1 agrees with only part')).toBeInTheDocument();
        expect(screen.getByRole('heading', { name: 'Agrees (0)' })).toBeInTheDocument();
        expect(screen.getByRole('heading', { name: 'Agrees with only part (1)' })).toBeInTheDocument();
        expect(screen.getByRole('heading', { name: 'Disagrees (0)' })).toBeInTheDocument();
        expect(screen.getAllByText('None found')).toHaveLength(2);
      } else if (verdict === 'not_enough_evidence') {
        expect(screen.queryByText(/\d+ passages?:/)).not.toBeInTheDocument();
        expect(evidenceSection.querySelector('div[aria-hidden="true"]')).toBeNull();
        expect(screen.getByRole('heading', { name: 'Agrees (0)' })).toBeInTheDocument();
        expect(screen.getByRole('heading', { name: 'Agrees with only part (0)' })).toBeInTheDocument();
        expect(screen.getByRole('heading', { name: 'Disagrees (0)' })).toBeInTheDocument();
        expect(screen.getAllByText('None found')).toHaveLength(3);
      }
    }
  );

  it('F4: renders no_usable_evidence with chip, confidence, empty groups, and no-usable-passages sentence', async () => {
    checkReply = () =>
      makeCheckOk({
        outcome: 'no_usable_evidence',
        verdict: 'not_enough_evidence',
        confidence: 'not_very_sure',
        proofs: [],
        counts: {
          supports: 0,
          supports_only_part: 0,
          opposes: 0,
          says_nothing: 0,
          sites: { supports: 0, supports_only_part: 0, opposes: 0 },
        },
        passages_removed: 0,
        search_notes: {
          queries_run: 3,
          queries_failed: 0,
          results_skipped: 0,
          low_relevance_dropped: 0,
          social_skipped: 0,
          origin_excluded: 0,
          duplicates_merged: 0,
          passages_judged: 0,
          passages_trimmed: 0,
          fallback_used: false,
          fallback_issue: null,
          tavily_issue: null,
        },
      });

    await extractAndChoose();

    const chip = await screen.findByText('Not enough evidence yet');
    const confidence = screen.getByText('Not very sure');
    const emptySentence = screen.getByText('We could not find usable passages for this claim in this search.');
    expect(chip.compareDocumentPosition(emptySentence) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(confidence.compareDocumentPosition(emptySentence) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(screen.queryByText(/\d+ passages?:/)).not.toBeInTheDocument();
    expect(screen.getByRole('region', { name: 'Evidence for this claim' }).querySelector('div[aria-hidden="true"]')).toBeNull();
    expect(screen.getByRole('heading', { name: 'Agrees (0)' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Agrees with only part (0)' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Disagrees (0)' })).toBeInTheDocument();
    expect(screen.getAllByText('None found')).toHaveLength(3);
    expect(screen.queryByText(/say nothing|says nothing/i)).not.toBeInTheDocument();
    expect(screen.getByText('We searched the web with 3 short searches and read 0 passages.')).toBeInTheDocument();
  });

  it('renders plural tally text and omits zero stance parts', async () => {
    checkReply = () =>
      makeCheckOk({
        verdict: 'mixed',
        confidence: 'not_very_sure',
        proofs: [
          ...Array.from({ length: 5 }, (_, i) => ({
            ...validProof,
            tag: `E${i + 1}`,
            stance: 'supports_only_part',
            url: `https://example.org/p${i + 1}`,
            host: `s${i + 1}.example.org`,
            site_name: `Site ${i + 1}`,
            copy_group_id: `G${i + 1}`,
          })),
          {
            ...validProof,
            tag: 'E6',
            stance: 'opposes',
            url: 'https://bbc.com/disagrees',
            host: 'bbc.com',
            site_name: 'BBC',
            copy_group_id: 'G6',
          },
        ],
        counts: {
          supports: 0,
          supports_only_part: 5,
          opposes: 1,
          says_nothing: 0,
          sites: { supports: 0, supports_only_part: 5, opposes: 1 },
        },
        search_notes: {
          queries_run: 3,
          queries_failed: 0,
          results_skipped: 0,
          low_relevance_dropped: 0,
          social_skipped: 0,
          origin_excluded: 0,
          duplicates_merged: 0,
          passages_judged: 6,
          passages_trimmed: 0,
          fallback_used: false,
          fallback_issue: null,
          tavily_issue: null,
        },
      });

    await extractAndChoose();

    expect(await screen.findByText('6 passages: 5 agree with only part, 1 disagrees')).toBeInTheDocument();
    const evidenceSection = screen.getByRole('region', { name: 'Evidence for this claim' });
    expect(evidenceSection.querySelector('div[aria-hidden="true"]')?.querySelectorAll('span')).toHaveLength(6);

    checkReply = () =>
      makeCheckOk({
        verdict: 'mixed',
        confidence: 'not_very_sure',
        proofs: [
          { ...validProof, tag: 'E1', stance: 'supports', host: 'bbc.com', site_name: 'BBC', copy_group_id: 'G1' },
          { ...validProof, tag: 'E2', stance: 'supports', url: 'https://apnews.com/2', host: 'apnews.com', site_name: 'AP', copy_group_id: 'G2' },
          { ...validProof, tag: 'E3', stance: 'opposes', url: 'https://thehindu.com/3', host: 'thehindu.com', site_name: 'The Hindu', copy_group_id: 'G3' },
          { ...validProof, tag: 'E4', stance: 'opposes', url: 'https://reuters.com/4', host: 'reuters.com', site_name: 'Reuters', copy_group_id: 'G4' },
        ],
        counts: {
          supports: 2,
          supports_only_part: 0,
          opposes: 2,
          says_nothing: 0,
          sites: { supports: 2, supports_only_part: 0, opposes: 2 },
        },
        search_notes: {
          queries_run: 3,
          queries_failed: 0,
          results_skipped: 0,
          low_relevance_dropped: 0,
          social_skipped: 0,
          origin_excluded: 0,
          duplicates_merged: 0,
          passages_judged: 4,
          passages_trimmed: 0,
          fallback_used: false,
          fallback_issue: null,
          tavily_issue: null,
        },
      });

    fireEvent.click(screen.getByRole('button', { name: 'Check again' }));
    expect(await screen.findByText('4 passages: 2 agree, 2 disagree')).toBeInTheDocument();
  });

  it('renders Older page above Published only when published more than 12 months before frozen today', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.setSystemTime(new Date('2026-12-26T12:00:00Z'));

    checkReply = () =>
      makeCheckOk({
        proofs: [
          {
            ...validProof,
            tag: 'E1',
            published_date: '2025-12-25',
            host: 'bbc.com',
            site_name: 'BBC',
            copy_group_id: 'G1',
          },
          {
            ...validProof,
            tag: 'E2',
            published_date: '2025-12-26',
            url: 'https://apnews.com/2',
            host: 'apnews.com',
            site_name: 'Associated Press',
            copy_group_id: 'G2',
          },
          {
            ...validProof,
            tag: 'E3',
            published_date: null,
            url: 'https://thehindu.com/3',
            host: 'thehindu.com',
            site_name: 'The Hindu',
            copy_group_id: 'G3',
          },
        ],
        counts: {
          supports: 3,
          supports_only_part: 0,
          opposes: 0,
          says_nothing: 0,
          sites: { supports: 3, supports_only_part: 0, opposes: 0 },
        },
        search_notes: {
          queries_run: 3,
          queries_failed: 0,
          results_skipped: 0,
          low_relevance_dropped: 0,
          social_skipped: 0,
          origin_excluded: 0,
          duplicates_merged: 0,
          passages_judged: 3,
          passages_trimmed: 0,
          fallback_used: false,
          fallback_issue: null,
          tavily_issue: null,
        },
      });

    await extractAndChoose();

    const olderNotes = await screen.findAllByText('Older page');
    expect(olderNotes).toHaveLength(1);
    const oldPublished = screen.getByText('Published: 25 Dec 2025');
    expect(olderNotes[0]).toHaveClass('font-semibold', 'text-older');
    expect(oldPublished).toHaveClass('font-semibold', 'text-older');
    expect(olderNotes[0].compareDocumentPosition(oldPublished) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();

    const exactPublished = screen.getByText('Published: 26 Dec 2025');
    expect(exactPublished).not.toHaveClass('text-older');
    expect(screen.getByText('Publication date not supplied')).not.toHaveClass('text-older');
  });

  it('F7 & FA4: shows notes only when counts are above 0 and uses plural wording above 1', async () => {
    // All 0 -> no notes
    await extractAndChoose();
    await screen.findByText('Verified with evidence');
    expect(screen.queryByText('The original article was excluded from these results.')).not.toBeInTheDocument();
    expect(screen.queryByText(/removed because the quote did not match/)).not.toBeInTheDocument();
    expect(screen.queryByText(/social-media post/)).not.toBeInTheDocument();

    // Above 1 -> plural notes + plural says_nothing
    checkReply = () =>
      makeCheckOk({
        passages_removed: 2,
        proofs: [
          validProof,
          { ...validProof, tag: 'E2', stance: 'says_nothing', url: 'https://bbc.com/2', host: 'bbc.com', site_name: 'BBC' },
          { ...validProof, tag: 'E3', stance: 'says_nothing', url: 'https://apnews.com/3', host: 'apnews.com', site_name: 'Associated Press' },
        ],
        counts: {
          supports: 1,
          supports_only_part: 0,
          opposes: 0,
          says_nothing: 2,
          sites: { supports: 1, supports_only_part: 0, opposes: 0 },
        },
        search_notes: {
          queries_run: 3,
          queries_failed: 0,
          results_skipped: 0,
          low_relevance_dropped: 0,
          social_skipped: 3,
          origin_excluded: 2,
          duplicates_merged: 0,
          passages_judged: 5,
          passages_trimmed: 0,
          fallback_used: false,
          fallback_issue: null,
          tavily_issue: null,
        },
      });

    fireEvent.click(screen.getByRole('button', { name: 'Check again' }));

    expect(await screen.findByText('2 passages say nothing about this claim.')).toBeInTheDocument();
    expect(screen.getByText('The original article was excluded from these results.')).toBeInTheDocument();
    expect(screen.getByText('2 passages removed because the quote did not match the text.')).toBeInTheDocument();
    expect(screen.getByText('3 social-media posts skipped.')).toBeInTheDocument();
  });

  it('F8: removes Advanced options and renders no Tavily, Groq, Google News, or Judge text', async () => {
    await extractAndChoose();
    await screen.findByText('Verified with evidence');

    expect(screen.queryByText('Advanced options')).not.toBeInTheDocument();
    expect(screen.queryByLabelText('Search provider')).not.toBeInTheDocument();
    expect(screen.queryByLabelText('Query method')).not.toBeInTheDocument();

    const bodyText = document.body.textContent ?? '';
    expect(bodyText).not.toMatch(/\b(tavily|groq|google news|judge)\b/i);
  });

  // T5 Slice 4 (Red): Could Not Finish reason mapping, Try again, no Verdict chip, no leaked rule/provider words
  it.each([
    ['provider_not_configured', 503, 'raw backend msg', 'Web search is not set up on this computer yet.'],
    ['provider_denied', 503, 'raw backend msg', 'The search service did not accept our key.'],
    ['provider_rate_limited', 503, 'raw backend msg', 'The search service is busy, or its free limit is used up. Try again later.'],
    ['provider_unavailable', 503, 'raw backend msg', 'The search service is not answering.'],
    ['provider_timeout', 504, 'raw backend msg', 'This step took too long. Try again.'],
    ['check_timeout', 504, 'raw backend msg', 'This step took too long. Try again.'],
    ['provider_invalid_response', 502, 'raw backend msg', 'The search service sent an answer we could not read.'],
    ['judge_invalid_response', 502, 'Groq Judge rule leaked', 'The reading step could not finish. Try again.'],
    ['judge_input_too_large', 422, 'The reading step could not finish. Try again.', 'This claim is too long to check.'],
    ['judge_timeout', 504, 'raw judge timeout', 'The reading step could not finish. Try again.'],
    ['busy', 503, 'raw busy msg', 'The app is busy. Try again in a moment.'],
    ['content_not_found', 404, 'Saved Content was not found.', 'Saved Content was not found.'],
    ['unexpected_code', 500, 'A'.repeat(201), 'Something went wrong. Try again.'],
    ['unexpected_code', 500, 'Tavily failed badly', 'Something went wrong. Try again.'],
  ] as const)(
    'F5: shows Could Not Finish message for %s, hides Verdict chip and raw codes, and Try again repeats the call',
    async (reason, statusCode, backendMessage, expectedText) => {
      checkStatus = statusCode;
      checkReply = () => ({
        status: 'could_not_finish',
        reason,
        message: backendMessage,
        ...(reason === 'judge_invalid_response' ? { judge_issue: { rule: 'reply_truncated' } } : {}),
      });

      await extractAndChoose();

      const alert = await screen.findByRole('alert');
      expect(within(alert).getByRole('heading', { level: 3, name: 'We could not finish this check' })).toBeInTheDocument();
      expect(alert).toHaveTextContent(expectedText);
      expect(within(alert).getByRole('button', { name: 'Try again' })).toBeEnabled();
      expect(within(alert).getByRole('button', { name: 'Change claim' })).toBeEnabled();
      expect(screen.queryByRole('status')).not.toBeInTheDocument();
      expect(document.querySelector('[data-loading-skeleton]')).toBeNull();
      expect(document.querySelector('[data-verdict]')).toBeNull();
      expect(document.body.textContent).not.toContain('reply_truncated');
      if (reason !== 'busy') expect(document.body.textContent).not.toContain(reason);
      expect(document.body.textContent).not.toContain('raw busy msg');
      expect(document.body.textContent).not.toMatch(/\b(tavily|groq|google news|judge)\b/i);

      checkStatus = 200;
      checkReply = () => makeCheckOk();
      fireEvent.click(within(alert).getByRole('button', { name: 'Try again' }));

      expect(await screen.findByText('Verified with evidence')).toBeInTheDocument();
      expect(requests.filter(r => r.url.endsWith('/api/evidence/check'))).toHaveLength(2);
    }
  );

  it('F5: keeps existing messages for client timeout and network error with Try again and no Verdict chip', async () => {
    const baseFetch = vi.mocked(fetch).getMockImplementation()!;

    // Network error (TypeError)
    vi.mocked(fetch).mockImplementation((input, init) => {
      if (String(input).endsWith('/api/evidence/check')) {
        requests.push({ url: String(input), init: init! });
        return Promise.reject(new TypeError('network down'));
      }
      return baseFetch(input, init);
    });

    await extractAndChoose();
    let alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('We could not finish this check');
    expect(alert).toHaveTextContent('We could not connect. Please try again in a moment.');
    expect(alert.textContent).not.toMatch(/backend/i);
    expect(document.querySelector('[data-verdict]')).toBeNull();

    // Client timeout (70,000 ms)
    vi.useFakeTimers();
    vi.mocked(fetch).mockImplementation((input, init) => {
      if (String(input).endsWith('/api/evidence/check')) {
        requests.push({ url: String(input), init: init! });
        return new Promise((_, reject) =>
          init?.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')))
        );
      }
      return baseFetch(input, init);
    });

    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    await act(async () => { await vi.advanceTimersByTimeAsync(70_000); });
    vi.useRealTimers();

    alert = screen.getByRole('alert');
    expect(alert).toHaveTextContent('We could not finish this check');
    expect(alert).toHaveTextContent('This step took too long. You can retry when ready.');
    expect(document.querySelector('[data-verdict]')).toBeNull();
    expect(requests.filter(r => r.url.endsWith('/api/evidence/check'))).toHaveLength(2);
  });

  it('keeps says_nothing stance sentence in map, omits Show full quote at <=280 chars, and preserves StrictMode and Change claim behaviour', async () => {
    expect(STANCE_SENTENCE.says_nothing).toBe('This doesn’t tell us whether the claim is right.');

    render(<StrictMode><CheckPage /></StrictMode>);
    fireEvent.change(screen.getByLabelText('Article URL'), { target: { value: articleUrl } });
    fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));
    fireEvent.click(await screen.findByRole('button', { name: claim.claim_text }));

    expect(await screen.findByText('Verified with evidence')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Show full quote' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Back to sources' })).not.toBeInTheDocument();
    expect(requests.filter(r => r.url.endsWith('/api/evidence/check'))).toHaveLength(1);

    fireEvent.click(screen.getByRole('button', { name: 'Change claim' }));
    fireEvent.click(screen.getByRole('button', { name: `${claim.claim_text} Checked` }));
    expect(screen.getByText('Verified with evidence')).toBeInTheDocument();
    expect(requests.filter(r => r.url.endsWith('/api/evidence/check'))).toHaveLength(1);
  });

  it.each([
    ['daily_limit_reached', 'The free daily limit is used up. Please try again tomorrow.'],
    ['visitor_limit_reached', 'You have used your free checks for today. Please try again tomorrow.'],
  ] as const)(
    'shows %s message on Claim extraction with role="alert" and no Verdict chip',
    async (reason, expectedText) => {
      const baseFetch = vi.mocked(fetch).getMockImplementation()!;
      vi.mocked(fetch).mockImplementation((input, init) => {
        if (String(input).endsWith('/api/claims/extract')) {
          requests.push({ url: String(input), init: init! });
          return Promise.resolve(
            new Response(
              JSON.stringify({
                status: 'could_not_finish',
                reason,
                message: expectedText,
                claims: [],
                skipped_statements: [],
              }),
              { status: 429, headers: { 'Content-Type': 'application/json' } }
            )
          );
        }
        return baseFetch(input, init);
      });

      startArticle();

      const alert = await screen.findByRole('alert');
      expect(alert).toHaveTextContent(expectedText);
      expect(document.querySelector('[data-verdict]')).toBeNull();
      expect(screen.queryByText(/Verified with evidence|Evidence says this is false|Evidence shows only part of this is true|Not enough evidence yet/)).not.toBeInTheDocument();
    }
  );

  it.each([
    ['daily_limit_reached', 'The free daily limit is used up. Please try again tomorrow.'],
    ['visitor_limit_reached', 'You have used your free checks for today. Please try again tomorrow.'],
  ] as const)(
    'shows %s message on Evidence Check with Try again and no Verdict chip',
    async (reason, expectedText) => {
      checkStatus = 429;
      checkReply = () => ({
        status: 'could_not_finish',
        reason,
        message: expectedText,
      });

      await extractAndChoose();

      const alert = await screen.findByRole('alert');
      expect(alert).toHaveTextContent('We could not finish this check');
      expect(alert).toHaveTextContent(expectedText);
      expect(document.querySelector('[data-verdict]')).toBeNull();
      expect(screen.queryByText(/Verified with evidence|Evidence says this is false|Evidence shows only part of this is true|Not enough evidence yet/)).not.toBeInTheDocument();
    }
  );
});

describe('T2 first screen ExampleResult card', () => {
  it('shows the static Example result card on the first screen without calling fetch', () => {
    render(<CheckPage />);

    const card = screen.getByRole('region', { name: 'Example result' });
    expect(card).toBeInTheDocument();
    expect(within(card).getByText('Example result (made up)')).toBeInTheDocument();
    expect(within(card).getByText('The city added 12 new bus routes in March.')).toBeInTheDocument();
    expect(within(card).getByText('Evidence shows only part of this is true')).toBeInTheDocument();
    expect(within(card).getByText('Not very sure')).toBeInTheDocument();

    const tallyBar = card.querySelector('div[aria-hidden="true"]');
    expect(tallyBar).not.toBeNull();
    expect(tallyBar!.querySelectorAll('span')).toHaveLength(6);
    expect(within(card).getByText('6 passages: 5 agree with only part, 1 disagrees')).toBeInTheDocument();
    expect(requests).toHaveLength(0);
  });

  it('hides the Example result card when an error message shows', () => {
    render(<CheckPage />);
    expect(screen.getByRole('region', { name: 'Example result' })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));

    expect(screen.getByRole('alert')).toHaveTextContent('Paste a link first.');
    expect(screen.queryByRole('region', { name: 'Example result' })).not.toBeInTheDocument();
  });

  it('removes the Example result card after Claims load', async () => {
    render(<CheckPage />);
    expect(screen.getByRole('region', { name: 'Example result' })).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Article URL'), { target: { value: articleUrl } });
    fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));

    await screen.findByRole('heading', { level: 2, name: 'Choose one claim' });
    expect(screen.queryByRole('region', { name: 'Example result' })).not.toBeInTheDocument();
  });
});

describe('T2 url query prefill', () => {
  it('fills Article URL once from a valid ?url= query parameter with zero fetch calls', () => {
    searchParams = new URLSearchParams({ url: articleUrl });
    render(<CheckPage />);

    expect(screen.getByLabelText('Article URL')).toHaveValue(articleUrl);
    expect(requests).toHaveLength(0);
  });

  it.each(['javascript:alert(1)', 'ftp://example.org/story'])('ignores invalid ?url= value: %s', invalidUrl => {
    searchParams = new URLSearchParams({ url: invalidUrl });
    render(<CheckPage />);

    expect(screen.getByLabelText('Article URL')).toHaveValue('');
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    expect(requests).toHaveLength(0);
  });

  it('keeps user typing when ?url= prefilled the input', () => {
    searchParams = new URLSearchParams({ url: articleUrl });
    const { rerender } = render(<CheckPage />);

    const input = screen.getByLabelText('Article URL');
    expect(input).toHaveValue(articleUrl);

    const typed = 'https://apnews.com/article/typed-by-user';
    fireEvent.change(input, { target: { value: typed } });
    rerender(<CheckPage />);

    expect(screen.getByLabelText('Article URL')).toHaveValue(typed);
    expect(requests).toHaveLength(0);
  });
});

describe('T2 first screen status and error placement', () => {
  it('renders reading and extracting status inside the form area before Claims load', async () => {
    let releaseArticle!: () => void;
    let releaseClaims!: () => void;
    const normalFetch = vi.mocked(fetch).getMockImplementation()!;
    vi.mocked(fetch).mockImplementation((input, init) => {
      if (String(input).endsWith('/api/content/extract')) {
        requests.push({ url: String(input), init: init! });
        return new Promise<Response>(resolve => {
          releaseArticle = () => resolve(new Response(
            JSON.stringify({ status: 'ok', text: claim.claim_text, word_count: 5, final_url: articleUrl, message: 'Extracted.' }),
            { status: 200, headers: { 'Content-Type': 'application/json' } }
          ));
        });
      }
      if (String(input).endsWith('/api/claims/extract')) {
        requests.push({ url: String(input), init: init! });
        return new Promise<Response>(resolve => {
          releaseClaims = () => resolve(new Response(JSON.stringify(saved), { status: 200, headers: { 'Content-Type': 'application/json' } }));
        });
      }
      return normalFetch(input, init);
    });

    startArticle();

    const form = screen.getByLabelText('Article URL').closest('form');
    expect(form).not.toBeNull();
    const readingStatus = screen.getByRole('status');
    expect(readingStatus).toHaveTextContent('Reading article...');
    expect(form!.contains(readingStatus)).toBe(true);

    await act(async () => { releaseArticle(); });

    const extractingStatus = screen.getByRole('status');
    expect(extractingStatus).toHaveTextContent('Extracting and saving Claims...');
    expect(form!.contains(extractingStatus)).toBe(true);

    await act(async () => { releaseClaims(); });
    await screen.findByRole('heading', { level: 2, name: 'Choose one claim' });
  });

  it('renders error alert and Retry Claims inside the form area before Claims load', async () => {
    let fail = true;
    claimsReply = () => { if (fail) { fail = false; throw new TypeError('connection lost'); } return structuredClone(saved); };

    startArticle();

    const alert = await screen.findByRole('alert');
    const retryBtn = screen.getByRole('button', { name: 'Retry Claims' });
    const form = screen.getByLabelText('Article URL').closest('form');
    expect(form).not.toBeNull();
    expect(form!.contains(alert)).toBe(true);
    expect(form!.contains(retryBtn)).toBe(true);
    expect(alert.parentElement!.contains(retryBtn)).toBe(true);

    fireEvent.click(retryBtn);
    await screen.findByRole('heading', { level: 2, name: 'Choose one claim' });
  });
});

describe('T3 claim workspace', () => {
  it('arrow keys on Claim buttons start no check, while picking a Claim starts one check and marks aria-current', async () => {
    const claimB = { ...claim, id: 'c'.repeat(32), claim_text: 'The bridge opened in May.' };
    claimsReply = () => ({ ...saved, claims: [claim, claimB] });
    startArticle();

    const btn1 = await screen.findByRole('button', { name: claim.claim_text });
    const btn2 = screen.getByRole('button', { name: claimB.claim_text });
    expect(document.querySelectorAll('input[type="radio"][name="saved-claim"]')).toHaveLength(0);
    expect(screen.getByText('timesofindia.indiatimes.com · 5 words')).toBeInTheDocument();
    expect(screen.getByText('Article text we read')).toBeInTheDocument();

    btn1.focus();
    fireEvent.keyDown(btn1, { key: 'ArrowDown' });
    fireEvent.keyDown(btn1, { key: 'ArrowRight' });
    expect(btn1).not.toHaveAttribute('aria-current');
    expect(btn2).not.toHaveAttribute('aria-current');
    expect(requests.filter(r => r.url.endsWith('/api/evidence/check'))).toHaveLength(0);

    fireEvent.click(btn1);
    expect(await screen.findByText('Verified with evidence')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: `${claim.claim_text} Checked` })).toHaveAttribute('aria-current', 'true');
    expect(requests.filter(r => r.url.endsWith('/api/evidence/check'))).toHaveLength(1);
  });

  it('Check another article resets to an empty first screen', async () => {
    searchParams = new URLSearchParams({ url: articleUrl });
    render(<CheckPage />);
    fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));
    const btn1 = await screen.findByRole('button', { name: claim.claim_text });
    fireEvent.click(btn1);
    await screen.findByText('Verified with evidence');

    fireEvent.click(screen.getByRole('button', { name: 'Check another article' }));

    expect(screen.getByRole('region', { name: 'Example result' })).toBeInTheDocument();
    expect(screen.getByLabelText('Article URL')).toHaveValue('');
    expect(screen.queryByRole('heading', { level: 2, name: 'Choose one claim' })).not.toBeInTheDocument();
    expect(screen.queryByText('Verified with evidence')).not.toBeInTheDocument();
  });

  it('renders All N claims back button and moves focus between Selected claim and Choose one claim headings', async () => {
    const claimB = { ...claim, id: 'c'.repeat(32), claim_text: 'The bridge opened in May.' };
    claimsReply = () => ({ ...saved, claims: [claim, claimB] });
    startArticle();

    const btn1 = await screen.findByRole('button', { name: claim.claim_text });
    fireEvent.click(btn1);

    const selectedRegion = screen.getByRole('region', { name: 'Selected claim' });
    const selectedHeading = await within(selectedRegion).findByRole('heading', { level: 2, name: claim.claim_text });
    expect(selectedHeading).toHaveFocus();

    const backBtn = screen.getByRole('button', { name: 'All 2 claims' });
    fireEvent.click(backBtn);

    const listHeading = screen.getByRole('heading', { level: 2, name: 'Choose one claim' });
    expect(listHeading).toHaveFocus();
    expect(requests.filter(r => r.url.endsWith('/api/evidence/check'))).toHaveLength(1);
  });

  it('announces N Claims saved before picking a claim, renders paragraph gaps, and keeps disabled claims readable', async () => {
    const claimB = { ...claim, id: 'c'.repeat(32), claim_text: 'The bridge opened in May.' };
    const baseFetch = vi.mocked(fetch).getMockImplementation()!;
    let resolveCheck!: (res: Response) => void;
    vi.mocked(fetch).mockImplementation((input, init) => {
      const target = String(input);
      if (target.endsWith('/api/content/extract')) {
        requests.push({ url: target, init: init! });
        return Promise.resolve(new Response(
          JSON.stringify({
            status: 'ok',
            text: 'First paragraph.\n\nSecond paragraph.\nThird paragraph.',
            word_count: 6,
            final_url: articleUrl,
            message: 'Extracted.',
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        ));
      }
      if (target.endsWith('/api/evidence/check')) {
        requests.push({ url: target, init: init! });
        return new Promise<Response>(resolve => { resolveCheck = resolve; });
      }
      return baseFetch(input, init);
    });
    claimsReply = () => ({ ...saved, claims: [claim, claimB] });
    startArticle();

    const btn1 = await screen.findByRole('button', { name: claim.claim_text });
    const btn2 = screen.getByRole('button', { name: claimB.claim_text });
    expect(screen.getByRole('status')).toHaveTextContent('2 Claims saved.');

    const p1 = screen.getByText('First paragraph.');
    const p2 = screen.getByText('Second paragraph.');
    const p3 = screen.getByText('Third paragraph.');
    expect(p1.tagName).toBe('P');
    expect(p2.tagName).toBe('P');
    expect(p3.tagName).toBe('P');
    expect(p1.parentElement).toBe(p2.parentElement);
    expect(p1.parentElement).toHaveClass('space-y-3');

    fireEvent.click(btn1);
    expect(screen.getAllByRole('status')).toHaveLength(1);
    expect(screen.getByRole('status')).toHaveTextContent('Finding evidence for this claim...');
    expect(btn1).toBeDisabled();
    expect(btn2).toBeDisabled();
    expect(btn1.className).not.toContain('opacity-50');
    expect(btn2.className).not.toContain('opacity-50');
    expect(btn1).toHaveClass('bg-canvas', 'text-ink');
    expect(btn2).toHaveClass('disabled:text-ink-secondary');
    expect(getContrastBetweenTokens('ink', 'canvas')).toBeGreaterThanOrEqual(4.5);
    expect(getContrastBetweenTokens('ink-secondary', 'canvas-soft')).toBeGreaterThanOrEqual(4.5);

    await act(async () => {
      resolveCheck(new Response(JSON.stringify(found), { status: 200, headers: { 'Content-Type': 'application/json' } }));
    });
    expect(await screen.findByText('Verified with evidence')).toBeInTheDocument();
  });

  it('ignores a late check answer after Check another article, both immediately and after a new extraction', async () => {
    const baseFetch = vi.mocked(fetch).getMockImplementation()!;
    let resolveCheck1!: (res: Response) => void;
    let resolveCheck2!: (res: Response) => void;
    let resolveClaims3!: (res: Response) => void;
    let resolveCheck3!: (res: Response) => void;
    let checkCall = 0;
    let claimsCall = 0;

    vi.mocked(fetch).mockImplementation((input, init) => {
      const target = String(input);
      if (target.endsWith('/api/claims/extract')) {
        claimsCall += 1;
        requests.push({ url: target, init: init! });
        if (claimsCall === 3) {
          return new Promise<Response>(resolve => { resolveClaims3 = resolve; });
        }
        return Promise.resolve(new Response(JSON.stringify(saved), { status: 200, headers: { 'Content-Type': 'application/json' } }));
      }
      if (target.endsWith('/api/evidence/check')) {
        checkCall += 1;
        requests.push({ url: target, init: init! });
        if (checkCall === 1) return new Promise<Response>(resolve => { resolveCheck1 = resolve; });
        if (checkCall === 2) return new Promise<Response>(resolve => { resolveCheck2 = resolve; });
        return new Promise<Response>(resolve => { resolveCheck3 = resolve; });
      }
      return baseFetch(input, init);
    });

    // 1) Start check 1 -> Check another article -> old check 1 answers on first screen -> extract article 2
    startArticle();
    fireEvent.click(await screen.findByRole('button', { name: claim.claim_text }));
    fireEvent.click(screen.getByRole('button', { name: 'Check another article' }));
    expect(screen.getByRole('region', { name: 'Example result' })).toBeInTheDocument();

    const staleProof1 = structuredClone(found);
    staleProof1.proofs[0].quote = 'Stale check answer one.';
    await act(async () => {
      resolveCheck1(new Response(JSON.stringify(staleProof1), { status: 200, headers: { 'Content-Type': 'application/json' } }));
    });
    expect(screen.queryByText('Stale check answer one.')).not.toBeInTheDocument();
    expect(screen.queryByText('Verified with evidence')).not.toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Article URL'), { target: { value: `${articleUrl}?second=1` } });
    fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));
    const btnArticle2 = await screen.findByRole('button', { name: claim.claim_text });
    expect(screen.queryByText('Stale check answer one.')).not.toBeInTheDocument();
    expect(screen.queryByText('Verified with evidence')).not.toBeInTheDocument();

    // 2) Start check 2 -> Check another article -> start extracting article 3 -> check 2 answers mid-extraction
    fireEvent.click(btnArticle2);
    fireEvent.click(screen.getByRole('button', { name: 'Check another article' }));
    fireEvent.change(screen.getByLabelText('Article URL'), { target: { value: `${articleUrl}?third=1` } });
    fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));
    await act(async () => { await Promise.resolve(); });

    const staleProof2 = structuredClone(found);
    staleProof2.proofs[0].quote = 'Stale check answer two.';
    await act(async () => {
      resolveCheck2(new Response(JSON.stringify(staleProof2), { status: 200, headers: { 'Content-Type': 'application/json' } }));
    });
    expect(screen.getByLabelText('Article URL')).toBeDisabled();
    expect(screen.queryByText('Stale check answer two.')).not.toBeInTheDocument();

    await act(async () => {
      resolveClaims3(new Response(JSON.stringify(saved), { status: 200, headers: { 'Content-Type': 'application/json' } }));
    });
    const btnArticle3 = await screen.findByRole('button', { name: claim.claim_text });
    fireEvent.click(btnArticle3);

    expect(screen.queryByText('Stale check answer two.')).not.toBeInTheDocument();
    expect(screen.queryByText('Verified with evidence')).not.toBeInTheDocument();
    expect(requests.filter(r => r.url.endsWith('/api/evidence/check'))).toHaveLength(3);

    const freshProof3 = structuredClone(found);
    freshProof3.proofs[0].quote = 'Fresh check answer three.';
    await act(async () => {
      resolveCheck3(new Response(JSON.stringify(freshProof3), { status: 200, headers: { 'Content-Type': 'application/json' } }));
    });
    expect(await screen.findByText('Fresh check answer three.')).toBeInTheDocument();
  });

  it('shows verdict icon and neutral Checked mark in the claim list only for finished checks', async () => {
    const claimB = { ...claim, id: 'c'.repeat(32), claim_text: 'The bridge opened in May.' };
    const baseFetch = vi.mocked(fetch).getMockImplementation()!;
    let resolveCheck1!: (res: Response) => void;
    let resolveCheck2!: (res: Response) => void;
    let checkCall = 0;

    vi.mocked(fetch).mockImplementation((input, init) => {
      const target = String(input);
      if (target.endsWith('/api/evidence/check')) {
        checkCall += 1;
        requests.push({ url: target, init: init! });
        if (checkCall === 1) {
          return new Promise<Response>(resolve => { resolveCheck1 = resolve; });
        }
        return new Promise<Response>(resolve => { resolveCheck2 = resolve; });
      }
      return baseFetch(input, init);
    });
    claimsReply = () => ({ ...saved, claims: [claim, claimB] });
    startArticle();

    const list = await screen.findByRole('list', { name: 'Claims list' });
    const btn1 = within(list).getByRole('button', { name: claim.claim_text });
    const btn2 = within(list).getByRole('button', { name: claimB.claim_text });

    // Running: no Checked mark yet
    fireEvent.click(btn1);
    expect(within(list).queryByText('Checked')).not.toBeInTheDocument();

    // Finished: Claim 1 shows verdict icon + neutral Checked without data-verdict
    await act(async () => {
      resolveCheck1(new Response(JSON.stringify(found), { status: 200, headers: { 'Content-Type': 'application/json' } }));
    });
    expect(await within(btn1).findByText('Checked')).toBeInTheDocument();
    const checkedMark = within(btn1).getByText('Checked').parentElement;
    expect(checkedMark).not.toBeNull();
    expect(checkedMark).toHaveClass('text-ink-secondary');
    expect(checkedMark!.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
    expect(list.querySelector('[data-verdict]')).toBeNull();

    // Failed: Claim 2 does not show Checked; Claim 1 keeps Checked
    fireEvent.click(btn2);
    expect(within(btn2).queryByText('Checked')).not.toBeInTheDocument();
    await act(async () => {
      resolveCheck2(
        new Response(
          JSON.stringify({ status: 'could_not_finish', reason: 'busy', message: 'Busy.' }),
          { status: 503, headers: { 'Content-Type': 'application/json' } }
        )
      );
    });
    expect(await screen.findByRole('alert')).toHaveTextContent('We could not finish this check');
    expect(within(btn2).queryByText('Checked')).not.toBeInTheDocument();
    expect(within(btn1).getByText('Checked')).toBeInTheDocument();
  });

  it('moves keyboard focus to the claim title after Try again and Check again', async () => {
    const baseFetch = vi.mocked(fetch).getMockImplementation()!;
    let call = 0;
    vi.mocked(fetch).mockImplementation((input, init) => {
      if (String(input).endsWith('/api/evidence/check')) {
        call += 1;
        requests.push({ url: String(input), init: init! });
        if (call === 1) {
          return Promise.resolve(
            new Response(
              JSON.stringify({ status: 'could_not_finish', reason: 'busy', message: 'Busy.' }),
              { status: 503, headers: { 'Content-Type': 'application/json' } }
            )
          );
        }
        return Promise.resolve(new Response(JSON.stringify(found), { status: 200, headers: { 'Content-Type': 'application/json' } }));
      }
      return baseFetch(input, init);
    });

    await extractAndChoose();

    const tryAgainBtn = await screen.findByRole('button', { name: 'Try again' });
    tryAgainBtn.focus();
    fireEvent.click(tryAgainBtn);

    const claimHeading = within(screen.getByRole('region', { name: 'Selected claim' })).getByRole('heading', { level: 2, name: claim.claim_text });
    expect(claimHeading).toHaveFocus();
    expect(await screen.findByText('Verified with evidence')).toBeInTheDocument();
    expect(claimHeading).toHaveFocus();

    const checkAgainBtn = screen.getByRole('button', { name: 'Check again' });
    checkAgainBtn.focus();
    fireEvent.click(checkAgainBtn);
    expect(claimHeading).toHaveFocus();
    expect(await screen.findByText('Verified with evidence')).toBeInTheDocument();
    expect(claimHeading).toHaveFocus();
  });

  it('keeps an aria-live="polite" region in the DOM before result or failure arrives', async () => {
    const baseFetch = vi.mocked(fetch).getMockImplementation()!;
    let resolveCall1!: (res: Response) => void;
    let resolveCall2!: (res: Response) => void;
    let call = 0;
    vi.mocked(fetch).mockImplementation((input, init) => {
      if (String(input).endsWith('/api/evidence/check')) {
        call += 1;
        requests.push({ url: String(input), init: init! });
        if (call === 1) return new Promise<Response>(resolve => { resolveCall1 = resolve; });
        return new Promise<Response>(resolve => { resolveCall2 = resolve; });
      }
      return baseFetch(input, init);
    });

    await extractAndChoose();

    const evidenceSection = screen.getByRole('region', { name: 'Evidence for this claim' });
    const liveRegion = evidenceSection.querySelector('[aria-live="polite"]');
    expect(liveRegion).not.toBeNull();
    expect(liveRegion).toBeEmptyDOMElement();

    await act(async () => {
      resolveCall1(
        new Response(
          JSON.stringify({ status: 'could_not_finish', reason: 'busy', message: 'Busy.' }),
          { status: 503, headers: { 'Content-Type': 'application/json' } }
        )
      );
    });
    expect(evidenceSection.querySelector('[aria-live="polite"]')).toBe(liveRegion);
    expect(within(liveRegion as HTMLElement).getByRole('alert')).toHaveTextContent('We could not finish this check');

    fireEvent.click(within(liveRegion as HTMLElement).getByRole('button', { name: 'Try again' }));
    expect(evidenceSection.querySelector('[aria-live="polite"]')).toBe(liveRegion);
    expect(liveRegion).toBeEmptyDOMElement();

    await act(async () => {
      resolveCall2(new Response(JSON.stringify(found), { status: 200, headers: { 'Content-Type': 'application/json' } }));
    });
    expect(evidenceSection.querySelector('[aria-live="polite"]')).toBe(liveRegion);
    expect(within(liveRegion as HTMLElement).getByText('Verified with evidence')).toBeInTheDocument();
  });
});

describe('Text Check (T1)', () => {
  function selectClaimOrText() {
    render(<CheckPage />);
    fireEvent.click(screen.getByLabelText('Claim or text'));
  }

  it('shows Your text box, Find claims button, and privacy help line when Claim or text is chosen', () => {
    selectClaimOrText();

    const box = screen.getByLabelText('Your text');
    expect(box.tagName).toBe('TEXTAREA');
    expect(screen.getByRole('button', { name: 'Find claims' })).toBeInTheDocument();
    expect(screen.getByText(LIVE_TYPED_TEXT_HELP)).toHaveTextContent(
      'English only for now. Your text is saved, so leave out phone numbers and private details.'
    );
    expect(requests).toHaveLength(0);
  });

  it.each([
    { label: 'empty', input: '   ', expected: 'Paste some text or a link first.' },
    { label: 'too short', input: 'Too short', expected: 'Add a little more text so we have something to check.' },
    {
      label: 'over 2000 code points',
      input: 'A' + '😀'.repeat(2000),
      expected: 'That is too long. Paste up to 2,000 characters: the main part, or use the article link.',
    },
    { label: 'not English', input: 'తెలుగులో ఈ వార్త నిజమా కాదా', expected: 'Please type in English.' },
  ])('shows validation message ($label) without calling fetch', ({ input, expected }) => {
    selectClaimOrText();
    fireEvent.change(screen.getByLabelText('Your text'), { target: { value: input } });
    fireEvent.click(screen.getByRole('button', { name: 'Find claims' }));

    expect(screen.getByRole('alert')).toHaveTextContent(expected);
    expect(requests).toHaveLength(0);
  });

  it('sends NFKC-normalized text with input_kind typed, renders This is what we understood, sends origin_url null, and Edit your text keeps draft', async () => {
    const typedClaim = {
      id: 'd'.repeat(32),
      claim_text: 'RBI has stopped 500 rupee notes.',
      original_sentence: 'I heard RBI has stopped 500 rupee notes.',
      previous_sentence: null,
      place_in_content: 0,
      sensitive_domain: 'money',
      search_queries: ['RBI stopped 500 rupee notes'],
    };
    claimsReply = () => ({
      status: 'ok',
      reason: null,
      message: 'Claims extracted.',
      content_id: contentId,
      schema_version: 3,
      input_kind: 'typed',
      claims: [typedClaim],
      skipped_statements: [],
      removed_claims_count: 0,
      removed_claims_by_reason: {},
    });
    evidenceReply = () => ({ ...found, claim_id: typedClaim.id });

    selectClaimOrText();
    const box = screen.getByLabelText('Your text');
    fireEvent.change(box, { target: { value: '  Ｉ heard RBI has stopped 500 rupee notes.  ' } });
    fireEvent.click(screen.getByRole('button', { name: 'Find claims' }));

    expect(await screen.findByRole('heading', { level: 2, name: 'This is what we understood' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Your text' })).toBeInTheDocument();
    expect(screen.getByText('I heard RBI has stopped 500 rupee notes.')).toBeInTheDocument();

    expect(requests).toHaveLength(1);
    expect(requests[0].url).toMatch(/\/api\/claims\/extract$/);
    expect(JSON.parse(requests[0].init.body as string)).toEqual({
      text: 'I heard RBI has stopped 500 rupee notes.',
      input_kind: 'typed',
    });

    // Tapping a single Claim starts Evidence Check immediately with origin_url: null
    fireEvent.click(screen.getByRole('button', { name: typedClaim.claim_text }));
    expect(await screen.findByText('Verified with evidence')).toBeInTheDocument();
    expect(requests).toHaveLength(2);
    expect(requests[1].url).toMatch(/\/api\/evidence\/check$/);
    expect(JSON.parse(requests[1].init.body as string)).toEqual({
      content_id: contentId,
      claim_id: typedClaim.id,
      origin_url: null,
    });

    // Edit your text goes back to the box with the typed text preserved
    fireEvent.click(screen.getByRole('button', { name: 'Edit your text' }));
    expect(screen.getByDisplayValue('claim_or_text')).toBeChecked();
    expect(screen.getByLabelText('Your text')).toHaveValue('  Ｉ heard RBI has stopped 500 rupee notes.  ');
  });

  it('runs Link Check when a single link is pasted into Your text without changing Link Check bodies', async () => {
    selectClaimOrText();
    fireEvent.change(screen.getByLabelText('Your text'), { target: { value: articleUrl } });
    fireEvent.click(screen.getByRole('button', { name: 'Find claims' }));

    expect(await screen.findByRole('heading', { level: 2, name: 'Choose one claim' })).toBeInTheDocument();
    expect(requests).toHaveLength(2);
    expect(requests[0].url).toMatch(/\/api\/content\/extract$/);
    expect(JSON.parse(requests[0].init.body as string)).toEqual({ url: articleUrl });
    expect(requests[1].url).toMatch(/\/api\/claims\/extract$/);
    expect(JSON.parse(requests[1].init.body as string)).toEqual({ text: claim.claim_text });
  });

  it.each([
    {
      label: 'unclear statement',
      reply: {
        status: 'ok',
        reason: null,
        message: 'Done.',
        content_id: contentId,
        schema_version: 3,
        input_kind: 'typed',
        claims: [],
        skipped_statements: [
          {
            original_sentence: 'Bro that big company fired everyone!',
            place_in_content: 0,
            previous_sentence: null,
            start: 0,
            end: 36,
            sentence_start: 0,
            sentence_end: 36,
            text: 'Bro that big company fired everyone!',
            reason: 'unclear',
          },
        ],
        removed_claims_count: 1,
      },
      expected: 'Tell us who, where and when, then try again.',
    },
    {
      label: 'removed_claims_count above zero without unclear',
      reply: {
        status: 'ok',
        reason: null,
        message: 'Done.',
        content_id: contentId,
        schema_version: 3,
        input_kind: 'typed',
        claims: [],
        skipped_statements: [],
        removed_claims_count: 1,
      },
      expected: 'We could not turn your text into a claim. Try writing it another way.',
    },
    {
      label: 'opinion only or nothing checkable',
      reply: {
        status: 'ok',
        reason: null,
        message: 'Done.',
        content_id: contentId,
        schema_version: 3,
        input_kind: 'typed',
        claims: [],
        skipped_statements: [
          {
            original_sentence: 'This movie is the best ever.',
            place_in_content: 0,
            previous_sentence: null,
            start: 0,
            end: 28,
            sentence_start: 0,
            sentence_end: 28,
            text: 'This movie is the best ever.',
            reason: 'opinion',
          },
        ],
        removed_claims_count: 0,
      },
      expected: 'Nothing here to fact check.',
    },
  ])('shows zero-Claim message ($label) under the box in Text Check and keeps focus in box', async ({ reply, expected }) => {
    claimsReply = () => structuredClone(reply);
    selectClaimOrText();
    const box = screen.getByLabelText('Your text');
    fireEvent.change(box, { target: { value: 'Bro that big company fired everyone!' } });
    fireEvent.click(screen.getByRole('button', { name: 'Find claims' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(expected);
    expect(screen.queryByRole('heading', { name: 'This is what we understood' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Edit your text' })).not.toBeInTheDocument();
    expect(box).toHaveValue('Bro that big company fired everyone!');
    expect(box).toHaveFocus();
  });
});

describe('Follow-up Questions (F3)', () => {
  const unclearText = 'that company is planning to hire more people this year';
  const unclearReplyWithForm = {
    status: 'ok',
    reason: null,
    message: 'Done.',
    content_id: contentId,
    schema_version: 3,
    input_kind: 'typed',
    claims: [],
    skipped_statements: [
      {
        original_sentence: unclearText,
        place_in_content: 0,
        previous_sentence: null,
        start: 0,
        end: unclearText.length,
        sentence_start: 0,
        sentence_end: unclearText.length,
        text: unclearText,
        reason: 'unclear',
      },
    ],
    follow_up_questions: [
      { text: 'Which company?', required: true },
      { text: 'Which year?', required: false },
    ],
    removed_claims_count: 0,
    removed_claims_by_reason: {},
  };

  function openFollowUp() {
    render(<CheckPage />);
    fireEvent.click(screen.getByLabelText('Claim or text'));
    fireEvent.change(screen.getByLabelText('Your text'), { target: { value: unclearText } });
    fireEvent.click(screen.getByRole('button', { name: 'Find claims' }));
  }

  it('shows Follow-up Form under the box with labels, maxLength 100, and stays on first screen', async () => {
    claimsReply = () => structuredClone(unclearReplyWithForm);
    openFollowUp();

    const heading = await screen.findByRole('heading', { name: 'We need a bit more' });
    expect(heading).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'This is what we understood' })).not.toBeInTheDocument();

    const q1 = screen.getByLabelText('Which company? (needed)') as HTMLInputElement;
    const q2 = screen.getByLabelText('Which year? (optional)') as HTMLInputElement;
    expect(q1).toHaveAttribute('maxLength', '100');
    expect(q2).toHaveAttribute('maxLength', '100');
    expect(screen.getByRole('button', { name: 'Continue' })).toBeInTheDocument();
    expect(screen.getByRole('region', { name: 'We need a bit more' })).toBeInTheDocument();
  });

  it('blocks Continue with empty required field and shows Please fill this in. without calling fetch', async () => {
    claimsReply = () => structuredClone(unclearReplyWithForm);
    openFollowUp();

    await screen.findByRole('heading', { name: 'We need a bit more' });
    expect(requests).toHaveLength(1);

    fireEvent.click(screen.getByRole('button', { name: 'Continue' }));
    expect(screen.getByText('Please fill this in.')).toBeInTheDocument();
    expect(requests).toHaveLength(1);
  });

  it('removes Follow-up Form when the main text is changed', async () => {
    claimsReply = () => structuredClone(unclearReplyWithForm);
    openFollowUp();

    await screen.findByRole('heading', { name: 'We need a bit more' });
    fireEvent.change(screen.getByLabelText('Your text'), {
      target: { value: 'Infosys is planning to hire more people this year.' },
    });

    expect(screen.queryByRole('heading', { name: 'We need a bit more' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Continue' })).not.toBeInTheDocument();
  });

  it('Continue joins Extra details, omits empty optional answers, sends new Idempotency-Key, and shows Claims', async () => {
    const resolvedClaim = {
      id: 'f'.repeat(32),
      claim_text: 'Infosys is planning to hire more people this year.',
      original_sentence: unclearText,
      previous_sentence: null,
      place_in_content: 0,
      sensitive_domain: null,
      search_queries: ['Infosys planning to hire more people'],
    };
    let call = 0;
    claimsReply = () => {
      call += 1;
      if (call === 1) return structuredClone(unclearReplyWithForm);
      return {
        status: 'ok',
        reason: null,
        message: 'Done.',
        content_id: 'c'.repeat(32),
        schema_version: 3,
        input_kind: 'typed',
        claims: [resolvedClaim],
        skipped_statements: [],
        removed_claims_count: 0,
        removed_claims_by_reason: {},
      };
    };

    openFollowUp();
    await screen.findByRole('heading', { name: 'We need a bit more' });
    fireEvent.change(screen.getByLabelText('Which company? (needed)'), { target: { value: 'Infosys' } });
    fireEvent.click(screen.getByRole('button', { name: 'Continue' }));

    expect(await screen.findByRole('heading', { level: 2, name: 'This is what we understood' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: resolvedClaim.claim_text })).toBeInTheDocument();
    expect(requests).toHaveLength(2);

    const firstKey = new Headers(requests[0].init.headers).get('Idempotency-Key');
    const secondKey = new Headers(requests[1].init.headers).get('Idempotency-Key');
    expect(secondKey).toMatch(/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i);
    expect(secondKey).not.toBe(firstKey);
    expect(JSON.parse(requests[1].init.body as string)).toEqual({
      text: `${unclearText}\n\nExtra details:\nWhich company? Infosys`,
      input_kind: 'typed',
    });
  });

  it('Continue validates joined text length and English before calling fetch', async () => {
    claimsReply = () => structuredClone(unclearReplyWithForm);
    openFollowUp();

    await screen.findByRole('heading', { name: 'We need a bit more' });
    // Hindi answer fails English check on joined text if >10% non-Latin, or make original long + answer push >2000
    // Here test non-Latin answer with short original text? No, original text has ~46 Latin letters so 100 Telugu letters > 10%
    fireEvent.change(screen.getByLabelText('Which company? (needed)'), {
      target: { value: 'తెలుగులో ఈ వార్త నిజమా కాదా అని తనిఖీ చేయండి కంపెనీ' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Continue' }));

    expect(screen.getByRole('alert')).toHaveTextContent('Please type in English.');
    expect(requests).toHaveLength(1);
  });

  it('never shows Follow-up Form a second time and shows second failure message under the box with focus in box', async () => {
    claimsReply = () => structuredClone(unclearReplyWithForm);
    openFollowUp();

    await screen.findByRole('heading', { name: 'We need a bit more' });
    fireEvent.change(screen.getByLabelText('Which company? (needed)'), { target: { value: 'a big IT company' } });
    fireEvent.click(screen.getByRole('button', { name: 'Continue' }));

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent("We still can't check this. Add more detail to your text.");
    expect(screen.queryByRole('heading', { name: 'We need a bit more' })).not.toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'This is what we understood' })).not.toBeInTheDocument();
    const box = screen.getByLabelText('Your text');
    expect(box).toHaveValue(unclearText);
    expect(box).toHaveFocus();
  });

  it('blocks Continue if either of two required fields is empty and submits once both are filled', async () => {
    const twoReqText = 'He said it will happen tomorrow';
    const twoReqReply = {
      ...unclearReplyWithForm,
      skipped_statements: [{
        ...unclearReplyWithForm.skipped_statements[0],
        original_sentence: twoReqText,
        end: twoReqText.length,
        sentence_end: twoReqText.length,
        text: twoReqText,
      }],
      follow_up_questions: [
        { text: 'Who is he?', required: true },
        { text: 'What will happen?', required: true },
      ],
    };
    const resolvedClaim = {
      id: 'f'.repeat(32),
      claim_text: 'The Chief Minister of Kerala said schools will close tomorrow.',
      original_sentence: twoReqText,
      previous_sentence: null,
      place_in_content: 0,
      sensitive_domain: null,
      search_queries: ['Chief Minister of Kerala schools close tomorrow'],
    };
    let call = 0;
    claimsReply = () => {
      call += 1;
      if (call === 1) return structuredClone(twoReqReply);
      return {
        status: 'ok',
        reason: null,
        message: 'Done.',
        content_id: 'c'.repeat(32),
        schema_version: 3,
        input_kind: 'typed',
        claims: [resolvedClaim],
        skipped_statements: [],
        removed_claims_count: 0,
        removed_claims_by_reason: {},
      };
    };

    render(<CheckPage />);
    fireEvent.click(screen.getByLabelText('Claim or text'));
    fireEvent.change(screen.getByLabelText('Your text'), { target: { value: twoReqText } });
    fireEvent.click(screen.getByRole('button', { name: 'Find claims' }));

    const whoInput = await screen.findByLabelText('Who is he? (needed)');
    const whatInput = screen.getByLabelText('What will happen? (needed)');
    expect(requests).toHaveLength(1);

    // Only first filled -> blocked
    fireEvent.change(whoInput, { target: { value: 'the Chief Minister of Kerala' } });
    fireEvent.click(screen.getByRole('button', { name: 'Continue' }));
    expect(screen.getByText('Please fill this in.')).toBeInTheDocument();
    expect(whatInput).toHaveFocus();
    expect(requests).toHaveLength(1);

    // Clear first, fill only second -> blocked
    fireEvent.change(whoInput, { target: { value: '' } });
    fireEvent.change(whatInput, { target: { value: 'schools will close' } });
    fireEvent.click(screen.getByRole('button', { name: 'Continue' }));
    expect(screen.getByText('Please fill this in.')).toBeInTheDocument();
    expect(whoInput).toHaveFocus();
    expect(requests).toHaveLength(1);

    // Both filled -> submits
    fireEvent.change(whoInput, { target: { value: 'the Chief Minister of Kerala' } });
    fireEvent.click(screen.getByRole('button', { name: 'Continue' }));
    expect(await screen.findByRole('heading', { level: 2, name: 'This is what we understood' })).toBeInTheDocument();
    expect(requests).toHaveLength(2);
    expect(JSON.parse(requests[1].init.body as string)).toEqual({
      text: `${twoReqText}\n\nExtra details:\nWho is he? the Chief Minister of Kerala\nWhat will happen? schools will close`,
      input_kind: 'typed',
    });
  });

  it('leaves Link Check zero-Claim flow unchanged', async () => {
    claimsReply = () => ({ ...saved, claims: [] });
    startArticle();
    expect(await screen.findByText('No checkable Claims were found. Try another article.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Check another article' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'We need a bit more' })).not.toBeInTheDocument();
  });
});

describe('Text Check warning lines (T3)', () => {
  const OLD_NEWS_LINE = 'This looks like old news.';
  const ONE_SITE_AGREES_LINE = 'Only one site agrees. We need two to be sure.';
  const ONE_SITE_DISAGREES_LINE = 'Only one site disagrees. We need two to be sure.';

  const typedClaim = {
    id: 'e'.repeat(32),
    claim_text: 'RBI withdrew 2000 rupee notes from circulation in 2023.',
    original_sentence: 'RBI withdrew 2000 rupee notes from circulation in 2023.',
    previous_sentence: null,
    place_in_content: 0,
    sensitive_domain: 'money',
    search_queries: ['RBI withdrew 2000 rupee notes 2023'],
  };

  function makeProof(
    index: number,
    stance: 'supports' | 'supports_only_part' | 'opposes' | 'says_nothing',
    publishedDate: string | null,
    host = `site${index}.example.org`
  ) {
    return {
      tag: `E${index}`,
      stance,
      quote: `Passage ${index} about the currency policy.`,
      url: `https://${host}/story-${index}`,
      host,
      site_name: `Site ${index}`,
      title: `Story ${index}`,
      published_date: publishedDate,
      fetched_at: '2026-12-29T05:00:00Z',
      provider: 'tavily',
      preferred: false,
      copy_group_id: `G${index}`,
    };
  }

  function makeEvidenceReply(
    claimId: string,
    verdict: 'supported' | 'refuted' | 'mixed' | 'not_enough_evidence',
    proofs: ReturnType<typeof makeProof>[]
  ) {
    const count = (stance: string) => proofs.filter(p => p.stance === stance).length;
    const sites = (stance: string) => new Set(proofs.filter(p => p.stance === stance).map(p => p.host)).size;
    return {
      status: 'ok',
      schema_version: 1,
      outcome: proofs.length === 0 ? 'no_usable_evidence' : 'checked',
      message: 'Done.',
      claim_id: claimId,
      verdict,
      confidence: verdict === 'supported' || verdict === 'refuted' ? 'very_sure' : 'not_very_sure',
      proofs,
      counts: {
        supports: count('supports'),
        supports_only_part: count('supports_only_part'),
        opposes: count('opposes'),
        says_nothing: count('says_nothing'),
        sites: {
          supports: sites('supports'),
          supports_only_part: sites('supports_only_part'),
          opposes: sites('opposes'),
        },
      },
      passages_removed: 0,
      search_notes: {
        queries_run: 1,
        queries_failed: 0,
        results_skipped: 0,
        low_relevance_dropped: 0,
        social_skipped: 0,
        origin_excluded: 0,
        duplicates_merged: 0,
        passages_judged: proofs.length,
        passages_trimmed: 0,
        fallback_used: false,
        fallback_issue: null,
        tavily_issue: null,
      },
    };
  }

  async function runTypedCheck() {
    claimsReply = () => ({
      status: 'ok',
      reason: null,
      message: 'Saved.',
      content_id: contentId,
      schema_version: 3,
      input_kind: 'typed',
      claims: [typedClaim],
      skipped_statements: [],
      removed_claims_count: 0,
      removed_claims_by_reason: {},
    });
    render(<CheckPage />);
    fireEvent.click(screen.getByLabelText('Claim or text'));
    fireEvent.change(screen.getByLabelText('Your text'), { target: { value: typedClaim.original_sentence } });
    fireEvent.click(screen.getByRole('button', { name: 'Find claims' }));
    fireEvent.click(await screen.findByRole('button', { name: typedClaim.claim_text }));
  }

  it('shows Old News Line under the Verdict when more than half (4 of 5) dated agreeing cards are older', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.setSystemTime(new Date('2026-12-29T12:00:00Z'));

    const proofs = [
      makeProof(1, 'supports', '2024-05-19'),
      makeProof(2, 'supports', '2024-06-01'),
      makeProof(3, 'supports', '2025-12-28'),
      makeProof(4, 'supports_only_part', '2023-05-20'),
      makeProof(5, 'supports', '2026-12-01'),
    ];
    evidenceReply = () => makeEvidenceReply(typedClaim.id, 'mixed', proofs);

    await runTypedCheck();

    const line = await screen.findByText(OLD_NEWS_LINE);
    expect(line).toBeInTheDocument();
    const verdict = screen.getByText('Evidence shows only part of this is true');
    const agreesHeading = screen.getByRole('heading', { name: 'Agrees (4)' });
    expect(verdict.compareDocumentPosition(line) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(line.compareDocumentPosition(agreesHeading) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('hides Old News Line when exactly half (2 of 4) dated agreeing cards are older', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.setSystemTime(new Date('2026-12-29T12:00:00Z'));

    const proofs = [
      makeProof(1, 'supports', '2024-01-10'),
      makeProof(2, 'supports', '2024-02-10'),
      makeProof(3, 'supports', '2026-11-10'),
      makeProof(4, 'supports', '2025-12-29'),
    ];
    evidenceReply = () => makeEvidenceReply(typedClaim.id, 'supported', proofs);

    await runTypedCheck();
    await screen.findByText('Verified with evidence');

    expect(screen.queryByText(OLD_NEWS_LINE)).not.toBeInTheDocument();
  });

  it('hides Old News Line when all dated agreeing cards are new', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.setSystemTime(new Date('2026-12-29T12:00:00Z'));

    const proofs = [
      makeProof(1, 'supports', '2026-10-01'),
      makeProof(2, 'supports', '2026-12-15'),
    ];
    evidenceReply = () => makeEvidenceReply(typedClaim.id, 'supported', proofs);

    await runTypedCheck();
    await screen.findByText('Verified with evidence');

    expect(screen.queryByText(OLD_NEWS_LINE)).not.toBeInTheDocument();
  });

  it('hides Old News Line when agreeing cards have no published dates', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.setSystemTime(new Date('2026-12-29T12:00:00Z'));

    const proofs = [
      makeProof(1, 'supports', null),
      makeProof(2, 'supports', null),
    ];
    evidenceReply = () => makeEvidenceReply(typedClaim.id, 'supported', proofs);

    await runTypedCheck();
    await screen.findByText('Verified with evidence');

    expect(screen.queryByText(OLD_NEWS_LINE)).not.toBeInTheDocument();
  });

  it('hides Old News Line when only disagreeing pages are old', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.setSystemTime(new Date('2026-12-29T12:00:00Z'));

    const proofs = [
      makeProof(1, 'opposes', '2022-01-01'),
      makeProof(2, 'opposes', '2023-03-01'),
      makeProof(3, 'supports', '2026-12-15'),
    ];
    evidenceReply = () => makeEvidenceReply(typedClaim.id, 'mixed', proofs);

    await runTypedCheck();
    await screen.findByText('Evidence shows only part of this is true');

    expect(screen.queryByText(OLD_NEWS_LINE)).not.toBeInTheDocument();
  });

  it('shows One-Site Line under the Verdict when Verdict is not_enough_evidence and one site agrees', async () => {
    const proofs = [makeProof(1, 'supports', '2026-12-15', 'bbc.com')];
    evidenceReply = () => makeEvidenceReply(typedClaim.id, 'not_enough_evidence', proofs);

    await runTypedCheck();

    const line = await screen.findByText(ONE_SITE_AGREES_LINE);
    expect(line).toBeInTheDocument();
    expect(screen.queryByText(ONE_SITE_DISAGREES_LINE)).not.toBeInTheDocument();
    const verdict = screen.getByText('Not enough evidence yet');
    const agreesHeading = screen.getByRole('heading', { name: 'Agrees (1)' });
    expect(verdict.compareDocumentPosition(line) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(line.compareDocumentPosition(agreesHeading) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('shows One-Site Line under the Verdict when Verdict is not_enough_evidence and one site disagrees', async () => {
    const proofs = [makeProof(1, 'opposes', '2026-12-15', 'bbc.com')];
    evidenceReply = () => makeEvidenceReply(typedClaim.id, 'not_enough_evidence', proofs);

    await runTypedCheck();

    const line = await screen.findByText(ONE_SITE_DISAGREES_LINE);
    expect(line).toBeInTheDocument();
    expect(screen.queryByText(ONE_SITE_AGREES_LINE)).not.toBeInTheDocument();
    const verdict = screen.getByText('Not enough evidence yet');
    const disagreesHeading = screen.getByRole('heading', { name: 'Disagrees (1)' });
    expect(verdict.compareDocumentPosition(line) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(line.compareDocumentPosition(disagreesHeading) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('hides One-Site Line when two sites disagree', async () => {
    const proofs = [
      makeProof(1, 'opposes', '2026-12-15', 'bbc.com'),
      makeProof(2, 'opposes', '2026-12-16', 'apnews.com'),
    ];
    evidenceReply = () => makeEvidenceReply(typedClaim.id, 'refuted', proofs);

    await runTypedCheck();
    await screen.findByText('Evidence says this is false');

    expect(screen.queryByText(ONE_SITE_AGREES_LINE)).not.toBeInTheDocument();
    expect(screen.queryByText(ONE_SITE_DISAGREES_LINE)).not.toBeInTheDocument();
  });

  it('shows neither Old News Line nor One-Site Line in Link Check', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.setSystemTime(new Date('2026-12-29T12:00:00Z'));

    // Link Check with 4 of 5 old agreeing cards -> Old News Line must stay hidden
    evidenceReply = () =>
      makeEvidenceReply(claim.id, 'supported', [
        makeProof(1, 'supports', '2023-01-01'),
        makeProof(2, 'supports', '2023-02-01'),
        makeProof(3, 'supports', '2023-03-01'),
        makeProof(4, 'supports', '2023-04-01'),
        makeProof(5, 'supports', '2026-12-15'),
      ]);

    await extractAndChoose();
    await screen.findByText('Verified with evidence');
    expect(screen.queryByText(OLD_NEWS_LINE)).not.toBeInTheDocument();
    expect(screen.queryByText(ONE_SITE_AGREES_LINE)).not.toBeInTheDocument();
    expect(screen.queryByText(ONE_SITE_DISAGREES_LINE)).not.toBeInTheDocument();

    // Link Check with not_enough_evidence and 1 opposing site -> One-Site Line must stay hidden
    evidenceReply = () =>
      makeEvidenceReply(claim.id, 'not_enough_evidence', [makeProof(1, 'opposes', '2026-12-15', 'bbc.com')]);
    fireEvent.click(screen.getByRole('button', { name: 'Check again' }));
    await screen.findByText('Not enough evidence yet');
    expect(screen.queryByText(OLD_NEWS_LINE)).not.toBeInTheDocument();
    expect(screen.queryByText(ONE_SITE_AGREES_LINE)).not.toBeInTheDocument();
    expect(screen.queryByText(ONE_SITE_DISAGREES_LINE)).not.toBeInTheDocument();
  });
});
