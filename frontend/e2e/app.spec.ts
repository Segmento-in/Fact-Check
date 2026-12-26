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
    await expect(page.getByRole('heading', { name: 'Selected claim' })).toHaveCount(0);

    await page.keyboard.press('Enter');
    await expect(page.getByRole('heading', { name: 'Selected claim' })).toBeFocused();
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
    await expect(page.getByRole('heading', { name: 'Selected claim' })).toBeFocused();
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
      }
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
});

test.describe('Feed Card', () => {
  test('shows eight cards, three loaded Cover Images and five Cover Tiles', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, {
      baseURL,
      allowCovers: true,
      onFeedArticles: () => FEED_FIXTURE_ARTICLES,
    });

    await page.goto('/feed');
    const cards = page.locator('article');
    await expect(cards).toHaveCount(8);

    const images = cards.locator('img');
    await expect(images).toHaveCount(3);
    await expect(cards.locator('[data-cover-tile]')).toHaveCount(5);
    await expect.poll(() =>
      images.evaluateAll((nodes) =>
        nodes.every((node) => {
          const image = node as HTMLImageElement;
          return image.complete && image.naturalWidth > 0;
        })
      )
    ).toBe(true);
  });

  test('keeps every card in each desktop row the same height', async ({ page, baseURL }) => {
    verifyBackend = await installBackendFake(page, {
      baseURL,
      allowCovers: true,
      onFeedArticles: () => FEED_FIXTURE_ARTICLES,
    });

    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto('/feed');
    const cards = page.locator('article');
    await expect(cards).toHaveCount(8);
    await page.evaluate(() => document.fonts.ready.then(() => undefined));

    const boxes = await cards.evaluateAll((nodes) =>
      nodes.map((node) => {
        const box = node.getBoundingClientRect();
        return { top: box.top, height: box.height };
      })
    );
    const rows: Array<typeof boxes> = [];
    for (const box of boxes) {
      const row = rows.find((items) => Math.abs(items[0].top - box.top) <= 1);
      if (row) row.push(box);
      else rows.push([box]);
    }
    expect(rows.map((row) => row.length)).toEqual([3, 3, 2]);
    for (const row of rows) {
      const heights = row.map((box) => box.height);
      expect(Math.max(...heights) - Math.min(...heights)).toBeLessThanOrEqual(1);
    }
  });

  for (const width of [1280, 360]) {
    test(`passes axe with loaded Feed Cards at width ${width}`, async ({ page, baseURL }) => {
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

