import { expect, type Page } from '@playwright/test';

const COVER_SVG = (fill: string) =>
  `<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360"><rect width="640" height="360" fill="${fill}"/></svg>`;

const COVER_COLORS: Record<string, string> = {
  '/cover-1.svg': '#533afd',
  '/cover-2.svg': '#0d253d',
  '/cover-3.svg': '#9b6829',
};

export const FEED_FIXTURE_ARTICLES = [
  {
    article: {
      id: 'hn_1',
      hn_id: 1,
      title: 'Highland community council considers updated solar canopy ordinance',
      url: 'https://example.org/story/solar-canopy-ordinance',
      source: 'Hacker News',
      publisher: 'Civic Herald',
      published_at: '2026-11-01T10:00:00Z',
      hn_score: 412,
      image_url: 'https://images.example/cover-1.svg',
    },
  },
  {
    article: {
      id: 'med_2',
      title: 'Redwood Valley timber cooperative tests biochar soil amendments',
      url: 'https://example.org/story/timber-biochar-trials',
      source: 'Medium',
      publisher: 'Valley Dispatch',
      published_at: '2026-11-02T10:00:00Z',
      image_url: 'https://images.example/cover-2.svg',
    },
  },
  {
    article: {
      id: 'hn_3',
      hn_id: 3,
      title: 'Harbor City council votes on transit levy measures for local fleet',
      url: 'https://example.org/story/harbor-city-transit-levy',
      source: 'Hacker News',
      publisher: 'Portside Chronicle',
      published_at: '2026-11-03T10:00:00Z',
      hn_score: 642,
      image_url: 'https://images.example/cover-3.svg',
    },
  },
  {
    article: {
      id: 'hn_4',
      hn_id: 4,
      title: 'Orchard County fair confirms seasonal night market dates and permits',
      url: 'https://example.org/story/orchard-county-fair-schedule',
      source: 'Hacker News',
      publisher: 'County Gazette',
      published_at: '2026-11-04T10:00:00Z',
      hn_score: 789,
      image_url: null,
    },
  },
  {
    article: {
      id: 'hn_5',
      hn_id: 5,
      title: 'Meridian Cells announces battery production timelines for regional facility',
      url: 'https://example.org/story/meridian-cells-battery-facility',
      source: 'Hacker News',
      publisher: 'Industrial Weekly',
      published_at: '2026-11-05T10:00:00Z',
      hn_score: 815,
      image_url: null,
    },
  },
  {
    article: {
      id: 'hn_6',
      hn_id: 6,
      title: 'Pine Hollow trail conditions bulletin advises caution near northern ridges',
      url: 'https://example.org/story/pine-hollow-trail-bulletin',
      source: 'Hacker News',
      publisher: 'Outdoors Daily',
      published_at: '2026-11-06T10:00:00Z',
      hn_score: 310,
      image_url: null,
    },
  },
  {
    article: {
      id: 'med_7',
      title: 'Reflections on regional cultural events and civic identity this season',
      url: 'https://example.org/story/metro-review-cultural-essay',
      source: 'Medium',
      publisher: 'Metro Review',
      published_at: '2026-11-07T10:00:00Z',
      image_url: null,
    },
  },
  {
    article: {
      id: 'med_8',
      title: 'Harbor shipping logistics briefing delayed pending documentation reviews',
      url: 'https://example.org/story/harbor-shipping-briefing',
      source: 'Medium',
      publisher: 'Maritime Press',
      published_at: '2026-11-08T10:00:00Z',
      image_url: null,
    },
  },
];

export interface BackendFakeOptions {
  baseURL?: string;
  onFeedArticles?: () => typeof FEED_FIXTURE_ARTICLES;
  allowCovers?: boolean;
  allowEvidence?: boolean;
  onClaimsExtract?: (body: { text: string; input_kind?: string }) => { status: number; body: Record<string, unknown> } | undefined;
  onEvidenceCheck?: (claimId?: string) => { status: number; body: Record<string, unknown> } | undefined;
}

export async function installBackendFake(page: Page, options: BackendFakeOptions = {}) {
  const appOrigin = new URL(options.baseURL || 'http://localhost:3000').origin;
  const unexpected: string[] = [];

  const claims = [
    {
      id: '1'.repeat(32),
      claim_text: 'Riverford bridge opened in 2024.',
      original_sentence: 'Riverford bridge opened in 2024.',
      previous_sentence: '',
      place_in_content: 0,
      sensitive_domain: 'safety',
      search_queries: ['Riverford bridge opened 2024'],
    },
    {
      id: '2'.repeat(32),
      claim_text: 'Riverford ferry schedule remained unchanged.',
      original_sentence: 'Riverford ferry schedule remained unchanged.',
      previous_sentence: 'Riverford bridge opened in 2024.',
      place_in_content: 1,
      sensitive_domain: null,
      search_queries: ['Riverford ferry schedule'],
    },
  ];

  await page.route('**/*', async (route) => {
    const request = route.request();
    const url = new URL(request.url());

    if (url.protocol === 'data:' || url.protocol === 'blob:') {
      return route.continue();
    }

    if (url.origin === appOrigin && !url.pathname.startsWith('/api/')) {
      return route.continue();
    }

    if (options.allowCovers && url.origin === 'https://images.example' && url.pathname in COVER_COLORS) {
      return route.fulfill({
        status: 200,
        contentType: 'image/svg+xml',
        body: COVER_SVG(COVER_COLORS[url.pathname]),
      });
    }

    const headers = {
      'Access-Control-Allow-Origin': appOrigin,
      'Access-Control-Allow-Headers': 'content-type,idempotency-key',
      'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
    };

    if (url.pathname.startsWith('/api/') && request.method() === 'OPTIONS') {
      return route.fulfill({ status: 204, headers });
    }

    if (url.pathname === '/api/articles' && request.method() === 'GET' && options.onFeedArticles) {
      const articles = options.onFeedArticles();
      return route.fulfill({
        status: 200,
        headers,
        contentType: 'application/json',
        body: JSON.stringify({ articles, total: articles.length }),
      });
    }

    if (options.allowEvidence && request.method() === 'POST') {
      if (url.pathname === '/api/content/extract') {
        return route.fulfill({
          status: 200,
          headers,
          contentType: 'application/json',
          body: JSON.stringify({
            status: 'ok',
            message: 'Extracted.',
            text: claims.map((c) => c.claim_text).join(' '),
            word_count: 10,
            final_url: 'https://example.org/riverford-story',
          }),
        });
      }

      if (url.pathname === '/api/claims/extract') {
        const body = request.postDataJSON() as { text: string; input_kind?: string };
        const override = options.onClaimsExtract?.(body);
        if (override) {
          return route.fulfill({
            status: override.status,
            headers,
            contentType: 'application/json',
            body: JSON.stringify(override.body),
          });
        }
        return route.fulfill({
          status: 200,
          headers,
          contentType: 'application/json',
          body: JSON.stringify({
            status: 'ok',
            reason: null,
            message: 'Saved.',
            content_id: 'a'.repeat(32),
            schema_version: 3,
            ...(body?.input_kind === 'typed' ? { input_kind: 'typed' } : {}),
            claims,
            skipped_statements: [],
            removed_claims_count: 0,
          }),
        });
      }

      if (url.pathname === '/api/evidence/check') {
        const body = request.postDataJSON() as { claim_id?: string };
        const override = options.onEvidenceCheck?.(body.claim_id);
        if (override) {
          return route.fulfill({
            status: override.status,
            headers,
            contentType: 'application/json',
            body: JSON.stringify(override.body),
          });
        }
        const isFirst = body.claim_id === claims[0].id;
        return route.fulfill({
          status: 200,
          headers,
          contentType: 'application/json',
          body: JSON.stringify({
            status: 'ok',
            schema_version: 1,
            outcome: 'checked',
            message: 'Done.',
            claim_id: body.claim_id,
            verdict: isFirst ? 'supported' : 'refuted',
            confidence: isFirst ? 'fairly_sure' : 'very_sure',
            proofs: [
              {
                tag: 'E1',
                stance: isFirst ? 'supports' : 'opposes',
                quote: isFirst
                  ? 'The Riverford bridge opened in 2024.'
                  : 'The ferry schedule changed in autumn.',
                url: 'https://www.reuters.com/world/riverford-bridge',
                host: 'reuters.com',
                site_name: 'Reuters',
                title: 'Riverford report',
                published_date: '2026-11-30',
                fetched_at: '2026-12-17T09:41:07Z',
                provider: 'tavily',
                preferred: true,
                copy_group_id: 'G1',
              },
            ],
            counts: isFirst
              ? { supports: 1, supports_only_part: 0, opposes: 0, says_nothing: 0, sites: { supports: 1, supports_only_part: 0, opposes: 0 } }
              : { supports: 0, supports_only_part: 0, opposes: 1, says_nothing: 0, sites: { supports: 0, supports_only_part: 0, opposes: 1 } },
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
          }),
        });
      }
    }

    unexpected.push(`${request.method()} ${request.url()}`);
    return route.abort();
  });

  return () => {
    expect(unexpected, `Unexpected non-faked request(s): ${unexpected.join(', ')}`).toEqual([]);
  };
}

