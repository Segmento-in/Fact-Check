import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

// External HTTP fixtures only; no extraction quota or actual database writes.
for (const width of [1280, 390]) {
  test(`selected Claim source finding at ${width}px`, async ({ page }, testInfo) => {
    await page.setViewportSize({ width, height: 900 });
    const articleUrl = 'https://example.org/riverford-report';
    const publisherUrl = 'https://www.hindustantimes.com/india-news/bridge-report';
    const claimText = 'Riverford bridge opened in 2024.';
    const quote = 'The Riverford bridge opened in 2024.';
    const claim = { id: 'b'.repeat(32), claim_text: claimText, original_sentence: claimText,
      previous_sentence: '', place_in_content: 0, sensitive_domain: 'safety',
      needs_review: true, review_reasons: ['unclassified_text'], proposal_spans: [] };
    const claims = [claim, ...Array.from({ length: width === 1280 ? 30 : 0 }, (_, index) => ({ ...claim,
      id: 'c'.repeat(28) + index.toString(16).padStart(4, '0'),
      claim_text: `Riverford published inspection report ${index + 1}.`,
      original_sentence: `Riverford published inspection report ${index + 1}.` }))];
    const articleText = claims.map(item => item.claim_text).join(' ');
    const contentId = 'a'.repeat(32);
    const pageData = { page_index: 0, text: quote, final_url: publisherUrl, page_date: '2026-11-30',
      source_domain: 'hindustantimes.com', fetched_at: '2026-12-02T11:40:03Z', copy_group_id: 'G1' };
    const calls: { path: string; body: Record<string, unknown>; key?: string }[] = [];
    await page.route('**/*', async route => {
      const request = route.request(), url = new URL(request.url());
      if (url.origin === 'http://localhost:3001') return route.continue();
      if (url.origin !== 'http://localhost:8000') return route.abort();
      const headers = { 'Access-Control-Allow-Origin': 'http://localhost:3001',
        'Access-Control-Allow-Headers': 'content-type,idempotency-key', 'Access-Control-Allow-Methods': 'POST,OPTIONS' };
      if (request.method() === 'OPTIONS') return route.fulfill({ status: 204, headers });
      calls.push({ path: url.pathname, body: request.postDataJSON(), key: request.headers()['idempotency-key'] });
      let body;
      if (url.pathname === '/api/content/extract') body = { status: 'ok', message: 'Extracted.', text: articleText, word_count: articleText.split(' ').length, final_url: articleUrl };
      else if (url.pathname === '/api/claims/extract') body = { status: 'ok', message: 'Saved.', reason: null, content_id: contentId, schema_version: 2, claims, skipped_statements: [] };
      else if (url.pathname === '/api/evidence/retrieve') body = { status: 'ok', outcome: 'passages_found', reason: null,
        message: 'Passages found.', content_id: contentId, claim, review_warnings_acknowledged: true,
        pages: [pageData], passages: [{ ...pageData, tag: '[E1]', start: 0, end: 36 }],
        problems: [], excluded_pages: [], discovery: null };
      else throw new Error(`Unexpected API path: ${url.pathname}`);
      return route.fulfill({ status: 200, contentType: 'application/json', headers, body: JSON.stringify(body) });
    });
    await page.goto('/');
    await page.getByLabel('Article URL').fill(articleUrl);
    await page.getByRole('button', { name: 'Extract article and Claims' }).click();
    await page.getByRole('radio', { name: claimText }).check();
    await expect(page.getByRole('button', { name: 'Find sources' })).toBeDisabled();
    expect(calls).toHaveLength(2);
    if (width === 1280) await expect(page.getByRole('checkbox')).toBeInViewport();
    await page.getByRole('checkbox').check();
    await page.getByRole('button', { name: 'Find sources' }).click();
    await expect(page.getByText(quote, { exact: true })).toBeVisible();
    await expect(page.getByRole('link', { name: 'Read source article' })).toHaveAttribute('href', publisherUrl);
    expect(calls).toHaveLength(3);
    expect(calls[1].key).toMatch(/^[0-9a-f-]{36}$/i);
    expect(calls[2].body).toEqual({ content_id: contentId, claim_id: claim.id, provider: 'google_news',
      query_strategy: 'llm', acknowledge_review_warnings: true, origin_url: articleUrl });
    expect(await page.locator('a[href^="/report/"]').count()).toBe(0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    await page.screenshot({ path: testInfo.outputPath(`evidence-${width}.png`), fullPage: true });
  });
}
