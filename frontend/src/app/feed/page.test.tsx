import { within } from '@testing-library/react';
import type { Article } from '@/lib/contract';
import '@testing-library/jest-dom/vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import LiveFeedPage from './page';
import * as dataSourceModule from '@/lib/data-source';
import { hasPercent, hasEmoji } from '@/test/text-rules';

const FIXTURE_ARTICLES: Article[] = [
  {
    id: 'art-1',
    headline: 'Highland community council considers updated solar canopy ordinance',
    publisher: 'Civic Herald',
    feed: 'Hacker News',
    imageUrl: 'https://cdn.example/cover-1.png',
    feedScore: 412,
    publishedAt: '2026-11-01',
    url: 'https://example.org/story/solar-canopy-ordinance',
    state: { kind: 'not_checked_yet' },
  },
  {
    id: 'art-2',
    headline: 'Redwood Valley timber cooperative tests biochar soil amendments',
    publisher: 'Valley Dispatch',
    feed: 'Medium',
    imageUrl: 'https://cdn.example/cover-2.png',
    feedScore: null,
    publishedAt: '2026-11-02',
    url: 'https://example.org/story/timber-biochar-trials',
    state: { kind: 'not_checked_yet' },
  },
  {
    id: 'art-3',
    headline: 'Harbor City council votes on transit levy measures for local fleet',
    publisher: 'Portside Chronicle',
    feed: 'Hacker News',
    imageUrl: 'https://cdn.example/cover-3.png',
    feedScore: 642,
    publishedAt: '2026-11-03',
    url: 'https://example.org/story/harbor-city-transit-levy',
    state: { kind: 'not_checked_yet' },
  },
  {
    id: 'art-4',
    headline: 'Orchard County fair confirms seasonal night market dates and permits',
    publisher: 'County Gazette',
    feed: 'Hacker News',
    imageUrl: null,
    feedScore: 789,
    publishedAt: '2026-11-04',
    url: 'https://example.org/story/orchard-county-fair-schedule',
    state: { kind: 'not_checked_yet' },
  },
  {
    id: 'art-5',
    headline: 'Meridian Cells announces battery production timelines for regional facility',
    publisher: 'Industrial Weekly',
    feed: 'Hacker News',
    imageUrl: null,
    feedScore: 815,
    publishedAt: '2026-11-05',
    url: 'https://example.org/story/meridian-cells-battery-facility',
    state: { kind: 'not_checked_yet' },
  },
  {
    id: 'art-6',
    headline: 'Pine Hollow trail conditions bulletin advises caution near northern ridges',
    publisher: 'Outdoors Daily',
    feed: 'Hacker News',
    imageUrl: null,
    feedScore: 310,
    publishedAt: '2026-11-06',
    url: 'https://example.org/story/pine-hollow-trail-bulletin',
    state: { kind: 'not_checked_yet' },
  },
  {
    id: 'art-7',
    headline: 'Reflections on regional cultural events and civic identity this season',
    publisher: 'Metro Review',
    feed: 'Medium',
    imageUrl: null,
    feedScore: null,
    publishedAt: '2026-11-07',
    url: 'https://example.org/story/metro-review-cultural-essay',
    state: { kind: 'not_checked_yet' },
  },
  {
    id: 'art-8',
    headline: 'Harbor shipping logistics briefing delayed pending documentation reviews',
    publisher: 'Maritime Press',
    feed: 'Google News',
    imageUrl: null,
    feedScore: null,
    publishedAt: '2026-11-08',
    url: 'https://example.org/story/harbor-shipping-briefing',
    state: { kind: 'not_checked_yet' },
  },
];

function makeManyArticles(count: number): Article[] {
  const feeds = ['Hacker News', 'Medium', 'Google News'] as const;
  return Array.from({ length: count }, (_, i) => ({
    id: `bulk-${i + 1}`,
    headline: `Article headline number ${i + 1}`,
    publisher: `Publisher ${i + 1}`,
    feed: feeds[i % feeds.length],
    imageUrl: null,
    feedScore: i % feeds.length === 0 ? i + 10 : null,
    publishedAt: '2026-11-08',
    url: `https://example.org/story/bulk-${i + 1}`,
    state: { kind: 'not_checked_yet' },
  }));
}

function stubFeedArticles(articles: Article[] = FIXTURE_ARTICLES) {
  return vi.spyOn(dataSourceModule, 'getDataSource').mockReturnValue({
    getReport: vi.fn(),
    listFeedArticles: vi.fn().mockResolvedValue([...articles]),
  });
}

describe('LiveFeedPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.restoreAllMocks();
    stubFeedArticles();
  });

  it('renders header, subtitle, 8 Feed Rows, and no percent sign or emoji', async () => {
    const { container } = render(<LiveFeedPage />);

    await waitFor(() => {
      expect(screen.getAllByRole('article')).toHaveLength(8);
    });

    expect(screen.getByRole('heading', { level: 1, name: 'Live Feed' })).toBeInTheDocument();
    expect(screen.getByText('New articles. Pick one to check it.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Refresh Feed/i })).toHaveClass('rounded-md');

    const text = container.textContent || '';
    expect(hasPercent(text)).toBe(false);
    expect(hasEmoji(text)).toBe(false);
  });

  it('shows only Not checked yet and omits removed states and Verdict Chips', async () => {
    const { container } = render(<LiveFeedPage />);

    await waitFor(() => {
      expect(screen.getAllByText('Not checked yet')).toHaveLength(8);
    });

    expect(screen.queryByText('Checking')).not.toBeInTheDocument();
    expect(screen.queryByText('No checkable claims')).not.toBeInTheDocument();
    expect(screen.queryByText('We could not finish this check')).not.toBeInTheDocument();
    expect(container.querySelectorAll('[data-verdict]')).toHaveLength(0);
    expect(container.querySelectorAll('a[href^="/report/"]')).toHaveLength(0);
  });

  it('Check this links to /?url=<encoded>, has headline aria-label, and omits non-http(s) URLs without extra calls', async () => {
    const listFeedArticles = vi.fn().mockResolvedValue([
      {
        ...FIXTURE_ARTICLES[0],
        id: 'https-item',
        headline: 'HTTPS bridge story',
        url: 'https://example.org/story?a=1&b=two words',
      },
      {
        ...FIXTURE_ARTICLES[1],
        id: 'js-item',
        headline: 'Unsafe script story',
        url: 'javascript:alert(1)',
      },
      {
        ...FIXTURE_ARTICLES[2],
        id: 'ftp-item',
        headline: 'FTP story',
        url: 'ftp://example.org/file',
      },
    ]);
    vi.spyOn(dataSourceModule, 'getDataSource').mockReturnValue({
      getReport: vi.fn(),
      listFeedArticles,
    });

    render(<LiveFeedPage />);
    await waitFor(() => expect(screen.getAllByRole('article')).toHaveLength(3));

    const checkLink = screen.getByRole('link', { name: 'Check this: HTTPS bridge story' });
    expect(checkLink).toHaveAttribute(
      'href',
      '/?url=https%3A%2F%2Fexample.org%2Fstory%3Fa%3D1%26b%3Dtwo%20words'
    );
    expect(checkLink).toHaveTextContent('Check this');
    expect(checkLink).toHaveClass('focus-visible:outline-2', 'focus-visible:outline-primary');

    expect(screen.getAllByRole('link', { name: /^Check this:/ })).toHaveLength(1);
    expect(listFeedArticles).toHaveBeenCalledTimes(1);
  });

  it('filters by loaded Feed names with aria-pressed and resets missing filter to All after Refresh', async () => {
    const initial = FIXTURE_ARTICLES; // Hacker News, Medium, Google News
    const refreshed = FIXTURE_ARTICLES.filter((a) => a.feed !== 'Google News');
    const listFeedArticles = vi
      .fn()
      .mockResolvedValueOnce(initial)
      .mockResolvedValueOnce(refreshed);
    vi.spyOn(dataSourceModule, 'getDataSource').mockReturnValue({
      getReport: vi.fn(),
      listFeedArticles,
    });

    render(<LiveFeedPage />);
    await waitFor(() => expect(screen.getAllByRole('article')).toHaveLength(8));

    const filterGroup = screen.getByRole('group', { name: 'Filter by feed' });
    const filterButtons = within(filterGroup).getAllByRole('button');
    expect(filterButtons.map((btn) => btn.textContent)).toEqual([
      'All',
      'Hacker News',
      'Medium',
      'Google News',
    ]);
    expect(within(filterGroup).queryByRole('button', { name: 'NewsAPI' })).not.toBeInTheDocument();

    const allBtn = within(filterGroup).getByRole('button', { name: 'All' });
    expect(allBtn).toHaveAttribute('aria-pressed', 'true');
    expect(allBtn).toHaveClass('bg-ink', 'text-canvas', 'min-h-11');

    const googleBtn = within(filterGroup).getByRole('button', { name: 'Google News' });
    fireEvent.click(googleBtn);
    expect(googleBtn).toHaveAttribute('aria-pressed', 'true');
    expect(googleBtn).toHaveClass('bg-ink', 'text-canvas');
    expect(allBtn).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getAllByRole('article')).toHaveLength(1);

    fireEvent.click(screen.getByRole('button', { name: /Refresh Feed/i }));

    await waitFor(() => {
      expect(screen.getAllByRole('article')).toHaveLength(7);
    });
    expect(within(screen.getByRole('group', { name: 'Filter by feed' })).getByRole('button', { name: 'All' })).toHaveAttribute('aria-pressed', 'true');
  });

  it('shows 12 rows, adds 12 on Show more, hides when none left, and resets to 12 on filter change', async () => {
    stubFeedArticles(makeManyArticles(26));
    render(<LiveFeedPage />);

    await waitFor(() => expect(screen.getAllByRole('article')).toHaveLength(12));
    const showMoreBtn = screen.getByRole('button', { name: 'Show more' });
    fireEvent.click(showMoreBtn);
    expect(screen.getAllByRole('article')).toHaveLength(24);

    fireEvent.click(screen.getByRole('button', { name: 'Show more' }));
    expect(screen.getAllByRole('article')).toHaveLength(26);
    expect(screen.queryByRole('button', { name: 'Show more' })).not.toBeInTheDocument();

    // Switch to All after filtering -> resets back to 12
    const hackerNewsBtn = screen.getByRole('button', { name: 'Hacker News' });
    fireEvent.click(hackerNewsBtn);
    expect(screen.getAllByRole('article')).toHaveLength(9);

    // Go back to All when 26 items -> resets to 12
    fireEvent.click(screen.getByRole('button', { name: 'All' }));
    expect(screen.getAllByRole('article')).toHaveLength(12);
  });

  it('shows Could-Not-Finish block and Try again when listing fails', async () => {
    const mockList = vi.fn().mockRejectedValueOnce(new Error('Network failure')).mockResolvedValueOnce([]);
    vi.spyOn(dataSourceModule, 'getDataSource').mockReturnValue({
      getReport: vi.fn(),
      listFeedArticles: mockList,
    });

    render(<LiveFeedPage />);

    await waitFor(() => {
      expect(screen.getByText('We could not load the Feed')).toBeInTheDocument();
    });

    const tryAgainBtn = screen.getByRole('button', { name: 'Try again' });
    fireEvent.click(tryAgainBtn);

    await waitFor(() => {
      expect(screen.getByText('No Articles yet. Try Refresh Feed.')).toBeInTheDocument();
    });
  });

  it('keeps Feed name separate from Publisher, preserves image rules, Feed Score, and Loading Skeleton', async () => {
    const articles: Article[] = [
      {
        ...FIXTURE_ARTICLES[0],
        feed: 'Medium',
        publisher: 'Independent Publisher',
        imageUrl: 'https://cdn.example/cover-1.png',
        feedScore: null,
      },
      {
        ...FIXTURE_ARTICLES[1],
        id: 'hn-zero',
        feed: 'Hacker News',
        publisher: 'Zero Score Pub',
        imageUrl: null,
        feedScore: 0,
        publishedAt: '',
      },
    ];
    stubFeedArticles(articles);
    render(<LiveFeedPage />);
    await waitFor(() => expect(screen.getAllByRole('article')).toHaveLength(2));

    const [firstRow, secondRow] = screen.getAllByRole('article');
    const meta1 = firstRow.querySelector<HTMLElement>('[data-part="meta"]')!;
    expect(within(meta1).getByText('Medium')).toBeInTheDocument();
    expect(meta1).not.toHaveTextContent('Independent Publisher');
    expect(firstRow.querySelector('[data-part="byline"]')).toHaveTextContent('By Independent Publisher');
    expect(within(firstRow).queryByText(/Feed Score/)).not.toBeInTheDocument();

    const img = firstRow.querySelector('img')!;
    expect(img).toHaveAttribute('alt', '');
    expect(img).toHaveAttribute('loading', 'lazy');
    expect(img).toHaveAttribute('referrerpolicy', 'no-referrer');
    expect(img).toHaveAttribute('decoding', 'async');
    fireEvent.error(img);
    await waitFor(() => {
      expect(firstRow.querySelector('img')).toBeNull();
      expect(firstRow.querySelector('[data-cover-tile]')).toHaveAttribute('aria-hidden', 'true');
    });

    const meta2 = secondRow.querySelector<HTMLElement>('[data-part="meta"]')!;
    expect(meta2.textContent?.trim()).toBe('Hacker News');
    expect(meta2.querySelector('time')).toBeNull();
    expect(secondRow.querySelector('[data-part="byline"]')).toHaveTextContent('Feed Score 0');
  });

  it('uses cover and state blocks in the Loading Skeleton, without a spinner', () => {
    vi.spyOn(dataSourceModule, 'getDataSource').mockReturnValue({
      getReport: vi.fn(),
      listFeedArticles: () => new Promise<Article[]>(() => undefined),
    });
    const { container } = render(<LiveFeedPage />);
    const skeleton = screen.getByRole('status');
    expect(skeleton).toHaveTextContent('Loading the feed');
    expect(skeleton.querySelectorAll('[data-part="cover"]')).toHaveLength(6);
    expect(skeleton.querySelectorAll('[data-part="state"]')).toHaveLength(6);
    expect(container.querySelector('.animate-spin')).toBeNull();
  });
});
