import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

// Isolated browser verification. All API replies are synthetic external HTTP fixtures.
for (const width of [1280, 390]) {
  test(`automatic claim checking dashboard at ${width}px`, async ({ page, baseURL }, testInfo) => {
    if (!baseURL) throw new Error('Source dashboard check requires a base URL.');
    const appOrigin = new URL(baseURL).origin;
    await page.setViewportSize({ width, height: 900 });
    const articleUrl = 'https://example.org/riverford';
    const sourceUrl = 'https://www.hindustantimes.com/india-news/bridge-report';
    const otherUrl = sourceUrl + '-two';
    const claimText = 'Riverford bridge opened in 2024.';
    const claim = { id: 'b'.repeat(32), claim_text: claimText, original_sentence: claimText,
      previous_sentence: '', place_in_content: 0, sensitive_domain: 'safety',
      needs_review: false, review_reasons: [], proposal_spans: [] };
    const claims = [claim, ...Array.from({ length: width === 1280 ? 30 : 0 }, (_, i) => ({ ...claim,
      id: 'c'.repeat(28) + i.toString(16).padStart(4, '0'),
      claim_text: `Riverford published inspection report ${i + 1}.` }))];
    const contentId = 'a'.repeat(32);
    const metadata = { source_domain: 'hindustantimes.com', page_date: '2026-12-11',
      fetched_at: '2026-12-11T12:00:00Z', copy_group_id: 'G1', canonical_url: null };
    const oldQuote = 'The Riverford bridge was planned in 2023.';
    const unrelated = 'The council discussed a road project.';
    const first = { ...metadata, page_index: 0, requested_url: sourceUrl, final_url: sourceUrl, text: oldQuote };
    const second = { ...metadata, page_index: 1, requested_url: otherUrl, final_url: otherUrl, text: unrelated };
    const base = { status: 'ok', reason: null, content_id: contentId, claim, origin_status: 'known',
      review_warnings_acknowledged: false, copy_groups: [], excluded_pages: [], problems: [], discovery: null };
    const texts = ['The Riverford bridge opened in 2024.', 'The Riverford bridge opened in 2023.',
      'The bridge project has a long history, including planning meetings, council discussions, and engineering studies. This source also discusses earlier reports, possible effects on nearby roads, and remaining conditions. Readers should examine the full quote and the original reporting before drawing a conclusion about the exact claim. The article includes additional background about the town and the road network, with comments about earlier construction work and possible future changes. These background details provide context, but they do not replace checking the specific opening date against reliable reporting and official records.'];
    const calls: { path: string; body: Record<string, unknown> }[] = [];
    await page.route('**/*', async route => {
      const request = route.request(), url = new URL(request.url());
      if (url.origin === appOrigin) return route.continue();
      if (url.origin !== 'http://localhost:8000') return route.abort();
      const headers = { 'Access-Control-Allow-Origin': appOrigin,
        'Access-Control-Allow-Headers': 'content-type,idempotency-key', 'Access-Control-Allow-Methods': 'POST,OPTIONS' };
      if (request.method() === 'OPTIONS') return route.fulfill({ status: 204, headers });
      const input = request.postDataJSON();
      calls.push({ path: url.pathname, body: input });
      let body;
      if (url.pathname === '/api/content/extract') body = { status: 'ok', text: claimText, word_count: 5, final_url: articleUrl, message: 'Read.' };
      else if (url.pathname === '/api/claims/extract') body = { status: 'ok', content_id: contentId, claims, message: 'Saved.' };
      else if (url.pathname === '/api/evidence/retrieve') body = { ...base, outcome: 'passages_found', message: 'Found.', pages: [first, second],
        passages: [{ ...first, tag: '[E1]', start: 0, end: oldQuote.length }, { ...second, tag: '[E2]', start: 0, end: unrelated.length }] };
      else if (url.pathname === '/api/evidence/classify') {
        const chosen = input.url === otherUrl ? [unrelated] : texts;
        const capture = { ...metadata, page_index: 0, requested_url: input.url, final_url: input.url, text: '🧭 ' + chosen.join('\n') };
        let offset = 2;
        const passages = chosen.map((text, index) => {
          const start = offset; offset += Array.from(text).length + 1;
          return { ...capture, tag: `[E${index + 1}]`, text, start, end: offset - 1 };
        });
        body = { ...base, outcome: 'classified', message: 'Compared.', pages: [capture], passages,
          classifications: passages.map((passage, index) => ({ tag: passage.tag,
            stance: input.url === otherUrl ? 'says_nothing' : ['supports', 'opposes', 'supports_only_part'][index],
            quote: passage.text, quote_start: passage.start, quote_end: passage.end,
            detail_warnings: index === 2 ? ['context_details_omitted'] : [] })) };
      } else throw new Error(`Unexpected API: ${url.pathname}`);
      return route.fulfill({ status: 200, headers, contentType: 'application/json', body: JSON.stringify(body) });
    });
    await page.goto('/');
    await page.getByLabel('Article URL').fill(articleUrl);
    await page.getByRole('button', { name: 'Extract article and Claims' }).click();
    await page.getByRole('radio', { name: claimText, exact: true }).click();
    await expect(page.getByRole('heading', { name: 'Selected claim' })).toBeFocused();
    await expect(page.getByRole('radio')).toHaveCount(0);
    await expect(page.getByRole('heading', { name: 'Article and extracted text' })).toBeVisible();
    await expect(page.getByLabel('Article URL')).not.toBeVisible();
    await expect(page.getByLabel('Search provider')).not.toBeVisible();
    await expect(page.getByRole('article')).toHaveCount(1);
    await expect(page.getByText('This agrees with the claim.', { exact: true })).toBeVisible();
    await expect(page.getByText('This disagrees with the claim.', { exact: true })).toBeVisible();
    await expect(page.getByText('This agrees with only part of the claim.', { exact: true })).toBeVisible();
    await expect(page.getByText(oldQuote, { exact: true })).toHaveCount(0);
    const longQuote = page.locator('blockquote').filter({ hasText: texts[2] });
    const collapsedHeight = await longQuote.evaluate(element => element.getBoundingClientRect().height);
    await page.getByRole('button', { name: 'Show full quote' }).click();
    expect(await longQuote.evaluate(element => element.getBoundingClientRect().height)).toBeGreaterThan(collapsedHeight);
    await page.getByRole('button', { name: 'Show less' }).click();
    await expect(page.getByText('This doesn’t tell us whether the claim is right.', { exact: true })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Check again' })).toBeVisible();
    expect(calls).toHaveLength(5);
    await page.getByRole('button', { name: 'Change claim' }).click();
    await expect(page.getByRole('radio', { name: claimText, exact: true })).toBeFocused();
    await page.getByRole('button', { name: 'Back to sources' }).click();
    await expect(page.getByRole('heading', { name: 'Selected claim' })).toBeFocused();
    await expect(page.getByText('This agrees with the claim.', { exact: true })).toBeVisible();
    expect(calls).toHaveLength(5);
    expect(calls[3]).toEqual({ path: '/api/evidence/classify', body: { content_id: contentId, claim_id: claim.id, url: sourceUrl, origin_url: articleUrl } });
    expect(calls[4].body.url).toBe(otherUrl);
    await expect(page.getByRole('link', { name: 'Read source article' })).toHaveCount(2);
    await expect(page.getByRole('button', { name: 'Find sources' })).toHaveCount(0);
    await expect(page.getByRole('button', { name: 'Compare this source' })).toHaveCount(0);
    await expect(page.getByText(/AI comparisons may be wrong/)).toBeVisible();
    expect(await page.locator('a[href^="/report/"]').count()).toBe(0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    // Screenshot annotation only: every API above is a synthetic external fixture.
    await page.evaluate(() => {
      const notice = document.createElement('div');
      notice.textContent = 'Example data - layout preview';
      notice.style.cssText = 'background:#0b2942;color:white;padding:10px 16px;font:14px system-ui;text-align:center';
      document.body.prepend(notice);
    });
    await page.screenshot({ path: testInfo.outputPath(`dashboard-${width}.png`), fullPage: true });
  });
}
