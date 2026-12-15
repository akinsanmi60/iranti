import { CodeText } from '@/components/code-text';
import { byId, entries, example, totals, type Entry } from '@/lib/library';

/**
 * Four cards, one per step of the method, each split between words and the
 * thing that step actually produces. Every mock is fed from the repo: the
 * records from the precedent library, the sweep, the test and the sheet from
 * examples/report.json. Nothing is drawn from imagination.
 *
 * The panels alternate peach and dark, and the mock changes sides each time,
 * so the column has a rhythm rather than four identical slabs.
 */

export function FeatureCards() {
  return (
    <div className="flex flex-col gap-5">
      <Card
        title="A memory of real hacks"
        body={`${totals.precedents} incidents, from Parity in 2017 to Bankr in 2026. Each is cited to its postmortem or audit, with the attack reconstructed and the pattern generalised.`}
        tone="peach"
        panel={<LibraryMock />}
      />
      <Card
        title="Every precedent gets a verdict"
        body="Your agent puts each record’s question to your code and answers it: confirmed, ruled out, open or n/a. Each verdict names its proof, the line that stops it, or the proof that’s missing."
        tone="dark"
        flip
        panel={<SweepMock />}
      />
      <Card
        title="Proved, or it isn’t a finding"
        body={`A finding needs a local exploit test that passes and asserts the damage. Here, ${words(CALLS)} batched calls move ${MOVED} ${UNIT} past a ${CAP} ${UNIT} daily cap.`}
        tone="peach"
        panel={<TestMock />}
      />
      <Card
        title="It writes the report"
        body="Location, test, amounts, and the precedents it matches. Open leads and ruled-out paths come too. You hold the account, and you submit."
        tone="dark"
        flip
        panel={<SheetMock />}
      />
    </div>
  );
}

/**
 * One card: the mock on a coloured ground, the words on the panel's own.
 *
 * `flip` reverses the row rather than reordering the two children, so the mock
 * stays first in the document on every card. That matters when the row stacks
 * at narrow widths: the picture always arrives before the words that describe
 * it, and a screen reader meets them in that order too.
 */
function Card({
  title,
  body,
  tone,
  panel,
  flip,
}: {
  title: string;
  body: string;
  tone: 'peach' | 'dark';
  panel: React.ReactNode;
  flip?: boolean;
}) {
  const dark = tone === 'dark';

  return (
    <article
      data-reveal
      className={
        'ir-card ir-card-lift flex flex-wrap overflow-hidden rounded-ir-card ' +
        (flip ? 'flex-row-reverse' : '')
      }
    >
      <div
        className="relative flex min-h-[340px] min-w-0 flex-1 basis-[380px] items-center justify-center p-9"
        style={{
          background: dark
            ? 'radial-gradient(ellipse 90% 60% at 50% 115%, rgb(var(--ir-accent-rgb) / 0.7), rgb(var(--ir-dk)) 70%)'
            : 'linear-gradient(160deg, rgb(var(--ir-accent-rgb) / 0.42), rgb(var(--ir-accent-rgb) / 0.1) 75%)',
        }}
      >
        {/* Registration marks, as on a printer's sheet: they say the panel is
            a plate being shown, not a window into a running app. */}
        <span
          aria-hidden
          className={
            'pointer-events-none text-[16px] ' +
            (dark ? 'text-white/50' : 'text-white/70')
          }
        >
          <i className="ir-cross left-3 top-1.5" />
          <i className="ir-cross right-3 top-1.5" />
          <i className="ir-cross left-3 bottom-1.5" />
          <i className="ir-cross right-3 bottom-1.5" />
        </span>
        <div className="relative w-full max-w-[340px]">{panel}</div>
      </div>

      <div className="flex min-w-0 flex-1 basis-[320px] flex-col justify-center gap-3 p-10">
        <h3 className="ir-display text-[clamp(24px,2.4vw,32px)] leading-[1.15] tracking-[-0.035em] text-ir-fg">
          {title}
        </h3>
        <p className="text-[15px] leading-[1.6] text-ir-dim">{body}</p>
      </div>
    </article>
  );
}

/* --------------------------------------------------------------- the mocks

   All four sit on a coloured ground, so each is the constant light sheet
   rather than the theme's panel: a mock that inverted with the theme would
   vanish into the dark grounds on cards 2 and 4. */

function Sheet({
  children,
  className = '',
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={
        'flex w-full flex-col rounded-xl bg-ir-lt p-3.5 text-[12px] text-ir-dk ' +
        className
      }
    >
      {children}
    </div>
  );
}

/* ----------------------------------------------------------- 01 library */

/** What a reader searching the library for an initialisation bug would find. */
const QUERY = 'initializ';
const SHOWN = ['U-05', 'U-09', 'U-13'].map(byId);

/** The source count, stated only if every record shown really has that many. */
const SOURCES = SHOWN.map((e) => e.urls.length);
const SAME_SOURCES = SOURCES.every((n) => n === SOURCES[0]) ? SOURCES[0] : 0;

function LibraryMock() {
  return (
    <Sheet className="gap-2.5 shadow-[var(--ir-shadow-sheet)]">
      <div className="flex justify-between opacity-70">
        <span>Precedent library</span>
        <span>{totals.precedents} records</span>
      </div>

      <div className="ir-mono flex items-center gap-2 rounded-lg bg-ir-dk/6 px-2.5 py-2 text-[11.5px]">
        <svg
          aria-hidden
          width="12"
          height="12"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.4"
          strokeLinecap="round"
        >
          <circle cx="11" cy="11" r="7" />
          <path d="M20 20l-3.5-3.5" />
        </svg>
        {QUERY}
      </div>

      {SHOWN.map((e) => (
        <RecordRow key={e.id} entry={e} />
      ))}

      <div className="flex justify-between border-t border-ir-dk/10 pt-2 text-[11px]">
        {SAME_SOURCES ? (
          <span className="font-semibold text-ir-ok-ink">
            ✓ {SAME_SOURCES} sources each
          </span>
        ) : (
          <span className="font-semibold text-ir-ok-ink">
            ✓ every record cited
          </span>
        )}
        <span className="opacity-60">{CLASSES.join(' · ')}</span>
      </div>
    </Sheet>
  );
}

/** The library's classes, taken from the ids rather than listed here. */
const CLASSES = [...new Set(entries.map((e) => e.id.split('-')[0]))];

function RecordRow({ entry }: { entry: Entry }) {
  return (
    <div className="flex items-center gap-2.5">
      <span className="ir-mono w-[34px] shrink-0 text-[11px] text-ir-accent-ink">
        {entry.id}
      </span>
      <span className="min-w-0 flex-1 font-semibold leading-[1.3]">
        <CodeText>{headline(entry.title)}</CodeText>
      </span>
      {loss(entry.meta) ? (
        <span className="shrink-0 whitespace-nowrap rounded-[5px] bg-ir-glow/18 px-1.5 py-0.5 text-[10.5px] text-ir-accent-ink">
          {loss(entry.meta)}
        </span>
      ) : null}
    </div>
  );
}

/**
 * The title without its trailing parenthetical. Most records end in the loss
 * and date — "…trusted root to 0x00 ($190M, Aug 2022)" — which the chip beside
 * the row is already showing.
 */
function headline(title: string): string {
  return title.replace(/\s*\([^()]*\)\s*$/, '');
}

/**
 * The loss from a record's meta line, which reads "1 Aug 2022 · ~$190M".
 * Anything in brackets after it is the recovery note, which the chip has no
 * room for and the record page states in full.
 */
function loss(meta: string): string {
  const part = meta.split('·')[1];
  if (!part) return '';
  const amount = part.split('(')[0].trim();
  return /\d/.test(amount) ? amount : '';
}

/* ------------------------------------------------------------- 02 sweep */

/**
 * Five of the sweep's verdicts, the decided ones first.
 *
 * Ordering by verdict rather than by id is the honest way to show a sweep in
 * five rows: the file's own order opens on three ruled-out records, which is
 * true of the run and useless as a picture of it. Nothing is hidden — the
 * footer counts every verdict, including the ones no row shows.
 */
const RANK = ['confirmed', 'open', 'ruled out', 'n/a'];
const SWEPT = [...example.precedents].sort(
  (a, b) => RANK.indexOf(a.verdict) - RANK.indexOf(b.verdict),
);
const SWEPT_TOTAL = example.precedents.length;

function SweepMock() {
  return (
    <Sheet>
      <div className="flex items-center justify-between pb-2">
        <span className="opacity-70">Precedent sweep</span>
        <span className="ir-mono flex gap-1 text-[10px]">
          <span className="rounded bg-ir-dk/7 px-1.5 py-0.5">
            {example.programme.chain}
          </span>
          <span className="rounded bg-ir-dk/7 px-1.5 py-0.5">
            {SWEPT_TOTAL}
          </span>
        </span>
      </div>

      {SWEPT.slice(0, 5).map((p) => {
        const out = p.verdict === 'ruled out';
        return (
          <div
            key={p.id}
            className="flex items-center justify-between gap-2.5 border-t border-ir-dk/8 py-2"
          >
            <span className="flex min-w-0 flex-col gap-0.5">
              {/* Struck through when the verdict is "ruled out": the record
                  was asked and answered, and the line says so without a word. */}
              <span
                className={
                  'ir-mono text-[11.5px] font-medium ' +
                  (out ? 'line-through' : '')
                }
              >
                {p.id}
              </span>
              <span className="truncate text-[11px] opacity-65">
                {headline(byId(p.id).title)}
              </span>
            </span>
            <VerdictChip verdict={p.verdict} />
          </div>
        );
      })}

      <div className="flex justify-between gap-2 border-t border-ir-dk/10 pt-2 text-[11px] font-semibold">
        <span>Round 1</span>
        <span className="text-right text-ir-ok-ink">
          {RANK.filter((v) => example.verdictCounts[v])
            .map((v) => `${example.verdictCounts[v]} ${v}`)
            .join(' · ')}
        </span>
      </div>
    </Sheet>
  );
}

function VerdictChip({ verdict }: { verdict: string }) {
  const style =
    verdict === 'confirmed'
      ? 'bg-ir-ok-ink text-white'
      : verdict === 'open'
        ? 'border-[1.5px] border-dashed border-ir-accent-ink text-ir-accent-ink'
        : 'bg-ir-dk/7 text-ir-dk/70';

  return (
    <span
      className={`shrink-0 whitespace-nowrap rounded-[5px] px-[7px] py-[3px] text-[10.5px] font-semibold ${style}`}
    >
      {verdict}
    </span>
  );
}

/* -------------------------------------------------------------- 03 test */

/**
 * The bars are the example's own numbers: each is the running total after that
 * call, so the picture is the bug. The first bar is inside the cap and green;
 * every one after it has crossed the dashed line the per-call check never
 * looks at, and the last is the full amount that left.
 */
const { cap: CAP, calls: CALLS, perCall: PER_CALL, unit: UNIT } =
  example.finding.proofNumbers;
const MOVED_N = CALLS * PER_CALL;
const MOVED = MOVED_N.toLocaleString('en-GB');

function TestMock() {
  const { finding } = example;

  return (
    <Sheet className="gap-3 shadow-[var(--ir-shadow-sheet)]">
      <div className="flex justify-between opacity-70">
        <span>{finding.id} · exploit test</span>
        <span className="font-bold text-ir-ok-ink opacity-100">PASS</span>
      </div>

      <div className="flex gap-2">
        <Stat label="Daily cap" value={`${CAP}`} unit={UNIT} />
        <Stat label="Calls" value={`${CALLS}`} unit={`× ${PER_CALL} ${UNIT}`} />
        <Stat label="Moved" value={MOVED} unit="in one tx" bad />
      </div>

      <div className="relative flex h-[110px] items-end gap-[5px] pt-[18px]" aria-hidden>
        {/* The cap, drawn where the first call's total lands. */}
        <span
          className="absolute inset-x-0 border-t-[1.5px] border-dashed border-ir-ok-ink"
          style={{ bottom: `${(CAP / MOVED_N) * 92}%` }}
        />
        <span className="absolute left-0 text-[9.5px] font-semibold text-ir-ok-ink"
          style={{ bottom: `${(CAP / MOVED_N) * 92 + 3}%` }}>
          cap
        </span>
        {Array.from({ length: CALLS }, (_, i) => {
          const total = (i + 1) * PER_CALL;
          return (
            <span
              key={i}
              className="flex-1 rounded-t"
              style={{
                height: `${(total / MOVED_N) * 100}%`,
                background:
                  total <= CAP
                    ? 'var(--color-ir-ok-ink)'
                    : i === CALLS - 1
                      ? 'var(--color-ir-glow)'
                      : 'rgb(var(--ir-accent-rgb) / 0.35)',
              }}
            />
          );
        })}
      </div>

      <div className="ir-mono text-[10.5px] opacity-70 [overflow-wrap:anywhere]">
        {testName(finding.poc)}
      </div>
    </Sheet>
  );
}

/** The test's own name, without its directory or the .t.sol suffix. */
function testName(poc: string): string {
  return (poc.split('/').pop() ?? poc).replace(/\.t\.sol$/, '');
}

function Stat({
  label,
  value,
  unit,
  bad,
}: {
  label: string;
  value: string;
  unit: string;
  bad?: boolean;
}) {
  return (
    <div className="flex-1 rounded-lg bg-ir-dk/5 p-2">
      <div className="text-[10.5px] opacity-65">{label}</div>
      <div
        className={
          'text-[18px] font-bold leading-tight ' + (bad ? 'text-ir-accent-ink' : '')
        }
      >
        {value}
      </div>
      <div className="text-[10px] opacity-60">{unit}</div>
    </div>
  );
}

/* ------------------------------------------------------------- 04 sheet */

function SheetMock() {
  const { finding } = example;

  return (
    <div className="relative mx-auto w-full max-w-[320px] rotate-[-2deg] rounded-[10px] bg-ir-lt p-[18px] text-[12px] text-ir-dk">
      {/* Inside the sheet, not floating beside it: a stamp belongs on the
          document it qualifies. */}
      <div aria-hidden className="ir-stamp absolute right-3 top-3.5">
        EXAMPLE
      </div>

      <span className="ir-mono text-[10.5px] opacity-70">
        {finding.id} · {sentence(finding.severity)} ·{' '}
        {finding.submittable ? 'proved' : 'unproved'}
      </span>

      {/* The right padding keeps the title clear of the stamp. */}
      <div className="mt-2.5 pr-[70px] text-[15px] font-bold leading-[1.25]">
        {finding.title}
      </div>

      <Row label="Where">
        <span className="ir-mono text-[10.5px]">{file(finding.location)}</span>
      </Row>
      <Row label="Impact">
        <strong>
          {MOVED} {UNIT} past cap
        </strong>
      </Row>
      <Row label="Matches">
        <span className="ir-mono text-[10.5px] text-ir-accent-ink">
          {finding.matches.join(' · ')}
        </span>
      </Row>
    </div>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="mt-2 flex justify-between gap-2.5 border-t border-ir-dk/10 pt-2">
      <span className="opacity-65">{label}</span>
      {children}
    </div>
  );
}

/** "src/modules/SpendLimit.sol:112-139" as the sheet shows it. */
function file(location: string): string {
  return location.split('/').pop() ?? location;
}

function sentence(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

/** Small counts read better as words in a sentence. */
function words(n: number): string {
  return ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven',
    'eight', 'nine', 'ten'][n] ?? String(n);
}
