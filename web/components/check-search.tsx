'use client';

import { useEffect, useMemo, useRef, useState } from 'react';
import type { Entry, Library } from '@/lib/library';
import { CodeText } from './code-text';

/** The terms the README itself uses as examples of what a check names. */
const SUGGESTIONS = ['session key', 'CREATE2', 'permit', 'guardian', 'paymaster'];

const TYPE_MS = 110;
const HOLD_MS = 1600;

/**
 * The library, searchable, inside a dark app window on the landing page. A
 * visitor types what their contract does and gets back the questions Iranti
 * would put to it — before installing anything.
 *
 * The whole dataset is a build-time import, so searching is a filter over an
 * array in memory: no request, no index service, nothing that can be down.
 *
 * While nobody is using it the field types the README's own example terms, so
 * the window shows what it is for rather than sitting empty, and a "demo"
 * marker says that is what is happening. It stops for good the moment the
 * reader focuses the input — a field that keeps typing under you is a trap,
 * not a demo.
 */
export function CheckSearch({
  entries,
  libraries,
  limit = 3,
}: {
  entries: Entry[];
  libraries: Library[];
  limit?: number;
}) {
  const [query, setQuery] = useState('');
  const [lib, setLib] = useState('');
  const [taken, setTaken] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (taken) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    let cancelled = false;
    let word = 0;
    let at = 0;
    let erasing = false;

    function tick() {
      if (cancelled) return;
      const target = SUGGESTIONS[word];
      if (!erasing) {
        at += 1;
        setQuery(target.slice(0, at));
        if (at === target.length) {
          erasing = true;
          timer = setTimeout(tick, HOLD_MS);
          return;
        }
      } else {
        at -= 1;
        setQuery(target.slice(0, at));
        if (at === 0) {
          erasing = false;
          word = (word + 1) % SUGGESTIONS.length;
        }
      }
      timer = setTimeout(tick, erasing ? TYPE_MS / 2 : TYPE_MS);
    }

    let timer = setTimeout(tick, 900);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [taken]);

  const haystack = useMemo(
    () =>
      entries.map((e) => ({
        entry: e,
        text: `${e.id} ${e.title} ${e.check} ${e.section}`.toLowerCase(),
      })),
    [entries],
  );

  const term = query.trim().toLowerCase();
  const hits = useMemo(
    () =>
      haystack
        .filter(({ entry, text }) => {
          if (lib && entry.library !== lib) return false;
          if (!entry.check) return false;
          return !term || text.includes(term);
        })
        .map(({ entry }) => entry),
    [haystack, term, lib],
  );

  const shown = hits.slice(0, limit);

  return (
    // Rounded at the top only: the window rises out of the panel's bottom edge
    // rather than floating inside it, which is what makes it read as a thing
    // you could scroll into rather than a picture of one.
    //
    // The height is fixed, not minimum. These questions run to several
    // sentences, so a box that grew to fit them changed height on every
    // keystroke and shoved the rest of the page about. Fixed box, and the
    // results scroll inside it.
    // Column on a phone, row on a screen — and never `flex-wrap`. A wrapping
    // flex line takes its height from its content rather than from the
    // container, so the pane grew past the box and spilled instead of
    // scrolling. Without wrap the children stretch to the fixed height, which
    // is what gives the list something to scroll inside.
    <div className="flex h-[400px] flex-col overflow-hidden rounded-t-[14px] bg-ir-well ring-1 ring-ir-lt/8 sm:flex-row">
      <nav
        aria-label="Libraries"
        className="ir-scroll-x flex w-full shrink-0 gap-1.5 overflow-x-auto border-b border-ir-lt/8 p-3 text-[13px] sm:w-[200px] sm:flex-col sm:overflow-x-visible sm:border-b-0 sm:border-r sm:p-4"
      >
        {/* The window furniture only makes sense once the rail is a column;
            on a phone it is a scrolling row of filters instead. */}
        <div aria-hidden className="mb-2.5 hidden gap-1.5 sm:flex">
          <span className="size-[9px] rounded-full bg-ir-lt/20" />
          <span className="size-[9px] rounded-full bg-ir-lt/20" />
          <span className="size-[9px] rounded-full bg-ir-lt/20" />
        </div>

        <span className="hidden text-[11px] uppercase tracking-[0.08em] text-ir-lt/60 sm:block">
          Libraries
        </span>

        {/* The design's rail is a static list. Ours filters, so it keeps an
            "All" row: without one the default would be a single library, and
            the heading's claim that every question is searchable here would
            stop being true. */}
        <LibButton
          active={lib === ''}
          label="All"
          count={entries.filter((e) => e.check).length}
          onClick={() => setLib('')}
        />
        {libraries.map((l) => (
          <LibButton
            key={l.prefix}
            active={lib === l.prefix}
            label={l.heading.split(/[ ,]/)[0]}
            count={entries.filter((e) => e.library === l.prefix && e.check).length}
            onClick={() => setLib(l.prefix)}
          />
        ))}
      </nav>

      <div className="flex min-h-0 min-w-0 flex-1 flex-col gap-3 px-5 py-4">
        <label className="relative flex shrink-0 items-center gap-2.5 rounded-[10px] bg-ir-lt/6 px-3.5 shadow-[inset_0_0_0_1px_rgb(var(--ir-lt)/0.12)]">
          <svg
            viewBox="0 0 24 24"
            className="size-4 shrink-0 text-ir-glow"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.2"
            strokeLinecap="round"
            aria-hidden
          >
            <circle cx="11" cy="11" r="7" />
            <path d="M20 20l-3.5-3.5" />
          </svg>
          <span className="sr-only">
            Search the questions Iranti puts to a codebase
          </span>
          <input
            ref={inputRef}
            type="search"
            value={query}
            onFocus={() => setTaken(true)}
            onChange={(e) => {
              setTaken(true);
              setQuery(e.target.value);
            }}
            placeholder="session key, CREATE2, permit…"
            className="min-h-12 min-w-0 flex-1 bg-transparent text-[16px] font-semibold text-ir-lt outline-none placeholder:font-normal placeholder:text-ir-lt/35"
          />
          {/* Says the typing is a demonstration, not a result someone left
              in the box. It goes the moment the reader takes the field. */}
          {!taken ? (
            <span className="ir-mono shrink-0 whitespace-nowrap text-[10.5px] text-ir-lt/55">
              demo
            </span>
          ) : (
            <span className="ir-mono shrink-0 whitespace-nowrap text-[10.5px] text-ir-lt/55">
              {hits.length}
            </span>
          )}
        </label>

        {/* min-h-0 is what lets this shrink inside the fixed box instead of
            pushing it taller; without it the flex child refuses to go below
            its content and the scroll never engages. */}
        <div className="ir-scroll-y flex min-h-0 flex-1 flex-col gap-3">
          {shown.map((e) => (
            // The question alone, not the record's title: the panel asks what
            // it would ask you, so the answer is the question.
            <div
              key={e.id}
              className="flex shrink-0 gap-3.5 rounded-[10px] bg-ir-lt/4 px-3.5 py-3"
            >
              <span className="ir-mono shrink-0 text-[12.5px] text-ir-glow">
                {e.id}
              </span>
              <span className="min-w-0 text-[14px] leading-[1.45] text-ir-lt">
                <CodeText>{e.check}</CodeText>
              </span>
            </div>
          ))}

          {shown.length === 0 ? (
            <p className="px-1 py-6 text-[13px] text-ir-lt/60">
              No question mentions that yet. Try a mechanism — approval, nonce,
              initializer — rather than the name of an attack.
            </p>
          ) : null}
        </div>
      </div>
    </div>
  );
}

function LibButton({
  active,
  label,
  count,
  onClick,
}: {
  active: boolean;
  label: string;
  count: number;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={
        // shrink-0 so the filters keep their width in the scrolling row on a
        // phone rather than being squeezed into unreadable slivers.
        'flex min-w-0 shrink-0 items-center justify-between gap-2 rounded-[7px] px-2 py-1.5 text-left transition-colors ' +
        (active ? 'bg-ir-lt/8 text-ir-lt' : 'text-ir-lt/85 hover:text-ir-lt')
      }
    >
      <span className="min-w-0 truncate">{label}</span>
      <span className="shrink-0 text-ir-lt/60">{count}</span>
    </button>
  );
}
