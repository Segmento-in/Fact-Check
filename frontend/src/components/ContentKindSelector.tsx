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
  const hasLocked = lockedKinds.length > 0;

  return (
    <fieldset className="mb-6">
      <legend className="text-xs font-medium text-ink-secondary mb-2 block">
        What are you checking?
      </legend>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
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
                  className="h-full flex flex-col justify-center gap-0.5 px-2.5 py-2 rounded-pill bg-canvas border border-dashed border-hairline-input text-ink-mute cursor-not-allowed select-none transition-colors motion-reduce:transition-none peer-focus-visible:ring-2 peer-focus-visible:ring-primary-soft peer-focus-visible:outline-none"
                >
                  <span className="flex items-center gap-1.5 min-w-0">
                    <span
                      aria-hidden="true"
                      className="w-3.5 h-3.5 rounded-pill border border-hairline-input flex items-center justify-center shrink-0"
                    />
                    <Icon
                      size={ICON_SIZE}
                      strokeWidth={ICON_STROKE}
                      aria-hidden="true"
                      className="shrink-0 text-ink-mute"
                    />
                    <span className="text-xs leading-tight break-words">
                      {CONTENT_KIND_LABEL[kind]}
                    </span>
                  </span>
                  <span className="flex items-center gap-1 pl-5 text-[11px] leading-tight text-ink-mute">
                    <Lock
                      size={ICON_SIZE_SM}
                      strokeWidth={ICON_STROKE}
                      aria-hidden="true"
                      className="shrink-0"
                    />
                    <span>{COMING_SOON}</span>
                  </span>
                </label>
              ) : (
                <label
                  htmlFor={inputId}
                  className={`${
                    hasLocked ? 'h-full flex items-center gap-1.5 px-2.5 py-2' : 'flex items-center gap-2 px-3 py-2'
                  } rounded-pill bg-canvas cursor-pointer select-none transition-colors motion-reduce:transition-none peer-focus-visible:ring-2 peer-focus-visible:ring-primary-soft peer-focus-visible:outline-none ${
                    disabled ? 'cursor-not-allowed opacity-60' : ''
                  } ${
                    isSelected
                      ? 'border-2 border-primary text-ink font-medium shadow-sm'
                      : 'border border-hairline-input text-ink-secondary hover:text-ink hover:border-hairline-input'
                  }`}
                >
                  <span
                    aria-hidden="true"
                    className={`w-3.5 h-3.5 rounded-pill border flex items-center justify-center shrink-0 ${
                      isSelected ? 'border-primary' : 'border-hairline-input'
                    }`}
                  >
                    {isSelected && (
                      <span className="w-1.5 h-1.5 rounded-pill bg-primary" />
                    )}
                  </span>
                  <Icon
                    size={ICON_SIZE}
                    strokeWidth={ICON_STROKE}
                    aria-hidden="true"
                    className={`shrink-0 ${isSelected ? 'text-primary' : 'text-ink-secondary'}`}
                  />
                  <span className={hasLocked ? 'text-xs leading-tight break-words' : 'text-xs sm:text-sm whitespace-nowrap truncate'}>
                    {CONTENT_KIND_LABEL[kind]}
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

