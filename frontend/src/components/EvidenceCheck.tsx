'use client';

import { Suspense, useCallback, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { ArrowLeft, CircleAlert, Link2, Lock } from 'lucide-react';
import { getDataSource } from '@/lib/data-source';
import { validateCheckInput, validateTextCheckInput } from '@/lib/check-input';
import type { ContentKind } from '@/lib/contract';
import {
  COMING_SOON,
  ICON_SIZE_SM,
  ICON_STROKE,
  LIVE_ARTICLE_LINK_HELP,
  LIVE_LOCKED_KINDS,
  LIVE_TYPED_TEXT_HELP,
  VERDICT_ICON,
} from '@/lib/vocabulary';
import {
  ARTICLE_CAP_CHARS,
  ARTICLE_CAP_MESSAGE,
  type ArticleText,
  type EvidenceCheckOk,
  type FollowUpQuestion,
  type SavedExtraction,
  type SavedClaim,
} from '@/lib/evidence-contract';
import { ContentKindSelector } from './ContentKindSelector';
import { ExampleResult } from './ExampleResult';
import { LiveEvidenceResult } from './LiveEvidenceResult';

type ClaimCheckState =
  | { status: 'running' }
  | { status: 'done'; data: EvidenceCheckOk }
  | { status: 'failed'; message: string };

const FAILURE_REASON_MESSAGES: Record<string, string> = {
  provider_not_configured: 'Web search is not set up on this computer yet.',
  provider_denied: 'The search service did not accept our key.',
  provider_rate_limited: 'The search service is busy, or its free limit is used up. Try again later.',
  provider_unavailable: 'The search service is not answering.',
  provider_timeout: 'This step took too long. Try again.',
  check_timeout: 'This step took too long. Try again.',
  provider_invalid_response: 'The search service sent an answer we could not read.',
  judge_input_too_large: 'This claim is too long to check.',
  busy: 'The app is busy. Try again in a moment.',
};

const FORBIDDEN_UI_WORDS = /\b(tavily|groq|google news|judge)\b/i;

function couldNotFinishMessage(reason: string, message: string): string {
  if (reason in FAILURE_REASON_MESSAGES) return FAILURE_REASON_MESSAGES[reason];
  if (reason.startsWith('judge_')) return 'The reading step could not finish. Try again.';
  const trimmed = message.trim();
  if (trimmed.length > 0 && Array.from(trimmed).length <= 200 && !FORBIDDEN_UI_WORDS.test(trimmed)) {
    return trimmed;
  }
  return 'Something went wrong. Try again.';
}

function validSearchUrl(raw: string | null): string {
  if (!raw) return '';
  const result = validateCheckInput(raw, 'article_link');
  return result.ok ? result.value : '';
}

function UrlPrefill({ onUrl }: { onUrl: (value: string) => void }) {
  const searchParams = useSearchParams();
  const rawUrl = searchParams.get('url');
  const applied = useRef(false);

  useEffect(() => {
    if (applied.current) return;
    applied.current = true;
    const valid = validSearchUrl(rawUrl);
    if (valid) onUrl(valid);
  }, [rawUrl, onUrl]);

  return null;
}

function articleHost(rawUrl: string | undefined): string {
  if (!rawUrl) return '';
  try {
    return new URL(rawUrl).hostname.replace(/^www\./, '');
  } catch {
    return '';
  }
}

const button = 'min-h-11 rounded-md bg-primary px-5 py-2.5 text-sm font-semibold text-on-primary hover:bg-primary-deep active:bg-primary-press transition-colors motion-reduce:transition-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:opacity-50 disabled:cursor-not-allowed';
const secondaryButton = 'min-h-11 rounded-md border border-primary-subdued px-5 py-2.5 text-sm font-semibold text-primary transition-colors hover:bg-canvas-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:cursor-not-allowed disabled:opacity-50 motion-reduce:transition-none';
const control = 'min-h-11 w-full rounded-md border border-hairline-input bg-canvas px-3.5 py-2.5 text-sm text-ink placeholder:text-ink-mute focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:opacity-60';

export function EvidenceCheck() {
  const [workflow] = useState(() => getDataSource().evidence);
  const [contentKind, setContentKind] = useState<ContentKind>('article_link');
  const [url, setUrl] = useState('');
  const [typedText, setTypedText] = useState('');
  const userTyped = useRef(false);
  const handlePrefillUrl = useCallback((value: string) => {
    if (!userTyped.current) {
      setUrl(current => current || value);
    }
  }, []);
  // ponytail: retry and selection state are in memory; revisit when resuming a check after page refresh is scoped.
  const [pending, setPending] = useState<{ article: ArticleText; key: string; pastedUrl: string } | null>(null);
  const [pendingTyped, setPendingTyped] = useState<{ text: string; key: string; fromFollowUp?: boolean } | null>(null);
  const [submittedMode, setSubmittedMode] = useState<'link' | 'typed'>('link');
  const [submittedTypedText, setSubmittedTypedText] = useState('');
  const [followUpQuestions, setFollowUpQuestions] = useState<FollowUpQuestion[] | null>(null);
  const [followUpAnswers, setFollowUpAnswers] = useState<string[]>([]);
  const [followUpErrors, setFollowUpErrors] = useState<(string | null)[]>([]);
  const [saved, setSaved] = useState<SavedExtraction | null>(null);
  const [selectedId, setSelectedId] = useState('');
  const [choosing, setChoosing] = useState(true);
  const typedTextRef = useRef<HTMLTextAreaElement>(null);
  const [focusTypedSeq, setFocusTypedSeq] = useState(0);
  const followUpHeadingRef = useRef<HTMLHeadingElement>(null);
  const followUpInputRefs = useRef<(HTMLInputElement | null)[]>([]);
  const claimsHeading = useRef<HTMLHeadingElement>(null);
  const selectedHeading = useRef<HTMLHeadingElement>(null);
  const [busy, setBusy] = useState<'article' | 'claims' | 'evidence' | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [checksByClaim, setChecksByClaim] = useState<Record<string, ClaimCheckState>>({});
  const checking = useRef(false);
  const checkRunId = useRef(0);
  const mounted = useRef(true);
  const selected = saved?.claims.find(claim => claim.id === selectedId);
  const currentCheck = selectedId ? checksByClaim[selectedId] ?? null : null;

  useEffect(() => {
    mounted.current = true;
    return () => { mounted.current = false; };
  }, []);

  useEffect(() => {
    if (selectedId) (choosing ? claimsHeading.current : selectedHeading.current)?.focus();
  }, [selectedId, choosing]);

  useEffect(() => {
    if (followUpQuestions) followUpHeadingRef.current?.focus();
  }, [followUpQuestions]);

  useEffect(() => {
    if (focusTypedSeq > 0 && busy === null && !saved && contentKind === 'claim_or_text') {
      typedTextRef.current?.focus();
    }
  }, [focusTypedSeq, busy, saved, contentKind]);

  function clearFollowUp() {
    setFollowUpQuestions(null);
    setFollowUpAnswers([]);
    setFollowUpErrors([]);
  }

  function resetToFirstScreen(keepTyped = false) {
    checkRunId.current += 1;
    checking.current = false;
    setPending(null);
    setPendingTyped(null);
    clearFollowUp();
    setSaved(null);
    setSelectedId('');
    setChoosing(true);
    setChecksByClaim({});
    setError(null);
    setBusy(null);
    if (!keepTyped) {
      userTyped.current = true;
      setUrl('');
      setTypedText('');
      setSubmittedMode('link');
      setSubmittedTypedText('');
    }
  }

  async function extract(retry?: { article: ArticleText; key: string; pastedUrl: string }) {
    if (!workflow || busy) return;
    if (!retry && contentKind === 'claim_or_text') {
      const validation = validateTextCheckInput(typedText);
      if (!validation.ok) { setError(validation.message); return; }
      if (validation.mode === 'text') {
        await runTypedExtract({ text: validation.value, key: crypto.randomUUID() });
        return;
      }
      await runLinkExtract(validation.value);
      return;
    }
    const validation = validateCheckInput(url, 'article_link');
    if (!retry && !validation.ok) { setError(validation.message); return; }
    await runLinkExtract(validation.ok ? validation.value : url, retry);
  }

  async function runLinkExtract(pastedUrl: string, retry?: { article: ArticleText; key: string; pastedUrl: string }) {
    if (!workflow) return;
    setSubmittedMode('link'); setSubmittedTypedText(''); setPendingTyped(null); clearFollowUp();
    setError(null); setChecksByClaim({}); setSaved(null); setSelectedId(''); setChoosing(true);
    try {
      let attempt = retry;
      if (!attempt) {
        setPending(null); setBusy('article');
        const article = await workflow.extractArticle(pastedUrl);
        if (Array.from(article.text).length > ARTICLE_CAP_CHARS) {
          setError(ARTICLE_CAP_MESSAGE);
          return;
        }
        attempt = { article, key: crypto.randomUUID(), pastedUrl };
        setPending(attempt);
      }
      setBusy('claims');
      setSaved(await workflow.extractClaims(attempt.article.text, attempt.key));
    } catch (error) {
      if (error instanceof Error && error.message === ARTICLE_CAP_MESSAGE) setPending(null);
      setError(error instanceof Error ? error.message : 'This step could not finish. Try again when ready.');
    }
    finally { setBusy(null); }
  }

  async function runTypedExtract(attempt: { text: string; key: string; fromFollowUp?: boolean }) {
    if (!workflow || busy) return;
    setSubmittedMode('typed');
    if (!attempt.fromFollowUp) {
      setSubmittedTypedText(attempt.text);
      clearFollowUp();
    }
    setPending(null); setPendingTyped(attempt);
    setError(null); setChecksByClaim({}); setSaved(null); setSelectedId(''); setChoosing(true);
    let nextError: string | null = null;
    let shouldFocusTyped = false;
    try {
      setBusy('claims');
      const result = await workflow.extractClaims(attempt.text, attempt.key, 'typed');
      if (result.claims.length > 0) {
        clearFollowUp();
        setSubmittedTypedText(attempt.text);
        setPendingTyped(null);
        setSaved(result);
      } else if (!attempt.fromFollowUp && result.followUpQuestions && result.followUpQuestions.length > 0) {
        setPendingTyped(null);
        setFollowUpQuestions(result.followUpQuestions);
        setFollowUpAnswers(result.followUpQuestions.map(() => ''));
        setFollowUpErrors(result.followUpQuestions.map(() => null));
      } else {
        setPendingTyped(null);
        clearFollowUp();
        nextError =
          attempt.fromFollowUp && result.hasUnclearSkipped
            ? "We still can't check this. Add more detail to your text."
            : result.hasUnclearSkipped
              ? 'Tell us who, where and when, then try again.'
              : result.removedClaimsCount > 0
                ? 'We could not turn your text into a claim. Try writing it another way.'
                : 'Nothing here to fact check.';
        shouldFocusTyped = true;
      }
    } catch (error) {
      nextError = error instanceof Error ? error.message : 'This step could not finish. Try again when ready.';
    }
    finally {
      setBusy(null);
      if (nextError !== null) setError(nextError);
      if (shouldFocusTyped) setFocusTypedSeq(n => n + 1);
    }
  }

  async function handleFollowUpContinue() {
    if (!workflow || busy || !followUpQuestions) return;
    const nextErrors = followUpQuestions.map((q, i) =>
      q.required && !(followUpAnswers[i] ?? '').trim() ? 'Please fill this in.' : null
    );
    const firstMissing = nextErrors.findIndex(msg => msg !== null);
    if (firstMissing >= 0) {
      setFollowUpErrors(nextErrors);
      followUpInputRefs.current[firstMissing]?.focus();
      return;
    }
    const detailLines = followUpQuestions
      .map((q, i) => ({ question: q.text, answer: (followUpAnswers[i] ?? '').trim() }))
      .filter(pair => pair.answer.length > 0)
      .map(pair => `${pair.question} ${pair.answer}`);
    const baseText = submittedTypedText || typedText.normalize('NFKC').trim();
    const joined = detailLines.length > 0
      ? `${baseText}\n\nExtra details:\n${detailLines.join('\n')}`
      : baseText;
    const validation = validateTextCheckInput(joined);
    if (!validation.ok) {
      setError(validation.message);
      return;
    }
    await runTypedExtract({ text: validation.value, key: crypto.randomUUID(), fromFollowUp: true });
  }

  async function checkClaim(claim: SavedClaim) {
    if (!workflow || !saved || (submittedMode === 'link' && !pending) || !mounted.current || checking.current) return;
    const runId = checkRunId.current;
    checking.current = true;
    setBusy('evidence'); setError(null);
    setChecksByClaim(current => ({ ...current, [claim.id]: { status: 'running' } }));
    selectedHeading.current?.focus();
    try {
      const checked = await workflow.checkEvidence({
        contentId: saved.contentId,
        claimId: claim.id,
        originUrl: submittedMode === 'typed' ? null : pending?.pastedUrl ?? null,
      });
      if (!mounted.current || runId !== checkRunId.current) return;
      if (checked.status === 'ok') {
        setChecksByClaim(current => ({ ...current, [claim.id]: { status: 'done', data: checked } }));
      } else {
        setChecksByClaim(current => ({
          ...current,
          [claim.id]: {
            status: 'failed',
            message: couldNotFinishMessage(checked.reason, checked.message),
          },
        }));
      }
    } catch (err) {
      if (mounted.current && runId === checkRunId.current) {
        setChecksByClaim(current => ({
          ...current,
          [claim.id]: {
            status: 'failed',
            message: err instanceof Error ? err.message : 'This step could not finish. Try again when ready.',
          },
        }));
      }
    }
    finally {
      if (runId === checkRunId.current) {
        checking.current = false;
        if (mounted.current) { setBusy(null); }
      }
    }
  }

  if (!workflow) return <p role="alert">Source finding is unavailable.</p>;

  const host = articleHost(pending?.article.finalUrl || pending?.pastedUrl);

  return (
    <div className="min-h-[calc(100vh-64px)] bg-canvas">
      <Suspense fallback={null}>
        <UrlPrefill onUrl={handlePrefillUrl} />
      </Suspense>
      {!saved && (
        <div className="mesh px-4 py-10 sm:px-6 lg:py-16">
          <div className="mx-auto grid max-w-[1160px] grid-cols-1 items-center gap-10 lg:grid-cols-[1.1fr_1fr] lg:gap-16">
            <div>
              <header>
                <h1 className="text-[40px] font-light leading-[1.05] tracking-[-0.03em] text-ink sm:text-[56px]">What do the sources say?</h1>
                <p className="mt-4 text-base font-normal text-ink-secondary sm:text-lg">Choose one claim. We will find sources and check what they say about it.</p>
              </header>
              <div className="mt-8">
                <form noValidate onSubmit={event => { event.preventDefault(); void extract(); }}>
                  <ContentKindSelector
                    value={contentKind}
                    disabled={busy !== null}
                    onChange={kind => {
                      setContentKind(kind);
                      setPending(null);
                      setPendingTyped(null);
                      clearFollowUp();
                      setError(null);
                    }}
                    lockedKinds={LIVE_LOCKED_KINDS}
                  />
                  {contentKind === 'article_link' ? (
                    <>
                      <label htmlFor="evidence-article" className="mb-2 block text-sm font-semibold text-ink">Article URL</label>
                      <div className="flex flex-col gap-2.5 sm:flex-row">
                        <input id="evidence-article" type="url" value={url} disabled={busy !== null}
                          placeholder="https://publisher.com/article" aria-describedby="evidence-article-help" className={`${control} sm:flex-1`}
                          onChange={event => { userTyped.current = true; setUrl(event.target.value); setPending(null); setSaved(null); setSelectedId(''); setChoosing(true); setChecksByClaim({}); setError(null); }} />
                        <button type="submit" disabled={busy !== null} className={`${button} shrink-0 whitespace-nowrap`}>Extract article and Claims</button>
                      </div>
                    </>
                  ) : (
                    <>
                      <label htmlFor="evidence-typed-text" className="mb-2 block text-sm font-semibold text-ink">Your text</label>
                      <textarea
                        ref={typedTextRef}
                        id="evidence-typed-text"
                        rows={4}
                        value={typedText}
                        disabled={busy !== null}
                        placeholder="Paste a claim or short message to check..."
                        aria-describedby="evidence-typed-help"
                        className={`${control} resize-y`}
                        onChange={event => {
                          setTypedText(event.target.value);
                          setPendingTyped(null);
                          clearFollowUp();
                          setSaved(null);
                          setSelectedId('');
                          setChoosing(true);
                          setChecksByClaim({});
                          setError(null);
                        }}
                      />
                      <div className="mt-2.5">
                        <button type="submit" disabled={busy !== null} className={`${button} shrink-0 whitespace-nowrap`}>Find claims</button>
                      </div>
                    </>
                  )}
                  {(busy === 'article' || busy === 'claims') && (
                    <p role="status" className="mt-2.5 text-sm font-medium text-primary">
                      {busy === 'article'
                        ? 'Reading article...'
                        : submittedMode === 'typed'
                          ? 'Finding claims...'
                          : 'Extracting and saving Claims...'}
                    </p>
                  )}
                  {(error || (!busy && (pending || pendingTyped))) && (
                    <div className="mt-2.5 flex flex-wrap items-center gap-3">
                      {error && (
                        <p role="alert" className="flex items-center gap-1.5 text-sm font-medium text-ink">
                          <CircleAlert size={ICON_SIZE_SM} strokeWidth={ICON_STROKE} aria-hidden="true" className="shrink-0" />
                          <span>{error}</span>
                        </p>
                      )}
                      {!busy && (pending || pendingTyped) && (
                        <button
                          type="button"
                          className={button}
                          onClick={() => {
                            if (pending) void extract(pending);
                            else if (pendingTyped) void runTypedExtract(pendingTyped);
                          }}
                        >
                          Retry Claims
                        </button>
                      )}
                    </div>
                  )}
                  <p
                    id={contentKind === 'article_link' ? 'evidence-article-help' : 'evidence-typed-help'}
                    className="mt-2.5 text-xs text-ink-secondary"
                  >
                    {contentKind === 'article_link' ? LIVE_ARTICLE_LINK_HELP : LIVE_TYPED_TEXT_HELP}
                  </p>
                </form>

                {contentKind === 'claim_or_text' && followUpQuestions && (
                  <section
                    aria-labelledby="followup-heading"
                    className="mt-5 rounded-xl border border-hairline bg-canvas p-4 shadow-float sm:p-5"
                  >
                    <p role="status" className="sr-only">
                      We need a bit more detail before checking this.
                    </p>
                    <h2
                      ref={followUpHeadingRef}
                      id="followup-heading"
                      tabIndex={-1}
                      className="rounded-sm text-base font-semibold tracking-normal text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
                    >
                      We need a bit more
                    </h2>
                    <form
                      noValidate
                      className="mt-3 space-y-3"
                      onSubmit={event => {
                        event.preventDefault();
                        void handleFollowUpContinue();
                      }}
                    >
                      {followUpQuestions.map((question, index) => {
                        const fieldId = `followup-q-${index}`;
                        const errorId = `${fieldId}-error`;
                        const fieldError = followUpErrors[index];
                        return (
                          <div key={`${index}-${question.text}`}>
                            <label htmlFor={fieldId} className="mb-1.5 block text-sm font-medium text-ink">
                              {question.text}{' '}
                              <span className="font-normal text-ink-secondary">
                                {question.required ? '(needed)' : '(optional)'}
                              </span>
                            </label>
                            <input
                              ref={el => { followUpInputRefs.current[index] = el; }}
                              id={fieldId}
                              type="text"
                              maxLength={100}
                              value={followUpAnswers[index] ?? ''}
                              disabled={busy !== null}
                              aria-required={question.required || undefined}
                              aria-invalid={fieldError ? 'true' : undefined}
                              aria-describedby={fieldError ? errorId : undefined}
                              className={control}
                              onChange={event => {
                                const nextVal = event.target.value;
                                setFollowUpAnswers(prev => prev.map((v, idx) => (idx === index ? nextVal : v)));
                                if (followUpErrors[index]) {
                                  setFollowUpErrors(prev => prev.map((err, idx) => (idx === index ? null : err)));
                                }
                              }}
                            />
                            {fieldError && (
                              <p id={errorId} role="alert" className="mt-1 text-sm font-medium text-ink">
                                {fieldError}
                              </p>
                            )}
                          </div>
                        );
                      })}
                      <div>
                        <button type="submit" disabled={busy !== null} className={button}>
                          Continue
                        </button>
                      </div>
                    </form>
                  </section>
                )}

                <div className="mt-5 flex items-center justify-between gap-4 border-t border-hairline pt-4">
                  <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
                    <span id="live-author-switch-label" className="text-sm font-medium text-ink">I wrote this</span>
                    <span className="inline-flex items-center gap-1 text-xs text-ink-secondary">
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
                    className="relative inline-flex h-6 w-11 shrink-0 cursor-not-allowed rounded-pill border-2 border-transparent bg-ink-mute transition-colors duration-200 ease-in-out motion-reduce:transition-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
                  >
                    <span
                      aria-hidden="true"
                      className="pointer-events-none inline-block h-5 w-5 translate-x-0 transform rounded-pill bg-canvas shadow ring-0 transition duration-200 ease-in-out motion-reduce:transition-none"
                    />
                  </button>
                </div>

                <p className="mt-5 text-xs text-ink-secondary">Evidence comes from public web pages. Sources that are on our preferred list are shown first.</p>
                {pending && (
                  <details className="mt-4 text-sm text-ink-secondary">
                    <summary className="cursor-pointer rounded-sm hover:text-primary focus-visible:outline-2 focus-visible:outline-primary">Read extracted Article Text ({pending.article.wordCount} words)</summary>
                    <p className="mt-3 max-h-72 overflow-auto whitespace-pre-wrap leading-relaxed">{pending.article.text}</p>
                  </details>
                )}
              </div>
            </div>
            {!error && <ExampleResult />}
          </div>
        </div>
      )}
      {saved && (
        <div className="min-h-[calc(100vh-64px)] flex flex-col lg:grid lg:grid-cols-[400px_1fr]">
          <div className={`order-2 lg:order-none lg:col-start-1 lg:row-start-1 bg-canvas-soft border-y lg:border-y-0 lg:border-r border-hairline px-4 py-6 sm:px-6 lg:py-8 ${selected && !choosing ? 'hidden lg:block' : ''}`}>
            <div className="space-y-4">
              <div>
                {submittedMode === 'link' && pending && (
                  <p className="text-sm font-semibold text-ink">
                    {host ? `${host} · ` : ''}{pending.article.wordCount} words
                  </p>
                )}
                <div className="mt-1 flex flex-wrap gap-x-2 gap-y-0.5 text-xs text-ink-secondary">
                  <span role={!selected ? 'status' : undefined}>{saved.claims.length} {saved.claims.length === 1 ? 'Claim' : 'Claims'} saved.</span>
                  {saved.removedClaimsCount > 0 && (
                    <span>{saved.removedClaimsCount} {saved.removedClaimsCount === 1 ? 'Claim' : 'Claims'} removed</span>
                  )}
                  {saved.skippedCount > 0 && (
                    <span>{saved.skippedCount} {saved.skippedCount === 1 ? 'statement' : 'statements'} skipped</span>
                  )}
                </div>
              </div>

              {saved.claims.length === 0 ? (
                <p className="text-sm text-ink">
                  {submittedMode === 'typed'
                    ? saved.hasUnclearSkipped
                      ? 'Tell us who, where and when, then try again.'
                      : saved.removedClaimsCount > 0
                        ? 'We could not turn your text into a claim. Try writing it another way.'
                        : 'Nothing here to fact check.'
                    : 'No checkable Claims were found. Try another article.'}
                </p>
              ) : (
                <ul className="space-y-1.5" aria-label="Claims list">
                  {saved.claims.map((claim, index) => {
                    const isSelected = claim.id === selectedId;
                    const claimCheck = checksByClaim[claim.id];
                    const VerdictIcon = claimCheck?.status === 'done' ? VERDICT_ICON[claimCheck.data.verdict] : null;
                    return (
                      <li key={claim.id}>
                        <button
                          type="button"
                          disabled={busy !== null}
                          aria-current={isSelected ? 'true' : undefined}
                          onClick={() => {
                            setSelectedId(claim.id);
                            setChoosing(false);
                            setError(null);
                            if (!checksByClaim[claim.id]) {
                              void checkClaim(claim);
                            }
                          }}
                          className={`grid w-full min-h-11 grid-cols-[20px_1fr] items-start gap-2 rounded-md border px-3 py-2.5 text-left text-[13px] leading-snug transition-colors motion-reduce:transition-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:cursor-not-allowed ${
                            isSelected
                              ? 'border-hairline-input bg-canvas text-ink font-medium'
                              : 'border-transparent text-ink enabled:hover:bg-canvas/70 disabled:text-ink-secondary'
                          }`}
                        >
                          <span aria-hidden="true" className="text-ink-secondary tabular-nums">{index + 1}</span>
                          <span className="min-w-0">
                            <span className="block whitespace-pre-wrap break-words">{claim.claimText}</span>
                            {VerdictIcon && (
                              <>
                                {' '}
                                <span className="mt-1 flex items-center gap-1.5 text-xs font-normal text-ink-secondary">
                                  <VerdictIcon size={ICON_SIZE_SM} strokeWidth={ICON_STROKE} aria-hidden="true" className="shrink-0" />
                                  <span>Checked</span>
                                </span>
                              </>
                            )}
                          </span>
                        </button>
                      </li>
                    );
                  })}
                </ul>
              )}

              {submittedMode === 'typed' ? (
                <button
                  type="button"
                  onClick={() => resetToFirstScreen(true)}
                  className="inline-flex min-h-11 items-center gap-2 rounded-md text-sm font-medium text-primary hover:text-primary-deep focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
                >
                  <ArrowLeft size={16} strokeWidth={ICON_STROKE} aria-hidden="true" className="shrink-0" />
                  <span>Edit your text</span>
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => resetToFirstScreen(false)}
                  className="inline-flex min-h-11 items-center gap-2 rounded-md text-sm font-medium text-primary hover:text-primary-deep focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
                >
                  <Link2 size={16} strokeWidth={ICON_STROKE} aria-hidden="true" className="shrink-0" />
                  <span>Check another article</span>
                </button>
              )}
            </div>
          </div>

          <div className="contents lg:block lg:col-start-2 lg:row-start-1 lg:max-w-[920px] lg:w-full lg:px-14 lg:py-8">
            {choosing || !selected ? (
              <>
                <div className="order-1 px-4 pt-6 pb-4 lg:p-0">
                  <h2
                    ref={claimsHeading}
                    tabIndex={-1}
                    id="claims-heading"
                    className="rounded-sm text-[26px] font-medium leading-[1.3] tracking-[-0.015em] text-ink focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-primary"
                  >
                    {submittedMode === 'typed' ? 'This is what we understood' : 'Choose one claim'}
                  </h2>
                  <p className="mt-2 text-sm text-ink-secondary">
                    The check starts as soon as you pick. Each claim is checked on its own.
                  </p>
                </div>

                {(submittedMode === 'typed' ? submittedTypedText : pending?.article.text) && (
                  <div className="order-3 mx-4 mt-2 border-t-2 border-ink pt-5 pb-10 lg:mx-0 lg:mt-6 lg:pb-0">
                    <h3 className="text-sm font-semibold text-ink">
                      {submittedMode === 'typed' ? 'Your text' : 'Article text we read'}
                    </h3>
                    <div className="mt-3 space-y-3 text-sm leading-relaxed text-ink">
                      {(submittedMode === 'typed' ? submittedTypedText : pending?.article.text ?? '')
                        .split(/\r?\n+/)
                        .filter(paragraph => paragraph.trim().length > 0)
                        .map((paragraph, index) => (
                          <p key={index} className="whitespace-pre-wrap">
                            {paragraph}
                          </p>
                        ))}
                    </div>
                  </div>
                )}
              </>
            ) : (
              <div className="order-3 space-y-6 px-4 py-6 sm:px-6 lg:p-0">
                <button
                  type="button"
                  disabled={busy !== null}
                  onClick={() => setChoosing(true)}
                  className="flex w-full min-h-11 items-center justify-center gap-2 rounded-md border border-primary-subdued bg-canvas px-3.5 py-2 text-sm font-semibold text-primary hover:bg-canvas-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:cursor-not-allowed disabled:opacity-50 lg:hidden"
                >
                  <ArrowLeft size={16} strokeWidth={ICON_STROKE} aria-hidden="true" />
                  <span>All {saved.claims.length} {saved.claims.length === 1 ? 'claim' : 'claims'}</span>
                </button>

                <section className="min-w-0" aria-label="Selected claim">
                  <h2
                    ref={selectedHeading}
                    tabIndex={-1}
                    className="max-w-3xl rounded-sm whitespace-pre-wrap break-words text-[26px] font-medium leading-[1.3] tracking-[-0.015em] text-ink focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-primary"
                  >
                    {selected.claimText}
                  </h2>
                  <details className="mt-2.5 text-xs text-ink-secondary">
                    <summary className="cursor-pointer rounded-sm hover:text-primary focus-visible:outline-2 focus-visible:outline-primary">Read the claim in context</summary>
                    <div className="mt-4 space-y-4 text-sm">
                      {selected.previousSentence && <div><h3 className="font-medium text-ink">Preceding context</h3><p className="mt-1 whitespace-pre-wrap leading-relaxed">{selected.previousSentence}</p></div>}
                      <div><h3 className="font-medium text-ink">Source sentence</h3><p className="mt-1 whitespace-pre-wrap leading-relaxed">{selected.originalSentence}</p></div>
                    </div>
                  </details>
                </section>

                <section className="min-w-0 py-2" aria-labelledby="evidence-heading">
                  <h2 id="evidence-heading" className="sr-only">Evidence for this claim</h2>
                  {currentCheck?.status === 'running' && (
                    <div className="mt-6 space-y-5">
                      <p role="status" className="text-sm font-medium text-primary">
                        Finding evidence for this claim...
                      </p>
                      <div data-loading-skeleton="" aria-hidden="true">
                        <div className="h-[35px] w-full max-w-[309px] rounded-md bg-hairline animate-pulse motion-reduce:animate-none" />
                        <div className="mt-6 border-t-2 border-ink pt-5">
                          <div className="space-y-3 animate-pulse motion-reduce:animate-none">
                            {[0, 1, 2].flatMap(group =>
                              ['w-1/4', 'w-full', 'w-[70%]'].map((width, index) => (
                                <div key={`${group}-${index}`} className={`h-[14px] ${width} rounded-sm bg-hairline`} />
                              ))
                            )}
                          </div>
                        </div>
                      </div>
                      <button type="button" disabled={busy !== null} onClick={() => setChoosing(true)} className={secondaryButton}>Change claim</button>
                    </div>
                  )}

                  <div aria-live="polite">
                    {currentCheck && currentCheck.status !== 'running' && (
                      <div className="mt-6 space-y-4">
                        {currentCheck.status === 'failed'
                          ? <div role="alert" className="space-y-4 rounded-xl border border-hairline bg-canvas p-6 shadow-float">
                              <div>
                                <h3 className="flex items-start gap-2.5 text-[26px] font-medium leading-[1.3] tracking-[-0.015em] text-ink">
                                  <CircleAlert size={ICON_SIZE_SM} strokeWidth={ICON_STROKE} aria-hidden="true" className="mt-2.5 shrink-0" />
                                  <span>We could not finish this check</span>
                                </h3>
                                <p className="mt-2 text-sm text-ink">{currentCheck.message}</p>
                              </div>
                              <div className="flex flex-wrap gap-3">
                                <button type="button" disabled={busy !== null} className={button} onClick={() => void checkClaim(selected)}>Try again</button>
                                <button type="button" disabled={busy !== null} onClick={() => setChoosing(true)} className={secondaryButton}>Change claim</button>
                              </div>
                            </div>
                          : <LiveEvidenceResult
                              data={currentCheck.data}
                              busy={busy !== null}
                              inputKind={submittedMode}
                              onCheckAgain={() => void checkClaim(selected)}
                              onChangeClaim={() => setChoosing(true)}
                            />}
                      </div>
                    )}
                  </div>
                </section>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
