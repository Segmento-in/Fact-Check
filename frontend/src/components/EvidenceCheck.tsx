'use client';

import { useEffect, useRef, useState } from 'react';
import { Lock } from 'lucide-react';
import { getDataSource } from '@/lib/data-source';
import { validateCheckInput } from '@/lib/check-input';
import { COMING_SOON, ICON_SIZE_SM, ICON_STROKE, LIVE_ARTICLE_LINK_HELP, LIVE_LOCKED_KINDS } from '@/lib/vocabulary';
import type { ArticleText, EvidenceProvider, FoundEvidence, QueryStrategy, SavedExtraction, SavedClaim, SourceComparison } from '@/lib/evidence-contract';
import { ContentKindSelector } from './ContentKindSelector';
import { SourceResults } from './SourceResults';

const button = 'rounded-pill bg-primary px-5 py-3 text-sm font-medium text-on-primary hover:bg-primary-deep active:bg-primary-press transition-colors motion-reduce:transition-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:opacity-50 disabled:cursor-not-allowed';
const control = 'w-full rounded-md border border-hairline-input bg-canvas px-3 py-2 text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:opacity-60';
const panel = 'rounded-xl border border-hairline bg-canvas p-5 sm:p-6 shadow-card';
const notes: Record<string, string> = {
  context_restored: 'The full source sentence was restored around the proposed text.',
  unclassified_text: 'Some source wording still needs review.',
  unresolved_reference: 'A person or reference may be unclear without more context.',
  partial_sentence: 'The proposed text covers only part of a sentence.',
};

function failureMessage(result: FoundEvidence) {
  if (result.reason?.startsWith('planner_')) return 'The search query could not be prepared. Try the exact keyword option or choose another Claim.';
  if (result.reason === 'provider_rate_limited') return 'The search service has asked us to wait. Try again later.';
  if (result.reason?.startsWith('provider_')) return 'The search service could not finish this request. You can choose another provider or try later.';
  return result.message;
}

export function EvidenceCheck() {
  const [workflow] = useState(() => getDataSource().evidence);
  const [url, setUrl] = useState('');
  // ponytail: retry and selection state are in memory; revisit when resuming a check after page refresh is scoped.
  const [pending, setPending] = useState<{ article: ArticleText; key: string } | null>(null);
  const [saved, setSaved] = useState<SavedExtraction | null>(null);
  const [selectedId, setSelectedId] = useState('');
  const [choosing, setChoosing] = useState(true);
  const selectedHeading = useRef<HTMLHeadingElement>(null);
  const selectedRadio = useRef<HTMLInputElement>(null);
  const [acknowledged, setAcknowledged] = useState(false);
  const [provider, setProvider] = useState<EvidenceProvider>('google_news');
  const [strategy, setStrategy] = useState<QueryStrategy>('llm');
  const [busy, setBusy] = useState<'article' | 'claims' | 'evidence' | 'comparison' | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<FoundEvidence | null>(null);
  const checking = useRef(false);
  const mounted = useRef(true);
  const [sourceProgress, setSourceProgress] = useState<{ index: number; total: number } | null>(null);
  const [comparisons, setComparisons] = useState<Record<string, SourceComparison>>({});
  const selected = saved?.claims.find(claim => claim.id === selectedId);

  useEffect(() => {
    mounted.current = true;
    return () => { mounted.current = false; };
  }, []);

  useEffect(() => {
    if (selectedId) (choosing ? selectedRadio.current : selectedHeading.current)?.focus();
  }, [selectedId, choosing]);

  async function extract(retry?: { article: ArticleText; key: string }) {
    if (!workflow || busy) return;
    const validation = validateCheckInput(url, 'article_link');
    if (!retry && !validation.ok) { setError(validation.message); return; }
    setError(null); setResult(null); setComparisons({}); setSaved(null); setSelectedId(''); setChoosing(true); setAcknowledged(false);
    try {
      let attempt = retry;
      if (!attempt) {
        setPending(null); setBusy('article');
        const article = await workflow.extractArticle(validation.ok ? validation.value : url);
        attempt = { article, key: crypto.randomUUID() };
        setPending(attempt);
      }
      setBusy('claims');
      setSaved(await workflow.extractClaims(attempt.article.text, attempt.key));
    } catch (error) { setError(error instanceof Error ? error.message : 'This step could not finish. Try again when ready.'); }
    finally { setBusy(null); }
  }

  async function checkClaim(claim: SavedClaim, acknowledge = false) {
    if (!workflow || !saved || !pending || !mounted.current || checking.current || (claim.needsReview && !acknowledge)) return;
    checking.current = true;
    setBusy('evidence'); setError(null); setResult(null); setComparisons({}); setSourceProgress(null);
    try {
      const found = await workflow.retrieve({ contentId: saved.contentId, claim, provider,
        queryStrategy: strategy, acknowledgeReviewWarnings: claim.needsReview && acknowledge,
        originUrl: pending.article.finalUrl });
      if (!mounted.current) return;
      setResult(found);
      if (found.status !== 'ok' || found.passages.length === 0 || claim.needsReview) return;
      const urls = Array.from(new Set(found.passages.map(passage => passage.sourceUrl))).slice(0, 3);
      for (const [index, url] of urls.entries()) {
        setBusy('comparison'); setSourceProgress({ index: index + 1, total: urls.length });
        const comparison = await workflow.classify({ contentId: saved.contentId, claim,
          url, originUrl: pending.article.finalUrl });
        if (!mounted.current) return;
        setComparisons(current => ({ ...current, [url]: comparison }));
        if (comparison.status !== 'ok') break;
      }
    } catch (error) { if (mounted.current) setError(error instanceof Error ? error.message : 'Checking could not finish. Earlier results are kept.'); }
    finally { checking.current = false; if (mounted.current) { setBusy(null); setSourceProgress(null); } }
  }

  if (!workflow) return <p role="alert">Source finding is unavailable.</p>;
  return (
    <div className="min-h-[calc(100vh-64px)] bg-canvas-soft">
      <div className="mesh px-4 py-12 sm:px-6">
        <div className="mx-auto max-w-2xl">
          <header className="text-center">
            <h1 className="text-4xl font-light tracking-tight text-ink sm:text-5xl">What do the sources say?</h1>
            <p className="mt-3 text-lg font-light text-ink-secondary">Choose one claim. We will find sources and check what they say about it.</p>
          </header>

          <details className="mt-8 rounded-xl border border-hairline bg-canvas p-6 shadow-float sm:p-8" open={!selected || choosing}>
            <summary className="cursor-pointer rounded-sm text-ink hover:text-primary focus-visible:outline-2 focus-visible:outline-primary"><h2 id="article-heading" className="inline text-xl">{selected && !choosing ? 'Article and extracted text' : 'Add an article'}</h2></summary>
            <form className="mt-6" onSubmit={event => { event.preventDefault(); void extract(); }}>
              <ContentKindSelector value="article_link" onChange={() => {}} lockedKinds={LIVE_LOCKED_KINDS} />
              <label htmlFor="evidence-article" className="mb-2 block text-sm font-medium text-ink">Article URL</label>
              <input id="evidence-article" type="url" value={url} disabled={busy !== null}
                placeholder="https://publisher.com/article" aria-describedby="evidence-article-help" className={control}
                onChange={event => { setUrl(event.target.value); setPending(null); setSaved(null); setSelectedId(''); setChoosing(true); setAcknowledged(false); setResult(null); setComparisons({}); setError(null); }} />
              <p id="evidence-article-help" className="mt-2 text-xs text-ink-mute">{LIVE_ARTICLE_LINK_HELP}</p>

              <div className="mt-6 flex items-center justify-between border-t border-hairline pt-6">
                <div>
                  <span id="live-author-switch-label" className="block text-sm font-medium text-ink">I wrote this</span>
                  <span className="mt-0.5 flex items-center gap-1 text-xs text-ink-mute">
                    <Lock size={ICON_SIZE_SM} strokeWidth={ICON_STROKE} aria-hidden="true" className="shrink-0" />
                    <span>{COMING_SOON}</span>
                  </span>
                </div>
                <button
                  type="button"
                  role="switch"
                  aria-checked="false"
                  aria-disabled="true"
                  aria-labelledby="live-author-switch-label"
                  onClick={event => event.preventDefault()}
                  className="relative inline-flex h-6 w-11 shrink-0 cursor-not-allowed rounded-pill border-2 border-transparent bg-ink-mute transition-colors duration-200 ease-in-out motion-reduce:transition-none focus:outline-none focus:ring-2 focus:ring-primary-soft"
                >
                  <span
                    aria-hidden="true"
                    className="pointer-events-none inline-block h-5 w-5 translate-x-0 transform rounded-pill bg-canvas shadow ring-0 transition duration-200 ease-in-out motion-reduce:transition-none"
                  />
                </button>
              </div>

              <button type="submit" disabled={busy !== null} className={`${button} mt-8 w-full`}>Extract article and Claims</button>
              <p className="mt-4 text-center text-xs text-ink-mute">Only approved Sources can supply Evidence.</p>
            </form>
            {pending && <details className="mt-4 text-sm text-ink-secondary">
              <summary className="cursor-pointer rounded-sm hover:text-primary focus-visible:outline-2 focus-visible:outline-primary">Read extracted Article Text ({pending.article.wordCount} words)</summary>
              <p className="mt-3 max-h-72 overflow-auto whitespace-pre-wrap leading-relaxed">{pending.article.text}</p>
            </details>}
            {pending && !saved && !busy && <button type="button" className={`${button} mt-4`} onClick={() => void extract(pending)}>Retry Claims</button>}
          </details>
        </div>
      </div>

      <div className="px-4 pb-10 pt-6 sm:px-6">
        <div className="mx-auto max-w-4xl space-y-6">
          {busy && <p role="status" className="text-sm font-medium text-primary">{busy === 'article' ? 'Reading article...' : busy === 'claims' ? 'Extracting and saving Claims...' : busy === 'comparison' ? `Checking source ${sourceProgress?.index} of ${sourceProgress?.total}...` : 'Finding evidence for this claim...'}</p>}
          {error && <p role="alert" className="rounded-lg border border-hairline bg-canvas p-4 text-ink">{error}</p>}

        {saved && <div className="space-y-6">
          {choosing ? <section className={`${panel} min-w-0`} aria-labelledby="claims-heading">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 id="claims-heading" className="text-xl text-ink">Choose one claim</h2>
              {selected && <button type="button" className="inline-flex min-h-11 items-center rounded-sm text-sm font-medium text-primary underline underline-offset-4 hover:text-primary-deep focus-visible:outline-2 focus-visible:outline-primary" onClick={() => setChoosing(false)}>Back to sources</button>}
            </div>
            <p role="status" className="mt-2 text-sm text-ink-secondary">{saved.claims.length} {saved.claims.length === 1 ? 'Claim' : 'Claims'} saved. Review notes remain attached to their original text.</p>
            {saved.claims.length === 0 && <p className="mt-4 text-ink">No checkable Claims were found. Try another article.</p>}
            <fieldset disabled={busy !== null} className="mt-4 max-h-96 space-y-3 overflow-y-auto">
              <legend className="sr-only">Select a saved Claim</legend>
              {saved.claims.map((claim, index) => <label key={claim.id} className={`flex cursor-pointer items-start gap-3 rounded-lg border p-3 transition-colors hover:border-primary ${claim.id === selectedId ? 'border-primary bg-canvas-soft' : 'border-hairline-input'}`}>
                <input type="radio" name="saved-claim" aria-label={claim.claimText} value={claim.id}
                  ref={selectedId === claim.id ? selectedRadio : undefined} checked={selectedId === claim.id} className="mt-1 shrink-0 accent-primary focus-visible:outline-2 focus-visible:outline-primary"
                  onChange={() => { setSelectedId(claim.id); setChoosing(false); setAcknowledged(false); setResult(null); setComparisons({}); setError(null); void checkClaim(claim); }} />
                <span className="min-w-0">
                  <span className="block text-xs text-ink-secondary">Claim {index + 1}{claim.needsReview ? ' · Review notes' : ''}</span>
                  <span className="mt-1 block whitespace-pre-wrap text-sm leading-relaxed text-ink">{claim.claimText}</span>
                </span>
              </label>)}
            </fieldset>

          </section> : selected && <section className={`${panel} min-w-0`} aria-labelledby="selected-heading">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 ref={selectedHeading} tabIndex={-1} id="selected-heading" className="rounded-sm text-sm font-medium text-ink-secondary focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-primary">Selected claim</h2>
              <button type="button" disabled={busy !== null} onClick={() => setChoosing(true)} className="min-h-11 rounded-pill border border-primary px-4 py-2 text-sm font-medium text-primary transition-colors hover:bg-canvas-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:cursor-not-allowed disabled:opacity-50 motion-reduce:transition-none">Change claim</button>
            </div>
            <p className="mt-4 max-w-3xl whitespace-pre-wrap break-words text-xl font-medium leading-relaxed text-ink sm:text-2xl">{selected.claimText}</p>
            {selected && <details className="mt-5 border-t border-hairline pt-4 text-sm text-ink-secondary">
              <summary className="cursor-pointer rounded-sm font-medium hover:text-primary focus-visible:outline-2 focus-visible:outline-primary">Read the claim in context</summary>
              <div className="mt-4 space-y-4">
              {selected.previousSentence && <div><h3 className="font-medium text-ink">Preceding context</h3><p className="mt-1 whitespace-pre-wrap leading-relaxed">{selected.previousSentence}</p></div>}
              <div><h3 className="font-medium text-ink">Source sentence</h3><p className="mt-1 whitespace-pre-wrap leading-relaxed">{selected.originalSentence}</p></div>
              {selected.proposalSpans && selected.proposalSpans.length > 0 && <details>
                <summary className="cursor-pointer rounded-sm hover:text-primary focus-visible:outline-2 focus-visible:outline-primary">Proposed parts of the source sentence</summary>
                <ul className="mt-2 list-disc space-y-1 pl-5">{selected.proposalSpans.map((span, index) => <li key={index}>{span.quote}</li>)}</ul>
              </details>}
              </div>
            </details>}
          </section>}

          <section hidden={choosing && Boolean(selected)} className="min-w-0 py-2" aria-labelledby="evidence-heading">
            <h2 id="evidence-heading" className="text-2xl text-ink">Evidence for this claim</h2>
            {!selected && <p className="mt-3 text-sm text-ink-secondary">Choose one saved Claim to start finding sources.</p>}
            {selected?.needsReview && <div className="mt-4 rounded-lg border border-hairline bg-canvas-soft p-4 text-sm text-ink">
              <h3 className="font-medium">Review notes</h3>
              <ul className="mt-2 list-disc space-y-1 pl-5">{selected.reviewReasons.map(reason => <li key={reason}>{notes[reason] ?? 'Additional source wording needs review.'}</li>)}</ul>
              <p className="mt-3">This claim needs review. You can look for sources, but labels will wait until review is resolved.</p>
              <label className="mt-3 flex cursor-pointer items-start gap-2">
                <input type="checkbox" checked={acknowledged} disabled={busy !== null}
                  className="mt-1 accent-primary focus-visible:outline-2 focus-visible:outline-primary"
                  onChange={event => { setAcknowledged(event.target.checked); setResult(null); setComparisons({}); if (event.target.checked && selected) void checkClaim(selected, true); }} />
                <span>I understand these review notes and want to find sources.</span>
              </label>
            </div>}
            <details className="mt-4 text-sm text-ink-secondary">
              <summary className="w-fit cursor-pointer rounded-sm hover:text-primary focus-visible:outline-2 focus-visible:outline-primary">Advanced options</summary>
            <fieldset disabled={busy !== null} className="mt-3 grid gap-3 sm:grid-cols-2">
              <legend className="sr-only">Choose a search service and method</legend>
              <label className="text-sm text-ink">Search provider
                <select value={provider} className={`${control} mt-1`} onChange={event => { setProvider(event.target.value as EvidenceProvider); }}>
                  <option value="google_news">Google News (experimental)</option><option value="newsapi">NewsAPI</option>
                  <option value="newsdata">NewsData</option><option value="wikipedia">Wikipedia (background discovery)</option>
                </select>
              </label>
              <label className="text-sm text-ink">Query method
                <select value={strategy} className={`${control} mt-1`} onChange={event => { setStrategy(event.target.value as QueryStrategy); }}>
                  <option value="llm">Short AI query</option><option value="deterministic">Exact keyword query</option>
                </select>
              </label>
            </fieldset>
              <p className="mt-3 text-xs">Changes apply the next time you check. No extra search starts here.</p>
            </details>
            {selected && busy === null && (result || error) && <button type="button" className={`${button} mt-4`} disabled={selected.needsReview && !acknowledged} onClick={() => void checkClaim(selected, acknowledged)}>Check again</button>}

            {result && <div className="mt-6 space-y-4" aria-live="polite">
              {result.status === 'could_not_finish' ? <div role="alert"><h3 className="font-medium text-ink">Search could not finish</h3><p className="mt-1 text-sm text-ink-secondary">{failureMessage(result)}</p></div>
                : <h3 className="font-medium text-ink">{result.outcome === 'partial' ? 'Some sources found; search incomplete' : result.outcome === 'no_usable_passages' ? 'No usable evidence found' : 'Sources found'}</h3>}
              {result.outcome === 'no_usable_passages' && <p className="text-sm leading-relaxed text-ink-secondary">We could not find usable quotes for this claim in this search. No label was generated.</p>}
              {result.passages.length > 0 && <SourceResults passages={result.passages} comparisons={comparisons}
                needsReview={selected?.needsReview ?? true} />}
              {result.problems.length > 0 && <div className="text-sm text-ink-secondary"><h4 className="font-medium text-ink">Pages that could not be used</h4><ul className="mt-2 list-disc space-y-1 pl-5">{result.problems.map((message, index) => <li key={index}>{message}</li>)}</ul></div>}
              {result.originalExcluded && <p className="text-sm text-ink-secondary">The original article was excluded from these results.</p>}
              <p className="text-sm leading-relaxed text-ink-secondary">Different pages may repeat the same reporting. Missing results do not mean a claim is false.</p>
              {result.coverageNote && <details className="text-xs text-ink-secondary"><summary className="cursor-pointer rounded-sm hover:text-primary focus-visible:outline-2 focus-visible:outline-primary">Search coverage limits</summary><p className="mt-2 leading-relaxed">{result.coverageNote}</p></details>}
            </div>}
          </section>
        </div>}
        </div>
      </div>
    </div>
  );
}
