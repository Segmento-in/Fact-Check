import type { LucideIcon } from 'lucide-react';
import { CircleCheck, CircleX, TriangleAlert, CircleHelp } from 'lucide-react';
import type { Verdict, Confidence, Stance, WarningSign, ContentKind } from './contract';

export type { Verdict, Confidence, Stance, WarningSign, ContentKind };

export const CONTENT_KIND_ORDER: readonly [
  'claim_or_text',
  'article_link',
  'social_post',
  'headline',
] = [
  'claim_or_text',
  'article_link',
  'social_post',
  'headline',
] as const;

export const CONTENT_KIND_LABEL: Record<ContentKind, string> = {
  claim_or_text: 'Claim or text',
  article_link: 'Article link',
  social_post: 'Social post',
  headline: 'Headline',
};

export const COMING_SOON = 'Coming soon';
export const LIVE_LOCKED_KINDS: readonly ContentKind[] = ['claim_or_text', 'social_post', 'headline'] as const;
export const LIVE_ARTICLE_LINK_HELP = 'Starts with http:// or https://. The other kinds are coming soon.';

export const VERDICTS: readonly [
  'supported',
  'refuted',
  'mixed',
  'not_enough_evidence',
] = [
  'supported',
  'refuted',
  'mixed',
  'not_enough_evidence',
] as const;

export const VERDICT_LABEL: Record<Verdict, string> = {
  supported: 'Verified with evidence',
  refuted: 'Evidence says this is false',
  mixed: 'Evidence shows only part of this is true',
  not_enough_evidence: 'Not enough evidence yet',
};

export const VERDICT_ICON: Record<Verdict, LucideIcon> = {
  supported: CircleCheck,
  refuted: CircleX,
  mixed: TriangleAlert,
  not_enough_evidence: CircleHelp,
};

export const VERDICT_STYLE: Record<
  Verdict,
  { tint: string; icon: string }
> = {
  supported: {
    tint: 'bg-verified-tint',
    icon: 'text-verified',
  },
  refuted: {
    tint: 'bg-ruby-tint',
    icon: 'text-ruby',
  },
  mixed: {
    tint: 'bg-lemon-tint',
    icon: 'text-lemon',
  },
  not_enough_evidence: {
    tint: 'bg-ink-mute-tint',
    icon: 'text-ink-mute',
  },
};

export const TALLY_BAR_CLASS: Record<'supports' | 'supports_only_part' | 'opposes', string> = {
  supports: 'bg-verified',
  supports_only_part: 'bg-lemon',
  opposes: 'bg-ruby',
};

export const CONFIDENCE_LABEL: Record<Confidence, string> = {
  very_sure: 'Very sure',
  fairly_sure: 'Fairly sure',
  not_very_sure: 'Not very sure',
};

export const ICON_SIZE = 16;
export const ICON_SIZE_SM = 14;
export const ICON_STROKE = 2;

