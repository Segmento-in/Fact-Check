import type { Confidence, SensitiveDomain, Stance, Verdict } from '../contract';
import {
  ARTICLE_CAP_MESSAGE,
  type EvidenceCheckProof,
  type EvidenceCheckResult,
  type EvidenceWorkflow,
  type FallbackIssue,
  type FollowUpQuestion,
  type SavedClaim,
} from '../evidence-contract';

const NOTE_ONLY_REASONS = new Set(['unsupported_normalisation']);
const VALID_VERDICTS = new Set<Verdict>(['supported', 'refuted', 'mixed', 'not_enough_evidence']);
const VALID_CONFIDENCES = new Set<Confidence>(['very_sure', 'fairly_sure', 'not_very_sure']);
const VALID_STANCES = new Set<Stance>(['supports', 'opposes', 'supports_only_part', 'says_nothing']);
const VALID_FALLBACK_ISSUES = new Set<FallbackIssue>([
  'capture_disabled',
  'timeout',
  'provider_challenged',
  'failed',
]);

function invalid(): never {
  throw new Error('The service returned an unexpected response. No new results are shown.');
}
function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return invalid();
  return value as Record<string, unknown>;
}
function text(value: unknown): string {
  if (typeof value !== 'string') return invalid();
  return value;
}
function nonEmptyText(value: unknown): string {
  const result = text(value);
  if (result.trim().length === 0) return invalid();
  return result;
}
function integer(value: unknown): number {
  if (typeof value !== 'number' || !Number.isSafeInteger(value) || value < 0) return invalid();
  return value;
}
function bool(value: unknown): boolean {
  if (typeof value !== 'boolean') return invalid();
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
  if (result.length > 2000 || /[\s\u0000-\u001f\u007f]/.test(result)) return invalid();
  try {
    const parsed = new URL(result);
    if (
      parsed.username ||
      parsed.password ||
      !(httpsOnly ? parsed.protocol === 'https:' : ['http:', 'https:'].includes(parsed.protocol))
    ) {
      return invalid();
    }
  } catch {
    return invalid();
  }
  return result;
}
function isoDateOrNull(value: unknown): string | null {
  if (value === null) return null;
  const raw = text(value);
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(raw);
  if (!match) return invalid();
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  const parsed = new Date(Date.UTC(year, month - 1, day));
  if (
    parsed.getUTCFullYear() !== year ||
    parsed.getUTCMonth() + 1 !== month ||
    parsed.getUTCDate() !== day
  ) {
    return invalid();
  }
  return raw;
}
function utcIsoZ(value: unknown): string {
  const raw = text(value);
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$/.test(raw) || !Number.isFinite(Date.parse(raw))) {
    return invalid();
  }
  return raw;
}
function domain(value: unknown): SensitiveDomain | null {
  if (value === null) return null;
  if (value !== 'health' && value !== 'elections' && value !== 'money' && value !== 'safety') return invalid();
  return value;
}

export function sanitizeOriginUrl(value: string | null | undefined): string | null {
  if (typeof value !== 'string') return null;
  const trimmed = value.trim();
  if (!trimmed || trimmed.length > 2000 || /[\s\u0000-\u001f\u007f]/.test(trimmed)) return null;
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol !== 'https:' || parsed.username || parsed.password) return null;
    return trimmed;
  } catch {
    return null;
  }
}

function claim(value: unknown, schemaVersion?: 1 | 2 | 3): SavedClaim {
  const raw = object(value);
  const version = schemaVersion ?? (raw.needs_review !== undefined ? 2 : 3);
  if (version === 3) {
    if (raw.needs_review !== undefined || raw.review_reasons !== undefined || raw.proposal_spans !== undefined) {
      return invalid();
    }
    const queries = array(raw.search_queries, 3);
    if (queries.length < 1) return invalid();
    for (const query of queries) {
      if (text(query).trim().length === 0) return invalid();
    }
  } else {
    if (typeof raw.needs_review !== 'boolean') return invalid();
    const reasons = array(raw.review_reasons, 30).map(text);
    const blocking = reasons.some(reason => !NOTE_ONLY_REASONS.has(reason));
    if ((blocking && !raw.needs_review) || (raw.needs_review && reasons.length === 0)) return invalid();
    if (raw.proposal_spans != null) {
      array(raw.proposal_spans, 99).forEach(spanValue => {
        const span = object(spanValue);
        const start = integer(span.start), end = integer(span.end);
        if (end <= start) return invalid();
        text(span.quote);
        text(span.kind);
        domain(span.sensitive_domain);
      });
    }
  }
  return {
    id: id(raw.id),
    claimText: text(raw.claim_text),
    originalSentence: text(raw.original_sentence),
    previousSentence: raw.previous_sentence === null ? null : text(raw.previous_sentence),
    placeInContent: integer(raw.place_in_content),
    sensitiveDomain: domain(raw.sensitive_domain),
  };
}

function parseProof(value: unknown): EvidenceCheckProof {
  const raw = object(value);
  const tag = text(raw.tag);
  if (!/^E[0-9]+$/.test(tag)) return invalid();
  const stance = text(raw.stance) as Stance;
  if (!VALID_STANCES.has(stance)) return invalid();
  const quote = text(raw.quote);
  const quoteLen = Array.from(quote).length;
  if (quoteLen < 1 || quoteLen > 1200 || quote.trim().length === 0) return invalid();
  const provider = text(raw.provider);
  if (provider !== 'tavily' && provider !== 'google_news') return invalid();
  return {
    tag,
    stance,
    quote,
    url: link(raw.url, true),
    host: nonEmptyText(raw.host),
    siteName: nonEmptyText(raw.site_name),
    title: text(raw.title),
    publishedDate: isoDateOrNull(raw.published_date),
    fetchedAt: utcIsoZ(raw.fetched_at),
    provider,
    preferred: bool(raw.preferred),
    copyGroupId: nonEmptyText(raw.copy_group_id),
  };
}

function parseEvidenceCheck(raw: Record<string, unknown>, expectedClaimId: string, okStatus: boolean): EvidenceCheckResult {
  if (!okStatus) {
    if (raw.status !== 'could_not_finish') return invalid();
    if (raw.judge_issue !== undefined && raw.judge_issue !== null) {
      text(object(raw.judge_issue).rule);
    }
    return {
      status: 'could_not_finish',
      reason: nonEmptyText(raw.reason),
      message: text(raw.message),
    };
  }

  if (raw.status !== 'ok' || raw.schema_version !== 1) return invalid();
  const outcome = raw.outcome;
  if (outcome !== 'checked' && outcome !== 'no_usable_evidence') return invalid();
  const message = text(raw.message);
  const claimId = id(raw.claim_id);
  if (claimId !== expectedClaimId) return invalid();

  const verdict = text(raw.verdict) as Verdict;
  if (!VALID_VERDICTS.has(verdict)) return invalid();
  const confidence = text(raw.confidence) as Confidence;
  if (!VALID_CONFIDENCES.has(confidence)) return invalid();

  const proofs = array(raw.proofs, 6).map(parseProof);
  if (new Set(proofs.map(p => p.tag)).size !== proofs.length) return invalid();

  const rawCounts = object(raw.counts);
  const rawSites = object(rawCounts.sites);
  const counts = {
    supports: integer(rawCounts.supports),
    supportsOnlyPart: integer(rawCounts.supports_only_part),
    opposes: integer(rawCounts.opposes),
    saysNothing: integer(rawCounts.says_nothing),
    sites: {
      supports: integer(rawSites.supports),
      supportsOnlyPart: integer(rawSites.supports_only_part),
      opposes: integer(rawSites.opposes),
    },
  };

  const countByStance = (stance: Stance) => proofs.filter(p => p.stance === stance).length;
  const distinctHostsByStance = (stance: Stance) =>
    new Set(proofs.filter(p => p.stance === stance).map(p => p.host)).size;

  if (
    counts.supports !== countByStance('supports') ||
    counts.supportsOnlyPart !== countByStance('supports_only_part') ||
    counts.opposes !== countByStance('opposes') ||
    counts.saysNothing !== countByStance('says_nothing') ||
    counts.sites.supports !== distinctHostsByStance('supports') ||
    counts.sites.supportsOnlyPart !== distinctHostsByStance('supports_only_part') ||
    counts.sites.opposes !== distinctHostsByStance('opposes')
  ) {
    return invalid();
  }

  const passagesRemoved = integer(raw.passages_removed);
  const rawNotes = object(raw.search_notes);
  const fallbackIssue =
    rawNotes.fallback_issue === null ? null : (text(rawNotes.fallback_issue) as FallbackIssue);
  if (fallbackIssue !== null && !VALID_FALLBACK_ISSUES.has(fallbackIssue)) return invalid();
  const tavilyIssue = rawNotes.tavily_issue === null ? null : text(rawNotes.tavily_issue);

  const searchNotes = {
    queriesRun: integer(rawNotes.queries_run),
    queriesFailed: integer(rawNotes.queries_failed),
    resultsSkipped: integer(rawNotes.results_skipped),
    lowRelevanceDropped: integer(rawNotes.low_relevance_dropped),
    socialSkipped: integer(rawNotes.social_skipped),
    originExcluded: integer(rawNotes.origin_excluded),
    duplicatesMerged: integer(rawNotes.duplicates_merged),
    passagesJudged: integer(rawNotes.passages_judged),
    passagesTrimmed: integer(rawNotes.passages_trimmed),
    fallbackUsed: bool(rawNotes.fallback_used),
    fallbackIssue,
    tavilyIssue,
  };

  if (outcome === 'no_usable_evidence') {
    if (
      proofs.length !== 0 ||
      passagesRemoved !== 0 ||
      verdict !== 'not_enough_evidence' ||
      confidence !== 'not_very_sure'
    ) {
      return invalid();
    }
  } else if (proofs.length === 0) {
    return invalid();
  }

  return {
    status: 'ok',
    schemaVersion: 1,
    outcome,
    message,
    claimId,
    verdict,
    confidence,
    proofs,
    counts,
    passagesRemoved,
    searchNotes,
  };
}

export function createEvidenceWorkflow(baseUrl: string): EvidenceWorkflow {
  async function request(path: string, body: unknown, timeout: number, key?: string, keepFailure = false) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeout);
    try {
      const response = await fetch(baseUrl + path, {
        method: 'POST',
        cache: 'no-store',
        signal: controller.signal,
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
          ...(key ? { 'Idempotency-Key': key } : {}),
        },
        body: JSON.stringify(body),
      });
      let raw: Record<string, unknown>;
      try {
        raw = object(await response.json());
      } catch {
        return invalid();
      }
      if (!response.ok && keepFailure && raw.status !== 'could_not_finish') return invalid();
      if (!response.ok && !keepFailure) {
        if (response.status === 413 && raw.reason === 'text_too_long_for_provider') {
          throw new Error(ARTICLE_CAP_MESSAGE);
        }
        throw new Error(typeof raw.message === 'string' ? raw.message : 'This step could not finish. Try again when ready.');
      }
      return { raw, ok: response.ok };
    } catch (error) {
      if (controller.signal.aborted) throw new Error('This step took too long. You can retry when ready.');
      if (error instanceof TypeError) throw new Error('We could not connect. Please try again in a moment.');
      throw error;
    } finally {
      clearTimeout(timer);
    }
  }

  return {
    async extractArticle(url) {
      const { raw } = await request('/api/content/extract', { url }, 30_000);
      if (raw.status !== 'ok' || !text(raw.text).trim()) throw new Error(text(raw.message));
      return { text: text(raw.text), finalUrl: link(raw.final_url, false), wordCount: integer(raw.word_count) };
    },
    async extractClaims(articleText, key, inputKind) {
      const payload = inputKind === 'typed' ? { text: articleText, input_kind: 'typed' } : { text: articleText };
      const { raw } = await request('/api/claims/extract', payload, 280_000, key);
      if (raw.status !== 'ok') throw new Error(text(raw.message));
      if (raw.content_id == null) {
        throw new Error('Claims were not saved. Please try again in a moment.');
      }
      const version = raw.schema_version === undefined ? 1 : raw.schema_version;
      if (version !== 1 && version !== 2 && version !== 3) return invalid();
      if (raw.input_kind !== undefined && raw.input_kind !== 'typed' && raw.input_kind !== 'link') {
        return invalid();
      }
      const claims = array(raw.claims, 99).map(item => claim(item, version));
      if (new Set(claims.map(c => c.id)).size !== claims.length) return invalid();
      const skippedStatements = raw.skipped_statements === undefined ? [] : array(raw.skipped_statements, 150);
      const skippedCount = skippedStatements.length;
      const hasUnclearSkipped = skippedStatements.some(item => object(item).reason === 'unclear');
      let followUpQuestions: FollowUpQuestion[] | undefined;
      if (raw.follow_up_questions !== undefined) {
        const parsedQuestions = array(raw.follow_up_questions, 3).map(q => {
          const item = object(q);
          return { text: nonEmptyText(item.text), required: bool(item.required) };
        });
        if (parsedQuestions.length < 1) return invalid();
        followUpQuestions = parsedQuestions;
      }
      const removedClaimsCount = raw.removed_claims_count === undefined ? 0 : integer(raw.removed_claims_count);
      const removedClaimsByReason: Record<string, number> = {};
      if (raw.removed_claims_by_reason !== undefined) {
        const byReason = object(raw.removed_claims_by_reason);
        for (const [reason, count] of Object.entries(byReason)) {
          removedClaimsByReason[reason] = integer(count);
        }
      }
      return {
        contentId: id(raw.content_id),
        inputKind: raw.input_kind === 'typed' ? 'typed' : 'link',
        claims,
        skippedCount,
        hasUnclearSkipped,
        ...(followUpQuestions ? { followUpQuestions } : {}),
        removedClaimsCount,
        removedClaimsByReason,
      };
    },
    async checkEvidence(input) {
      const { raw, ok } = await request(
        '/api/evidence/check',
        {
          content_id: input.contentId,
          claim_id: input.claimId,
          origin_url: sanitizeOriginUrl(input.originUrl),
        },
        70_000,
        undefined,
        true
      );
      return parseEvidenceCheck(raw, input.claimId, ok);
    },
  };
}
