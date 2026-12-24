'use client';

import Link from 'next/link';
import { getDataSource } from '@/lib/data-source';
import { useLoad } from '@/lib/use-load';

export function ReportView({ id }: { id: string }) {
  const { status } = useLoad(() => getDataSource().getReport(id));

  if (status === 'loading') {
    return (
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
    );
  }

  return (
    <div className="max-w-md mx-auto px-4 py-16 text-center">
      <h1 className="text-2xl font-light text-ink tracking-tight">
        We could not find this report
      </h1>
      <p className="text-ink-secondary text-sm mt-2">
        It may have been removed, or the link is wrong.
      </p>
      <Link
        href="/"
        className="mt-6 inline-block rounded-pill bg-primary hover:bg-primary-deep text-on-primary px-6 py-2.5 text-sm font-medium transition-colors"
      >
        Check something
      </Link>
    </div>
  );
}
