import { useId, useState } from 'react';
import type { FoundPassage, SourceComparison } from '@/lib/evidence-contract';
import type { Stance } from '@/lib/contract';

// ponytail: local pilot labels use the current Judge; revisit after held-out quality checks and before removing the visible AI limitation.
const labels: Record<Stance, string> = {
  supports: 'This agrees with the claim.',
  opposes: 'This disagrees with the claim.',
  supports_only_part: 'This agrees with only part of the claim.',
  says_nothing: 'This doesn’t tell us whether the claim is right.',
};
const publishers: Record<string, string> = {
  'hindustantimes.com': 'Hindustan Times', 'timesofindia.indiatimes.com': 'The Times of India',
  'reuters.com': 'Reuters', 'apnews.com': 'Associated Press', 'factcheck.org': 'FactCheck.org',
  'fec.gov': 'Federal Election Commission', 'nist.gov': 'NIST', 'arxiv.org': 'arXiv',
  'github.com': 'GitHub', 'arstechnica.com': 'Ars Technica',
};
const detailNotes: Record<string, string> = {
  numbers_differ: 'Numbers in the claim and quote differ.', names_differ: 'Names in the claim and quote differ.',
  qualifiers_differ: 'Conditions or wording that limits the meaning differ.',
  context_details_omitted: 'The full passage contains extra details. Read it before deciding.',
  details_present_for_says_nothing: 'Some details overlap, even though the AI did not find agreement or disagreement.',
};

function QuoteText({ text }: { text: string }) {
  const [expanded, setExpanded] = useState(false);
  const id = useId();
  const long = Array.from(text).length > 280;
  return <div>
    <blockquote id={id} className={`max-w-prose whitespace-pre-wrap break-words text-base leading-relaxed text-ink ${long && !expanded ? 'line-clamp-4' : ''}`}>{text}</blockquote>
    {long && <button type="button" aria-expanded={expanded} aria-controls={id} onClick={() => setExpanded(!expanded)}
      className="mt-2 rounded-sm text-sm font-medium text-primary underline underline-offset-4 hover:text-primary-deep focus-visible:outline-2 focus-visible:outline-primary">{expanded ? 'Show less' : 'Show full quote'}</button>}
  </div>;
}

export function SourceResults({ passages, comparisons, busy, needsReview, onCompare }: {
  passages: FoundPassage[]; comparisons: Record<string, SourceComparison>; busy: boolean;
  needsReview: boolean; onCompare: (url: string) => void;
}) {
  const groups = new Map<string, Map<string, FoundPassage[]>>();
  for (const passage of passages) {
    const current = comparisons[passage.sourceUrl]?.quotes[0] ?? passage;
    const domain = new URL(current.sourceUrl).hostname.replace(/^www\./, '');
    if (!groups.has(domain)) groups.set(domain, new Map());
    const pages = groups.get(domain)!;
    pages.set(passage.sourceUrl, [...(pages.get(passage.sourceUrl) ?? []), passage]);
  }
  return <div className="space-y-5">
    <p className="text-sm leading-relaxed text-ink-secondary">AI comparisons may be wrong. Read the quotes and sources before drawing a conclusion.</p>
    {Array.from(groups, ([domain, pages]) => <article key={domain} className="overflow-hidden rounded-xl border border-hairline bg-canvas">
      <header className="border-b border-hairline bg-canvas-soft px-5 py-4">
        <h4 className="text-lg font-medium text-ink">{publishers[domain] ?? domain}</h4>
        <p className="mt-1 break-all text-xs text-ink-secondary">{domain}</p>
      </header>
      {Array.from(pages, ([url, earlier]) => {
        const compared = comparisons[url];
        const quotes = compared?.outcome === 'classified'
          ? compared.quotes.map(passage => ({ passage, comparison: passage }))
          : earlier.map(passage => ({ passage, comparison: null }));
        return <div key={url} className="space-y-4 px-5 py-5 [&+div]:border-t [&+div]:border-hairline">
          <a href={compared?.quotes[0]?.sourceUrl ?? url} target="_blank" rel="noopener noreferrer" referrerPolicy="no-referrer"
            className="inline-flex min-h-11 items-center rounded-sm text-sm font-medium text-primary underline underline-offset-4 hover:text-primary-deep focus-visible:outline-2 focus-visible:outline-primary">Read source article</a>
          <div className="border-t border-hairline pt-4">
            <button type="button" disabled={busy || needsReview} onClick={() => onCompare(url)}
              className="min-h-11 rounded-pill border border-primary px-4 py-2 text-sm font-medium text-primary transition-colors hover:bg-canvas-soft active:bg-canvas-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:cursor-not-allowed disabled:opacity-50 motion-reduce:transition-none">Compare this source</button>
            <p className="mt-2 text-xs leading-relaxed text-ink-secondary">{needsReview ? 'This claim needs review before sources can be compared.' : 'Uses fresh text from this source. Quotes may change.'}</p>
          </div>
          {compared?.status === 'could_not_finish' && <p role="alert" className="text-sm text-ink">The comparison could not finish. These earlier passages have no labels. Try again when ready.</p>}
          {compared?.outcome === 'no_usable_passages' && <p role="status" className="text-sm text-ink">No useful quotes were found when this source was refreshed. Earlier passages below have no labels.</p>}
          {quotes.map(({ passage, comparison }, index) => {
            const quote = comparison?.quote ?? passage.text;
            return <div key={index} className="space-y-3 [&+div]:border-t [&+div]:border-hairline [&+div]:pt-4">
              <p className={comparison ? 'inline-block rounded-md bg-canvas-soft px-3 py-2 text-sm font-medium leading-relaxed text-ink' : 'text-sm text-ink-secondary'}>{comparison ? labels[comparison.stance] : 'Not compared yet'}</p>
              <QuoteText text={quote} />
              {comparison && comparison.detailWarnings.length > 0 && <p className="text-sm text-ink-secondary">Some details need a closer look. See source details below.</p>}
              <details className="text-sm text-ink-secondary">
                <summary className="cursor-pointer rounded-sm hover:text-primary focus-visible:outline-2 focus-visible:outline-primary">Source details</summary>
                <div className="mt-3 space-y-2">
                  {passage.text !== quote && <p className="whitespace-pre-wrap break-words leading-relaxed">{passage.text}</p>}
                  <p>{passage.pageDate ? `Published: ${passage.pageDate}` : 'Publication date not supplied'}</p>
                  <p>Fetched: <time dateTime={passage.fetchedAt}>{new Date(passage.fetchedAt).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}</time></p>
                  {comparison?.detailWarnings.map(note => <p key={note}>{detailNotes[note] ?? 'An additional detail needs review.'}</p>)}
                </div>
              </details>
            </div>;
          })}

        </div>;
      })}
    </article>)}
  </div>;
}
