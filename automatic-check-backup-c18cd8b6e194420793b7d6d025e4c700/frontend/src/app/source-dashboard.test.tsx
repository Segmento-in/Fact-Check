import '@testing-library/jest-dom/vitest';
import { render, screen, fireEvent, cleanup, within, act } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import CheckPage from './page';

vi.mock('next/navigation', () => ({ useRouter: () => ({ push: vi.fn() }) }));

// External HTTP fixtures only. Never seeded into product Evidence or storage.
const articleUrl = 'https://timesofindia.indiatimes.com/city/riverford/original';
const publisherUrl = 'https://www.hindustantimes.com/india-news/bridge-report';
const contentId = 'a'.repeat(32);
const claim = { id: 'b'.repeat(32), claim_text: 'Riverford bridge opened in 2024.',
  original_sentence: 'Riverford bridge opened in 2024.', previous_sentence: '',
  place_in_content: 0, sensitive_domain: 'safety', needs_review: false,
  review_reasons: [] as string[], proposal_spans: [] };
const oldQuote = 'The Riverford bridge was planned in 2023.';
const freshQuote = 'The Riverford bridge opened in 2024.';
const page = { page_index: 0, requested_url: publisherUrl, final_url: publisherUrl,
  canonical_url: null, source_domain: 'hindustantimes.com', page_date: '2026-12-11',
  fetched_at: '2026-12-11T12:00:00Z', copy_group_id: 'G1', text: oldQuote };
const found = { status: 'ok', outcome: 'passages_found', reason: null, message: 'Found.',
  content_id: contentId, claim, origin_status: 'known', review_warnings_acknowledged: false,
  pages: [page], passages: [{ ...page, tag: '[E1]', start: 0, end: 41 }],
  copy_groups: [], excluded_pages: [], problems: [], discovery: null };
const classified = { ...found, outcome: 'classified', pages: [{ ...page, text: '🧭 ' + freshQuote }],
  passages: [{ ...page, text: freshQuote, tag: '[E1]', start: 2, end: 38 }],
  classifications: [{ tag: '[E1]', stance: 'supports', quote: freshQuote,
    quote_start: 2, quote_end: 38, detail_warnings: [] as string[] }],
  classification_limit: 'Pilot labels only.' };
const calls: { path: string; body: Record<string, unknown> }[] = [];
let reply: () => unknown;
let claimsReply: () => unknown;
let retrievalReply: () => unknown;
let status: number;

beforeEach(() => {
  vi.stubEnv('NEXT_PUBLIC_DATA_SOURCE', 'live');
  vi.stubEnv('NEXT_PUBLIC_API_BASE_URL', 'http://localhost:8000');
  calls.length = 0;
  reply = () => structuredClone(classified);
  claimsReply = () => ({ status: 'ok', content_id: contentId, claims: [claim], message: 'Saved.' });
  retrievalReply = () => structuredClone(found);
  status = 200;
  vi.stubGlobal('fetch', vi.fn(async (url: string, init: RequestInit) => {
    const path = new URL(url).pathname;
    calls.push({ path, body: JSON.parse(init.body as string) });
    const body = path === '/api/content/extract'
      ? { status: 'ok', text: claim.claim_text, word_count: 5, final_url: articleUrl, message: 'Read.' }
      : path === '/api/claims/extract'
      ? claimsReply()
      : path === '/api/evidence/retrieve' ? retrievalReply()
      : path === '/api/evidence/classify' ? reply()
      : (() => { throw new Error('Unexpected external HTTP request'); })();
    return new Response(JSON.stringify(body), { status: path === '/api/evidence/classify' ? status : 200 });
  }));
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.unstubAllEnvs(); vi.restoreAllMocks(); });

async function findSources() {
  render(<CheckPage />);
  fireEvent.change(screen.getByLabelText('Article URL'), { target: { value: articleUrl } });
  fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));
  fireEvent.click(await screen.findByRole('radio', { name: claim.claim_text }));
  fireEvent.click(screen.getByRole('button', { name: 'Find sources' }));
  await screen.findByText(oldQuote);
}

it('focuses one selected Claim and preserves its comparison when returning from the chooser', async () => {
  await findSources();
  const selected = screen.getByRole('region', { name: 'Selected claim' });
  expect(within(selected).getAllByText(claim.claim_text)[0]).toBeVisible();
  expect(screen.queryByRole('radio')).not.toBeInTheDocument();
  expect(screen.getByText('Article and extracted text').closest('details')).not.toHaveAttribute('open');
  fireEvent.click(screen.getByRole('button', { name: 'Compare this source' }));
  await screen.findByText('This agrees with the claim.');
  fireEvent.click(screen.getByRole('button', { name: 'Change claim' }));
  expect(screen.getByRole('radio', { name: claim.claim_text })).toBeChecked();
  expect(screen.getByRole('radio', { name: claim.claim_text })).toHaveFocus();
  fireEvent.click(screen.getByRole('button', { name: 'Back to sources' }));
  expect(screen.getByText('This agrees with the claim.')).toBeInTheDocument();
  expect(screen.getByRole('heading', { name: 'Selected claim' })).toHaveFocus();
  expect(calls).toHaveLength(4);
});

it('compares one source explicitly and labels its fresh quote rather than an earlier passage', async () => {
  await findSources();
  expect(calls).toHaveLength(3);
  expect(screen.queryByText('This agrees with the claim.')).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Compare this source' }));
  expect(await screen.findByText('This agrees with the claim.')).toBeInTheDocument();
  expect(screen.getByText(freshQuote)).toBeInTheDocument();
  expect(screen.queryByText(oldQuote)).not.toBeInTheDocument();
  expect(screen.getByText(/AI comparisons may be wrong/)).toBeInTheDocument();
  expect(calls).toEqual([
    { path: '/api/content/extract', body: { url: articleUrl } },
    { path: '/api/claims/extract', body: { text: claim.claim_text } },
    { path: '/api/evidence/retrieve', body: { content_id: contentId, claim_id: claim.id,
      provider: 'google_news', query_strategy: 'llm', acknowledge_review_warnings: false, origin_url: articleUrl } },
    { path: '/api/evidence/classify', body: { content_id: contentId, claim_id: claim.id, url: publisherUrl, origin_url: articleUrl } },
  ]);
  expect(within(screen.getByRole('article')).getByRole('link', { name: 'Read source article' })).toHaveAttribute('href', publisherUrl);
  expect(document.querySelector('a[href^="/report/"]')).toBeNull();
});

it('keeps the selected Claim stable until an in-flight comparison finishes', async () => {
  await findSources();
  let finish!: (response: Response) => void;
  vi.mocked(fetch).mockImplementationOnce(async (url, init) => {
    calls.push({ path: new URL(String(url)).pathname, body: JSON.parse(init!.body as string) });
    return new Promise<Response>(resolve => { finish = resolve; });
  });
  fireEvent.click(screen.getByRole('button', { name: 'Compare this source' }));
  expect(screen.getByRole('button', { name: 'Change claim' })).toBeDisabled();
  expect(screen.getByRole('button', { name: 'Find sources' })).toBeDisabled();
  fireEvent.click(screen.getByRole('button', { name: 'Change claim' }));
  expect(screen.queryByRole('radio')).not.toBeInTheDocument();
  await act(async () => { finish(new Response(JSON.stringify(classified), { status: 200 })); });
  expect(await screen.findByText('This agrees with the claim.')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Change claim' })).toBeEnabled();
  expect(calls).toHaveLength(4);
});

it('keeps search settings available behind an optional disclosure', async () => {
  await findSources();
  const options = screen.getByText('Search options').closest('details');
  expect(options).not.toBeNull();
  expect(options).not.toHaveAttribute('open');
  fireEvent.click(screen.getByText('Search options'));
  fireEvent.change(screen.getByLabelText('Search provider'), { target: { value: 'newsapi' } });
  expect(calls).toHaveLength(3);
});

it('lets the reader expand a long exact quote without changing its words', async () => {
  const longQuote = 'This long source passage explains the history of the Riverford bridge, the planning meetings, the construction dates, and the different statements made by the council. It also describes earlier reports and includes extra context so that readers can understand the limits of this comparison before deciding what to believe.';
  reply = () => ({ ...classified, pages: [{ ...page, text: longQuote }],
    passages: [{ ...page, text: longQuote, tag: '[E1]', start: 0, end: 322 }],
    classifications: [{ tag: '[E1]', stance: 'says_nothing', quote: longQuote, quote_start: 0, quote_end: 322, detail_warnings: [] }] });
  await findSources();
  fireEvent.click(screen.getByRole('button', { name: 'Compare this source' }));
  expect(await screen.findByText(longQuote)).toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Show full quote' }));
  expect(screen.getByRole('button', { name: 'Show less' })).toBeInTheDocument();
  expect(screen.getByText(longQuote)).toBeInTheDocument();
});

it('uses the fresh publisher identity after a capture redirects to another approved publisher', async () => {
  const redirected = 'https://timesofindia.indiatimes.com/city/riverford/source-report';
  reply = () => ({ ...classified,
    pages: [{ ...classified.pages[0], final_url: redirected, source_domain: 'timesofindia.indiatimes.com' }],
    passages: [{ ...classified.passages[0], final_url: redirected, source_domain: 'timesofindia.indiatimes.com' }] });
  await findSources();
  fireEvent.click(screen.getByRole('button', { name: 'Compare this source' }));
  await screen.findByText('This agrees with the claim.');
  expect(screen.getByRole('heading', { name: 'The Times of India' })).toBeInTheDocument();
  expect(screen.queryByRole('heading', { name: 'Hindustan Times' })).not.toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Read source article' })).toHaveAttribute('href', redirected);
});

it.each([
  ['supports', 'This agrees with the claim.'],
  ['opposes', 'This disagrees with the claim.'],
  ['supports_only_part', 'This agrees with only part of the claim.'],
  ['says_nothing', 'This doesn’t tell us whether the claim is right.'],
])('shows the agreed everyday wording for %s without a Claim verdict', async (stance, wording) => {
  reply = () => ({ ...classified, classifications: [{ ...classified.classifications[0], stance }] });
  await findSources();
  fireEvent.click(screen.getByRole('button', { name: 'Compare this source' }));
  expect(await screen.findByText(wording)).toBeInTheDocument();
  expect(screen.getByText(freshQuote)).toBeInTheDocument();
  expect(calls).toHaveLength(4);
  expect(screen.queryByText(/very sure|fairly sure|final verdict/i)).not.toBeInTheDocument();
});

it.each(['quote', 'offset', 'stance', 'tag', 'claim', 'content', 'requested_url', 'unsafe_link', 'duplicate', 'missing', 'http', 'oversized'])('rejects an invalid %s comparison without labels or automatic retry', async fault => {
  reply = () => {
    const result = structuredClone(classified);
    if (fault === 'quote') result.classifications[0].quote = 'An invented quote.';
    if (fault === 'offset') result.classifications[0].quote_start = 3;
    if (fault === 'stance') result.classifications[0].stance = 'true';
    if (fault === 'tag') result.classifications[0].tag = '[E3]';
    if (fault === 'claim') result.claim = { ...claim, claim_text: 'A different saved claim.' };
    if (fault === 'content') result.content_id = 'c'.repeat(32);
    if (fault === 'requested_url') result.pages[0].requested_url = publisherUrl + '-other';
    if (fault === 'unsafe_link') result.pages[0].final_url = result.passages[0].final_url = 'javascript:alert(1)';
    if (fault === 'duplicate') result.classifications.push({ ...result.classifications[0] });
    if (fault === 'missing') result.classifications = [];
    if (fault === 'oversized') {
      const text = 'a'.repeat(1200) + '.';
      result.pages[0].text = text;
      result.passages[0] = { ...result.passages[0], text, start: 0, end: 1201 };
      result.classifications[0] = { ...result.classifications[0], quote: text, quote_start: 0, quote_end: 1201 };
    }
    return result;
  };
  if (fault === 'http') status = 503;
  await findSources();
  fireEvent.click(screen.getByRole('button', { name: 'Compare this source' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('unexpected response');
  expect(screen.getByText(oldQuote)).toBeInTheDocument();
  expect(screen.queryByText('This agrees with the claim.')).not.toBeInTheDocument();
  expect(calls).toHaveLength(4);
});

it.each(['failure', 'empty'])('keeps %s classification separate from a real unrelated label', async mode => {
  reply = () => ({ ...classified, status: mode === 'failure' ? 'could_not_finish' : 'ok',
    outcome: mode === 'failure' ? null : 'no_usable_passages', reason: mode === 'failure' ? 'judge_rate_limited' : null,
    classifications: [], passages: [], pages: [] });
  status = mode === 'failure' ? 503 : 200;
  await findSources();
  fireEvent.click(screen.getByRole('button', { name: 'Compare this source' }));
  expect(await screen.findByText(mode === 'failure'
    ? /comparison could not finish/ : /No useful quotes were found when this source was refreshed/)).toBeInTheDocument();
  expect(screen.getByText(oldQuote)).toBeInTheDocument();
  expect(screen.queryByText('This doesn’t tell us whether the claim is right.')).not.toBeInTheDocument();
  expect(calls).toHaveLength(4);
});

it('keeps a flagged Claim blocked from comparison after discovery acknowledgement', async () => {
  const flagged = { ...claim, needs_review: true, review_reasons: ['unclassified_text'] };
  claimsReply = () => ({ status: 'ok', content_id: contentId, claims: [flagged], message: 'Saved.' });
  retrievalReply = () => ({ ...found, claim: flagged, review_warnings_acknowledged: true });
  render(<CheckPage />);
  fireEvent.change(screen.getByLabelText('Article URL'), { target: { value: articleUrl } });
  fireEvent.click(screen.getByRole('button', { name: 'Extract article and Claims' }));
  fireEvent.click(await screen.findByRole('radio', { name: claim.claim_text }));
  fireEvent.click(screen.getByRole('checkbox'));
  fireEvent.click(screen.getByRole('button', { name: 'Find sources' }));
  await screen.findByText(oldQuote);
  expect(screen.getByRole('button', { name: 'Compare this source' })).toBeDisabled();
  expect(screen.getByText('Some source wording still needs review.')).toBeInTheDocument();
  expect(calls).toHaveLength(3);
});

it('clears a previous comparison when a different Claim is selected', async () => {
  const other = { ...claim, id: 'd'.repeat(32), claim_text: 'A second claim.' };
  claimsReply = () => ({ status: 'ok', content_id: contentId, claims: [claim, other], message: 'Saved.' });
  await findSources();
  fireEvent.click(screen.getByRole('button', { name: 'Compare this source' }));
  await screen.findByText('This agrees with the claim.');
  fireEvent.click(screen.getByRole('button', { name: 'Change claim' }));
  fireEvent.click(screen.getByRole('radio', { name: other.claim_text }));
  expect(screen.queryByText('This agrees with the claim.')).not.toBeInTheDocument();
  expect(screen.queryByText(freshQuote)).not.toBeInTheDocument();
  expect(calls).toHaveLength(4);
});

it('groups different pages from the same publisher without a combined publisher label', async () => {
  const otherQuote = 'The council shared a bridge update.';
  const other = { ...page, page_index: 1, requested_url: publisherUrl + '-two', final_url: publisherUrl + '-two', text: otherQuote };
  retrievalReply = () => ({ ...found, pages: [page, other],
    passages: [...found.passages, { ...other, tag: '[E2]', start: 0, end: 35 }] });
  await findSources();
  expect(screen.getAllByRole('article')).toHaveLength(1);
  expect(screen.getAllByRole('link', { name: 'Read source article' })).toHaveLength(2);
  expect(screen.getAllByRole('button', { name: 'Compare this source' })).toHaveLength(2);
  expect(screen.getAllByText('Not compared yet')).toHaveLength(2);
  expect(calls).toHaveLength(3);
});
