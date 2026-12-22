import { describe, it, expect } from 'vitest';
import { PREFERRED_SOURCE_HOSTS, isPreferredLink } from './preferred-sources';

describe('preferred-sources module', () => {
  it('PREFERRED_SOURCE_HOSTS matches exactly the 8 hand-picked hosts', () => {
    // Source: earlier project notes. The UL does not list the specific hosts.
    expect(PREFERRED_SOURCE_HOSTS).toEqual([
      'apnews.com',
      'reuters.com',
      'fec.gov',
      'nist.gov',
      'arxiv.org',
      'github.com',
      'arstechnica.com',
      'factcheck.org',
    ]);
  });

  describe('isPreferredLink', () => {
    it('returns true for preferred https links and subdomains', () => {
      expect(isPreferredLink('https://www.reuters.com/x')).toBe(true);
      expect(isPreferredLink('https://apnews.com/a')).toBe(true);
      expect(isPreferredLink('https://sub.reuters.com/story')).toBe(true);
      expect(isPreferredLink('https://factcheck.org/2026/01/sample-claim/')).toBe(true);
    });

    it('returns false for lookalike sites, wrong protocol, non-preferred domains and garbage', () => {
      expect(isPreferredLink('https://apnews.com.fake-site.com/a')).toBe(false);
      expect(isPreferredLink('https://notreuters.com/a')).toBe(false);
      expect(isPreferredLink('http://reuters.com/a')).toBe(false);
      expect(isPreferredLink('javascript:alert(1)')).toBe(false);
      expect(isPreferredLink('garbage-not-a-url')).toBe(false);
      expect(isPreferredLink('')).toBe(false);
    });

    it('never throws on unexpected input types or malformed URLs', () => {
      expect(() => isPreferredLink('https://')).not.toThrow();
      expect(() => isPreferredLink(null as unknown as string)).not.toThrow();
      expect(() => isPreferredLink(undefined as unknown as string)).not.toThrow();
      expect(() => isPreferredLink('://bad-url')).not.toThrow();
    });
  });
});

