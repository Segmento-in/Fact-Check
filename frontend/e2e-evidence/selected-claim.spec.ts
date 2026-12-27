import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

// External HTTP fixtures only; no extraction quota or actual database writes.
for (const width of [1280, 360]) {
  test(`selected Claim evidence check and keyboard walk-through at ${width}px`, async ({ page }, testInfo) => {
    await page.setViewportSize({ width, height: 900 });
    const articleUrl = 'https://example.org/riverford-report';
    const publisherUrl = 'https://www.hindustantimes.com/india-news/bridge-report';
    const claimText = 'Riverford bridge opened in 2024.';
    const quote = 'The Riverford bridge opened in 2024.';
    const claim = {
      id: 'b'.repeat(32),
      claim_text: claimText,
      original_sentence: claimText,
      previous_sentence: '',
      place_in_content: 0,
      sensitive_domain: 'safety',
      search_queries: [
        'Riverford bridge opened 2024',
        'Riverford bridge opening date',
        'Riverford bridge opened fact check',
      ],
    };
    const claims = [
      claim,
      ...Array.from({ length: width === 1280 ? 10 : 0 }, (_, index) => ({
        ...claim,
        id: 'c'.repeat(28) + index.toString(16).padStart(4, '0'),
        claim_text: `Riverford published inspection report ${index + 1}.`,
        original_sentence: `Riverford published inspection report ${index + 1}.`,
      })),
    ];
    const articleText = claims.map(item => item.claim_text).join(' ');
    const contentId = 'a'.repeat(32);
    const calls: { path: string; body: Record<string, unknown>; key?: string }[] = [];

    await page.route('**/*', async route => {
      const request = route.request();
      const url = new URL(request.url());
      if (url.origin === 'http://localhost:3001') return route.continue();
      if (url.origin !== 'http://localhost:8000') return route.abort();
      const headers = {
        'Access-Control-Allow-Origin': 'http://localhost:3001',
        'Access-Control-Allow-Headers': 'content-type,idempotency-key',
        'Access-Control-Allow-Methods': 'POST,OPTIONS',
      };
      if (request.method() === 'OPTIONS') return route.fulfill({ status: 204, headers });
      calls.push({ path: url.pathname, body: request.postDataJSON(), key: request.headers()['idempotency-key'] });

      let body;
      if (url.pathname === '/api/content/extract') {
        body = {
          status: 'ok',
          message: 'Extracted.',
          text: articleText,
          word_count: articleText.split(' ').length,
          final_url: articleUrl,
        };
      } else if (url.pathname === '/api/claims/extract') {
        body = {
          status: 'ok',
          message: 'Saved.',
          reason: null,
          content_id: contentId,
          schema_version: 3,
          claims,
          skipped_statements: [],
          removed_claims_count: 1,
          removed_claims_by_reason: { source_sentence_not_found: 1 },
        };
      } else if (url.pathname === '/api/evidence/check') {
        body = {
          status: 'ok',
          schema_version: 1,
          outcome: 'checked',
          message: 'Evidence found and compared.',
          claim_id: claim.id,
          verdict: 'supported',
          confidence: 'fairly_sure',
          proofs: [
            {
              tag: 'E1',
              stance: 'supports',
              quote,
              url: publisherUrl,
              host: 'hindustantimes.com',
              site_name: 'Hindustan Times',
              title: 'Bridge opens',
              published_date: '2026-11-30',
              fetched_at: '2026-12-17T09:41:07Z',
              provider: 'tavily',
              preferred: true,
              copy_group_id: 'G1',
            },
          ],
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
      } else {
        throw new Error(`Unexpected API path: ${url.pathname}`);
      }
      return route.fulfill({ status: 200, contentType: 'application/json', headers, body: JSON.stringify(body) });
    });

    await page.goto('/');
    const urlInput = page.getByLabel('Article URL');
    await urlInput.focus();
    await urlInput.fill(articleUrl);
    await page.getByRole('button', { name: 'Extract article and Claims' }).press('Enter');

    await expect(page.getByText('1 Claim removed')).toBeVisible();
    await expect(page.getByRole('checkbox')).toHaveCount(0);

    const firstClaim = page.getByRole('button', { name: claimText });
    await firstClaim.focus();
    await firstClaim.press('ArrowDown');
    await firstClaim.press('ArrowRight');
    await expect(page.getByRole('region', { name: 'Selected claim' })).toHaveCount(0);
    await firstClaim.press('Enter');

    await expect(page.getByRole('region', { name: 'Selected claim' }).getByRole('heading', { level: 2, name: claimText })).toBeFocused();
    await expect(page.getByText('Verified with evidence')).toBeVisible();
    await expect(page.getByText('Fairly sure')).toBeVisible();
    await expect(page.getByText(quote, { exact: true })).toBeVisible();
    await expect(page.getByRole('link', { name: 'Read source article' })).toHaveAttribute('href', publisherUrl);

    // Keyboard walk-through of result actions
    const checkAgainBtn = page.getByRole('button', { name: 'Check again' });
    const changeClaimBtn = page.getByRole('button', { name: 'Change claim' });
    await checkAgainBtn.focus();
    await expect(checkAgainBtn).toBeFocused();
    await page.keyboard.press('Tab');
    await expect(changeClaimBtn).toBeFocused();

    expect(calls).toHaveLength(3);
    expect(calls[1].key).toMatch(/^[0-9a-f-]{36}$/i);
    expect(calls[2].body).toEqual({
      content_id: contentId,
      claim_id: claim.id,
      origin_url: articleUrl,
    });
    expect(await page.locator('a[href^="/report/"]').count()).toBe(0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    expect(
      (await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()).violations
    ).toEqual([]);
    await page.screenshot({ path: testInfo.outputPath(`evidence-${width}.png`), fullPage: true });
  });
}
