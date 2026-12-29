'use client';

import { useId, useState } from 'react';
import { ExternalLink, RotateCw } from 'lucide-react';
import type { Stance } from '@/lib/contract';
import type { EvidenceCheckOk, EvidenceCheckProof, InputKind } from '@/lib/evidence-contract';
import { formatDate, isOlderPage } from '@/lib/format';
import { ICON_SIZE, ICON_SIZE_SM, ICON_STROKE, TALLY_BAR_CLASS } from '@/lib/vocabulary';
import { VerdictChip } from './VerdictChip';
import { ConfidenceLine } from './ConfidenceLine';

export const STANCE_SENTENCE: Record<Stance, string> = {
  supports: 'This agrees with the claim.',
  opposes: 'This disagrees with the claim.',
  supports_only_part: 'This agrees with only part of the claim.',
  says_nothing: 'This doesn’t tell us whether the claim is right.',
};

const primaryButton =
  'inline-flex min-h-11 items-center gap-2 rounded-md bg-primary px-5 py-2.5 text-sm font-semibold text-on-primary hover:bg-primary-deep active:bg-primary-press transition-colors motion-reduce:transition-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:opacity-50 disabled:cursor-not-allowed';
const secondaryButton =
  'inline-flex min-h-11 items-center gap-2 rounded-md border border-primary-subdued px-5 py-2.5 text-sm font-semibold text-primary hover:bg-canvas-soft transition-colors motion-reduce:transition-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:opacity-50 disabled:cursor-not-allowed';

function formatTallyText(agrees: number, part: number, disagrees: number): string {
  const total = agrees + part + disagrees;
  const parts: string[] = [];
  if (agrees > 0) parts.push(`${agrees} ${agrees === 1 ? 'agrees' : 'agree'}`);
  if (part > 0) parts.push(`${part} ${part === 1 ? 'agrees with only part' : 'agree with only part'}`);
  if (disagrees > 0) parts.push(`${disagrees} ${disagrees === 1 ? 'disagrees' : 'disagree'}`);
  return `${total} ${total === 1 ? 'passage' : 'passages'}: ${parts.join(', ')}`;
}

function QuoteText({ text }: { text: string }) {
  const [expanded, setExpanded] = useState(false);
  const id = useId();
  const long = Array.from(text).length > 280;

  return (
    <div>
      <blockquote
        id={id}
        className={`max-w-prose whitespace-pre-wrap [overflow-wrap:anywhere] text-sm leading-relaxed text-ink before:content-['“'] after:content-['”'] ${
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
          className="mt-1 inline-flex min-h-11 items-center rounded-sm text-xs font-medium text-primary underline underline-offset-4 hover:text-primary-deep focus-visible:outline-2 focus-visible:outline-primary"
        >
          {expanded ? 'Show less' : 'Show full quote'}
        </button>
      )}
    </div>
  );
}

function ProofRow({ proof }: { proof: EvidenceCheckProof }) {
  const older = isOlderPage(proof.publishedDate);

  return (
    <article className="grid grid-cols-1 gap-2 py-3.5 @2xl:grid-cols-[150px_minmax(0,1fr)_150px] @2xl:gap-5">
      <div className="min-w-0">
        <h4 className="text-sm font-semibold text-ink [overflow-wrap:anywhere]">{proof.siteName}</h4>
        <p className="mt-0.5 text-xs text-ink-secondary">{STANCE_SENTENCE[proof.stance]}</p>
      </div>

      <div className="min-w-0">
        <QuoteText text={proof.quote} />
        <a
          href={proof.url}
          target="_blank"
          rel="noopener noreferrer"
          referrerPolicy="no-referrer"
          className="inline-flex min-h-11 items-center gap-1.5 rounded-sm text-xs font-medium text-primary hover:text-primary-deep focus-visible:outline-2 focus-visible:outline-primary"
        >
          <span>Read source article</span>
          <ExternalLink size={ICON_SIZE_SM} strokeWidth={ICON_STROKE} aria-hidden="true" className="shrink-0" />
        </a>
      </div>

      <div className="flex flex-col gap-0.5 text-xs text-ink-secondary @2xl:text-right">
        {older && (
          <span className="font-semibold text-older">Older page</span>
        )}
        {proof.publishedDate ? (
          <span className={`whitespace-nowrap ${older ? 'font-semibold text-older' : ''}`}>
            Published: {formatDate(proof.publishedDate)}
          </span>
        ) : (
          <span>Publication date not supplied</span>
        )}
        <span className="whitespace-nowrap">
          Fetched: <time dateTime={proof.fetchedAt}>{formatDate(proof.fetchedAt)}</time>
        </span>
      </div>
    </article>
  );
}

export function LiveEvidenceResult({
  data,
  busy,
  inputKind = 'link',
  onCheckAgain,
  onChangeClaim,
}: {
  data: EvidenceCheckOk;
  busy: boolean;
  inputKind?: InputKind;
  onCheckAgain: () => void;
  onChangeClaim: () => void;
}) {
  const agrees = data.proofs.filter(proof => proof.stance === 'supports');
  const agreesWithPart = data.proofs.filter(proof => proof.stance === 'supports_only_part');
  const disagrees = data.proofs.filter(proof => proof.stance === 'opposes');

  const isTyped = inputKind === 'typed';
  const oneSiteLine =
    isTyped && data.verdict === 'not_enough_evidence'
      ? data.counts.sites.supports === 1 && data.counts.sites.opposes === 0
        ? 'Only one site agrees. We need two to be sure.'
        : data.counts.sites.opposes === 1 && data.counts.sites.supports === 0
          ? 'Only one site disagrees. We need two to be sure.'
          : null
      : null;

  const datedAgreeing = isTyped
    ? [...agrees, ...agreesWithPart].filter(proof => Boolean(proof.publishedDate))
    : [];
  const olderAgreeing = datedAgreeing.filter(proof => isOlderPage(proof.publishedDate)).length;
  const showOldNewsLine = datedAgreeing.length > 0 && olderAgreeing * 2 > datedAgreeing.length;

  const barGroups = [
    { key: 'supports', count: agrees.length, barClass: TALLY_BAR_CLASS.supports },
    { key: 'supports_only_part', count: agreesWithPart.length, barClass: TALLY_BAR_CLASS.supports_only_part },
    { key: 'opposes', count: disagrees.length, barClass: TALLY_BAR_CLASS.opposes },
  ].filter(group => group.count > 0);
  const tallyTotal = agrees.length + agreesWithPart.length + disagrees.length;

  const groups = [
    { title: `Agrees (${agrees.length})`, items: agrees },
    { title: `Agrees with only part (${agreesWithPart.length})`, items: agreesWithPart },
    { title: `Disagrees (${disagrees.length})`, items: disagrees },
  ];

  return (
    <div className="@container mt-6 space-y-6">
      <div className="space-y-2">
        <div className="flex flex-wrap items-center gap-3">
          <VerdictChip verdict={data.verdict} />
          <ConfidenceLine confidence={data.confidence} />
        </div>
        {(oneSiteLine || showOldNewsLine) && (
          <div className="space-y-1 text-sm leading-relaxed text-ink-secondary">
            {oneSiteLine && <p>{oneSiteLine}</p>}
            {showOldNewsLine && <p>This looks like old news.</p>}
          </div>
        )}
      </div>

      {tallyTotal > 0 && (
        <div className="space-y-1.5">
          <div aria-hidden="true" className="flex gap-1">
            {barGroups.flatMap((group, groupIndex) =>
              Array.from({ length: group.count }, (_, index) => (
                <span
                  key={`${group.key}-${index}`}
                  className={`h-2 flex-1 max-w-[44px] rounded-[2px] ${group.barClass}${
                    groupIndex > 0 && index === 0 ? ' ml-2' : ''
                  }`}
                />
              ))
            )}
          </div>
          <p className="text-xs text-ink-secondary">
            {formatTallyText(agrees.length, agreesWithPart.length, disagrees.length)}
          </p>
        </div>
      )}

      {data.outcome === 'no_usable_evidence' && (
        <p className="text-sm leading-relaxed text-ink-secondary">
          We could not find usable passages for this claim in this search.
        </p>
      )}

      <div className="space-y-7">
        {groups.map(({ title, items }) => (
          <div key={title} className="border-t-2 border-ink pt-2">
            <h3 className="text-sm font-semibold text-ink">{title}</h3>
            {items.length === 0 ? (
              <p className="mt-2 text-sm text-ink-secondary">None found</p>
            ) : (
              <div className="mt-1 divide-y divide-hairline border-b border-hairline">
                {items.map(proof => (
                  <ProofRow key={proof.tag} proof={proof} />
                ))}
              </div>
            )}
          </div>
        ))}
      </div>

      <div className="space-y-1 text-sm text-ink-secondary">
        {data.counts.saysNothing > 0 && (
          <p>
            {data.counts.saysNothing === 1
              ? '1 passage says nothing about this claim.'
              : `${data.counts.saysNothing} passages say nothing about this claim.`}
          </p>
        )}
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
        <p>
          We searched the web with {data.searchNotes.queriesRun} short searches and read{' '}
          {data.searchNotes.passagesJudged} passages.
        </p>
      </div>

      <div className="flex flex-wrap gap-3">
        <button type="button" disabled={busy} className={primaryButton} onClick={onCheckAgain}>
          <RotateCw size={ICON_SIZE} strokeWidth={ICON_STROKE} aria-hidden="true" className="shrink-0" />
          <span>Check again</span>
        </button>
        <button type="button" disabled={busy} className={secondaryButton} onClick={onChangeClaim}>
          Change claim
        </button>
      </div>
    </div>
  );
}
