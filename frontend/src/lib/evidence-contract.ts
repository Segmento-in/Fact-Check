import type { ClaimRecord, Confidence, Stance, Verdict } from './contract';

// ponytail: must equal ARTICLE_CAP_CHARS in the backend. Limit: two copies. Trigger: revisit if the cap changes more than once, or when a shared contract file exists.
export const ARTICLE_CAP_CHARS = 8500;
export const ARTICLE_CAP_MESSAGE =
  'We only accept shorter articles for now (about 1,300 words). Please try a link to a shorter article.';

export interface SavedClaim extends Omit<ClaimRecord, 'previousSentence'> {
  previousSentence: string | null;
}

export interface ArticleText {
  text: string;
  finalUrl: string;
  wordCount: number;
}

export type InputKind = 'link' | 'typed';

export interface FollowUpQuestion {
  text: string;
  required: boolean;
}

export interface SavedExtraction {
  contentId: string;
  inputKind?: InputKind;
  claims: SavedClaim[];
  skippedCount: number;
  hasUnclearSkipped?: boolean;
  followUpQuestions?: FollowUpQuestion[];
  removedClaimsCount: number;
  removedClaimsByReason: Record<string, number>;
}

export interface EvidenceCheckRequest {
  contentId: string;
  claimId: string;
  originUrl: string | null;
}

export interface EvidenceCheckProof {
  tag: string;
  stance: Stance;
  quote: string;
  url: string;
  host: string;
  siteName: string;
  title: string;
  publishedDate: string | null;
  fetchedAt: string;
  provider: 'tavily' | 'google_news';
  preferred: boolean;
  copyGroupId: string;
}

export interface EvidenceCheckCounts {
  supports: number;
  supportsOnlyPart: number;
  opposes: number;
  saysNothing: number;
  sites: {
    supports: number;
    supportsOnlyPart: number;
    opposes: number;
  };
}

export type FallbackIssue = 'capture_disabled' | 'timeout' | 'provider_challenged' | 'failed';

export interface SearchNotes {
  queriesRun: number;
  queriesFailed: number;
  resultsSkipped: number;
  lowRelevanceDropped: number;
  socialSkipped: number;
  originExcluded: number;
  duplicatesMerged: number;
  passagesJudged: number;
  passagesTrimmed: number;
  fallbackUsed: boolean;
  fallbackIssue: FallbackIssue | null;
  tavilyIssue: string | null;
}

export interface EvidenceCheckOk {
  status: 'ok';
  schemaVersion: 1;
  outcome: 'checked' | 'no_usable_evidence';
  message: string;
  claimId: string;
  verdict: Verdict;
  confidence: Confidence;
  proofs: EvidenceCheckProof[];
  counts: EvidenceCheckCounts;
  passagesRemoved: number;
  searchNotes: SearchNotes;
}

export interface EvidenceCheckFailure {
  status: 'could_not_finish';
  reason: string;
  message: string;
}

export type EvidenceCheckResult = EvidenceCheckOk | EvidenceCheckFailure;

export interface EvidenceWorkflow {
  extractArticle(url: string): Promise<ArticleText>;
  extractClaims(text: string, idempotencyKey: string, inputKind?: InputKind): Promise<SavedExtraction>;
  checkEvidence(input: EvidenceCheckRequest): Promise<EvidenceCheckResult>;
}
