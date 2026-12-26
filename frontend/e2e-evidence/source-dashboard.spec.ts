import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

// Isolated browser verification. All API replies are synthetic external HTTP fixtures.
for (const width of [1280, 360]) {
  test(`live result view covers 4 verdicts, no_usable_evidence, could_not_finish, caching, and axe at ${width}px`, async ({
    page,
    baseURL,
  }, testInfo) => {
    if (!baseURL) throw new Error('Live result check requires a base URL.');
    const appOrigin = new URL(baseURL).origin;
    await page.setViewportSize({ width, height: 900 });

    const articleUrl = 'https://example.org/riverford';
    const contentId = 'a'.repeat(32);
    const claimIds = Array.from({ length: 6 }, (_, i) => String(i + 1).repeat(32));
    const claimTexts = [
      'Riverford bridge opened in 2024.',
      'Riverford closed the ferry service.',
      'Riverford spent 10 million on repairs.',
      'Riverford plans a second bridge.',
      'Riverford planted 500 trees nearby.',
      'Riverford held a public hearing.',
    ];
    const claims = claimTexts.map((text, index) => ({
      id: claimIds[index],
      claim_text: text,
      original_sentence: text,
      previous_sentence: '',
      place_in_content: index,
      sensitive_domain: index === 0 ? 'safety' : null,
      search_queries: [`Riverford claim ${index + 1}`],
    }));

    const longQuote =
      'The bridge project has a long history, including planning meetings, council discussions, and engineering studies. ' +
      'This source also discusses earlier reports, possible effects on nearby roads, and remaining conditions before opening. ' +
      'Readers should examine the full quote and original reporting before drawing a conclusion about the claim.';

    const baseNotes = {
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
    };

    const makeProof = (tag: string, stance: string, host: string, siteName: string, quote: string) => ({
      tag,
      stance,
      quote,
      url: `https://www.${host}/story/${tag.toLowerCase()}`,
      host,
      site_name: siteName,
      title: 'Story',
      published_date: '2026-12-10',
      fetched_at: '2026-12-17T09:41:07Z',
      provider: 'tavily',
      preferred: true,
      copy_group_id: `G${tag.slice(1)}`,
    });

    const calls: { path: string; body: Record<string, unknown> }[] = [];
    let failClaim6 = true;

    await page.route('**/*', async route => {
      const request = route.request();
      const url = new URL(request.url());
      if (url.origin === appOrigin) return route.continue();
      if (url.origin !== 'http://localhost:8000') return route.abort();

      const headers = {
        'Access-Control-Allow-Origin': appOrigin,
        'Access-Control-Allow-Headers': 'content-type,idempotency-key',
        'Access-Control-Allow-Methods': 'POST,OPTIONS',
      };
      if (request.method() === 'OPTIONS') return route.fulfill({ status: 204, headers });

      const input = request.postDataJSON() as Record<string, unknown>;
      calls.push({ path: url.pathname, body: input });

      if (url.pathname === '/api/content/extract') {
        return route.fulfill({
          status: 200,
          headers,
          contentType: 'application/json',
          body: JSON.stringify({
            status: 'ok',
            text: claimTexts.join(' '),
            word_count: 30,
            final_url: articleUrl,
            message: 'Read.',
          }),
        });
      }
      if (url.pathname === '/api/claims/extract') {
        return route.fulfill({
          status: 200,
          headers,
          contentType: 'application/json',
          body: JSON.stringify({
            status: 'ok',
            reason: null,
            schema_version: 3,
            message: 'Saved.',
            content_id: contentId,
            claims,
            skipped_statements: [],
            removed_claims_count: 0,
          }),
        });
      }
      if (url.pathname === '/api/evidence/check') {
        const cid = input.claim_id as string;
        if (cid === claimIds[5] && failClaim6) {
          failClaim6 = false;
          return route.fulfill({
            status: 503,
            headers,
            contentType: 'application/json',
            body: JSON.stringify({
              status: 'could_not_finish',
              reason: 'provider_rate_limited',
              message: 'Tavily quota reached.',
            }),
          });
        }

        let body;
        if (cid === claimIds[0]) {
          body = {
            status: 'ok',
            schema_version: 1,
            outcome: 'checked',
            message: 'Done.',
            claim_id: cid,
            verdict: 'supported',
            confidence: 'very_sure',
            proofs: [
              makeProof('E1', 'supports', 'bbc.com', 'BBC', 'Riverford bridge opened in May 2024.'),
              makeProof('E2', 'supports', 'apnews.com', 'Associated Press', 'The Riverford bridge is open.'),
            ],
            counts: {
              supports: 2,
              supports_only_part: 0,
              opposes: 0,
              says_nothing: 0,
              sites: { supports: 2, supports_only_part: 0, opposes: 0 },
            },
            passages_removed: 0,
            search_notes: { ...baseNotes, passages_judged: 2, social_skipped: 1, origin_excluded: 1 },
          };
        } else if (cid === claimIds[1]) {
          body = {
            status: 'ok',
            schema_version: 1,
            outcome: 'checked',
            message: 'Done.',
            claim_id: cid,
            verdict: 'refuted',
            confidence: 'fairly_sure',
            proofs: [makeProof('E1', 'opposes', 'bbc.com', 'BBC', 'The ferry continues to run daily.')],
            counts: {
              supports: 0,
              supports_only_part: 0,
              opposes: 1,
              says_nothing: 0,
              sites: { supports: 0, supports_only_part: 0, opposes: 1 },
            },
            passages_removed: 0,
            search_notes: baseNotes,
          };
        } else if (cid === claimIds[2]) {
          body = {
            status: 'ok',
            schema_version: 1,
            outcome: 'checked',
            message: 'Done.',
            claim_id: cid,
            verdict: 'mixed',
            confidence: 'not_very_sure',
            proofs: [makeProof('E1', 'supports_only_part', 'thehindu.com', 'The Hindu', longQuote)],
            counts: {
              supports: 0,
              supports_only_part: 1,
              opposes: 0,
              says_nothing: 0,
              sites: { supports: 0, supports_only_part: 1, opposes: 0 },
            },
            passages_removed: 1,
            search_notes: { ...baseNotes, passages_judged: 2 },
          };
        } else if (cid === claimIds[3]) {
          body = {
            status: 'ok',
            schema_version: 1,
            outcome: 'checked',
            message: 'Done.',
            claim_id: cid,
            verdict: 'not_enough_evidence',
            confidence: 'not_very_sure',
            proofs: [makeProof('E1', 'says_nothing', 'example.org', 'example.org', 'Council met in April.')],
            counts: {
              supports: 0,
              supports_only_part: 0,
              opposes: 0,
              says_nothing: 1,
              sites: { supports: 0, supports_only_part: 0, opposes: 0 },
            },
            passages_removed: 0,
            search_notes: baseNotes,
          };
        } else {
          body = {
            status: 'ok',
            schema_version: 1,
            outcome: 'no_usable_evidence',
            message: 'None found.',
            claim_id: cid,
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
            search_notes: { ...baseNotes, passages_judged: 0 },
          };
        }

        return route.fulfill({ status: 200, headers, contentType: 'application/json', body: JSON.stringify(body) });
      }
      throw new Error(`Unexpected API: ${url.pathname}`);
    });

    await page.goto('/');
    await page.getByLabel('Article URL').fill(articleUrl);
    await page.getByRole('button', { name: 'Extract article and Claims' }).click();

    // 1. Supported (Very sure) + notes + caching
    await page.getByRole('button', { name: claimTexts[0], exact: true }).click();
    await expect(page.getByText('Verified with evidence')).toBeVisible();
    await expect(page.getByText('Very sure')).toBeVisible();
    await expect(page.getByText('The original article was excluded from these results.')).toBeVisible();
    await expect(page.getByText('1 social-media post skipped.')).toBeVisible();
    await expect(page.getByText('None found')).toHaveCount(2);
    expect(
      (await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()).violations
    ).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);

    // 2. Refuted (Fairly sure)
    await page.getByRole('button', { name: 'Change claim' }).click();
    await page.getByRole('button', { name: claimTexts[1], exact: true }).click();
    await expect(page.getByText('Evidence says this is false')).toBeVisible();
    await expect(page.getByText('Fairly sure')).toBeVisible();

    // 3. Mixed (Not very sure) + Show full quote
    await page.getByRole('button', { name: 'Change claim' }).click();
    await page.getByRole('button', { name: claimTexts[2], exact: true }).click();
    await expect(page.getByText('Evidence shows only part of this is true')).toBeVisible();
    await expect(page.getByText('Not very sure')).toBeVisible();
    const expandBtn = page.getByRole('button', { name: 'Show full quote' });
    await expandBtn.focus();
    await expandBtn.press('Enter');
    await expect(page.getByRole('button', { name: 'Show less' })).toBeVisible();

    // 4. Not enough evidence yet (checked says_nothing)
    await page.getByRole('button', { name: 'Change claim' }).click();
    await page.getByRole('button', { name: claimTexts[3], exact: true }).click();
    await expect(page.getByText('Not enough evidence yet')).toBeVisible();
    await expect(page.getByText('1 passage says nothing about this claim.')).toBeVisible();

    // 5. no_usable_evidence
    await page.getByRole('button', { name: 'Change claim' }).click();
    await page.getByRole('button', { name: claimTexts[4], exact: true }).click();
    await expect(page.getByText('We could not find usable passages for this claim in this search.')).toBeVisible();
    expect(
      (await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()).violations
    ).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);

    // 6. could_not_finish + axe + keyboard Try again
    await page.getByRole('button', { name: 'Change claim' }).click();
    await page.getByRole('button', { name: claimTexts[5], exact: true }).click();
    const alert = page.getByRole('region', { name: 'Evidence for this claim' }).getByRole('alert');
    await expect(alert).toContainText('We could not finish this check');
    await expect(alert).toContainText('The search service is busy, or its free limit is used up. Try again later.');
    expect(await page.locator('[data-verdict]').count()).toBe(0);
    expect(
      (await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()).violations
    ).toEqual([]);
    const tryAgainBtn = page.getByRole('button', { name: 'Try again' });
    await tryAgainBtn.focus();
    await tryAgainBtn.press('Enter');
    await expect(page.getByText('Not enough evidence yet')).toBeVisible();

    // Returning to Claim 1 makes no new call (cached)
    const callsBeforeCachedSwitch = calls.length;
    await page.getByRole('button', { name: 'Change claim' }).click();
    await page.getByRole('button', { name: `${claimTexts[0]} Checked`, exact: true }).click();
    await expect(page.getByText('Verified with evidence')).toBeVisible();
    expect(calls).toHaveLength(callsBeforeCachedSwitch);

    await expect(page.getByLabel('Search provider')).toHaveCount(0);
    expect(await page.locator('a[href^="/report/"]').count()).toBe(0);
    await page.screenshot({ path: testInfo.outputPath(`dashboard-${width}.png`), fullPage: true });
  });
}
