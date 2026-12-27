import React from 'react';
import type { LucideIcon } from 'lucide-react';
import { Quote, Link2, MessageSquare, Heading, Lock } from 'lucide-react';
import type { ContentKind } from '@/lib/contract';
import {
  CONTENT_KIND_ORDER,
  CONTENT_KIND_LABEL,
  COMING_SOON,
  ICON_STROKE,
  ICON_SIZE,
  ICON_SIZE_SM,
} from '@/lib/vocabulary';

const KIND_ICONS: Record<ContentKind, LucideIcon> = {
  claim_or_text: Quote,
  article_link: Link2,
  social_post: MessageSquare,
  headline: Heading,
};

export interface ContentKindSelectorProps {
  value: ContentKind;
  onChange: (kind: ContentKind) => void;
  disabled?: boolean;
  lockedKinds?: readonly ContentKind[];
}

export function ContentKindSelector({
  value,
  onChange,
  disabled = false,
  lockedKinds = [],
}: ContentKindSelectorProps) {
  return (
    <fieldset className="mb-5">
      <legend className="sr-only">What are you checking?</legend>
      <div className="grid grid-cols-2 sm:grid-cols-4 sm:border-b sm:border-hairline">
        {CONTENT_KIND_ORDER.map((kind) => {
          const Icon = KIND_ICONS[kind];
          const isSelected = value === kind;
          const isLocked = lockedKinds.includes(kind);
          const inputId = `content-kind-${kind}`;

          return (
            <div key={kind} className="relative">
              <input
                type="radio"
                id={inputId}
                name="content-kind"
                value={kind}
                checked={isSelected}
                disabled={disabled}
                aria-disabled={isLocked ? 'true' : undefined}
                onChange={() => {
                  if (!isLocked) onChange(kind);
                }}
                onClick={isLocked ? (e) => e.preventDefault() : undefined}
                className="sr-only peer"
              />
              {isLocked ? (
                <label
                  htmlFor={inputId}
                  className="flex min-h-11 h-full flex-col justify-start gap-0.5 border-b border-hairline sm:border-b-2 sm:border-transparent -mb-px px-2 py-2 text-ink-secondary cursor-not-allowed select-none transition-colors motion-reduce:transition-none peer-focus-visible:ring-2 peer-focus-visible:ring-primary-soft peer-focus-visible:outline-none rounded-t-xs"
                >
                  <span className="flex items-center gap-1.5 min-w-0 text-xs sm:text-[13px] leading-5">
                    <Lock
                      size={ICON_SIZE_SM}
                      strokeWidth={ICON_STROKE}
                      aria-hidden="true"
                      className="shrink-0"
                    />
                    <span className="truncate">{CONTENT_KIND_LABEL[kind]}</span>
                  </span>
                  <span className="pl-5 text-[11px] leading-tight text-ink-secondary">
                    {COMING_SOON}
                  </span>
                </label>
              ) : (
                <label
                  htmlFor={inputId}
                  className={`flex min-h-11 h-full flex-col justify-start gap-0.5 -mb-px px-2 py-2 cursor-pointer select-none transition-colors motion-reduce:transition-none peer-focus-visible:ring-2 peer-focus-visible:ring-primary-soft peer-focus-visible:outline-none rounded-t-xs ${
                    disabled ? 'cursor-not-allowed opacity-60' : ''
                  } ${
                    isSelected
                      ? 'border-b-2 border-primary text-ink font-semibold'
                      : 'border-b border-hairline sm:border-b-2 sm:border-transparent text-ink-secondary hover:text-ink'
                  }`}
                >
                  <span className="flex items-center gap-1.5 min-w-0 text-xs sm:text-[13px] leading-5">
                    <Icon
                      size={ICON_SIZE}
                      strokeWidth={ICON_STROKE}
                      aria-hidden="true"
                      className={`shrink-0 ${isSelected ? 'text-ink' : 'text-ink-secondary'}`}
                    />
                    <span className="whitespace-nowrap truncate">
                      {CONTENT_KIND_LABEL[kind]}
                    </span>
                  </span>
                </label>
              )}
            </div>
          );
        })}
      </div>
    </fieldset>
  );
}

