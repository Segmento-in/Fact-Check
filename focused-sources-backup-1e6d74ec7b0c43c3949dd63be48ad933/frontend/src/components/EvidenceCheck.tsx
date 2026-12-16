'use client';

import { useState } from 'react';
import { getDataSource } from '@/lib/data-source';
import { validateCheckInput } from '@/lib/check-input';
import type { ArticleText, EvidenceProvider, FoundEvidence, QueryStrategy, SavedExtraction } from '@/lib/evidence-contract';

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
  const [acknowledged, setAcknowledged] = useState(false);
  const [provider, setProvider] = useState<EvidenceProvider>('google_news');
  const [strategy, setStrategy] = useState<QueryStrategy>('llm');
  const [busy, setBusy] = useState<'article' | 'claims' | 'evidence' | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<FoundEvidence | null>(null);
  const selected = saved?.claims.find(claim => claim.id === selectedId);

  async function extract(retry?: { article: ArticleText; key: string }) {
    if (!workflow || busy) return;
    const validation = validateCheckInput(url, 'article_link');
    if (!retry && !validation.ok) { setError(validation.message); return; }
    setError(null); setResult(null); setSaved(null); setSelectedId(''); setAcknowledged(false);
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

  async function findSources() {
    if (!workflow || !saved || !pending || !selected || busy || (selected.needsReview && !acknowledged)) return;
    setBusy('evidence'); setError(null); setResult(null);
    try {
      setResult(await workflow.retrieve({ contentId: saved.contentId, claim: selected, provider,
        queryStrategy: strategy, acknowledgeReviewWarnings: selected.needsReview && acknowledged,
        originUrl: pending.article.finalUrl }));
    } catch (error) { setError(error instanceof Error ? error.message : 'Source finding could not finish.'); }
    finally { setBusy(null); }
  }

  if (!workflow) return <p role="alert">Source finding is unavailable.</p>;
  return (
    <div className="mesh min-h-[calc(100vh-64px)] px-4 py-10 sm:px-6">
      <div className="mx-auto max-w-5xl space-y-6">
        <header>
          <p className="text-sm font-medium text-primary">Evidence finder</p>
          <h1 className="mt-2 text-4xl text-ink sm:text-5xl">Find sources for a Claim</h1>
          <p className="mt-3 max-w-2xl text-ink-secondary">Paste an article link, choose one Claim, then read passages from approved publishers. Passages need review before any conclusion.</p>
        </header>

        <section className={panel} aria-labelledby="article-heading">
          <h2 id="article-heading" className="text-xl text-ink">1. Add an article</h2>
          <form className="mt-4" onSubmit={event => { event.preventDefault(); void extract(); }}>
            <label htmlFor="evidence-article" className="mb-2 block text-sm font-medium text-ink">Article URL</label>
            <div className="flex flex-col gap-3 sm:flex-row">
              <input id="evidence-article" type="url" value={url} disabled={busy !== null}
                placeholder="https://publisher.com/article" className={control}
                onChange={event => { setUrl(event.target.value); setPending(null); setSaved(null); setSelectedId(''); setAcknowledged(false); setResult(null); setError(null); }} />
              <button type="submit" disabled={busy !== null} className={`${button} shrink-0`}>Extract article and Claims</button>
            </div>
          </form>
          {pending && <details className="mt-4 text-sm text-ink-secondary">
            <summary className="cursor-pointer rounded-sm hover:text-primary focus-visible:outline-2 focus-visible:outline-primary">Read extracted Article Text ({pending.article.wordCount} words)</summary>
            <p className="mt-3 max-h-72 overflow-auto whitespace-pre-wrap leading-relaxed">{pending.article.text}</p>
          </details>}
          {pending && !saved && !busy && <button type="button" className={`${button} mt-4`} onClick={() => void extract(pending)}>Retry Claims</button>}
        </section>

        {busy && <p role="status" className="text-sm font-medium text-primary">{busy === 'article' ? 'Reading article...' : busy === 'claims' ? 'Extracting and saving Claims...' : 'Finding source passages...'}</p>}
        {error && <p role="alert" className="rounded-lg border border-hairline bg-canvas p-4 text-ink">{error}</p>}

        {saved && <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)]">
          <section className={panel} aria-labelledby="claims-heading">
            <h2 id="claims-heading" className="text-xl text-ink">2. Choose one Claim</h2>
            <p role="status" className="mt-2 text-sm text-ink-secondary">{saved.claims.length} {saved.claims.length === 1 ? 'Claim' : 'Claims'} saved. Review notes remain attached to their original text.</p>
            {saved.claims.length === 0 && <p className="mt-4 text-ink">No checkable Claims were found. Try another article.</p>}
            <fieldset disabled={busy !== null} className="mt-4 max-h-96 space-y-3 overflow-y-auto">
              <legend className="sr-only">Select a saved Claim</legend>
              {saved.claims.map((claim, index) => <label key={claim.id} className={`flex cursor-pointer items-start gap-3 rounded-lg border p-3 transition-colors hover:border-primary ${claim.id === selectedId ? 'border-primary bg-canvas-soft' : 'border-hairline-input'}`}>
                <input type="radio" name="saved-claim" aria-label={claim.claimText} value={claim.id}
                  checked={selectedId === claim.id} className="mt-1 shrink-0 accent-primary focus-visible:outline-2 focus-visible:outline-primary"
                  onChange={() => { setSelectedId(claim.id); setAcknowledged(false); setResult(null); setError(null); }} />
                <span className="min-w-0">
                  <span className="block text-xs text-ink-secondary">Claim {index + 1}{claim.needsReview ? ' · Review notes' : ''}</span>
                  <span className="mt-1 block whitespace-pre-wrap text-sm leading-relaxed text-ink">{claim.claimText}</span>
                </span>
              </label>)}
            </fieldset>
            {selected && <div className="mt-5 space-y-4 border-t border-hairline pt-5 text-sm text-ink-secondary">
              {selected.previousSentence && <div><h3 className="font-medium text-ink">Preceding context</h3><p className="mt-1 whitespace-pre-wrap leading-relaxed">{selected.previousSentence}</p></div>}
              <div><h3 className="font-medium text-ink">Source sentence</h3><p className="mt-1 whitespace-pre-wrap leading-relaxed">{selected.originalSentence}</p></div>
              {selected.proposalSpans && selected.proposalSpans.length > 0 && <details>
                <summary className="cursor-pointer rounded-sm hover:text-primary focus-visible:outline-2 focus-visible:outline-primary">Proposed parts of the source sentence</summary>
                <ul className="mt-2 list-disc space-y-1 pl-5">{selected.proposalSpans.map((span, index) => <li key={index}>{span.quote}</li>)}</ul>
              </details>}
            </div>}
          </section>

          <section className={panel} aria-labelledby="evidence-heading">
            <h2 id="evidence-heading" className="text-xl text-ink">3. Read source passages</h2>
            {!selected && <p className="mt-3 text-sm text-ink-secondary">Choose one saved Claim to start finding sources.</p>}
            {selected?.needsReview && <div className="mt-4 rounded-lg border border-hairline bg-canvas-soft p-4 text-sm text-ink">
              <h3 className="font-medium">Review notes</h3>
              <ul className="mt-2 list-disc space-y-1 pl-5">{selected.reviewReasons.map(reason => <li key={reason}>{notes[reason] ?? 'Additional source wording needs review.'}</li>)}</ul>
              <p className="mt-3">Acknowledgement permits finding sources. These notes remain unresolved.</p>
              <label className="mt-3 flex cursor-pointer items-start gap-2">
                <input type="checkbox" checked={acknowledged} disabled={busy !== null}
                  className="mt-1 accent-primary focus-visible:outline-2 focus-visible:outline-primary"
                  onChange={event => { setAcknowledged(event.target.checked); setResult(null); }} />
                <span>I understand these review notes and want to find sources.</span>
              </label>
            </div>}
            <fieldset disabled={busy !== null} className="mt-4 grid gap-3 sm:grid-cols-2">
              <legend className="sr-only">Search options</legend>
              <label className="text-sm text-ink">Search provider
                <select value={provider} className={`${control} mt-1`} onChange={event => { setProvider(event.target.value as EvidenceProvider); setResult(null); }}>
                  <option value="google_news">Google News (experimental)</option><option value="newsapi">NewsAPI</option>
                  <option value="newsdata">NewsData</option><option value="wikipedia">Wikipedia (background discovery)</option>
                </select>
              </label>
              <label className="text-sm text-ink">Query method
                <select value={strategy} className={`${control} mt-1`} onChange={event => { setStrategy(event.target.value as QueryStrategy); setResult(null); }}>
                  <option value="llm">Short AI query</option><option value="deterministic">Exact keyword query</option>
                </select>
              </label>
            </fieldset>
            <button type="button" className={`${button} mt-4`} disabled={busy !== null || !selected || (selected.needsReview && !acknowledged)} onClick={() => void findSources()}>Find sources</button>

            {result && <div className="mt-6 space-y-4" aria-live="polite">
              {result.status === 'could_not_finish' ? <div role="alert"><h3 className="font-medium text-ink">Search could not finish</h3><p className="mt-1 text-sm text-ink-secondary">{failureMessage(result)}</p></div>
                : <h3 className="font-medium text-ink">{result.outcome === 'partial' ? 'Some passages found; search incomplete' : result.outcome === 'no_usable_passages' ? 'No usable passages found in this search' : 'Passages found'}</h3>}
              {result.passages.map(passage => <article key={passage.tag} className="rounded-lg border border-hairline bg-canvas-soft p-4">
                <p className="text-xs font-medium text-primary">{passage.tag} · {passage.sourceDomain}</p>
                <blockquote className="mt-3 whitespace-pre-wrap text-base leading-relaxed text-ink">{passage.text}</blockquote>
                <p className="mt-3 text-xs text-ink-secondary">{passage.pageDate ? `Published: ${passage.pageDate}` : 'Publication date not supplied'}</p>
                <p className="mt-1 text-xs text-ink-secondary">Fetched: <time dateTime={passage.fetchedAt}>{new Date(passage.fetchedAt).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}</time></p>
                <a href={passage.sourceUrl} target="_blank" rel="noopener noreferrer" referrerPolicy="no-referrer" className="mt-3 inline-block rounded-sm text-sm font-medium text-primary underline underline-offset-4 hover:text-primary-deep focus-visible:outline-2 focus-visible:outline-primary">Read source article</a>
              </article>)}
              {result.problems.length > 0 && <div className="text-sm text-ink-secondary"><h4 className="font-medium text-ink">Pages that could not be used</h4><ul className="mt-2 list-disc space-y-1 pl-5">{result.problems.map((message, index) => <li key={index}>{message}</li>)}</ul></div>}
              {result.originalExcluded && <p className="text-sm text-ink-secondary">The original article was excluded from these results.</p>}
              <p className="text-sm text-ink-secondary">Passages are matched by shared words and may miss context. Separate reporting is not confirmed. Missing results do not mean a Claim is false.</p>
              {result.coverageNote && <details className="text-xs text-ink-secondary"><summary className="cursor-pointer rounded-sm hover:text-primary focus-visible:outline-2 focus-visible:outline-primary">Search coverage limits</summary><p className="mt-2 leading-relaxed">{result.coverageNote}</p></details>}
            </div>}
          </section>
        </div>}
      </div>
    </div>
  );
}
