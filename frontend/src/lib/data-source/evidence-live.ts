import type { SensitiveDomain } from '../contract';
import type { EvidenceRequest, EvidenceWorkflow, FoundEvidence, SavedClaim, SourceComparisonRequest, SourceComparison, ComparedQuote } from '../evidence-contract';

const NOTE_ONLY_REASONS = new Set(['unsupported_normalisation']);

function invalid(): never { throw new Error('The service returned an unexpected response. No new results are shown.'); }
function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return invalid();
  return value as Record<string, unknown>;
}
function text(value: unknown): string {
  if (typeof value !== 'string') return invalid();
  return value;
}
function integer(value: unknown): number {
  if (typeof value !== 'number' || !Number.isSafeInteger(value) || value < 0) return invalid();
  return value;
}
function array(value: unknown, maximum: number): unknown[] {
  if (!Array.isArray(value) || value.length > maximum) return invalid();
  return value;
}
function id(value: unknown): string {
  const result = text(value);
  if (!/^[0-9a-f]{32}$/.test(result)) return invalid();
  return result;
}
function link(value: unknown, httpsOnly = true): string {
  const result = text(value);
  try {
    const parsed = new URL(result);
    if (parsed.username || parsed.password || !(httpsOnly ? parsed.protocol === 'https:' : ['http:', 'https:'].includes(parsed.protocol))) return invalid();
  } catch { return invalid(); }
  return result;
}
function domain(value: unknown): SensitiveDomain | null {
  if (value === null) return null;
  if (value !== 'health' && value !== 'elections' && value !== 'money' && value !== 'safety') return invalid();
  return value;
}
function claim(value: unknown): SavedClaim {
  const raw = object(value);
  if (typeof raw.needs_review !== 'boolean') return invalid();
  const reasons = array(raw.review_reasons, 30).map(text);
  const blocking = reasons.some(reason => !NOTE_ONLY_REASONS.has(reason));
  if ((blocking && !raw.needs_review) || (raw.needs_review && reasons.length === 0)) return invalid();
  return {
    id: id(raw.id), claimText: text(raw.claim_text), originalSentence: text(raw.original_sentence),
    previousSentence: text(raw.previous_sentence), placeInContent: integer(raw.place_in_content),
    sensitiveDomain: domain(raw.sensitive_domain), needsReview: raw.needs_review, reviewReasons: reasons,
    proposalSpans: raw.proposal_spans == null ? null : array(raw.proposal_spans, 99).map(value => {
      const span = object(value);
      const start = integer(span.start), end = integer(span.end);
      if (end <= start) return invalid();
      return { quote: text(span.quote), start, end, kind: text(span.kind), sensitiveDomain: domain(span.sensitive_domain) };
    }),
  };
}

function evidence(raw: Record<string, unknown>, input: Pick<EvidenceRequest, 'contentId' | 'claim'>): FoundEvidence {
  if (raw.status !== 'ok' && raw.status !== 'could_not_finish') return invalid();
  if (raw.outcome !== null && raw.outcome !== 'passages_found' && raw.outcome !== 'partial' && raw.outcome !== 'no_usable_passages') return invalid();
  if (raw.content_id != null && raw.content_id !== input.contentId) return invalid();
  if (raw.claim != null && JSON.stringify(claim(raw.claim)) !== JSON.stringify(input.claim)) return invalid();
  if (raw.status === 'ok' && (raw.content_id !== input.contentId || raw.claim == null || raw.outcome === null)) return invalid();
  const pages = array(raw.pages, 3).map(object);
  const passages = array(raw.passages, 3).map(value => {
    const passage = object(value), pageIndex = integer(passage.page_index);
    if (pageIndex >= pages.length) return invalid();
    const page = pages[pageIndex];
    const points = Array.from(text(page.text));
    const start = integer(passage.start), end = integer(passage.end);
    if (integer(page.page_index) !== pageIndex || end <= start || end > points.length || points.slice(start, end).join('') !== passage.text) return invalid();
    if (passage.final_url !== page.final_url || passage.page_date !== page.page_date || passage.fetched_at !== page.fetched_at || passage.copy_group_id !== page.copy_group_id) return invalid();
    const pageDate = page.page_date === null ? null : text(page.page_date);
    const fetchedAt = text(page.fetched_at);
    if ((pageDate !== null && !/^\d{4}-\d{2}-\d{2}$/.test(pageDate)) || !Number.isFinite(Date.parse(fetchedAt))) return invalid();
    return { tag: text(passage.tag), text: text(passage.text), sourceUrl: link(page.final_url),
      sourceDomain: text(page.source_domain), pageDate, fetchedAt };
  });
  if (new Set(passages.map(p => p.tag)).size !== passages.length) return invalid();
  if ((raw.outcome === 'passages_found' || raw.outcome === 'partial') && passages.length === 0) return invalid();
  if (raw.outcome === 'no_usable_passages' && passages.length !== 0) return invalid();
  const discovery = raw.discovery == null ? null : object(raw.discovery);
  return { status: raw.status, outcome: raw.outcome, reason: raw.reason == null ? null : text(raw.reason),
    message: text(raw.message), passages,
    problems: array(raw.problems, 10).map(value => text(object(value).message)),
    originalExcluded: array(raw.excluded_pages, 10).some(value => ['origin_url', 'original_content'].includes(text(object(value).reason))),
    coverageNote: discovery?.coverage_note == null ? null : text(discovery.coverage_note) };
}

function comparison(raw: Record<string, unknown>, input: SourceComparisonRequest): SourceComparison {
  if (raw.outcome !== null && raw.outcome !== 'classified' && raw.outcome !== 'no_usable_passages') return invalid();
  const parsed = evidence({ ...raw, outcome: raw.outcome === 'classified' ? 'passages_found' : raw.outcome }, input);
  const labels = array(raw.classifications, 3).map(object);
  if (parsed.status === 'could_not_finish' || raw.outcome !== 'classified') {
    if (labels.length || (parsed.status === 'could_not_finish' && raw.outcome !== null)) return invalid();
    return { status: parsed.status, outcome: raw.outcome, reason: parsed.reason, quotes: [] };
  }
  const pages = array(raw.pages, 1).map(object);
  if (pages.length !== 1 || pages[0].requested_url !== input.url || raw.judge_issue != null || raw.reason != null
      || labels.length !== parsed.passages.length || new Set(labels.map(item => item.tag)).size !== labels.length) return invalid();
  const quotes = parsed.passages.map<ComparedQuote>(passage => {
    const label = labels.find(item => item.tag === passage.tag);
    if (!label || !/^\[E[1-3]\]$/.test(passage.tag)) return invalid();
    const stance = label.stance;
    if (stance !== 'supports' && stance !== 'opposes' && stance !== 'supports_only_part' && stance !== 'says_nothing') return invalid();
    const quote = text(label.quote), start = integer(label.quote_start), end = integer(label.quote_end);
    const points = Array.from(text(pages[0].text));
    const original = array(raw.passages, 3).map(object).find(item => item.tag === passage.tag)!;
    if (!quote.trim() || Array.from(quote).length > 1200 || start < integer(original.start) || end > integer(original.end)
        || end <= start || points.slice(start, end).join('') !== quote || !passage.text.includes(quote)
        || passage.text.indexOf(quote) !== passage.text.lastIndexOf(quote)) return invalid();
    return { ...passage, stance, quote, detailWarnings: array(label.detail_warnings, 10).map(text) };
  });
  return { status: 'ok', outcome: 'classified', reason: null, quotes };
}

export function createEvidenceWorkflow(baseUrl: string): EvidenceWorkflow {
  async function request(path: string, body: unknown, timeout: number, key?: string, keepFailure = false) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeout);
    try {
      const response = await fetch(baseUrl + path, { method: 'POST', cache: 'no-store', signal: controller.signal,
        headers: { Accept: 'application/json', 'Content-Type': 'application/json', ...(key ? { 'Idempotency-Key': key } : {}) },
        body: JSON.stringify(body) });
      let raw: Record<string, unknown>;
      try { raw = object(await response.json()); } catch { return invalid(); }
      if (!response.ok && keepFailure && raw.status !== 'could_not_finish') return invalid();
      if (!response.ok && !keepFailure) throw new Error(typeof raw.message === 'string' ? raw.message : 'This step could not finish. Try again when ready.');
      return raw;
    } catch (error) {
      if (controller.signal.aborted) throw new Error('This step took too long. You can retry when ready.');
      if (error instanceof TypeError) throw new Error('Could not reach the backend. Check that it is running, then try again.');
      throw error;
    } finally { clearTimeout(timer); }
  }
  return {
    async extractArticle(url) {
      const raw = await request('/api/content/extract', { url }, 30_000);
      if (raw.status !== 'ok' || !text(raw.text).trim()) throw new Error(text(raw.message));
      return { text: text(raw.text), finalUrl: link(raw.final_url, false), wordCount: integer(raw.word_count) };
    },
    async extractClaims(articleText, key) {
      const raw = await request('/api/claims/extract', { text: articleText }, 280_000, key);
      if (raw.status !== 'ok') throw new Error(text(raw.message));
      if (raw.content_id == null) throw new Error('Claims were not saved. Start the local backend with Claim storage enabled, then retry Claims.');
      const claims = array(raw.claims, 99).map(claim);
      if (new Set(claims.map(c => c.id)).size !== claims.length) return invalid();
      return { contentId: id(raw.content_id), claims };
    },
    async retrieve(input) {
      const raw = await request('/api/evidence/retrieve', { content_id: input.contentId, claim_id: input.claim.id,
        provider: input.provider, query_strategy: input.queryStrategy,
        acknowledge_review_warnings: input.acknowledgeReviewWarnings, origin_url: input.originUrl }, 70_000, undefined, true);
      return evidence(raw, input);
    },
    async classify(input) {
      if (input.claim.needsReview) throw new Error('This claim needs review before sources can be compared.');
      const raw = await request('/api/evidence/classify', { content_id: input.contentId, claim_id: input.claim.id,
        url: link(input.url), origin_url: input.originUrl }, 70_000, undefined, true);
      return comparison(raw, input);
    },
  };
}
