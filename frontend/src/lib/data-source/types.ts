import type {
  VerificationReport,
  Article,
} from '../contract';
import type { EvidenceWorkflow } from '../evidence-contract';

export interface DataSource {
  evidence?: EvidenceWorkflow;
  getReport(id: string): Promise<VerificationReport | null>;
  listFeedArticles(): Promise<Article[]>;
}

