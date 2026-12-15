'use client';

import { useState } from 'react';
import { CopyButton } from '@/components/copy-button';
import { installCommands } from '@/lib/shared';

/** The copy install, from INSTALL.md — look before you install, then install. */
const COPY_COMMANDS = [
  './scripts/install.sh --list',
  './scripts/install.sh --all',
];

/** Where it goes on each agent, from the table in INSTALL.md. */
const HARNESSES = [
  ['Claude Code', '~/.claude/skills'],
  ['Codex CLI', '$CODEX_HOME/skills'],
  ['OpenCode', '~/.agents/skills'],
  ['Hermes', '~/.hermes/skills'],
];

/**
 * The note is the instruction for that route, which the design puts above the
 * commands rather than beside the tab label — a tab reads as a noun, and
 * "a plugin" hung off it was doing a sentence's job.
 */
const ROUTES = [
  {
    name: 'Claude Code',
    note: 'Add the marketplace, then install the plugin.',
    commands: installCommands,
  },
  {
    name: 'Copy install',
    note: 'See every path it would write, then write them.',
    commands: COPY_COMMANDS,
  },
] as const;

export function Install() {
  const [route, setRoute] = useState(0);
  const active = ROUTES[route];

  return (
    <div className="flex flex-col items-center gap-3.5">
      <div className="ir-card flex w-full max-w-[640px] flex-col gap-3.5 p-4">
        {/* A compact pill group at the card's top-left, not two half-width
            buttons: there are two routes, so the control should be the size of
            two words. */}
        <div
          role="tablist"
          aria-label="Install route"
          className="flex self-start gap-0.5 rounded-[10px] bg-ir-sunk p-[3px]"
        >
          {ROUTES.map((r, i) => (
            <button
              key={r.name}
              role="tab"
              type="button"
              aria-selected={route === i}
              tabIndex={route === i ? 0 : -1}
              onClick={() => setRoute(i)}
              className={
                'min-h-[34px] rounded-lg px-3 text-[12.5px] font-semibold transition-colors ' +
                (route === i
                  ? 'bg-ir-panel text-ir-fg shadow-[var(--ir-shadow-hair)]'
                  : 'text-ir-dim hover:text-ir-fg')
              }
            >
              {r.name}
            </button>
          ))}
        </div>

        <div role="tabpanel" aria-label={active.name} className="flex flex-col gap-3.5">
          <p className="text-[14px] text-ir-dim">{active.note}</p>

          {/* The copy button lives inside the terminal, not beside it: it acts
              on what the block holds, so it belongs on the same surface. The
              ground is the constant dark, not the theme's panel — a terminal
              that turned pale in light mode would stop reading as one. */}
          <div className="flex items-center gap-2.5 rounded-[10px] bg-ir-dk py-1.5 pl-4 pr-1.5 text-ir-lt">
            <pre className="ir-mono ir-scroll-x min-w-0 flex-1 overflow-x-auto whitespace-nowrap text-[13px] leading-[1.8]">
              {active.commands.map((c) => (
                <div key={c}>
                  <span className="select-none opacity-50">$ </span>
                  {c}
                </div>
              ))}
            </pre>
            <CopyButton
              text={active.commands.join('\n')}
              label={`Copy the ${active.name} commands`}
              className="grid size-10 shrink-0 place-items-center rounded-lg bg-ir-lt/10 text-ir-lt transition-colors hover:bg-ir-lt/20"
            />
          </div>
        </div>
      </div>

      {/* Where the skill lands on each agent. Hairlines between the cells
          rather than a gap, so the four read as one strip of a table. */}
      <div className="ir-card flex w-full max-w-[640px] flex-wrap overflow-hidden shadow-none ring-1 ring-ir-line">
        {HARNESSES.map(([name, where], i) => (
          <div
            key={name}
            className={
              'flex flex-1 basis-[110px] flex-col items-center gap-1.5 px-2.5 py-4 text-center ' +
              (i < HARNESSES.length - 1
                ? 'shadow-[inset_-1px_0_0_var(--ir-line)]'
                : '')
            }
          >
            <span className="text-[13px] font-bold text-ir-fg">{name}</span>
            {/* These paths are short and matter, so they wrap rather than
                truncate — a cut-off install path is worse than two lines. */}
            <span className="ir-mono break-all text-[10.5px] leading-snug text-ir-dim">
              {where}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
