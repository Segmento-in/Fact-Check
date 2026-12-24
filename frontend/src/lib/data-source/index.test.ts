import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { getDataSource } from './index';

describe('data-source selector (getDataSource)', () => {
  const originalEnv = process.env.NEXT_PUBLIC_DATA_SOURCE;

  beforeEach(() => {
    vi.unstubAllEnvs();
    delete process.env.NEXT_PUBLIC_DATA_SOURCE;
  });

  afterEach(() => {
    if (originalEnv !== undefined) {
      process.env.NEXT_PUBLIC_DATA_SOURCE = originalEnv;
    } else {
      delete process.env.NEXT_PUBLIC_DATA_SOURCE;
    }
  });

  it('returns live source when NEXT_PUBLIC_DATA_SOURCE is unset', async () => {
    const ds = getDataSource();

    expect(ds.evidence).toBeDefined();
    await expect(
      ds.submitCheck({ text: 'test', iWroteThis: false, contentKind: 'claim_or_text' })
    ).rejects.toThrow(/Submit is not available in live mode yet/i);
    await expect(ds.getReport('any-id')).rejects.toThrow(
      /Report is not available in live mode yet/i
    );
  });
});

