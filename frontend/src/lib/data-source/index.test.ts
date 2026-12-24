import { describe, it, expect } from 'vitest';
import { getDataSource } from './index';

describe('data-source selector (getDataSource)', () => {
  it('returns the live DataSource', async () => {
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

