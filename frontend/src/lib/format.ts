/**
 * Formats an ISO date string as '12 Oct 2026' (en-GB, UTC)
 * so server and browser output match without hydration mismatch.
 */
export function formatDate(isoString: string | null | undefined): string {
  if (!isoString) return '';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;

  const day = date.getUTCDate();
  const months = [
    'Jan',
    'Feb',
    'Mar',
    'Apr',
    'May',
    'Jun',
    'Jul',
    'Aug',
    'Sep',
    'Oct',
    'Nov',
    'Dec',
  ];
  const month = months[date.getUTCMonth()];
  const year = date.getUTCFullYear();

  return `${day} ${month} ${year}`;
}

const OLDER_PAGE_MONTHS = 12;

/**
 * True only when publishedDate is strictly more than 12 calendar months before today (UTC dates only).
 */
export function isOlderPage(
  publishedDate: string | null | undefined,
  today: Date | string = new Date()
): boolean {
  if (!publishedDate) return false;
  const pub = new Date(publishedDate);
  const ref = typeof today === 'string' ? new Date(today) : today;
  if (Number.isNaN(pub.getTime()) || Number.isNaN(ref.getTime())) return false;

  const pubUtcDay = Date.UTC(pub.getUTCFullYear(), pub.getUTCMonth(), pub.getUTCDate());
  const totalMonths = ref.getUTCFullYear() * 12 + ref.getUTCMonth() - OLDER_PAGE_MONTHS;
  const cutoffYear = Math.floor(totalMonths / 12);
  const cutoffMonth = ((totalMonths % 12) + 12) % 12;
  const maxDay = new Date(Date.UTC(cutoffYear, cutoffMonth + 1, 0)).getUTCDate();
  const cutoffUtcDay = Date.UTC(cutoffYear, cutoffMonth, Math.min(ref.getUTCDate(), maxDay));

  return pubUtcDay < cutoffUtcDay;
}

