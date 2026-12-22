// Source: the earlier project notes. The UL does not list them.
export const PREFERRED_SOURCE_HOSTS = [
  'apnews.com',
  'reuters.com',
  'fec.gov',
  'nist.gov',
  'arxiv.org',
  'github.com',
  'arstechnica.com',
  'factcheck.org',
] as const;

export type PreferredSourceHost = (typeof PREFERRED_SOURCE_HOSTS)[number];

/**
 * Checks whether a URL is an allowed preferred link:
 * - Must use HTTPS protocol
 * - Host must match exactly one of the 8 preferred source domains or be a valid subdomain of one
 * - Never throws on invalid or garbage input
 */
export function isPreferredLink(url: string): boolean {
  if (typeof url !== 'string' || !url.trim()) {
    return false;
  }

  try {
    const parsed = new URL(url);
    if (parsed.protocol !== 'https:') {
      return false;
    }

    const host = parsed.hostname.toLowerCase();
    return PREFERRED_SOURCE_HOSTS.some(
      (preferredHost) => host === preferredHost || host.endsWith(`.${preferredHost}`)
    );
  } catch {
    return false;
  }
}

