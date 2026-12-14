'use client';

import { useMemo, useState } from 'react';
import type { Entry, Library } from '@/lib/library';
import { CodeText } from './code-text';

type Mode = 'checks' | 'precedents';

/**
 * The full library, filterable. 142 rows is small enough to keep in memory and
 * filter on every keystroke, so there is no index service and nothing to fail.
 */
export function LibraryBrowser({
  entries,
  libraries,
  mode,
}: {
  entries: Entry[];
  libraries: Library[];
  mode: Mode;
}) {
  const [query, setQuery] = useState('');
  const [lib, setLib] = useState('');

  const haystack = useMemo(
    () =>
      entries.map((e) => ({
        entry: e,
        text: `${e.id} ${e.title} ${e.check} ${e.section} ${e.meta} ${e.urls.join(' ')}`
          .toLowerCase(),
      })),
    [entries],
  );

  const term = query.trim().toLowerCase();
  const hits = useMemo(
    () =>
      haystack
        .filter(({ entry, text }) => {
          if (lib && entry.library !== lib) return false;
          if (mode === 'checks' && !entry.check) return false;
          return !term || text.includes(term);
        })
        .map(({ entry }) => entry),
    [haystack, term, lib, mode],
  );

  const pool = mode === 'checks' ? entries.filter((e) => e.check) : entries;

  return (
    <div>
      <div className="sticky top-14 z-10 -mx-6 border-b border-line bg-ground/95 px-6 py-4 backdrop-blur">
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={
            mode === 'checks'
              ? 'session key, CREATE2, permit, guardian, paymaster…'
              : 'Parity, Ronin, passkey, router, W-04…'
          }
          aria-label="Search the library"
          className="w-full rounded-xl border border-line bg-raise px-4 py-3 text-bone
            placeholder:text-faint outline-none focus-visible:border-amber"
        />
        <div className="mt-3 flex flex-wrap items-center gap-1.5">
          <Chip active={lib === ''} onClick={() => setLib('')}>
            All
          </Chip>
          {libraries.map((l) => (
            <Chip key={l.prefix} active={lib === l.prefix} onClick={() => setLib(l.prefix)}>
              {l.heading.split(',')[0]}
            </Chip>
          ))}
          <span className="ml-auto ir-mono text-xs text-faint">
            {hits.length} of {pool.length}
          </span>
        </div>
      </div>

      <ul className="divide-y divide-line">
        {hits.map((e) => (
          <li key={e.id} className="py-6">
            <div className="flex flex-wrap items-baseline gap-3">
              <span className="ir-mono text-xs font-bold text-amber">{e.id}</span>
              {e.section ? (
                <span className="ir-mono text-[11px] uppercase tracking-[0.12em] text-faint">
                  {e.section}
                </span>
              ) : null}
            </div>
            <h2 className="mt-1.5 font-semibold text-bone">
              <CodeText>{e.title}</CodeText>
            </h2>

            {e.xref ? (
              <p className="mt-2 text-[15px] text-dim">
                Same incident as <span className="ir-mono text-amber">{e.xref}</span> —
                the full entry is there.
              </p>
            ) : (
              <>
                {mode === 'checks' && e.check ? (
                  <p className="mt-2 max-w-4xl text-[15px] leading-relaxed text-dim">
                    <CodeText>{e.check}</CodeText>
                  </p>
                ) : null}
                {mode === 'precedents' ? (
                  <div className="mt-2 flex flex-wrap items-baseline gap-x-3 gap-y-1 text-sm text-dim">
                    {e.meta ? <span>{e.meta}</span> : null}
                    <span className="text-faint">·</span>
                    {e.urls.length > 0 ? (
                      <span className="flex flex-wrap gap-2">
                        {e.urls.map((u, i) => (
                          <a
                            key={u}
                            href={u}
                            rel="noreferrer"
                            className="text-amber underline underline-offset-4"
                          >
                            {i + 1}
                          </a>
                        ))}
                      </span>
                    ) : (
                      <span className="text-faint">{e.sourceText}</span>
                    )}
                  </div>
                ) : null}
              </>
            )}
          </li>
        ))}
        {hits.length === 0 ? (
          <li className="py-16 text-dim">
            Nothing matches. Try a weaker word — the checks are written in the
            target&rsquo;s language, not the attack&rsquo;s.
          </li>
        ) : null}
      </ul>
    </div>
  );
}

function Chip({
  active,
  onClick,
  children,
}: {
  active: boolean;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={`rounded-full border px-3 py-1.5 text-sm transition-colors ${
        active
          ? 'border-amber text-amber font-semibold'
          : 'border-line text-dim hover:text-bone'
      }`}
    >
      {children}
    </button>
  );
}
