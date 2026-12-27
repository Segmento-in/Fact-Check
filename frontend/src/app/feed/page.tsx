'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { RefreshCw, Newspaper, Clock } from 'lucide-react';
import { getDataSource } from '@/lib/data-source';
import { useLoad } from '@/lib/use-load';
import { formatDate } from '@/lib/format';
import { ICON_SIZE_SM, ICON_STROKE } from '@/lib/vocabulary';
import type { Article } from '@/lib/contract';

const PAGE_SIZE = 12;

const secondaryButton =
  'inline-flex min-h-11 items-center justify-center gap-2 rounded-md border border-primary-subdued bg-canvas px-4 py-2 text-sm font-semibold text-primary hover:bg-canvas-soft transition-colors motion-reduce:transition-none disabled:opacity-50 disabled:cursor-not-allowed focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary';

function safeCheckHref(rawUrl: string): string | null {
  try {
    const parsed = new URL(rawUrl);
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') return null;
    return `/?url=${encodeURIComponent(rawUrl)}`;
  } catch {
    return null;
  }
}

export default function LiveFeedPage() {
  const {
    status,
    data: articles,
    retry,
  } = useLoad(() => getDataSource().listFeedArticles());
  const [selectedFeed, setSelectedFeed] = useState('All');
  const [visibleCount, setVisibleCount] = useState(PAGE_SIZE);

  const availableFeeds = articles
    ? Array.from(new Set(articles.map((article) => article.feed)))
    : [];
  const activeFeed =
    selectedFeed === 'All' || availableFeeds.includes(selectedFeed)
      ? selectedFeed
      : 'All';
  const filterOptions = ['All', ...availableFeeds];
  const filteredArticles = articles
    ? activeFeed === 'All'
      ? articles
      : articles.filter((article) => article.feed === activeFeed)
    : [];
  const visibleArticles = filteredArticles.slice(0, visibleCount);
  const hasMore = filteredArticles.length > visibleCount;

  function handleSelectFeed(feed: string) {
    setSelectedFeed(feed);
    setVisibleCount(PAGE_SIZE);
  }

  return (
    <div className="min-h-[calc(100vh-64px)] bg-canvas py-6 px-4 sm:px-6 md:py-10">
      <div className="mx-auto max-w-[1040px]">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-3xl sm:text-[40px] font-light tracking-tight text-ink">
              Live Feed
            </h1>
            <p className="mt-1 text-sm text-ink-secondary">
              New articles. Pick one to check it.
            </p>
          </div>
          <button
            type="button"
            disabled={status === 'loading'}
            onClick={retry}
            className={secondaryButton}
          >
            <RefreshCw
              size={ICON_SIZE_SM}
              strokeWidth={ICON_STROKE}
              aria-hidden="true"
            />
            <span>Refresh Feed</span>
          </button>
        </div>

        {status === 'loading' && (
          <div
            role="status"
            className="mt-6 divide-y divide-hairline border-t border-b border-hairline animate-pulse motion-reduce:animate-none"
          >
            <span className="sr-only">Loading the feed</span>
            {Array.from({ length: 6 }).map((_, i) => (
              <div
                key={i}
                aria-hidden="true"
                className="grid grid-cols-[96px_minmax(0,1fr)] gap-3 py-4 md:grid-cols-[128px_minmax(0,1fr)_170px_130px] md:items-center md:gap-5"
              >
                <div data-part="cover" className="aspect-video rounded-sm bg-hairline" />
                <div className="space-y-2">
                  <div className="h-3 w-32 rounded bg-hairline" />
                  <div className="h-5 w-4/5 rounded bg-hairline" />
                  <div className="h-3 w-28 rounded bg-hairline" />
                </div>
                <div data-part="state" className="col-start-2 h-4 w-28 rounded bg-hairline md:col-start-auto" />
                <div className="col-start-2 h-11 w-full rounded-md bg-hairline md:col-start-auto" />
              </div>
            ))}
          </div>
        )}

        {status === 'error' && (
          <div
            role="alert"
            className="my-12 max-w-md mx-auto rounded-xl border border-hairline bg-canvas p-8 text-center"
          >
            <h2 className="text-lg font-medium text-ink">
              We could not load the Feed
            </h2>
            <button
              type="button"
              onClick={retry}
              className="mt-4 inline-flex min-h-11 items-center justify-center rounded-md bg-primary px-5 py-2.5 text-sm font-semibold text-on-primary hover:bg-primary-deep active:bg-primary-press transition-colors motion-reduce:transition-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
            >
              Try again
            </button>
          </div>
        )}

        {status === 'ready' && articles && articles.length === 0 && (
          <div className="my-12 rounded-xl border border-hairline bg-canvas p-12 text-center">
            <p className="text-base text-ink-secondary">
              No Articles yet. Try Refresh Feed.
            </p>
          </div>
        )}

        {status === 'ready' && articles && articles.length > 0 && (
          <>
            <div className="mt-5 flex flex-wrap gap-2" role="group" aria-label="Filter by feed">
              {filterOptions.map((feed) => {
                const isSelected = activeFeed === feed;
                return (
                  <button
                    key={feed}
                    type="button"
                    aria-pressed={isSelected}
                    onClick={() => handleSelectFeed(feed)}
                    className={`min-h-11 rounded-md border px-3.5 py-2 text-xs sm:text-sm font-medium transition-colors motion-reduce:transition-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary ${
                      isSelected
                        ? 'border-ink bg-ink text-canvas'
                        : 'border-hairline-input bg-canvas text-ink hover:border-primary-subdued'
                    }`}
                  >
                    {feed}
                  </button>
                );
              })}
            </div>

            <div className="mt-4 divide-y divide-hairline border-t border-b border-hairline">
              {visibleArticles.map((article) => (
                <FeedRow key={article.id} article={article} />
              ))}
            </div>

            {hasMore && (
              <div className="mt-6">
                <button
                  type="button"
                  onClick={() => setVisibleCount((count) => count + PAGE_SIZE)}
                  className={secondaryButton}
                >
                  Show more
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}

function FeedRow({ article }: { article: Article }) {
  const [failedImageUrl, setFailedImageUrl] = useState<string | null>(null);
  const imageUrl =
    article.imageUrl && article.imageUrl !== failedImageUrl
      ? article.imageUrl
      : null;
  const publishedDate = formatDate(article.publishedAt);
  const checkHref = safeCheckHref(article.url);

  return (
    <article className="grid grid-cols-[96px_minmax(0,1fr)] gap-3 py-4 md:grid-cols-[128px_minmax(0,1fr)_170px_130px] md:items-center md:gap-5">
      <div
        data-part="cover"
        className="aspect-video w-full overflow-hidden rounded-sm bg-canvas-soft"
      >
        {imageUrl ? (
          // ponytail: cover images are hotlinked from the Publisher or Feed host, so that host sees the reader's IP. Revisit before any public deploy (proxy or cache images).
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={imageUrl}
            alt=""
            width={640}
            height={360}
            loading="lazy"
            referrerPolicy="no-referrer"
            decoding="async"
            onError={() => setFailedImageUrl(imageUrl)}
            className="h-full w-full object-cover"
          />
        ) : (
          <div
            data-cover-tile
            aria-hidden="true"
            className="flex h-full w-full items-center justify-center text-primary-soft"
          >
            <Newspaper size={24} strokeWidth={ICON_STROKE} aria-hidden="true" />
          </div>
        )}
      </div>

      <div className="min-w-0">
        <div
          data-part="meta"
          className="flex flex-wrap items-center gap-x-1.5 text-xs text-ink-secondary"
        >
          <span>{article.feed}</span>
          {publishedDate ? (
            <>
              <span aria-hidden="true">&middot;</span>
              <time dateTime={article.publishedAt} className="tabular-nums">
                {publishedDate}
              </time>
            </>
          ) : null}
        </div>

        <h2 className="mt-1 text-base font-medium leading-snug text-ink [overflow-wrap:anywhere]">
          {article.headline}
        </h2>

        <p
          data-part="byline"
          className="mt-1 text-xs text-ink-secondary [overflow-wrap:anywhere]"
        >
          By {article.publisher}
          {typeof article.feedScore === 'number' ? (
            <span className="tabular-nums"> &middot; Feed Score {article.feedScore}</span>
          ) : null}
        </p>
      </div>

      <div data-part="state" className="col-start-2 md:col-start-auto">
        <span className="inline-flex items-center gap-1.5 text-xs font-medium text-ink-secondary">
          <Clock size={ICON_SIZE_SM} strokeWidth={ICON_STROKE} aria-hidden="true" className="shrink-0" />
          <span>Not checked yet</span>
        </span>
      </div>

      <div className="col-start-2 md:col-start-auto">
        {checkHref ? (
          <Link
            href={checkHref}
            aria-label={`Check this: ${article.headline}`}
            className="flex w-full min-h-11 items-center justify-center rounded-md border border-primary-subdued bg-canvas px-4 py-2 text-sm font-semibold text-primary transition-colors hover:bg-canvas-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary motion-reduce:transition-none"
          >
            Check this
          </Link>
        ) : null}
      </div>
    </article>
  );
}
