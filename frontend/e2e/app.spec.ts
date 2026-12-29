import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { FEED_FIXTURE_ARTICLES, installBackendFake } from './fake-backend';

let verifyBackend: (() => void) | undefined;

test.afterEach(() => {
  const verify = verifyBackend;
  verifyBackend = undefined;
  verify?.();
});

test.describe('App E2E', () => {
  test('Journey: / submit URL -> extract claims -> check claim -> switch claim', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, { baseURL, allowEvidence: true });
    await page.goto('/');

    const input = page.locator('#evidence-article');
    await expect(input).toBeVisible();
    await input.fill('https://example.org/riverford-story');
    await page.getByRole('button', { name: 'Extract article and Claims' }).click();

    await expect(page.getByRole('heading', { name: 'Choose one claim' })).toBeVisible();
    const claim1 = page.getByRole('button', { name: 'Riverford bridge opened in 2024.' });
    const claim2 = page.getByRole('button', { name: 'Riverford ferry schedule remained unchanged.' });
    await expect(claim1).toBeVisible();
    await expect(claim2).toBeVisible();

    await claim1.click();
    await expect(claim1).toHaveAttribute('aria-current', 'true');
    await expect(page.getByText('Verified with evidence')).toBeVisible();
    await expect(page.getByText('Fairly sure')).toBeVisible();
    await expect(page.getByRole('link', { name: 'Read source article' })).toBeVisible();

    await page.getByRole('button', { name: 'Change claim' }).click();
    await expect(page.getByRole('heading', { name: 'Choose one claim' })).toBeVisible();

    await claim2.click();
    await expect(page.getByText('Evidence says this is false')).toBeVisible();
    await expect(page.getByText('Very sure')).toBeVisible();
  });

  test('Validation: empty click shows the message and stays on /', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, { baseURL });
    await page.goto('/');

    await expect(page.locator('#evidence-article')).toBeVisible();
    await page.getByRole('button', { name: 'Extract article and Claims' }).click();

    await expect(page.locator('main').getByRole('alert')).toHaveText('Paste a link first.');
    expect(page.url()).toMatch(/\/$/);
  });

  test('/?url= prefills Article URL once with zero backend calls and ignores javascript:', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, { baseURL });
    await page.goto('/?url=https%3A%2F%2Fexample.org%2Friverford-story');

    const input = page.locator('#evidence-article');
    await expect(input).toHaveValue('https://example.org/riverford-story');
    await input.fill('https://example.org/typed');
    await expect(input).toHaveValue('https://example.org/typed');

    await page.goto('/?url=javascript%3Aalert(1)');
    await expect(page.locator('#evidence-article')).toHaveValue('');
  });

  test('/feed: 8 cards and Refresh Feed reloads articles', async ({ page, baseURL }) => {
    let calls = 0;
    verifyBackend = await installBackendFake(page, {
      baseURL,
      allowCovers: true,
      onFeedArticles: () => {
        calls++;
        return FEED_FIXTURE_ARTICLES;
      },
    });

    await page.goto('/feed');
    await expect(page.locator('article')).toHaveCount(8);
    expect(calls).toBeGreaterThanOrEqual(1);
    const callsBeforeRefresh = calls;

    const refreshBtn = page.getByRole('button', { name: /Refresh Feed/i });
    await expect(refreshBtn).toBeVisible();
    await refreshBtn.click();

    await expect.poll(() => calls).toBe(callsBeforeRefresh + 1);
    await expect(page.locator('article')).toHaveCount(8);
  });

  test('/report/unknown shows not-found screen', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, { baseURL });
    await page.goto('/report/unknown');

    await expect(page.getByRole('heading', { level: 1, name: 'We could not find this report' })).toBeVisible();
    await expect(page.getByText('It may have been removed, or the link is wrong.')).toBeVisible();
    await expect(page.getByRole('link', { name: 'Check something' })).toHaveAttribute('href', '/');
  });

  test('Keyboard only submission journey', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, { baseURL, allowEvidence: true });
    await page.goto('/');

    await page.keyboard.press('Tab'); // Skip to content
    await page.keyboard.press('Tab'); // Check
    await page.keyboard.press('Tab'); // Live Feed
    await page.keyboard.press('Tab'); // ContentKindSelector checked radio (article_link)

    const radioFocused = page.locator(':focus');
    await expect(radioFocused).toHaveAttribute('name', 'content-kind');
    await expect(radioFocused).toHaveAttribute('value', 'article_link');

    await page.keyboard.press('Tab'); // Article URL input
    const inputFocused = page.locator(':focus');
    await expect(inputFocused).toHaveAttribute('id', 'evidence-article');
    await page.keyboard.type('https://example.org/riverford-story');

    await page.keyboard.press('Tab'); // Submit button (beside Article URL)
    const buttonFocused = page.locator(':focus');
    await expect(buttonFocused).toHaveText('Extract article and Claims');

    await page.keyboard.press('Tab'); // Locked I wrote this switch
    const switchFocused = page.locator(':focus');
    await expect(switchFocused).toHaveAttribute('role', 'switch');
    await page.keyboard.press('Space');
    await expect(switchFocused).toHaveAttribute('aria-checked', 'false');

    await page.keyboard.press('Shift+Tab'); // Back to Submit button
    await expect(page.locator(':focus')).toHaveText('Extract article and Claims');
    await page.keyboard.press('Enter');

    await expect(page.getByRole('heading', { name: 'Choose one claim' })).toBeVisible();
    const claim1 = page.getByRole('button', { name: 'Riverford bridge opened in 2024.' });
    await expect(claim1).toBeVisible();

    await claim1.focus();
    await page.keyboard.press('ArrowDown');
    await page.keyboard.press('ArrowRight');
    await expect(page.getByRole('region', { name: 'Selected claim' })).toHaveCount(0);

    await page.keyboard.press('Enter');
    await expect(page.getByRole('region', { name: 'Selected claim' }).getByRole('heading', { level: 2, name: 'Riverford bridge opened in 2024.' })).toBeFocused();
    await expect(page.getByText('Verified with evidence')).toBeVisible();
  });

  test('Mobile 390px Claim workspace: list before text, All N claims hides list and focuses headings, Check another article resets', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, { baseURL, allowEvidence: true });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/');

    await page.locator('#evidence-article').fill('https://example.org/riverford-story');
    await page.getByRole('button', { name: 'Extract article and Claims' }).click();

    const listHeading = page.getByRole('heading', { name: 'Choose one claim' });
    const claim1 = page.getByRole('button', { name: 'Riverford bridge opened in 2024.' });
    const articleHeading = page.getByRole('heading', { name: 'Article text we read' });
    await expect(listHeading).toBeVisible();
    await expect(claim1).toBeVisible();
    await expect(articleHeading).toBeVisible();

    const bHeading = await listHeading.boundingBox();
    const bClaim1 = await claim1.boundingBox();
    const bArticle = await articleHeading.boundingBox();
    expect(bHeading!.y).toBeLessThan(bClaim1!.y);
    expect(bClaim1!.y).toBeLessThan(bArticle!.y);

    await claim1.click();
    await expect(page.getByRole('region', { name: 'Selected claim' }).getByRole('heading', { level: 2, name: 'Riverford bridge opened in 2024.' })).toBeFocused();
    await expect(page.getByRole('list', { name: 'Claims list' })).toBeHidden();

    const allBtn = page.getByRole('button', { name: 'All 2 claims' });
    await expect(allBtn).toBeVisible();
    await allBtn.click();

    await expect(listHeading).toBeFocused();
    await expect(page.getByRole('list', { name: 'Claims list' })).toBeVisible();

    await page.getByRole('button', { name: 'Check another article' }).click();
    await expect(page.locator('#evidence-article')).toHaveValue('');
    await expect(page.getByRole('region', { name: 'Example result' })).toBeVisible();
  });

  test('Mobile 390px failed check: shows Could Not Finish card, Try again, Change claim, and no sideways scroll', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, {
      baseURL,
      allowEvidence: true,
      onEvidenceCheck: () => ({
        status: 429,
        body: {
          status: 'could_not_finish',
          reason: 'daily_limit_reached',
          message: 'The free daily limit is used up. Please try again tomorrow.',
        },
      }),
    });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/');

    await page.locator('#evidence-article').fill('https://example.org/riverford-story');
    await page.getByRole('button', { name: 'Extract article and Claims' }).click();
    await page.getByRole('button', { name: 'Riverford bridge opened in 2024.' }).click();

    const evidenceRegion = page.getByRole('region', { name: 'Evidence for this claim' });
    const alert = evidenceRegion.getByRole('alert');
    await expect(alert).toBeVisible();
    await expect(alert.getByRole('heading', { level: 3, name: 'We could not finish this check' })).toBeVisible();
    await expect(alert).toContainText('The free daily limit is used up. Please try again tomorrow.');
    await expect(alert.getByRole('button', { name: 'Try again' })).toBeVisible();
    await expect(alert.getByRole('button', { name: 'Change claim' })).toBeVisible();
    expect(await page.locator('[data-verdict]').count()).toBe(0);

    const scrollFits = await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth
    );
    expect(scrollFits, 'Sideways scroll detected on failed check at 390px').toBe(true);
  });

  test('Result with long site name and unbroken quote has no sideways scroll at 390px and 1024px', async ({ page, baseURL }) => {
    const longSite = 'verylongunbrokenpublishersubdomainregionalnewsnetwork.example.org';
    const longUnbrokenQuote = `${'UnbrokenVerificationToken'.repeat(6)} https://example.org/${'x'.repeat(120)}`;
    verifyBackend = await installBackendFake(page, {
      baseURL,
      allowEvidence: true,
      onEvidenceCheck: (claimId) => ({
        status: 200,
        body: {
          status: 'ok',
          schema_version: 1,
          outcome: 'checked',
          message: 'Done.',
          claim_id: claimId,
          verdict: 'supported',
          confidence: 'fairly_sure',
          proofs: [
            {
              tag: 'E1',
              stance: 'supports',
              quote: longUnbrokenQuote,
              url: 'https://www.reuters.com/world/riverford-bridge',
              host: longSite,
              site_name: longSite,
              title: 'Riverford report',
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
        },
      }),
    });

    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/');
    await page.locator('#evidence-article').fill('https://example.org/riverford-story');
    await page.getByRole('button', { name: 'Extract article and Claims' }).click();
    await page.getByRole('button', { name: 'Riverford bridge opened in 2024.' }).click();
    await expect(page.getByText('Verified with evidence')).toBeVisible();
    await expect(page.getByText(longSite)).toBeVisible();

    expect(
      await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
      'Sideways scroll detected on result at 390px'
    ).toBe(true);

    await page.setViewportSize({ width: 1024, height: 800 });
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
      'Sideways scroll detected on result at 1024px'
    ).toBe(true);
  });

  test('Result quote renders CSS curly quotes via ::before and ::after without changing DOM text', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, { baseURL, allowEvidence: true });
    await page.goto('/');

    await page.locator('#evidence-article').fill('https://example.org/riverford-story');
    await page.getByRole('button', { name: 'Extract article and Claims' }).click();
    await page.getByRole('button', { name: 'Riverford bridge opened in 2024.' }).click();
    await expect(page.getByText('Verified with evidence')).toBeVisible();

    const quoteEl = page.getByRole('region', { name: 'Evidence for this claim' }).locator('blockquote');
    await expect(quoteEl).toHaveText('The Riverford bridge opened in 2024.');
    const quotes = await quoteEl.evaluate(el => ({
      before: window.getComputedStyle(el, '::before').content,
      after: window.getComputedStyle(el, '::after').content,
    }));
    expect(quotes.before).toContain('\u201C');
    expect(quotes.after).toContain('\u201D');
  });

  test('Desktop 1280px Published date line stays on one line without wrapping', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, {
      baseURL,
      allowEvidence: true,
      onEvidenceCheck: (claimId) => ({
        status: 200,
        body: {
          status: 'ok',
          schema_version: 1,
          outcome: 'checked',
          message: 'Done.',
          claim_id: claimId,
          verdict: 'supported',
          confidence: 'fairly_sure',
          proofs: [
            {
              tag: 'E1',
              stance: 'supports',
              quote: 'The Riverford bridge opened in 2024.',
              url: 'https://www.reuters.com/world/riverford-bridge',
              host: 'reuters.com',
              site_name: 'Reuters',
              title: 'Riverford report',
              published_date: '2026-12-26',
              fetched_at: '2026-12-26T09:41:07Z',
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
        },
      }),
    });
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto('/');

    await page.locator('#evidence-article').fill('https://example.org/riverford-story');
    await page.getByRole('button', { name: 'Extract article and Claims' }).click();
    await page.getByRole('button', { name: 'Riverford bridge opened in 2024.' }).click();

    const published = page.getByText('Published: 26 Dec 2026');
    await expect(published).toBeVisible();
    const layout = await published.evaluate(el => {
      const range = document.createRange();
      range.selectNodeContents(el);
      const lines = new Set(Array.from(range.getClientRects()).map(rect => Math.round(rect.top)));
      return {
        lines: lines.size,
        whiteSpace: window.getComputedStyle(el).whiteSpace,
      };
    });
    expect(layout.lines).toBe(1);
    expect(layout.whiteSpace).toBe('nowrap');
  });

  test('Phone 360x740 on /, /feed, and /report/unknown: no sideways scroll', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, {
      baseURL,
      allowCovers: true,
      onFeedArticles: () => FEED_FIXTURE_ARTICLES,
    });
    await page.setViewportSize({ width: 360, height: 740 });

    for (const route of ['/', '/feed', '/report/unknown']) {
      await page.goto(route);
      if (route === '/feed') {
        await expect(page.locator('article')).toHaveCount(8);
      }
      const scrollFits = await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth
      );
      expect(scrollFits, `Sideways scroll detected on ${route}`).toBe(true);
    }
  });

  test('Accessibility: axe checks on /, /report/unknown, /feed at 1280 and 360 widths', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, {
      baseURL,
      allowCovers: true,
      onFeedArticles: () => FEED_FIXTURE_ARTICLES,
    });

    const viewports = [
      { width: 1280, height: 800 },
      { width: 390, height: 844 },
      { width: 360, height: 740 },
    ];

    for (const vp of viewports) {
      await page.setViewportSize(vp);
      for (const route of ['/', '/report/unknown', '/feed']) {
        await page.goto(route);
        if (route === '/feed') {
          await expect(page.locator('article')).toHaveCount(8);
        } else if (route === '/report/unknown') {
          await expect(page.getByRole('heading', { name: 'We could not find this report' })).toBeVisible();
        }
        await page.waitForLoadState('networkidle');

        const axeResults = await new AxeBuilder({ page })
          .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
          .analyze();

        expect(
          axeResults.violations,
          `Accessibility violations on ${route} at ${vp.width}x${vp.height}: ${JSON.stringify(axeResults.violations, null, 2)}`
        ).toEqual([]);
        expect(
          await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
          `Sideways scroll detected on ${route} at ${vp.width}x${vp.height}`
        ).toBe(true);
      }
    }
  });

  test('Claim result and report not-found pass axe, keyboard checks, and have no sideways scroll at 1280px and 390px', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, { baseURL, allowEvidence: true });

    for (const vp of [
      { width: 1280, height: 800 },
      { width: 390, height: 844 },
    ]) {
      await page.setViewportSize(vp);
      await page.goto('/report/unknown');
      const checkSomething = page.getByRole('link', { name: 'Check something' });
      await expect(checkSomething).toBeVisible();
      await checkSomething.focus();
      await expect(checkSomething).toBeFocused();
      await checkSomething.press('Enter');
      await expect(page).toHaveURL(/\/$/);

      await page.locator('#evidence-article').fill('https://example.org/riverford-story');
      await page.getByRole('button', { name: 'Extract article and Claims' }).click();
      await page.getByRole('button', { name: 'Riverford bridge opened in 2024.' }).click();
      await expect(page.getByText('Verified with evidence')).toBeVisible();

      const axeResult = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
        .analyze();
      expect(axeResult.violations).toEqual([]);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
        `Sideways scroll detected on claim result at ${vp.width}px`
      ).toBe(true);

      const checkAgain = page.getByRole('button', { name: 'Check again' });
      await checkAgain.focus();
      await checkAgain.press('Enter');
      await expect(
        page.getByRole('region', { name: 'Selected claim' }).getByRole('heading', { level: 2, name: 'Riverford bridge opened in 2024.' })
      ).toBeFocused();
    }
  });

  test('Accessibility: axe checks on / in error state at 1280 and 360', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, { baseURL });
    const viewports = [
      { width: 1280, height: 800 },
      { width: 360, height: 740 },
    ];

    for (const vp of viewports) {
      await page.setViewportSize(vp);
      await page.goto('/');

      await page.getByRole('button', { name: 'Extract article and Claims' }).click();
      await expect(page.locator('main').getByRole('alert')).toHaveText('Paste a link first.');

      const axeResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
        .analyze();
      expect(axeResults.violations).toEqual([]);
    }
  });

  test('/feed and /report/unknown have no .mesh element', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, {
      baseURL,
      allowCovers: true,
      onFeedArticles: () => FEED_FIXTURE_ARTICLES,
    });

    await page.goto('/feed');
    await expect(page.locator('article')).toHaveCount(8);
    expect(await page.locator('.mesh').count()).toBe(0);

    await page.goto('/report/unknown');
    await expect(page.getByRole('heading', { name: 'We could not find this report' })).toBeVisible();
    expect(await page.locator('.mesh').count()).toBe(0);

    await page.goto('/');
    expect(await page.locator('.mesh').count()).toBeGreaterThan(0);
  });

  test('Text Check: Claim or text at 1280px and 360px passes axe, keyboard, and Edit your text', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, { baseURL, allowEvidence: true });

    for (const vp of [
      { width: 1280, height: 800 },
      { width: 360, height: 740 },
    ]) {
      await page.setViewportSize(vp);
      await page.goto('/');

      await page.getByText('Claim or text').click();
      const box = page.getByLabel('Your text');
      await expect(box).toBeVisible();
      await box.fill('I heard Riverford bridge opened in 2024.');
      await page.getByRole('button', { name: 'Find claims' }).click();

      await expect(page.getByRole('heading', { level: 2, name: 'This is what we understood' })).toBeVisible();
      await expect(page.getByRole('heading', { name: 'Your text' })).toBeVisible();

      const axeResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
        .analyze();
      expect(axeResults.violations).toEqual([]);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
        `Sideways scroll detected on Text Check Claim list at ${vp.width}px`
      ).toBe(true);

      await page.getByRole('button', { name: 'Edit your text' }).click();
      await expect(page.getByLabel('Your text')).toHaveValue('I heard Riverford bridge opened in 2024.');
    }
  });

  test('Text Check result warning lines at 1280px and 360px pass axe and have no sideways scroll', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, {
      baseURL,
      allowEvidence: true,
      onEvidenceCheck: (claimId) => ({
        status: 200,
        body: {
          status: 'ok',
          schema_version: 1,
          outcome: 'checked',
          message: 'Done.',
          claim_id: claimId,
          verdict: 'not_enough_evidence',
          confidence: 'not_very_sure',
          proofs: [
            {
              tag: 'E1',
              stance: 'supports',
              quote: 'The Riverford bridge opened in 2023.',
              url: 'https://www.reuters.com/world/riverford-bridge',
              host: 'reuters.com',
              site_name: 'Reuters',
              title: 'Riverford report',
              published_date: '2023-06-01',
              fetched_at: '2026-12-29T05:00:00Z',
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
            queries_run: 1,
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
        },
      }),
    });

    for (const vp of [
      { width: 1280, height: 800 },
      { width: 360, height: 740 },
    ]) {
      await page.setViewportSize(vp);
      await page.goto('/');
      await page.getByText('Claim or text').click();
      await page.getByLabel('Your text').fill('I heard Riverford bridge opened in 2023.');
      await page.getByRole('button', { name: 'Find claims' }).click();
      await page.getByRole('button', { name: 'Riverford bridge opened in 2024.' }).click();

      await expect(page.getByText('Not enough evidence yet')).toBeVisible();
      await expect(page.getByText('Only one site agrees. We need two to be sure.')).toBeVisible();
      await expect(page.getByText('This looks like old news.')).toBeVisible();

      const axeResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
        .analyze();
      expect(axeResults.violations).toEqual([]);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
        `Sideways scroll detected on Text Check warning lines at ${vp.width}px`
      ).toBe(true);
    }
  });

  test('Text Check Follow-up Form at 1280px and 360px passes axe, keyboard, and Continue', async ({ page, baseURL }) => {
    const unclearText = 'that company is planning to hire more people this year';
    verifyBackend = await installBackendFake(page, {
      baseURL,
      allowEvidence: true,
      onClaimsExtract: (body) => {
        if (!body.text.includes('Extra details:')) {
          return {
            status: 200,
            body: {
              status: 'ok',
              reason: null,
              message: 'Done.',
              content_id: 'a'.repeat(32),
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
            },
          };
        }
        return {
          status: 200,
          body: {
            status: 'ok',
            reason: null,
            message: 'Done.',
            content_id: 'c'.repeat(32),
            schema_version: 3,
            input_kind: 'typed',
            claims: [
              {
                id: '1'.repeat(32),
                claim_text: 'Infosys is planning to hire more people this year.',
                original_sentence: unclearText,
                previous_sentence: null,
                place_in_content: 0,
                sensitive_domain: null,
                search_queries: ['Infosys hiring more people this year'],
              },
            ],
            skipped_statements: [],
            removed_claims_count: 0,
            removed_claims_by_reason: {},
          },
        };
      },
    });

    for (const vp of [
      { width: 1280, height: 800 },
      { width: 360, height: 740 },
    ]) {
      await page.setViewportSize(vp);
      await page.goto('/');
      await page.getByText('Claim or text').click();
      await page.getByLabel('Your text').fill(unclearText);
      await page.getByRole('button', { name: 'Find claims' }).click();

      const followUpHeading = page.getByRole('heading', { name: 'We need a bit more' });
      await expect(followUpHeading).toBeVisible();
      await expect(followUpHeading).toBeFocused();
      await expect(page.getByLabel('Which company? (needed)')).toBeVisible();
      await expect(page.getByLabel('Which year? (optional)')).toBeVisible();

      const axeResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
        .analyze();
      expect(axeResults.violations).toEqual([]);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
        `Sideways scroll detected on Follow-up Form at ${vp.width}px`
      ).toBe(true);

      await page.keyboard.press('Tab');
      await expect(page.getByLabel('Which company? (needed)')).toBeFocused();
      await page.keyboard.type('Infosys');
      await page.keyboard.press('Enter');

      await expect(page.getByRole('heading', { level: 2, name: 'This is what we understood' })).toBeVisible();
      await expect(page.getByRole('button', { name: 'Infosys is planning to hire more people this year.' })).toBeVisible();
    }
  });
});

test.describe('Feed Row', () => {
  test('shows eight rows, three loaded Cover Images and five Cover Tiles', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, {
      baseURL,
      allowCovers: true,
      onFeedArticles: () => FEED_FIXTURE_ARTICLES,
    });

    await page.goto('/feed');
    const rows = page.locator('article');
    await expect(rows).toHaveCount(8);

    const images = rows.locator('img');
    await expect(images).toHaveCount(3);
    await expect(rows.locator('[data-cover-tile]')).toHaveCount(5);
    await expect.poll(() =>
      images.evaluateAll((nodes) =>
        nodes.every((node) => {
          const image = node as HTMLImageElement;
          return image.complete && image.naturalWidth > 0;
        })
      )
    ).toBe(true);
  });

  test('Check this link has visible focus ring and navigates to /?url= without starting a check', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, {
      baseURL,
      allowCovers: true,
      onFeedArticles: () => FEED_FIXTURE_ARTICLES,
    });

    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto('/feed');
    const rows = page.locator('article');
    await expect(rows).toHaveCount(8);

    // Rows stack 1 per row vertically on desktop
    const tops = await rows.evaluateAll((nodes) => nodes.map((node) => Math.round(node.getBoundingClientRect().top)));
    for (let i = 1; i < tops.length; i++) {
      expect(tops[i]).toBeGreaterThan(tops[i - 1]);
    }

    const firstCheckLink = page.getByRole('link', {
      name: 'Check this: Highland community council considers updated solar canopy ordinance',
    });
    await firstCheckLink.focus();
    await page.keyboard.press('Shift+Tab');
    await page.keyboard.press('Tab');
    await expect(firstCheckLink).toBeFocused();
    const outlineStyle = await firstCheckLink.evaluate((el) => window.getComputedStyle(el).outlineStyle);
    expect(outlineStyle).not.toBe('none');

    await firstCheckLink.click();
    await expect(page).toHaveURL(/\/\?url=https%3A%2F%2Fexample\.org%2Fstory%2Fsolar-canopy-ordinance$/);
    await expect(page.locator('#evidence-article')).toHaveValue('https://example.org/story/solar-canopy-ordinance');
    await expect(page.getByRole('region', { name: 'Example result' })).toBeVisible();
  });

  test('no sideways scroll at 360px and 390px with a very long unbroken headline and byline', async ({ page, baseURL }) => {
    const longHeadline = 'UnbrokenFeedHeadline'.repeat(5);
    const longPublisher = 'VeryLongUnbrokenPublisherNameWithoutSpaces'.repeat(2);
    verifyBackend = await installBackendFake(page, {
      baseURL,
      allowCovers: true,
      onFeedArticles: () => [
        {
          article: {
            id: 'long_1',
            hn_id: 99,
            title: longHeadline,
            url: 'https://example.org/story/long-item',
            source: 'Hacker News',
            publisher: longPublisher,
            published_at: '2026-11-01T10:00:00Z',
            hn_score: 412,
            image_url: null,
          },
        },
      ],
    });

    for (const width of [360, 390]) {
      await page.setViewportSize({ width, height: 844 });
      await page.goto('/feed');
      await expect(page.getByText(longHeadline)).toBeVisible();
      const scrollFits = await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth
      );
      expect(scrollFits, `Sideways scroll detected on /feed at ${width}px`).toBe(true);
    }
  });

  for (const width of [1280, 390]) {
    test(`passes axe with loaded Feed Rows at width ${width}`, async ({ page, baseURL }) => {
      verifyBackend = await installBackendFake(page, {
        baseURL,
        allowCovers: true,
        onFeedArticles: () => FEED_FIXTURE_ARTICLES,
      });

      await page.setViewportSize({ width, height: 800 });
      await page.goto('/feed');
      await expect(page.locator('article')).toHaveCount(8);
      const results = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
        .analyze();
      expect(results.violations).toEqual([]);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)
      ).toBe(true);
    });
  }
});

