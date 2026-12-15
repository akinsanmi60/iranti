'use client';

import { useEffect, useRef, useState } from 'react';
import { Timeline } from '@/components/timeline';
import { CodeText } from '@/components/code-text';
import { totals, type Entry, type ExampleHunt } from '@/lib/library';

const TABS = ['Hunt', 'Timeline', 'Record', 'Report'] as const;
type Tab = (typeof TABS)[number];

const ADVANCE_MS = 7000;

/**
 * The product shot, in four views. It auto-advances until the reader takes
 * over — picking a tab, focusing one, or hovering the shot — and then stays
 * where they left it, because a panel that moves while you are reading it is
 * worse than one that never moved at all.
 *
 * Everything shown is real: the hunt and the report come from
 * examples/report.json, the record from the precedent library, the timeline
 * from the dated incidents. Each one carries an "example" chip, so nothing
 * here can be mistaken for a finding against someone's live code.
 */
export function Gallery({
  example,
  record,
}: {
  example: ExampleHunt;
  record: Entry;
}) {
  const [tab, setTab] = useState<Tab>('Hunt');
  const [held, setHeld] = useState(false);
  const tabsRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (held) return;
    const id = setTimeout(
      () => setTab(TABS[(TABS.indexOf(tab) + 1) % TABS.length]),
      ADVANCE_MS,
    );
    return () => clearTimeout(id);
  }, [tab, held]);

  /** Arrow keys move between tabs, as a tablist is expected to. */
  function onKeyDown(e: React.KeyboardEvent) {
    const step = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
    if (!step) return;
    e.preventDefault();
    setHeld(true);
    const next = TABS[(TABS.indexOf(tab) + step + TABS.length) % TABS.length];
    setTab(next);
    tabsRef.current
      ?.querySelector<HTMLButtonElement>(`[data-tab="${next}"]`)
      ?.focus();
  }

  return (
    <div
      onMouseEnter={() => setHeld(true)}
      onFocusCapture={() => setHeld(true)}
    >
      <div
        ref={tabsRef}
        role="tablist"
        aria-label="What Iranti produces"
        onKeyDown={onKeyDown}
        className="mx-auto flex w-fit max-w-full gap-1 overflow-x-auto rounded-full bg-ir-lt/22 p-1 backdrop-blur"
      >
        {TABS.map((t) => (
          <button
            key={t}
            data-tab={t}
            role="tab"
            type="button"
            aria-selected={tab === t}
            tabIndex={tab === t ? 0 : -1}
            onClick={() => {
              setHeld(true);
              setTab(t);
            }}
            className={
              'shrink-0 rounded-full px-4 py-1.5 text-[13px] font-medium transition-colors ' +
              (tab === t
                ? 'bg-ir-lt text-ir-dk'
                : 'text-ir-dk/62 hover:text-ir-dk')
            }
          >
            {t}
          </button>
        ))}
      </div>

      <div className="ir-shot ir-arrive mx-auto mt-6 max-w-[var(--ir-w-shot)] overflow-hidden">
        <div className="flex items-center gap-3 border-b border-ir-lt/10 px-4 py-2.5">
          {/* Window chrome. The same three in both themes, so they are tokens
              of their own rather than anything derived from the palette. */}
          <span aria-hidden className="flex gap-1.5">
            {['bg-ir-win-close', 'bg-ir-win-min', 'bg-ir-win-max'].map((c) => (
              <span key={c} className={`size-2.5 rounded-full opacity-70 ${c}`} />
            ))}
          </span>
          <span className="ir-mono min-w-0 flex-1 truncate text-center text-[11.5px] text-ir-lt/50">
            {TITLES[tab](example, record)}
          </span>
          <span className="ir-mono shrink-0 rounded-full bg-ir-glow/20 px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] text-ir-sun">
            example
          </span>
        </div>

        <div
          key={tab}
          role="tabpanel"
          aria-label={tab}
          // The handoff's 330px fits the Hunt tab and nothing else: the
          // timeline's year row and the report sheet both ran past it, and
          // because all four tabs share this box the shortest one was setting
          // the height for the tallest. 460px holds the tallest panel whole,
          // so switching tabs no longer resizes the window either.
          className="ir-wipe flex min-h-[460px] flex-col justify-center p-4 sm:p-6"
        >
          {tab === 'Hunt' ? <Hunt example={example} /> : null}
          {tab === 'Timeline' ? <TimelinePanel /> : null}
          {tab === 'Record' ? <Record record={record} /> : null}
          {tab === 'Report' ? <Report example={example} /> : null}
        </div>
      </div>
    </div>
  );
}

/**
 * The window title reads as a path in the design — `iranti · <what> · <which>`
 * — so the four panels announce themselves the same way instead of each
 * inventing a phrase. The precedent count is read from the library rather
 * than written into the string.
 */
const TITLES: Record<Tab, (e: ExampleHunt, r: Entry) => string> = {
  Hunt: (e) => `iranti · ${e.target} · hunt`,
  Timeline: () => `iranti · ${totals.precedents} precedents · timeline`,
  Record: (_e, r) => `iranti · precedents · ${r.id}`,
  Report: (e) => `iranti · report · ${e.finding.id}`,
};

/* ------------------------------------------------------------------ Hunt */

function Hunt({ example }: { example: ExampleHunt }) {
  const { finding, open, verdictCounts, precedents } = example;
  const total = Object.values(verdictCounts).reduce((a, b) => a + b, 0);
  let i = 0;

  return (
    <div className="ir-mono space-y-2.5 text-[12.5px] leading-[1.7]">
      <Line i={i++} cmd="/iranti:scope">
        engagement card filled — target{' '}
        <span className="text-ir-lt">{example.target}</span>, scope
        and known issues read first
      </Line>

      <Line i={i++} cmd="/iranti:recon">
        cloned at the pinned commit, built, attack surface mapped
      </Line>

      <Line i={i++} cmd="/iranti:sweep">
        {total} precedents put to the code
      </Line>

      <div className="flex flex-wrap gap-1.5 pl-0 sm:pl-[220px]">
        {precedents.slice(0, 10).map((p) => (
          <Verdict key={p.id} id={p.id} verdict={p.verdict} />
        ))}
        <span className="self-center text-[11px] text-ir-lt/45">
          + {Math.max(0, total - 10)} more
        </span>
      </div>

      {/* The repo's own re-run command, from USAGE.md: a finding exists only
          once this passes against the target's build. */}
      <Line i={i++} cmd="forge test --match-path">
        <span className="break-all">&apos;**/iranti/**&apos;</span>{' '}
        <span className="text-ir-ok-bright">
          [PASS] {finding.poc.split('/').pop()}
        </span>
      </Line>

      <Line i={i++} cmd="/iranti:report">
        {example.findingCount} confirmed ({finding.severity}), {example.openCount}{' '}
        open —{' '}
        <span className="text-ir-glow">
          {open.id} held back, missing proof named
        </span>
      </Line>
    </div>
  );
}

function Line({
  i,
  cmd,
  children,
}: {
  i: number;
  cmd: string;
  children: React.ReactNode;
}) {
  return (
    <div
      className="ir-line-in flex flex-col gap-0.5 sm:flex-row sm:gap-3"
      style={{ ['--i' as string]: i }}
    >
      <span className="shrink-0 text-ir-glow sm:w-[220px]">
        <span aria-hidden className="select-none opacity-60">
          ›{' '}
        </span>
        {cmd}
      </span>
      <span className="min-w-0 flex-1 text-ir-lt/72">
        {children}
      </span>
    </div>
  );
}

function Verdict({ id, verdict }: { id: string; verdict: string }) {
  const style =
    verdict === 'confirmed'
      ? 'bg-ir-ok-bright text-ir-dk'
      : verdict === 'open'
        ? 'border-[1.5px] border-dashed border-ir-glow text-ir-glow'
        : 'bg-ir-lt/8 text-ir-lt/55';

  return (
    <span
      title={`${id} — ${verdict}`}
      className={`rounded px-1.5 py-0.5 text-[10.5px] ${style}`}
    >
      {id}
    </span>
  );
}

/* -------------------------------------------------------------- Timeline */

function TimelinePanel() {
  return (
    <div>
      {/* The chart carries its own 760px minimum, so this only has to let it
          scroll: below that width the dates would collide rather than shrink. */}
      <div className="ir-scroll-x overflow-x-auto">
        <Timeline />
      </div>
      {/* The chart is unlabelled without this: it says the dots are real
          records rather than an illustration of some. */}
      <p className="mt-2 text-center text-[13px] text-ir-lt/70">
        Every dot is a real incident in the library, placed by date and sized by
        loss.
      </p>
    </div>
  );
}

/* ---------------------------------------------------------------- Record */

function Record({ record }: { record: Entry }) {
  const [when, loss] = record.meta.split('·').map((s) => s.trim());

  return (
    <div className="flex flex-wrap items-center gap-6">
      <div className="ir-card min-w-0 flex-1 basis-[20rem] rotate-[-1.5deg] p-5">
        <div className="flex items-baseline gap-3">
          <span className="ir-mono text-[12px] font-bold text-ir-accent">
            {record.id}
          </span>
          <span className="ir-mono text-[11px] text-ir-faint">{record.section}</span>
        </div>
        <h3 className="mt-2.5 text-[16.5px] font-medium leading-snug text-ir-fg">
          <CodeText>{record.title}</CodeText>
        </h3>
        <dl className="mt-4 grid grid-cols-2 gap-x-4 border-t border-ir-line pt-3">
          <div>
            <dt className="ir-tag text-[10px] text-ir-faint">when</dt>
            <dd className="ir-mono mt-1 text-[13px] text-ir-dim">{when}</dd>
          </div>
          <div>
            <dt className="ir-tag text-[10px] text-ir-faint">loss</dt>
            <dd className="ir-mono mt-1 text-[13px] text-ir-fg">{loss}</dd>
          </div>
        </dl>
        <p className="ir-mono mt-3 border-t border-ir-line pt-3 text-[11px] text-ir-faint">
          {record.urls.length} sources, re-resolved weekly
        </p>
      </div>

      <div className="min-w-0 flex-1 basis-[18rem]">
        <div className="ir-tag text-[10.5px] text-ir-glow">
          {record.id} → asked of your code
        </div>
        <p className="mt-3 text-[15px] leading-relaxed text-ir-lt/85">
          <CodeText>{record.check}</CodeText>
        </p>
      </div>
    </div>
  );
}

/* ---------------------------------------------------------------- Report */

function Report({ example }: { example: ExampleHunt }) {
  const { finding } = example;

  // The sheet is the submission as it would be filed: who it is against, what
  // the finding is, and the four facts a programme triages on. The steps are
  // the Hunt tab's job — repeating them here made the sheet a story rather
  // than a record.
  const severity = finding.severity.charAt(0).toUpperCase() + finding.severity.slice(1);
  const verdict = [severity, finding.poc ? 'proved' : 'unproved']
    .concat(finding.submittable ? ['submittable'] : [])
    .join(' · ');

  const rows: Array<[string, React.ReactNode]> = [
    ['Severity', <strong key="s">{verdict}</strong>],
    ['Location', <Mono key="l">{finding.location}</Mono>],
    ['Test', <Mono key="t">{finding.poc.split('/').pop()}</Mono>],
    [
      'Matches',
      <Mono key="m" accent>
        {finding.matches.join(' · ')}
      </Mono>,
    ],
  ];

  return (
    <article className="relative mx-auto w-full max-w-[620px] rounded-xl bg-ir-lt p-8 text-ir-dk">
      {/* Inside the sheet, not floating beside it: a stamp belongs on the
          document it qualifies. */}
      <div aria-hidden className="ir-stamp absolute right-[22px] top-6">
        EXAMPLE
      </div>

      <span className="ir-mono text-[12px] opacity-70">
        {example.target} · commit {example.commit}
      </span>

      <h3 className="mt-3.5 pr-[110px] text-[24px] font-bold leading-[1.2] tracking-[-0.02em]">
        {finding.id} — {finding.title}
      </h3>

      <div className="mt-3.5 flex flex-col text-[14px]">
        {rows.map(([label, value]) => (
          <div
            key={label}
            className="flex justify-between gap-4 border-t border-ir-dk/12 py-2.5 last:border-b"
          >
            <span className="shrink-0 opacity-70">{label}</span>
            {value}
          </div>
        ))}
      </div>
    </article>
  );
}

/** Right-aligned mono value for the report sheet's rows. */
function Mono({ children, accent }: { children: React.ReactNode; accent?: boolean }) {
  return (
    <span
      className={
        'ir-mono text-right text-[12.5px] [overflow-wrap:anywhere] ' +
        (accent ? 'text-ir-accent' : '')
      }
    >
      {children}
    </span>
  );
}
