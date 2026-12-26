'use client';

import Link from 'next/link';
import { getDataSource } from '@/lib/data-source';
import { useLoad } from '@/lib/use-load';

export function ReportView({ id }: { id: string }) {
  const { status } = useLoad(() => getDataSource().getReport(id));

  if (status === 'loading') {
    return (
      <div className="min-h-[calc(100vh-64px)] bg-canvas">
        <div
          role="status"
          className="max-w-[1200px] mx-auto px-4 sm:px-6 py-10 animate-pulse motion-reduce:animate-none space-y-8"
        >
          <span className="sr-only">Loading the report</span>
          <div className="space-y-3">
            <div className="h-8 bg-hairline rounded w-1/2" />
            <div className="h-4 bg-hairline rounded w-1/4" />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-4">
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="h-24 bg-hairline rounded-lg" />
            ))}
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-[280px_1fr_320px] gap-8">
            <div className="h-64 bg-hairline rounded-lg" />
            <div className="h-96 bg-hairline rounded-lg" />
            <div className="h-64 bg-hairline rounded-lg" />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-[calc(100vh-64px)] bg-canvas">
      <div className="mx-auto max-w-[520px] px-4 py-28 text-center">
        <h1 className="text-[26px] font-medium leading-[1.3] tracking-[-0.015em] text-ink">
          We could not find this report
        </h1>
        <p className="mt-2 text-sm text-ink-secondary">
          It may have been removed, or the link is wrong.
        </p>
        <Link
          href="/"
          className="mt-6 inline-flex min-h-11 items-center justify-center rounded-md bg-primary px-5 py-2.5 text-sm font-semibold text-on-primary hover:bg-primary-deep active:bg-primary-press transition-colors motion-reduce:transition-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
        >
          Check something
        </Link>
      </div>
    </div>
  );
}
