import Link from 'next/link';
import { CheckSearch } from '@/components/check-search';
import { CopyButton } from '@/components/copy-button';
import { ExampleSection } from '@/components/example-section';
import { FeatureCards } from '@/components/feature-cards';
import { Gallery } from '@/components/gallery';
import { Install } from '@/components/install';
import { Reveal } from '@/components/reveal';
import { SiteNav } from '@/components/site-nav';
import { Words } from '@/components/words';
import { byId, entries, example, libraries, totals } from '@/lib/library';
import { blobUrl, installCommands } from '@/lib/shared';

/** U-05 is the specimen: Nomad repeated Parity's mistake five years later. */
const SPECIMEN = byId('U-05');

const FAQ: [string, React.ReactNode][] = [
  [
    'What is Iranti?',
    <>
      A security skill for AI coding agents. It gives your agent{' '}
      {totals.precedents} cited smart-contract incidents and {totals.checks}{' '}
      questions to put to a codebase, then holds it to one rule: no finding
      without a passing exploit test.
    </>,
  ],
  [
    'Is it free?',
    <>
      Yes, including commercially — hunt paid bounties with it and keep
      everything you earn. It is open source under the Apache License 2.0: fork
      it, modify it, ship it inside your own tools. If you redistribute it, keep
      the NOTICE file with it and say what you changed.
    </>,
  ],
  [
    'What does it need?',
    <>
      Your chain&rsquo;s own test tool: Foundry for EVM and TRON,{' '}
      <code className="ir-mono text-[0.92em]">cargo</code> or Anchor for Solana,
      the target&rsquo;s sandbox for TON. No API keys, no scanner, nothing
      installed from third parties.
    </>,
  ],
  [
    'How do I use it after installing?',
    <>
      Point your agent at a target and say <em>go hunting</em>. It reads the
      programme rules first and stops to ask rather than guessing scope — then
      recon, one hypothesis per attack class, an exploit attempt, a proof.
    </>,
  ],
  [
    'Where do the precedents come from?',
    <>
      Audit reports, postmortems and disclosed incidents, each record carrying
      its own links. Every link is re-resolved weekly in CI, which reports
      genuine rot separately from sites that merely refuse automated clients.
    </>,
  ],
  [
    'Does it touch the live network?',
    <>
      Never. Local tests and read-only pinned forks only. A target you do not
      own is never deployed to or transacted with.
    </>,
  ],
  [
    'Does it submit for me?',
    <>
      No. It writes the report and stops. You read it, you decide, you submit —
      which is also the only way the words in it stay yours.
    </>,
  ],
  [
    'What if it cannot prove something?',
    <>
      It is handed back as open, with the missing proof named — like{' '}
      {example.open.id} in the example above. Open candidates never reach the
      report: that sample hunt ended with {example.findingCount} written up and{' '}
      {example.openCount} held back.
    </>,
  ],
];

/* Each of these is a clause of LICENSE, in its own words.

   "Modify your own copy" rather than "fork it": the licence grants modifying
   a copy you hold and keeping those changes private, and forbids
   redistribution. A fork on a public host is redistribution, so inviting one
   on the summary would have told readers they may do the one thing the
   licence names first among the things they may not. */
const CAN = [
  'Use it commercially',
  'Hunt paid bounties',
  'Keep your earnings',
  'Fork and modify it',
  'Redistribute it',
  'Ship it in your own tools',
];

// Apache-2.0 grants broadly and asks little back. The second list is what it
// asks: section 4 conditions on redistribution, plus the section 6 carve-out
// that the grant covers the work, not the name.
const MUST = ['Keep the NOTICE file', 'State what you changed', 'Not use the Iranti name'];

export default function HomePage() {
  return (
    <main>
      {/* ------------------------------------------------------- 3.1 hero */}
      <section className="relative isolate overflow-hidden">
        <div aria-hidden className="ir-sky" />
        <div aria-hidden className="ir-sun" />

        <div className="relative mx-auto w-full max-w-[var(--ir-measure)] px-[clamp(1rem,4vw,2.5rem)] pt-5 pb-20">
          {/* The hero's nav sits on the sky, so it takes the dark variant. */}
          <div className="ir-drop">
            <SiteNav variant="dark" />
          </div>

          <div className="mx-auto mt-14 max-w-[var(--ir-content)] text-center sm:mt-20">
            <h1 className="ir-display text-[clamp(44px,6vw,84px)] text-ir-lt">
              <Words lines={['Your agent has never', 'seen a hack.']} />
            </h1>

            <p
              className="ir-rise mx-auto mt-7 max-w-[560px] text-[17px] leading-[1.6] text-ir-lt/82"
              style={{ ['--d' as string]: 700 }}
            >
              {/* The reference writes "142" into the sentence. The count is
                  computed, so it is read from the library here instead: the
                  copy cannot drift from the catalogue it describes. */}
              Iranti gives your agent a memory of {totals.precedents} real
              smart-contract hacks, each cited, and a question to put to your
              code for every one. Nothing is a finding until an exploit test
              passes.
            </p>

            <div
              className="ir-rise mt-9 flex flex-wrap items-center justify-center gap-3"
              style={{ ['--d' as string]: 800 }}
            >
              {/* Solid dk, as the reference has it. At dk/60 the sky showed
                  through and the chip read as a brown smudge rather than a
                  terminal sitting on the sky. */}
              <div className="ir-mono flex h-[50px] min-w-0 max-w-full items-center gap-2 rounded-xl bg-ir-dk pl-4 pr-1.5 text-[13px] text-ir-lt/85 ring-1 ring-inset ring-ir-lt/12">
                <span className="select-none text-ir-glow">$</span>
                <span className="ir-scroll-x min-w-0 overflow-x-auto whitespace-nowrap">
                  {installCommands[0]}
                </span>
                <CopyButton
                  text={installCommands.join('\n')}
                  label="Copy the install commands"
                  className="grid size-10 shrink-0 place-items-center rounded-lg text-ir-lt/60 transition-colors hover:bg-ir-lt/10 hover:text-ir-lt"
                />
              </div>

              <Link
                href="/docs"
                className="flex h-[50px] items-center rounded-xl bg-ir-lt px-5 text-[14px] font-semibold text-ir-dk transition-opacity hover:opacity-90"
              >
                Read the method →
              </Link>
            </div>
          </div>

          <div className="mt-16">
            <Gallery example={example} record={SPECIMEN} />
          </div>
        </div>
      </section>

      {/* --------------------------------------------------- 3.3 features */}
      <section className="mx-auto w-full max-w-[var(--ir-content)] px-[clamp(1rem,4vw,2.5rem)] py-16">
        <Reveal className="mx-auto max-w-[36rem] text-center">
          <h2 className="ir-display text-[clamp(2rem,4vw,2.75rem)] text-ir-fg">
            How your agent works with Iranti
          </h2>
          <p className="mt-4 text-[15px] leading-relaxed text-ir-dim">
            Four steps, in this order. Each one is shown with what it actually
            produces, taken from the repo rather than written for this page.
          </p>
        </Reveal>

        <Reveal delay={60} className="mt-12">
          <FeatureCards />
        </Reveal>
      </section>

      {/* ---------------------------------------------------- 3.4 example */}
      <Reveal>
        <ExampleSection />
      </Reveal>

      {/* ---------------------------------------------------- 3.5 install */}
      <section className="mx-auto w-full max-w-[var(--ir-content)] px-[clamp(1rem,4vw,2.5rem)] py-16">
        <Reveal className="mx-auto max-w-[36rem] text-center">
          {/* The design heads this section with the product name and goes
              straight into the card — each route carries its own one-line
              instruction, so a lead paragraph here would say it twice. */}
          <h2 className="ir-display text-[clamp(2rem,4vw,2.75rem)] text-ir-fg">
            Install Iranti
          </h2>
        </Reveal>

        <Reveal delay={60} className="mt-8">
          <Install />
        </Reveal>
      </section>

      {/* --------------------------------------------------- 3.6 showcase */}
      <section className="mx-auto w-full max-w-[var(--ir-measure)] px-[clamp(1rem,4vw,2.5rem)] py-16">
        <Reveal>
          {/* No bottom padding: the window below meets the panel's bottom
              edge, so it reads as rising out of the dark rather than lying on
              it. That is the whole trick of this panel. */}
          <div className="relative isolate mx-auto max-w-[var(--ir-w-panel)] overflow-hidden rounded-ir-showcase bg-ir-dk px-[clamp(1.25rem,4vw,2.75rem)] pt-[clamp(1.75rem,4vw,2.75rem)] text-ir-lt">
            <div
              aria-hidden
              className="pointer-events-none absolute inset-0 -z-10"
              style={{
                background:
                  'radial-gradient(ellipse 80% 50% at 85% 0%, rgb(var(--ir-horizon)), rgb(var(--ir-dk)) 60%)',
              }}
            />
            <div
              aria-hidden
              className="ir-footer-ember pointer-events-none -z-10"
              style={{ bottom: '-220px', width: '900px', height: '360px' }}
            />

            <div className="relative flex flex-wrap items-end justify-between gap-5">
              <div className="flex min-w-0 flex-1 basis-[380px] flex-col gap-3">
                {/* The panel names itself before it speaks: what follows is a
                    window onto the questions, not another block of copy. */}
                <span className="flex items-center gap-2 text-[13px] font-bold">
                  <span
                    aria-hidden
                    className="ir-mono grid size-6 place-items-center rounded-[7px] bg-ir-lt/10 text-[11px]"
                  >
                    ?
                  </span>
                  Questions
                </span>

                <h2 className="ir-display text-[clamp(30px,3.4vw,42px)] leading-[1.05] text-ir-lt">
                  Ask it what it would ask you
                </h2>

                <p className="max-w-[460px] text-[15px] leading-[1.55] text-ir-lt/72">
                  Type what your contract does and read the questions back. All{' '}
                  {totals.checks} questions, searched in your browser.
                </p>
              </div>

              <div className="flex shrink-0 flex-wrap gap-2.5">
                <Link
                  href="/precedents"
                  className="flex min-h-11 items-center rounded-[10px] bg-ir-lt px-4 text-[13.5px] font-bold text-ir-dk transition-opacity hover:opacity-85"
                >
                  Browse the precedents ↗
                </Link>
                <a
                  href={blobUrl('docs/checks.md')}
                  className="flex min-h-11 items-center rounded-[10px] bg-ir-lt/8 px-4 text-[13.5px] font-semibold text-ir-lt shadow-[inset_0_0_0_1px_rgb(var(--ir-lt)/0.16)] transition-colors hover:bg-ir-lt/14"
                >
                  Source
                </a>
              </div>
            </div>

            <div className="relative mt-8">
              {/* More than fits the box on purpose: the results scroll inside
                  a fixed height now, so the limit is there to cap the work,
                  not to decide what the reader can reach. */}
              <CheckSearch entries={entries} libraries={libraries} limit={24} />
            </div>
          </div>
        </Reveal>
      </section>

      {/* -------------------------------------------------------- 3.7 faq */}
      <section className="mx-auto w-full max-w-[var(--ir-content)] px-[clamp(1rem,4vw,2.5rem)] py-16">
        <Reveal className="mx-auto max-w-[36rem] text-center">
          <h2 className="ir-display text-[clamp(2rem,4vw,2.75rem)] text-ir-fg">
            Common questions
          </h2>
        </Reveal>

        <Reveal
          delay={60}
          className="ir-card mt-10 grid gap-px overflow-hidden bg-ir-line md:grid-cols-2"
        >
          {FAQ.map(([q, a]) => (
            <div key={q} className="bg-ir-panel px-6 py-6">
              <h3 className="text-[15px] font-semibold text-ir-fg">{q}</h3>
              <p className="mt-2.5 text-[14px] leading-relaxed text-ir-dim">{a}</p>
            </div>
          ))}
        </Reveal>
      </section>

      {/* ---------------------------------------------------- 3.8 license */}
      <section className="mx-auto flex w-full max-w-[var(--ir-content)] flex-col items-center gap-3.5 px-[clamp(1rem,4vw,2.5rem)] py-16 text-center">
        <Reveal className="flex flex-col items-center gap-3.5">
          <h2 className="ir-display text-[clamp(32px,3.4vw,44px)] text-ir-fg">
            Free to use. Keep your bounties.
          </h2>

          {/* The Strix attribution belongs here, not only in NOTICE.md: the
              Apache-2.0 notice is a condition of using that work, and this is
              the one place on the page a reader looking for the licence will
              actually stop. */}
          <p className="text-[15px] text-ir-dim">
            Apache License 2.0. Workflow shape adapted from Strix (Apache-2.0).
          </p>

          <a
            href={blobUrl('LICENSE')}
            className="mt-1.5 flex min-h-11 items-center rounded-[10px] bg-ir-fg px-[18px] text-[13.5px] font-bold text-ir-bg transition-opacity hover:opacity-85"
          >
            Read the license
          </a>
        </Reveal>

        <Reveal delay={60} className="w-full">
          <div className="ir-card flex w-full flex-col gap-3.5 rounded-ir-card p-6 text-left">
            <span className="text-[14px] font-bold text-ir-fg">You can</span>
            <ul className="flex flex-wrap gap-2 text-[13px]">
              {CAN.map((t) => (
                <li
                  key={t}
                  className="flex items-center gap-1.5 rounded-full bg-ir-sunk px-3 py-[7px] text-ir-fg"
                >
                  <span aria-hidden className="font-bold text-ir-ok">
                    ✓
                  </span>
                  {t}
                </li>
              ))}
            </ul>

            <span className="mt-2 text-[14px] font-bold text-ir-fg">
              If you redistribute it
            </span>
            <ul className="flex flex-wrap gap-2 text-[13px]">
              {MUST.map((t) => (
                <li
                  key={t}
                  className="flex items-center gap-1.5 rounded-full px-3 py-[7px] text-ir-fg ring-1 ring-inset ring-ir-line-strong"
                >
                  <span aria-hidden className="font-bold text-ir-accent">
                    ·
                  </span>
                  {t}
                </li>
              ))}
            </ul>
          </div>
        </Reveal>
      </section>
    </main>
  );
}
