'use client';

import { useState } from 'react';

type Props = {
  /** What lands on the clipboard. */
  text: string;
  /** Spoken name, since most uses of this button are an icon alone. */
  label: string;
  className?: string;
  /** Icon only, or the word "copy" as well. */
  children?: (state: State) => React.ReactNode;
};

type State = 'idle' | 'copied' | 'failed';

/**
 * The one copy button. Copy is a convenience, never the only route — every
 * command on the site is selectable text, and where the clipboard is refused
 * (older desktop app views do refuse it) the button says "select it instead"
 * rather than claiming a copy that did not happen.
 */
export function CopyButton({ text, label, className = '', children }: Props) {
  const [state, setState] = useState<State>('idle');

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setState('copied');
    } catch {
      setState('failed');
    }
    setTimeout(() => setState('idle'), 2200);
  }

  return (
    <button
      type="button"
      onClick={copy}
      aria-label={state === 'failed' ? `${label} — select it instead` : label}
      className={className}
    >
      {children ? (
        children(state)
      ) : state === 'copied' ? (
        <CheckIcon />
      ) : state === 'failed' ? (
        <span className="ir-mono text-[10px] leading-none">select</span>
      ) : (
        <CopyIcon />
      )}
    </button>
  );
}

function CopyIcon() {
  return (
    <svg viewBox="0 0 24 24" className="size-[15px]" fill="none" aria-hidden>
      <rect
        x="9"
        y="9"
        width="11"
        height="11"
        rx="2.5"
        stroke="currentColor"
        strokeWidth="1.7"
      />
      <path
        d="M5 15H4.5A1.5 1.5 0 0 1 3 13.5v-9A1.5 1.5 0 0 1 4.5 3h9A1.5 1.5 0 0 1 15 4.5V5"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
      />
    </svg>
  );
}

function CheckIcon() {
  return (
    <svg viewBox="0 0 24 24" className="size-[15px]" fill="none" aria-hidden>
      <path
        d="m5 12.5 4.5 4.5L19 7"
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
