import { describe, expect, it } from 'vitest';
import { isOlderPage } from './format';

describe('isOlderPage', () => {
  it('returns false when published exactly 12 months before today (UTC dates only)', () => {
    expect(isOlderPage('2025-12-26', new Date('2026-12-26T23:59:59Z'))).toBe(false);
    expect(isOlderPage('2025-12-26T00:00:00Z', new Date('2026-12-26T23:59:59Z'))).toBe(false);
  });

  it('returns true when published one day more than 12 months before today', () => {
    expect(isOlderPage('2025-12-25', new Date('2026-12-26T00:00:00Z'))).toBe(true);
    expect(isOlderPage('2025-12-25T23:59:59Z', new Date('2026-12-26T00:00:00Z'))).toBe(true);
  });

  it('returns false when publishedDate is missing or invalid', () => {
    const today = new Date('2026-12-26T12:00:00Z');
    expect(isOlderPage(null, today)).toBe(false);
    expect(isOlderPage(undefined, today)).toBe(false);
    expect(isOlderPage('', today)).toBe(false);
    expect(isOlderPage('not-a-date', today)).toBe(false);
  });

  it('uses 28 Feb as cutoff when today is 29 Feb', () => {
    const leapDay = new Date('2024-02-29T18:00:00Z');
    expect(isOlderPage('2023-02-28', leapDay)).toBe(false);
    expect(isOlderPage('2023-02-27', leapDay)).toBe(true);
  });
});

