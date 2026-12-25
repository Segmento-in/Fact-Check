import { VerdictChip } from '@/components/VerdictChip';
import { ConfidenceLine } from '@/components/ConfidenceLine';
import { TALLY_BAR_CLASS } from '@/lib/vocabulary';

const EXAMPLE_PASSAGES = [
  { source: 'example.com', quote: 'The city opened new routes this spring' },
  { source: 'example.org', quote: 'Only nine of the routes are running so far' },
] as const;

const EXAMPLE_BARS = [
  TALLY_BAR_CLASS.supports_only_part,
  TALLY_BAR_CLASS.supports_only_part,
  TALLY_BAR_CLASS.supports_only_part,
  TALLY_BAR_CLASS.supports_only_part,
  TALLY_BAR_CLASS.supports_only_part,
  TALLY_BAR_CLASS.opposes,
] as const;

export function ExampleResult() {
  return (
    <section
      aria-label="Example result"
      className="rounded-xl border border-hairline bg-canvas p-6 shadow-float"
    >
      <p className="text-xs font-medium text-ink-secondary">
        Example result (made up)
      </p>
      <h2 className="mt-2 text-xl sm:text-[22px] font-medium leading-snug tracking-tight text-ink">
        The city added 12 new bus routes in March.
      </h2>
      <div className="mt-4 flex flex-col items-start gap-2.5">
        <VerdictChip verdict="mixed" />
        <ConfidenceLine confidence="not_very_sure" />
      </div>

      <div className="mt-4 space-y-1.5">
        <div aria-hidden="true" className="flex gap-1">
          {EXAMPLE_BARS.map((barClass, index) => (
            <span
              key={index}
              className={`h-2 flex-1 max-w-[44px] rounded-[2px] ${barClass}`}
            />
          ))}
        </div>
        <p className="text-xs text-ink-secondary">
          6 passages: 5 agree with only part, 1 disagrees
        </p>
      </div>

      <ul className="mt-4 divide-y divide-hairline border-t border-hairline">
        {EXAMPLE_PASSAGES.map((item) => (
          <li key={item.source} className="py-3 last:pb-0">
            <p className="text-sm font-semibold text-ink">{item.source}</p>
            <p className="mt-0.5 text-sm text-ink-secondary">
              &ldquo;{item.quote}&rdquo;
            </p>
          </li>
        ))}
      </ul>
    </section>
  );
}

