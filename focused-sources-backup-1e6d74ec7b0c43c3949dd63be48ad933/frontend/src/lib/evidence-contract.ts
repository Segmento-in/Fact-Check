import type { ClaimRecord, SensitiveDomain } from './contract';

export interface SavedClaim extends ClaimRecord {
  needsReview: boolean;
  reviewReasons: string[];
  proposalSpans: { quote: string; start: number; end: number; kind: string; sensitiveDomain: SensitiveDomain | null }[] | null;
}

export interface ArticleText {
  text: string;
  finalUrl: string;
  wordCount: number;
}

export interface SavedExtraction {
  contentId: string;
  claims: SavedClaim[];
}

export type EvidenceProvider = 'google_news' | 'newsapi' | 'newsdata' | 'wikipedia';
export type QueryStrategy = 'llm' | 'deterministic';

export interface EvidenceRequest {
  contentId: string;
  claim: SavedClaim;
  provider: EvidenceProvider;
  queryStrategy: QueryStrategy;
  acknowledgeReviewWarnings: boolean;
  originUrl: string;
}

export interface FoundPassage {
  tag: string;
  text: string;
  sourceUrl: string;
  sourceDomain: string;
  pageDate: string | null;
  fetchedAt: string;
}

export interface FoundEvidence {
  status: 'ok' | 'could_not_finish';
  outcome: 'passages_found' | 'partial' | 'no_usable_passages' | null;
  reason: string | null;
  message: string;
  passages: FoundPassage[];
  problems: string[];
  originalExcluded: boolean;
  coverageNote: string | null;
}

export interface EvidenceWorkflow {
  extractArticle(url: string): Promise<ArticleText>;
  extractClaims(text: string, idempotencyKey: string): Promise<SavedExtraction>;
  retrieve(input: EvidenceRequest): Promise<FoundEvidence>;
}
