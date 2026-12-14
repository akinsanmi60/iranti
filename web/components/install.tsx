'use client';

import { useState } from 'react';
import { installCommands } from '@/lib/shared';

/**
 * The install block. Copy is a convenience, not the only route — the commands
 * are selectable text, and if the clipboard API is refused the button says so
 * instead of claiming a copy that did not happen.
 */
export function Install() {
  const [state, setState] = useState<'idle' | 'copied' | 'failed'>('idle');

  async function copy() {
    try {
      await navigator.clipboard.writeText(installCommands.join('\n'));
      setState('copied');
    } catch {
      setState('failed');
    }
    setTimeout(() => setState('idle'), 2200);
  }

  return (
    <div className="rounded-xl border border-line bg-raise">
      <div className="flex items-center justify-between border-b border-line px-4 py-2">
        <span className="ir-mono text-[11px] uppercase tracking-[0.14em] text-faint">
          in Claude Code
        </span>
        <button
          type="button"
          onClick={copy}
          className="ir-mono text-xs text-dim transition-colors hover:text-amber"
        >
          {state === 'copied' ? 'copied' : state === 'failed' ? 'select it instead' : 'copy'}
        </button>
      </div>
      <pre className="ir-mono overflow-x-auto px-4 py-3 text-[13px] leading-6 text-bone">
        {installCommands.map((c) => (
          <div key={c}>
            <span className="text-faint select-none">$ </span>
            {c}
          </div>
        ))}
      </pre>
    </div>
  );
}
