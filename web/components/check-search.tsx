'use client';

import { useMemo, useState } from 'react';
import type { Entry } from '@/lib/library';
import { CodeText } from './code-text';

const SUGGESTIONS = [
  'session key',
  'CREATE2',
  'permit',
  'guardian',
  'paymaster',
  'blacklist',
];

const LIBS: { key: string; label: string }[] = [
  { key: '', label: 'All' },
  { key: 'W', label: 'Wallets' },
  { key: 'U', label: 'Upgrades' },
  { key: 'P', label: 'Payments' },
  { key: 'D', label: 'Delegation' },
];

/**
 * The library, searchable, on the page. A visitor types what their contract
 * does and gets back the questions Iranti would put to it — before installing
 * anything.
 *
 * The whole dataset is a build-time import, so searching is a filter over an
 * array in memory. No request, no index service, nothing to go down.
 */
export function CheckSearch({
  entries,
  limit = 6,
}: {
  entries: Entry[];
  limit?: number;
}) {
  const [query, setQuery] = useState('');
  const [lib, setLib] = useState('');

  const haystack = useMemo(
    () =>
      entries.map((e) => ({
        entry: e,
        text: `${e.id} ${e.title} ${e.check} ${e.section}`.toLowerCase(),
      })),
    [entries],
  );

  const term = query.trim().toLowerCase();
  const hits = useMemo(() => {
    return haystack
      .filter(({ entry, text }) => {
        if (lib && entry.library !== lib) return false;
        if (!term) return Boolean(entry.check);
        return text.includes(term);
      })
      .map(({ entry }) => entry);
  }, [haystack, term, lib]);

  const shown = hits.slice(0, limit);

  return (
    <div>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="What does your contract do? session keys, a router, a passkey…"
          aria-label="Search the checks"
          className="flex-1 rounded-xl border border-line bg-raise px-4 py-3 text-bone
            placeholder:text-faint outline-none focus-visible:border-amber"
        />
        <div className="flex flex-wrap gap-1.5">
          {LIBS.map((l) => (
            <button
              key={l.key || 'all'}
              type="button"
              onClick={() => setLib(l.key)}
              aria-pressed={lib === l.key}
              className={`rounded-full border px-3 py-1.5 text-sm transition-colors ${
                lib === l.key
                  ? 'border-amber text-amber font-semibold'
                  : 'border-line text-dim hover:text-bone'
              }`}
            >
              {l.label}
            </button>
          ))}
        </div>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2 text-sm text-dim">
        <span className="text-faint">Try</span>
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => setQuery(s)}
            className="ir-mono rounded-md border border-line px-2 py-0.5 text-xs
              text-dim transition-colors hover:border-amber hover:text-amber"
          >
            {s}
          </button>
        ))}
        <span className="ml-auto ir-mono text-xs text-faint">
          {hits.length} of {entries.length}
        </span>
      </div>

      <ul className="mt-6 divide-y divide-line border-y border-line">
        {shown.map((e) => (
          <li key={e.id} className="py-5">
            <div className="ir-mono text-xs font-bold text-amber">{e.id}</div>
            <div className="mt-1 font-semibold text-bone">
              <CodeText>{e.title}</CodeText>
            </div>
            {e.check ? (
              <p className="mt-2 text-[15px] leading-relaxed text-dim">
                <CodeText>{e.check}</CodeText>
              </p>
            ) : e.xref ? (
              <p className="mt-2 text-[15px] text-dim">
                Same incident as <span className="ir-mono text-amber">{e.xref}</span> —
                the full entry is there.
              </p>
            ) : null}
          </li>
        ))}
        {shown.length === 0 ? (
          <li className="py-10 text-dim">
            Nothing matches. Try a weaker word — the checks are written in the
            target&rsquo;s language, not the attack&rsquo;s.
          </li>
        ) : null}
      </ul>

      {hits.length > shown.length ? (
        <p className="mt-4 text-sm text-dim">
          {hits.length - shown.length} more match.{' '}
          <a href="/checks" className="text-amber underline underline-offset-4">
            See all {entries.length} →
          </a>
        </p>
      ) : null}
    </div>
  );
}
