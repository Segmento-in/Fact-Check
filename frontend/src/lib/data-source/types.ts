import type {
  CheckSubmission,
  VerificationReport,
  Article,
} from '../contract';
import type { EvidenceWorkflow } from '../evidence-contract';

export interface DataSource {
  evidence?: EvidenceWorkflow;
  submitCheck(input: CheckSubmission): Promise<{ reportId: string }>;
  getReport(id: string): Promise<VerificationReport | null>;
  listFeedArticles(): Promise<Article[]>;
}

