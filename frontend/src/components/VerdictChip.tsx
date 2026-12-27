import type { Verdict } from '@/lib/contract';
import {
  VERDICT_LABEL,
  VERDICT_ICON,
  VERDICT_STYLE,
  ICON_SIZE,
  ICON_STROKE,
} from '@/lib/vocabulary';

interface VerdictChipProps {
  verdict: Verdict;
}

export function VerdictChip({ verdict }: VerdictChipProps) {
  const Icon = VERDICT_ICON[verdict];
  const style = VERDICT_STYLE[verdict];

  return (
    <span
      data-verdict={verdict}
      className={`inline-flex h-[28px] items-center gap-1.5 rounded-pill border border-hairline px-2.5 text-sm font-medium leading-none ${style.tint}`}
    >
      <Icon
        size={ICON_SIZE}
        strokeWidth={ICON_STROKE}
        aria-hidden="true"
        className={`shrink-0 ${style.icon}`}
      />
      <span className="text-ink">{VERDICT_LABEL[verdict]}</span>
    </span>
  );
}
