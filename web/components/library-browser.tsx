'use client';

import { type CSSProperties, type ReactNode, useMemo, useState } from 'react';
import type { Entry, Library } from '@/lib/library';
import { CodeText } from './code-text';

const FIRST_PAGE = 14;
const PAGE = 20;

/**
 * The whole library, filterable. 142 rows is small enough to keep in memory
 * and filter on every keystroke, so there is no index service and nothing to
 * fail — and no backend to be offline. A row opens to show the question the
 * sweep puts to a target's code, which is why there is no separate /checks.
 *
 * The page header is passed in rather than rendered above this component:
 * the design runs the section rail the full height of the column, starting
 * level with the heading, and a sticky rail can only do that if the heading
 * is inside the column it sits beside.
 */
export function LibraryBrowser({
  entries,
  libraries,
  uniqueSources,
  header,
}: {
  entries: Entry[];
  libraries: Library[];
  uniqueSources: number;
  header: ReactNode;
}) {
  const [query, setQuery] = useState('');
  const [lib, setLib] = useState('');
  const [section, setSection] = useState('');
  const [shown, setShown] = useState(FIRST_PAGE);
  const [open, setOpen] = useState<string | null>(null);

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
          if (section && entry.section !== section) return false;
          return !term || text.includes(term);
        })
        .map(({ entry }) => entry),
    [haystack, term, lib, section],
  );

  /** The sections of whichever library is in view, in the order they appear. */
  const sections = useMemo(() => {
    const seen: string[] = [];
    for (const e of entries) {
      if (lib && e.library !== lib) continue;
      if (e.section && !seen.includes(e.section)) seen.push(e.section);
    }
    return seen;
  }, [entries, lib]);

  function pick(prefix: string) {
    setLib(prefix);
    setSection('');
    setShown(FIRST_PAGE);
  }

  const visible = hits.slice(0, shown);
  const more = hits.length - visible.length;

  return (
    <div className="flex flex-wrap items-start gap-x-12 gap-y-10">
      <div className="order-1 flex min-w-0 flex-1 basis-[36rem] flex-col gap-7">
        {header}

        {/* The libraries as tabs. Each count and each id range comes from the
            data, so a new precedent shows up here without anything being
            retyped.

            The page settles in reading order: header, then the tabs, then the
            list. --d is the delay in ms; the animation is in global.css so it
            is off under prefers-reduced-motion and before hydration. */}
        <div className="ir-rise flex flex-wrap gap-2.5" style={{ '--d': 110 } as CSSProperties}>
          <LibraryCard
            active={lib === ''}
            count={entries.length}
            range="all"
            name="All libraries"
            onClick={() => pick('')}
          />
          {libraries.map((l) => (
            <LibraryCard
              key={l.prefix}
              active={lib === l.prefix}
              count={l.count}
              // "W" alone names nothing, and "35" alone does not say which
              // ids. Together they read as the span the card covers.
              range={`${l.prefix}-01…${l.count}`}
              name={l.short}
              onClick={() => pick(l.prefix)}
            />
          ))}
        </div>

        <div className="ir-rise ir-card overflow-hidden" style={{ '--d': 200 } as CSSProperties}>
          <label className="flex items-center gap-3 border-b border-ir-line px-5">
            <SearchIcon />
            <span className="sr-only">Search the precedents</span>
            <input
              type="search"
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setShown(FIRST_PAGE);
              }}
              placeholder="Search incidents, ids or patterns: Nomad, initializer, permit…"
              className="h-[60px] min-w-0 flex-1 bg-transparent text-[16px] text-ir-fg outline-none placeholder:text-ir-faint"
            />
            <span className="ir-mono shrink-0 text-[12px] text-ir-faint">
              {hits.length} of {entries.length}
            </span>
          </label>

          {hits.length === 0 ? (
            <p className="px-5 py-7 text-[15px] text-ir-dim">
              No precedent matches that. Try a mechanism (approval, nonce,
              initializer) instead of a product name.
            </p>
          ) : (
            <ul className="divide-y divide-ir-line">
              {visible.map((e) => (
                <Row
                  key={e.id}
                  entry={e}
                  open={open === e.id}
                  onToggle={() => setOpen(open === e.id ? null : e.id)}
                />
              ))}
            </ul>
          )}

          {more > 0 ? (
            // A centred pill inside the card, not a full-width bar: the bar
            // read as a second row of the list.
            <div className="flex justify-center border-t border-ir-line p-4">
              <button
                type="button"
                onClick={() => setShown(shown + PAGE)}
                className="h-11 rounded-[10px] bg-ir-sunk px-[18px] text-[13.5px] font-bold text-ir-fg transition-colors hover:bg-ir-line"
              >
                Show {Math.min(PAGE, more)} more
              </button>
            </div>
          ) : null}
        </div>

        <p
          className="ir-rise text-[13px] leading-relaxed text-ir-faint"
          style={{ '--d': 260 } as CSSProperties}
        >
          {uniqueSources} linked sources in all. Where a source is not a web page
          — a PoC file, an audit PDF, the entry above it — the record names it
          instead of linking it.
        </p>
      </div>

      {/* A 200px rail beside the column from 1024px, sticky so it stays level
          with the list. Below it on a phone, where a 200px column of names
          under the list would be a dead strip, the same sections become a
          wrapping row of chips. Every box in the chain needs min-w-0: without
          it the longest name sets the row's min-content width and pushes the
          page sideways. */}
      <nav
        aria-label="Sections"
        className="ir-rise order-2 w-full min-w-0 shrink-0 lg:sticky lg:top-6 lg:w-[200px] lg:grow-0 lg:self-start lg:pt-2"
        style={{ '--d': 200 } as CSSProperties}
      >
        {/* Just "Sections", not "U sections": the list below already narrows
            to the selected library, and the selected card says which. */}
        <span className="block text-[12px] font-semibold text-ir-faint">Sections</span>
        <ul className="mt-2.5 flex max-w-full flex-wrap gap-1.5 lg:mt-1.5 lg:block lg:gap-0">
          {sections.map((name) => {
            const active = section === name;
            return (
              <li key={name} className="min-w-0 max-w-full">
                <button
                  type="button"
                  aria-pressed={active}
                  onClick={() => {
                    setSection(active ? '' : name);
                    setShown(FIRST_PAGE);
                  }}
                  className={
                    'max-w-full break-words rounded-md border border-ir-line px-2.5 py-1.5 text-left text-[12.5px] transition-colors hover:text-ir-fg ' +
                    'lg:w-full lg:rounded-none lg:border-0 lg:border-l-2 lg:py-[5px] lg:pl-3 lg:pr-0 ' +
                    (active
                      ? 'border-ir-accent bg-ir-sunk font-bold text-ir-fg lg:border-l-ir-glow lg:bg-transparent'
                      : 'border-ir-line font-medium text-ir-dim lg:border-l-ir-line')
                  }
                >
                  {name}
                </button>
              </li>
            );
          })}
        </ul>
      </nav>
    </div>
  );
}

function Row({
  entry: e,
  open,
  onToggle,
}: {
  entry: Entry;
  open: boolean;
  onToggle: () => void;
}) {
  return (
    <li>
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={open}
        className={
          'flex w-full items-start gap-4 px-5 py-4 text-left transition-colors ' +
          // An open row is washed with the accent at 8%, which is what marks it
          // as the one you opened. Hover is the neutral sunk tint, so the two
          // states stay tellable apart.
          (open ? 'bg-ir-glow/8' : 'hover:bg-ir-sunk')
        }
      >
        {/* A fixed 48px column, so every title in the list starts on the same
            vertical and the ids read as a column rather than as ragged text. */}
        <span className="ir-mono w-12 shrink-0 pt-0.5 text-[13px] font-medium text-ir-accent">
          {e.id}
        </span>

        <span className="min-w-0 flex-1">
          <span className="block text-[15px] font-semibold leading-[1.4] text-ir-fg">
            <CodeText>{e.title}</CodeText>
          </span>
          {e.meta ? (
            // The design wraps the meta line rather than truncating it: a date
            // cut off at "…" is worth less than a second line.
            <span className="mt-1 block text-[12.5px] leading-snug text-ir-faint">
              {e.meta}
              {e.section ? ` · ${e.section}` : ''}
            </span>
          ) : null}
        </span>

        <span
          className={
            // A 6px rounded rect in the design, not a pill, and set in the body
            // face rather than mono.
            'shrink-0 whitespace-nowrap rounded-md px-2 py-[3px] text-[11.5px] font-semibold ' +
            (e.urls.length > 0
              ? 'bg-ir-sunk text-ir-dim'
              : 'border border-dashed border-ir-line-strong text-ir-faint')
          }
        >
          {e.urls.length > 0
            ? `${e.urls.length} source${e.urls.length > 1 ? 's' : ''}`
            : 'source named'}
        </span>
      </button>

      {open ? (
        // No tint and no rule in the design: the panel is indented to the
        // title's own left edge (48px column + 16px gap + 20px padding) so it
        // reads as that row continuing, not as a separate band.
        <div className="ir-rise-quick flex min-w-0 flex-col gap-2 break-words pb-[18px] pl-[84px] pr-5">
          <span className="ir-mono text-[11.5px] text-ir-accent">
            {e.id} → asked of your code
          </span>

          {e.xref ? (
            <p className="text-[15px] font-medium leading-[1.55] text-ir-fg">
              This record&rsquo;s question lives under{' '}
              <span className="ir-mono text-ir-accent">{e.xref}</span>, the entry it
              cross-references.
            </p>
          ) : e.check ? (
            <p className="text-[15px] font-medium leading-[1.55] text-ir-fg">
              <CodeText>{e.check}</CodeText>
            </p>
          ) : (
            <p className="text-[15px] font-medium leading-[1.55] text-ir-fg">
              This record carries no question of its own.
            </p>
          )}
        </div>
      ) : null}
    </li>
  );
}

function LibraryCard({
  active,
  name,
  range,
  count,
  onClick,
}: {
  active: boolean;
  name: string;
  range: string;
  count: number;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={
        // flex-wrap breaks a line at the items' *base* size before it shrinks
        // any of them, so this basis is what decides whether all five cards
        // share one row. 140 × 5 + four 10px gaps = 740, which the 792px
        // column clears; a narrower column drops the fifth, as it should.
        'flex min-h-[76px] flex-1 basis-[140px] flex-col gap-1 rounded-[14px] px-4 py-3.5 text-left transition-colors ' +
        (active
          ? 'bg-ir-fg text-ir-bg shadow-[var(--ir-shadow-tab)]'
          : 'bg-ir-panel text-ir-fg shadow-[0_0_0_1px_rgb(var(--ir-ink)/0.08)] hover:bg-ir-sunk')
      }
    >
      <span className="flex items-baseline gap-2">
        <span className="ir-display text-[26px] leading-none">{count}</span>
        <span className="ir-mono text-[12px] opacity-70">{range}</span>
      </span>
      <span className="text-[13px] font-semibold">{name}</span>
    </button>
  );
}

function SearchIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      className="size-[18px] shrink-0 text-ir-accent"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      aria-hidden
    >
      <circle cx="11" cy="11" r="7" />
      <path d="M20 20l-3.5-3.5" />
    </svg>
  );
}
