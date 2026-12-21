'use client';

import { useId, useState } from 'react';
import type { Stance } from '@/lib/contract';
import type { EvidenceCheckOk, EvidenceCheckProof } from '@/lib/evidence-contract';
import { formatDate } from '@/lib/format';
import { VerdictChip } from './VerdictChip';
import { ConfidenceLine } from './ConfidenceLine';

export const STANCE_SENTENCE: Record<Stance, string> = {
  supports: 'This agrees with the claim.',
  opposes: 'This disagrees with the claim.',
  supports_only_part: 'This agrees with only part of the claim.',
  says_nothing: 'This doesn’t tell us whether the claim is right.',
};

const primaryButton =
  'min-h-11 rounded-pill bg-primary px-5 py-2.5 text-sm font-medium text-on-primary hover:bg-primary-deep active:bg-primary-press transition-colors motion-reduce:transition-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:opacity-50 disabled:cursor-not-allowed';
const secondaryButton =
  'min-h-11 rounded-pill border border-primary px-5 py-2.5 text-sm font-medium text-primary hover:bg-canvas-soft transition-colors motion-reduce:transition-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:opacity-50 disabled:cursor-not-allowed';

function QuoteText({ text }: { text: string }) {
  const [expanded, setExpanded] = useState(false);
  const id = useId();
  const long = Array.from(text).length > 280;

  return (
    <div>
      <blockquote
        id={id}
        className={`max-w-prose whitespace-pre-wrap break-words text-base leading-relaxed text-ink ${
          long && !expanded ? 'line-clamp-4' : ''
        }`}
      >
        {text}
      </blockquote>
      {long && (
        <button
          type="button"
          aria-expanded={expanded}
          aria-controls={id}
          onClick={() => setExpanded(current => !current)}
          className="mt-2 inline-flex min-h-11 items-center rounded-sm text-sm font-medium text-primary underline underline-offset-4 hover:text-primary-deep focus-visible:outline-2 focus-visible:outline-primary"
        >
          {expanded ? 'Show less' : 'Show full quote'}
        </button>
      )}
    </div>
  );
}

function LiveProofCard({ proof }: { proof: EvidenceCheckProof }) {
  return (
    <article className="space-y-3 rounded-xl border border-hairline bg-canvas p-5 shadow-card">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h4 className="text-base font-medium text-ink">{proof.siteName}</h4>
        <p className="rounded-md bg-canvas-soft px-3 py-1 text-sm font-medium text-ink">
          {STANCE_SENTENCE[proof.stance]}
        </p>
      </div>

      <QuoteText text={proof.quote} />

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-hairline pt-3 text-sm text-ink-secondary">
        <a
          href={proof.url}
          target="_blank"
          rel="noopener noreferrer"
          referrerPolicy="no-referrer"
          className="inline-flex min-h-11 items-center rounded-sm font-medium text-primary underline underline-offset-4 hover:text-primary-deep focus-visible:outline-2 focus-visible:outline-primary"
        >
          Read source article
        </a>
        <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-secondary">
          <span>
            {proof.publishedDate
              ? `Published: ${formatDate(proof.publishedDate)}`
              : 'Publication date not supplied'}
          </span>
          <span>
            Fetched: <time dateTime={proof.fetchedAt}>{formatDate(proof.fetchedAt)}</time>
          </span>
        </div>
      </div>
    </article>
  );
}

export function LiveEvidenceResult({
  data,
  busy,
  onCheckAgain,
  onChangeClaim,
}: {
  data: EvidenceCheckOk;
  busy: boolean;
  onCheckAgain: () => void;
  onChangeClaim: () => void;
}) {
  const supports = data.proofs.filter(
    proof => proof.stance === 'supports' || proof.stance === 'supports_only_part'
  );
  const challenges = data.proofs.filter(proof => proof.stance === 'opposes');

  return (
    <div className="mt-6 space-y-6">
      <div className="flex flex-wrap items-center gap-3">
        <VerdictChip verdict={data.verdict} />
        <ConfidenceLine confidence={data.confidence} />
      </div>

      {data.outcome === 'no_usable_evidence' && (
        <p className="text-sm leading-relaxed text-ink-secondary">
          We could not find usable passages for this claim in this search.
        </p>
      )}

      <div className="space-y-5">
        <div className="space-y-3">
          <h3 className="text-sm font-semibold uppercase tracking-wider text-ink-secondary">
            Supports
          </h3>
          {supports.length === 0 ? (
            <p className="text-sm text-ink-secondary">None found</p>
          ) : (
            <div className="space-y-3">
              {supports.map(proof => (
                <LiveProofCard key={proof.tag} proof={proof} />
              ))}
            </div>
          )}
        </div>

        <div className="space-y-3">
          <h3 className="text-sm font-semibold uppercase tracking-wider text-ink-secondary">
            Challenges
          </h3>
          {challenges.length === 0 ? (
            <p className="text-sm text-ink-secondary">None found</p>
          ) : (
            <div className="space-y-3">
              {challenges.map(proof => (
                <LiveProofCard key={proof.tag} proof={proof} />
              ))}
            </div>
          )}
        </div>

        {data.counts.saysNothing > 0 && (
          <p className="text-sm text-ink-secondary">
            {data.counts.saysNothing === 1
              ? '1 passage says nothing about this claim.'
              : `${data.counts.saysNothing} passages say nothing about this claim.`}
          </p>
        )}
      </div>

      {(data.searchNotes.originExcluded > 0 ||
        data.passagesRemoved > 0 ||
        data.searchNotes.socialSkipped > 0) && (
        <div className="space-y-1 text-sm text-ink-secondary">
          {data.searchNotes.originExcluded > 0 && (
            <p>The original article was excluded from these results.</p>
          )}
          {data.passagesRemoved > 0 && (
            <p>
              {data.passagesRemoved === 1
                ? '1 passage removed because the quote did not match the text.'
                : `${data.passagesRemoved} passages removed because the quote did not match the text.`}
            </p>
          )}
          {data.searchNotes.socialSkipped > 0 && (
            <p>
              {data.searchNotes.socialSkipped === 1
                ? '1 social-media post skipped.'
                : `${data.searchNotes.socialSkipped} social-media posts skipped.`}
            </p>
          )}
        </div>
      )}

      <p className="text-sm text-ink-secondary">
        We searched the web with {data.searchNotes.queriesRun} short searches and read{' '}
        {data.searchNotes.passagesJudged} passages.
      </p>

      <div className="flex flex-wrap gap-3">
        <button type="button" disabled={busy} className={primaryButton} onClick={onCheckAgain}>
          Check again
        </button>
        <button type="button" disabled={busy} className={secondaryButton} onClick={onChangeClaim}>
          Change claim
        </button>
      </div>
    </div>
  );
}

