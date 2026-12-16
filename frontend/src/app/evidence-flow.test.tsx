import '@testing-library/jest-dom/vitest';
import { render, screen, fireEvent, cleanup, act, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import CheckPage from './page';
import { CONTENT_KIND_LABEL, CONTENT_KIND_ORDER, LIVE_ARTICLE_LINK_HELP } from '@/lib/vocabulary';
import { hasEmoji, hasPercent } from '@/test/text-rules';
import { getContrastBetweenTokens } from '@/lib/contrast';

vi.mock('next/navigation', () => ({ useRouter: () => ({ push: vi.fn() }) }));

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
const saved = { status: 'ok', reason: null, message: 'Saved.', content_id: contentId,
  schema_version: 2, claims: [claim], skipped_statements: [] };
const quote = 'The Riverford bridge opened in 2024.';
const captured = { text: '🚀 ' + quote, page_index: 0, final_url: publisherUrl,
  requested_url: publisherUrl, canonical_url: null, source_domain: 'hindustantimes.com',
  page_date: null, fetched_at: '2026-12-02T11:40:03Z', copy_group_id: 'G1' };
const found = { status: 'ok', outcome: 'passages_found', reason: null, message: 'Passages found.',
  content_id: contentId, claim, review_warnings_acknowledged: true, origin_status: 'known',
  pages: [captured], passages: [{ ...captured, tag: '[E1]', text: quote, start: 2, end: 38 }],
  problems: [], excluded_pages: [], copy_groups: [{ id: 'G1', page_indexes: [0], basis: 'single_page', independence: 'not_established' }],
  discovery: { coverage_note: 'Bounded discovery can miss pages.', candidates: [{ url: publisherUrl }] } };

const requests: { url: string; init: RequestInit }[] = [];
let claimsReply: () => unknown;
let evidenceReply: () => unknown;
let evidenceStatus: number;

beforeEach(() => {
  vi.stubEnv('NEXT_PUBLIC_DATA_SOURCE', 'live');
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
      : input.endsWith('/api/evidence/retrieve') ? evidenceReply()
      : input.endsWith('/api/evidence/classify') ? { ...evidenceReply() as typeof found, outcome: 'no_usable_passages', pages: [], passages: [], classifications: [] }
      : (() => { throw new Error('Unexpected external HTTP request'); })();
    return new Response(JSON.stringify(data), { status: input.endsWith('/api/evidence/retrieve') ? evidenceStatus : 200, headers: { 'Content-Type': 'application/json' } });
  }));
});

it('does not present a contradictory HTTP failure body as successful passages', async () => {
  await extractAndChoose();
  evidenceStatus = 503;
  fireEvent.click(screen.getByLabelText('I understand these review notes and want to find sources.'));
  expect(await screen.findByRole('alert')).toHaveTextContent('unexpected response');
  expect(screen.queryByText(quote)).not.toBeInTheDocument();
  expect(requests).toHaveLength(3);
});
afterEach(() => { cleanup(); vi.useRealTimers(); vi.unstubAllGlobals(); vi.unstubAllEnvs(); vi.restoreAllMocks(); });

function startArticle() {
  render(<CheckPage />);
  fireEvent.change(screen.getByLabelText('Article URL'), { target: { value: articleUrl } });
  fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));
}
async function extractAndChoose() {
  startArticle();
  fireEvent.click(await screen.findByRole('radio', { name: claim.claim_text }));
}

it('takes an Article URL through saved Claims and one acknowledged evidence search without a fake report', async () => {
  await extractAndChoose();
  expect(screen.queryByRole('button', { name: 'Find sources' })).not.toBeInTheDocument();
  expect(requests).toHaveLength(2);
  fireEvent.click(screen.getByLabelText('I understand these review notes and want to find sources.'));
  expect(await screen.findByText(quote)).toBeInTheDocument();
  expect(screen.getByText('Publication date not supplied')).toBeInTheDocument();
  const link = screen.getByRole('link', { name: 'Read source article' });
  expect(link).toHaveAttribute('href', publisherUrl);
  expect(link).toHaveAttribute('rel', 'noopener noreferrer');
  expect(requests).toHaveLength(3);
  expect(JSON.parse(requests[0].init.body as string)).toEqual({ url: articleUrl });
  expect(JSON.parse(requests[1].init.body as string)).toEqual({ text: claim.claim_text });
  const key = new Headers(requests[1].init.headers).get('Idempotency-Key');
  expect(key).toMatch(/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i);
  expect(JSON.parse(requests[2].init.body as string)).toEqual({ content_id: contentId, claim_id: claim.id,
    provider: 'google_news', query_strategy: 'llm', acknowledge_review_warnings: true, origin_url: articleUrl });
  expect(screen.queryByText('Supported', { exact: true })).not.toBeInTheDocument();
  expect(document.querySelector('a[href^="/report/"]')).not.toBeInTheDocument();
});

it('retries an uncertain Claim save with the identical key/text and a new intended extraction gets a new key', async () => {
  let fail = true;
  claimsReply = () => { if (fail) { fail = false; throw new TypeError('connection lost'); } return structuredClone(saved); };
  startArticle();
  fireEvent.click(await screen.findByRole('button', { name: 'Retry Claims' }));
  await screen.findByRole('radio', { name: claim.claim_text });
  expect(requests).toHaveLength(3);
  expect(requests[1].url).toBe(requests[2].url);
  expect(requests[1].init.body).toBe(requests[2].init.body);
  const key = new Headers(requests[1].init.headers).get('Idempotency-Key');
  expect(new Headers(requests[2].init.headers).get('Idempotency-Key')).toBe(key);
  fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));
  await screen.findByRole('radio', { name: claim.claim_text });
  expect(requests).toHaveLength(5);
  expect(new Headers(requests[4].init.headers).get('Idempotency-Key')).not.toBe(key);
});

it.each([1, 2])('allows a safety-tagged warning-free Claim without acknowledgement in schema %s', async version => {
  const ordinary = { ...claim, needs_review: false, review_reasons: [], proposal_spans: version === 1 ? undefined : claim.proposal_spans };
  claimsReply = () => ({ ...saved, schema_version: version, claims: [ordinary] });
  evidenceReply = () => ({ ...found, claim: ordinary, review_warnings_acknowledged: false });
  await extractAndChoose();
  expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
  await screen.findByRole('button', { name: 'Check again' });
  expect(requests).toHaveLength(4);
  expect(JSON.parse(requests[2].init.body as string).acknowledge_review_warnings).toBe(false);
});

it('resets acknowledgement on another flagged Claim and never searches it before acknowledgement or on option changes', async () => {
  const second = { ...claim, id: 'c'.repeat(32), claim_text: 'The council approved the bridge.', original_sentence: 'The council approved the bridge.', previous_sentence: claim.claim_text };
  claimsReply = () => ({ ...saved, claims: [claim, second] });
  await extractAndChoose();
  fireEvent.click(screen.getByRole('checkbox'));
  await screen.findByRole('button', { name: 'Check again' });
  fireEvent.click(screen.getByRole('button', { name: 'Change claim' }));
  fireEvent.click(screen.getByRole('radio', { name: second.claim_text }));
  expect(screen.getByRole('checkbox')).not.toBeChecked();
  expect(screen.queryByRole('button', { name: 'Check again' })).not.toBeInTheDocument();
  fireEvent.click(screen.getByText('Advanced options'));
  fireEvent.change(screen.getByLabelText('Search provider'), { target: { value: 'newsapi' } });
  fireEvent.change(screen.getByLabelText('Query method'), { target: { value: 'deterministic' } });
  expect(requests).toHaveLength(3);
  fireEvent.click(screen.getByText('Read the claim in context'));
  expect(screen.getByText('Preceding context')).toBeVisible();
});

it.each(['empty', 'partial', 'failure'])('shows %s retrieval distinctly without a retry or fallback', async mode => {
  evidenceReply = () => mode === 'partial' ? { ...found, outcome: 'partial', problems: [{ url: null, reason: 'timeout', message: 'A second page timed out.' }] }
    : { ...found, status: mode === 'failure' ? 'could_not_finish' : 'ok', outcome: mode === 'failure' ? null : 'no_usable_passages',
        reason: mode === 'failure' ? 'provider_unavailable' : null, pages: [], passages: [] };
  evidenceStatus = mode === 'failure' ? 503 : 200;
  await extractAndChoose();
  fireEvent.click(screen.getByRole('checkbox'));
  const heading = mode === 'partial' ? 'Some sources found; search incomplete' : mode === 'empty' ? 'No usable evidence found' : 'Search could not finish';
  expect(await screen.findByText(heading)).toBeInTheDocument();
  if (mode === 'partial') { expect(screen.getByText(quote)).toBeInTheDocument(); expect(screen.getByText('A second page timed out.')).toBeInTheDocument(); }
  else expect(screen.queryByText(quote)).not.toBeInTheDocument();
  expect(requests).toHaveLength(3);
});

it.each(['offset', 'unsafe_link', 'claim', 'content', 'warnings'])('rejects mismatched %s in the returned passages', async fault => {
  evidenceReply = () => {
    const result = structuredClone(found);
    if (fault === 'offset') result.passages[0].start = 3;
    if (fault === 'unsafe_link') result.pages[0].final_url = result.passages[0].final_url = 'javascript:alert(1)';
    if (fault === 'claim') result.claim.id = 'd'.repeat(32);
    if (fault === 'content') result.content_id = 'e'.repeat(32);
    if (fault === 'warnings') { result.claim.needs_review = false; result.claim.review_reasons = []; }
    return result;
  };
  await extractAndChoose();
  fireEvent.click(screen.getByRole('checkbox'));
  expect(await screen.findByRole('alert')).toHaveTextContent('unexpected response');
  expect(screen.queryByText(quote)).not.toBeInTheDocument();
  expect(requests).toHaveLength(3);
});

it('keeps unsaved extraction from becoming searchable', async () => {
  claimsReply = () => ({ ...saved, content_id: null });
  startArticle();
  expect(await screen.findByRole('alert')).toHaveTextContent('Claims were not saved');
  expect(screen.queryByRole('radio', { name: claim.claim_text })).not.toBeInTheDocument();
  expect(requests).toHaveLength(2);
});

it('shows no checkable Claims without a report or an evidence call', async () => {
  claimsReply = () => ({ ...saved, claims: [] });
  startArticle();
  expect(await screen.findByText('No checkable Claims were found. Try another article.')).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Check again' })).not.toBeInTheDocument();
  expect(requests).toHaveLength(2);
});

it('clears old Claims and passages when the Article URL changes', async () => {
  await extractAndChoose();
  fireEvent.click(screen.getByRole('checkbox'));
  await screen.findByText(quote);
  fireEvent.click(screen.getByText('Article and extracted text'));
  fireEvent.change(screen.getByLabelText('Article URL'), { target: { value: 'https://apnews.com/article/another' } });
  expect(screen.queryByText(quote)).not.toBeInTheDocument();
  expect(screen.queryByRole('radio', { name: claim.claim_text })).not.toBeInTheDocument();
  expect(requests).toHaveLength(3);
});

it('bounds a stalled request and leaves retry explicit', async () => {
  await extractAndChoose();
  vi.useFakeTimers();
  vi.mocked(fetch).mockImplementationOnce((input, init) => {
    requests.push({ url: String(input), init: init! });
    return new Promise((_, reject) => init?.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError'))));
  });
  fireEvent.click(screen.getByRole('checkbox'));
  expect(screen.getByLabelText('Article URL')).toBeDisabled();
  await act(async () => { await vi.advanceTimersByTimeAsync(70_000); });
  expect(screen.getByRole('alert')).toHaveTextContent('took too long');
  expect(screen.getByRole('button', { name: 'Check again' })).toBeEnabled();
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
  expect(screen.getByRole('radio', { name: claim.claim_text })).toBeInTheDocument();
  expect(requests).toHaveLength(3);
  expect(requests[2].init.body).toBe(requests[1].init.body);
  expect(new Headers(requests[2].init.headers).get('Idempotency-Key')).toBe(new Headers(requests[1].init.headers).get('Idempotency-Key'));
});

it('renders the Sample-style top block with Article link open and three Locked Kinds', () => {
  render(<CheckPage />);
  expect(screen.getByRole('heading', { level: 1, name: 'What do the sources say?' })).toBeInTheDocument();
  expect(screen.getByText('Choose one claim. We will find sources and check what they say about it.')).toBeInTheDocument();
  expect(screen.getByText('What are you checking?')).toBeInTheDocument();

  const radios = screen.getAllByRole('radio');
  expect(radios).toHaveLength(4);
  CONTENT_KIND_ORDER.forEach((kind, index) => {
    expect(radios[index]).toHaveAttribute('value', kind);
    if (kind === 'article_link') {
      expect(radios[index]).toBeChecked();
      expect(radios[index]).not.toHaveAttribute('aria-disabled', 'true');
    } else {
      expect(radios[index]).not.toBeChecked();
      expect(radios[index]).toHaveAttribute('aria-disabled', 'true');
    }
  });
});

it('shows exactly four "Coming soon" labels for the three Locked Kinds and locked switch', () => {
  render(<CheckPage />);
  expect(screen.getAllByText('Coming soon', { exact: true })).toHaveLength(4);
});

it('ignores clicks on Locked Kinds and their labels without calling fetch or changing input', () => {
  render(<CheckPage />);
  const urlInput = screen.getByLabelText('Article URL') as HTMLInputElement;
  fireEvent.change(urlInput, { target: { value: articleUrl } });

  for (const kind of ['claim_or_text', 'social_post', 'headline'] as const) {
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

it('shows live help and footer copy with no percent sign or emoji in the top block', () => {
  const { container } = render(<CheckPage />);
  expect(document.getElementById('evidence-article-help')).toHaveTextContent(LIVE_ARTICLE_LINK_HELP);
  expect(screen.getByText('Only approved Sources can supply Evidence.')).toBeInTheDocument();
  const mesh = container.querySelector('.mesh');
  const topText = mesh?.textContent ?? '';
  expect(hasPercent(topText)).toBe(false);
  expect(hasEmoji(topText)).toBe(false);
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

it('accepts a new note-only Claim without an acknowledgement checkbox and sends acknowledge_review_warnings false', async () => {
  const noteOnly = { ...claim, needs_review: false, review_reasons: ['unsupported_normalisation'] };
  claimsReply = () => ({ ...saved, claims: [noteOnly] });
  evidenceReply = () => ({ ...found, claim: noteOnly, review_warnings_acknowledged: false });

  startArticle();
  const radio = await screen.findByRole('radio', { name: noteOnly.claim_text });
  expect(radio).toBeInTheDocument();
  fireEvent.click(radio);

  expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
  await screen.findByRole('button', { name: 'Check again' });
  expect(JSON.parse(requests[2].init.body as string).acknowledge_review_warnings).toBe(false);
});

it('accepts a legacy note-only Claim with needs_review true and shows the acknowledgement checkbox', async () => {
  const legacyNoteOnly = { ...claim, needs_review: true, review_reasons: ['unsupported_normalisation'] };
  claimsReply = () => ({ ...saved, claims: [legacyNoteOnly] });
  evidenceReply = () => ({ ...found, claim: legacyNoteOnly, review_warnings_acknowledged: true });

  await extractAndChoose();

  expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  const checkbox = screen.getByLabelText('I understand these review notes and want to find sources.');
  expect(checkbox).toBeInTheDocument();
  expect(checkbox).not.toBeChecked();
  fireEvent.click(checkbox);
  expect(await screen.findByText(quote)).toBeInTheDocument();
  expect(JSON.parse(requests[2].init.body as string).acknowledge_review_warnings).toBe(true);
});

it.each([
  { label: 'blocking reason with needs_review false', needs_review: false, review_reasons: ['unresolved_reference'] },
  { label: 'empty reasons with needs_review true', needs_review: true, review_reasons: [] as string[] },
])('rejects invalid review flag combination ($label)', async ({ needs_review, review_reasons }) => {
  const invalidClaim = { ...claim, needs_review, review_reasons };
  claimsReply = () => ({ ...saved, claims: [invalidClaim] });

  startArticle();

  expect(await screen.findByRole('alert')).toHaveTextContent('unexpected response');
  expect(screen.queryByRole('radio', { name: invalidClaim.claim_text })).not.toBeInTheDocument();
  expect(requests).toHaveLength(2);
});
