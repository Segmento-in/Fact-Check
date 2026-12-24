import '@testing-library/jest-dom/vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, afterEach } from 'vitest';
import { ReportView } from './ReportView';
import * as dataSourceModule from '@/lib/data-source';

describe('ReportView component', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('shows loading skeleton without spinner while getReport is pending', () => {
    vi.spyOn(dataSourceModule, 'getDataSource').mockReturnValue({
      submitCheck: vi.fn(),
      getReport: () => new Promise(() => undefined),
      listFeedArticles: vi.fn(),
    });

    const { container } = render(<ReportView id="any-report-id" />);

    expect(screen.getByRole('status')).toHaveTextContent('Loading the report');
    expect(container.querySelector('.animate-spin')).toBeNull();
  });

  it('unknown id renders Empty State', async () => {
    vi.spyOn(dataSourceModule, 'getDataSource').mockReturnValue({
      submitCheck: vi.fn(),
      getReport: vi.fn().mockResolvedValue(null),
      listFeedArticles: vi.fn(),
    });

    render(<ReportView id="unknown-report-xyz" />);

    await waitFor(() => {
      expect(screen.getByRole('heading', { level: 1, name: 'We could not find this report' })).toBeInTheDocument();
      expect(screen.getByRole('link', { name: 'Check something' })).toHaveAttribute('href', '/');
    });
  });

  it('when getReport rejects, renders Empty State with no Verdict Chip', async () => {
    vi.spyOn(dataSourceModule, 'getDataSource').mockReturnValue({
      submitCheck: vi.fn(),
      getReport: vi.fn().mockRejectedValueOnce(new Error('Report is not available in live mode yet.')),
      listFeedArticles: vi.fn(),
    });

    const { container } = render(<ReportView id="any-report-id" />);

    await waitFor(() => {
      expect(screen.getByRole('heading', { level: 1, name: 'We could not find this report' })).toBeInTheDocument();
      expect(screen.getByRole('link', { name: 'Check something' })).toHaveAttribute('href', '/');
    });
    expect(container.querySelector('[data-verdict]')).toBeNull();
  });
});

