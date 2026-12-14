import Link from 'next/link';
import { Timeline } from '@/components/timeline';
import { Words } from '@/components/words';
import { Reveal } from '@/components/reveal';
import { CheckSearch } from '@/components/check-search';
import { Install } from '@/components/install';
import { entries, totals, yearsCovered } from '@/lib/library';
import { repoUrl } from '@/lib/shared';

const ARCS = [
  {
    span: '2017 → 2022',
    cause: 'Uninitialised implementation',
    from: 'Parity’s wallet library was never initialised. A stranger claimed it, called kill, and froze ~513k ETH.',
    to: 'Nomad’s upgrade initialised the trusted root to 0x00, and every message validated. $190M, five years later.',
  },
  {
    span: '2022 → 2025',
    cause: 'Key or delegation left live',
    from: 'Ronin still honoured an Axie DAO allowlist granted months earlier for a traffic spike. Nobody revoked it. $620M.',
    to: 'UPCX’s withdrawByAdmin stayed reachable from one compromised key. $70M.',
  },
  {
    span: '2022 → 2024',
    cause: 'Router holds the approvals',
    from: 'Transit Swap executed caller-supplied swap data, so the router called transferFrom on its own users.',
    to: 'LI.FI shipped a facet without the validation the others had, five days before it was drained.',
  },
];

const VERDICTS = [
  ['confirmed', 'an exploit test passes', 'the test path'],
  ['ruled out', 'the code stops it', 'the line or test that stops it'],
  ['open', 'might be real, not proven', 'precisely what proof is missing'],
  ['n/a', 'the feature it needs is absent', 'the named feature'],
];

const IN_SCOPE = [
  ['Bug bounty', 'Immunefi, HackenProof, Cantina — in-scope assets, local forks'],
  ['Audit contests', 'Sherlock, Cantina, inside the window'],
  ['Your own contracts', 'any repo you own, including pre-deployment'],
  ['Languages', 'Solidity, Vyper, Rust/Anchor, FunC, Tact'],
];

const OUT_SCOPE = [
  ['Off-chain infrastructure', 'the web app, API, RPC, CI/CD, cloud, admin panels'],
  ['Key management and opsec', 'how signers hold keys — a code tool cannot see that'],
  ['Formal verification', 'it writes exploit tests; it never proves a bug absent'],
  ['Economic and MEV modelling', 'entry points yes, market simulation no'],
  ['Automated scanning', 'no automated analysis at all; it does not run itself'],
  ['Submission automation', 'you hold the account, you submit'],
];

const CHAINS = [
  ['EVM', 'Foundry', 'Native — the library is written in its terms'],
  ['TRON / TVM', 'Foundry', 'Verified on-chain, Nov 2026'],
  ['Solana / SVM', 'cargo / anchor', 'Attack-class taxonomy, not individually sourced'],
  ['TON', 'target’s sandbox', 'Taxonomy, least verified — confirm before relying on it'],
];

export default function HomePage() {
  return (
    <main className="ir">
      {/* ------------------------------------------------------------ hero */}
      <section className="relative overflow-hidden border-b border-line">
        <div
          aria-hidden
          className="ir-glow pointer-events-none absolute left-1/2 top-[-28%] h-[560px]
            w-[900px] -translate-x-1/2 rounded-full opacity-60 blur-[90px]"
          style={{
            background:
              'radial-gradient(closest-side, rgba(224,163,62,0.22), rgba(224,163,62,0))',
          }}
        />

        <div className="relative mx-auto w-full max-w-6xl px-6 pt-20 pb-16 sm:pt-28">
          <p className="ir-rise ir-ink text-dim" style={{ ['--d' as string]: 40 }}>
            ìrántí — Yoruba: memory
          </p>

          <h1 className="mt-4 text-[clamp(2.1rem,6.4vw,4.2rem)] font-bold leading-[1.04] tracking-[-0.035em] text-bone">
            <Words lines={['Your agent has never', 'seen a hack.']} />
          </h1>

          <p
            className="ir-rise mt-6 max-w-2xl text-lg leading-relaxed text-dim"
            style={{ ['--d' as string]: 430 }}
          >
            Iranti remembers {totals.precedents}. Every one cited, every one carrying
            the question to put to your code — and nothing counts as a finding until
            an exploit test passes.
          </p>

          <div
            className="ir-rise mt-8 flex flex-col gap-3 sm:flex-row sm:items-center"
            style={{ ['--d' as string]: 530 }}
          >
            <Link
              href="/docs"
              className="rounded-full bg-bone px-5 py-2.5 text-center font-semibold
                text-ground transition-opacity hover:opacity-90"
            >
              Read the method
            </Link>
            <Link
              href="/precedents"
              className="rounded-full border border-line px-5 py-2.5 text-center
                font-semibold text-bone transition-colors hover:border-amber hover:text-amber"
            >
              Browse all {totals.precedents} →
            </Link>
            <span className="ir-mono text-xs text-faint sm:ml-2">
              EVM · TRON · SOLANA · TON
            </span>
          </div>

          <div className="mt-12">
            <Timeline />
            <p className="mt-2 text-center text-sm text-dim">
              <span className="text-bone">The same root causes, for a decade.</span>{' '}
              Every dot is a real incident in the library, placed by its date and sized
              by its loss.
            </p>
          </div>
        </div>
      </section>

      {/* -------------------------------------------------- the three arcs */}
      <Section
        eyebrow="Why a memory"
        title="An agent that has never seen Parity will write Nomad."
        lead="These are not similar bugs. They are the same bug, years apart, in codebases
          written by people who had every reason to know better."
      >
        <div className="grid gap-5 md:grid-cols-3">
          {ARCS.map((a, i) => (
            <Reveal
              key={a.cause}
              delay={i * 90}
              className="rounded-2xl border border-line bg-raise p-6"
            >
              <div className="ir-mono text-xs text-amber">{a.span}</div>
              <h3 className="mt-2 text-lg font-semibold text-bone">{a.cause}</h3>
              <p className="mt-4 text-[15px] leading-relaxed text-dim">{a.from}</p>
              <p className="mt-3 border-t border-line pt-3 text-[15px] leading-relaxed text-dim">
                {a.to}
              </p>
            </Reveal>
          ))}
        </div>
      </Section>

      {/* ------------------------------------------------------ live search */}
      <Section
        eyebrow="Try it here"
        title="Ask it what it would ask you."
        lead={`All ${totals.checks} checks, searchable right now. No install, no signup —
          type what your contract does and read the questions back.`}
        bordered
      >
        <Reveal>
          <CheckSearch entries={entries} />
        </Reveal>
      </Section>

      {/* ---------------------------------------------------- the refusals */}
      <Section
        eyebrow="What it refuses to do"
        title="The difference is what it throws away."
        lead="Noise gets accounts banned. Three rules do most of the work of keeping it
          out, and none of them is optional."
      >
        <div className="grid gap-5 md:grid-cols-3">
          {[
            [
              'No finding without a passing test',
              '“This looks odd” is not a finding. The test must show the attack succeeding on the current code and assert the damage — balance stolen, funds locked, invariant broken.',
            ],
            [
              'Scope before code',
              'The programme’s rules, payout table and known-issues list are filled in first. If the page can’t be read, it stops and asks rather than guessing. An out-of-scope finding pays nothing.',
            ],
            [
              'You submit, never the agent',
              'It writes the submission in the programme’s format and stops. The person who carries the risk of a bad report is the person who reads it.',
            ],
          ].map(([title, body], i) => (
            <Reveal key={title} delay={i * 90} className="border-t border-amber/40 pt-5">
              <h3 className="text-lg font-semibold text-bone">{title}</h3>
              <p className="mt-3 text-[15px] leading-relaxed text-dim">{body}</p>
            </Reveal>
          ))}
        </div>
      </Section>

      {/* ------------------------------------------------------- verdicts */}
      <Section
        eyebrow="The sweep"
        title={`${totals.precedents} precedents. One verdict each. No blanks.`}
        lead="Both ways of saying “no” cost something to write, so neither can be used as
          a way to move on."
        bordered
      >
        <Reveal className="overflow-x-auto">
          <table className="w-full min-w-[34rem] border-collapse text-left">
            <thead>
              <tr className="border-b border-line">
                {['Verdict', 'Means', 'Must carry'].map((h) => (
                  <th
                    key={h}
                    className="ir-mono pb-3 text-[11px] uppercase tracking-[0.12em] text-faint"
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {VERDICTS.map(([v, means, carry]) => (
                <tr key={v} className="border-b border-line/60">
                  <td className="py-4 pr-6 font-semibold text-amber">{v}</td>
                  <td className="py-4 pr-6 text-dim">{means}</td>
                  <td className="py-4 text-dim">{carry}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Reveal>
      </Section>

      {/* ---------------------------------------------------------- scope */}
      <Section
        eyebrow="Scope"
        title="What it is for, and what it is not."
        lead="The right-hand column is a design decision, not an omission. Better to read
          it here than to find out mid-contest."
      >
        <div className="grid gap-5 md:grid-cols-2">
          <Reveal className="rounded-2xl border border-line bg-raise p-6">
            <h3 className="ir-mono text-[11px] uppercase tracking-[0.14em] text-amber">
              In scope
            </h3>
            <dl className="mt-4 space-y-4">
              {IN_SCOPE.map(([k, v]) => (
                <div key={k}>
                  <dt className="font-semibold text-bone">{k}</dt>
                  <dd className="text-[15px] text-dim">{v}</dd>
                </div>
              ))}
            </dl>
          </Reveal>
          <Reveal delay={80} className="rounded-2xl border border-line p-6">
            <h3 className="ir-mono text-[11px] uppercase tracking-[0.14em] text-faint">
              Out of scope — by design
            </h3>
            <dl className="mt-4 space-y-4">
              {OUT_SCOPE.map(([k, v]) => (
                <div key={k}>
                  <dt className="font-semibold text-bone">{k}</dt>
                  <dd className="text-[15px] text-dim">{v}</dd>
                </div>
              ))}
            </dl>
          </Reveal>
        </div>
      </Section>

      {/* --------------------------------------------------------- chains */}
      <Section
        eyebrow="Chain coverage"
        title="Including how far we would trust it."
        lead="Precedents are written in EVM terms, and each chain file ends with a mapping
          table that translates them. The depth is not the same everywhere, so it says so."
        bordered
      >
        <Reveal className="overflow-x-auto">
          <table className="w-full min-w-[38rem] border-collapse text-left">
            <thead>
              <tr className="border-b border-line">
                {['Chain', 'Test tool', 'Depth'].map((h) => (
                  <th
                    key={h}
                    className="ir-mono pb-3 text-[11px] uppercase tracking-[0.12em] text-faint"
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {CHAINS.map(([chain, tool, depth]) => (
                <tr key={chain} className="border-b border-line/60">
                  <td className="py-4 pr-6 font-semibold text-bone">{chain}</td>
                  <td className="ir-mono py-4 pr-6 text-sm text-dim">{tool}</td>
                  <td className="py-4 text-dim">{depth}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Reveal>
      </Section>

      {/* -------------------------------------------------------- install */}
      <section className="border-t border-line">
        <div className="mx-auto w-full max-w-6xl px-6 py-20">
          <Reveal className="grid items-center gap-10 md:grid-cols-2">
            <div>
              <h2 className="text-3xl font-semibold tracking-tight text-bone">
                Install it, keep what you earn.
              </h2>
              <p className="mt-4 text-[15px] leading-relaxed text-dim">
                Source-available and free to use, including commercially. Hunt paid
                bounties with it and keep everything. You may not redistribute it, sell
                it, or use it as training data.
              </p>
              <div className="mt-6 flex flex-wrap gap-4 text-sm">
                <Link href="/docs/install" className="text-amber underline underline-offset-4">
                  Other agents and copy install →
                </Link>
                <a href={repoUrl} className="text-dim underline underline-offset-4">
                  Source on GitHub →
                </a>
              </div>
            </div>
            <Install />
          </Reveal>

          <div className="mt-16 flex flex-wrap items-center gap-x-10 gap-y-3 border-t border-line pt-8">
            {[
              [totals.precedents, 'precedents, all cited'],
              [totals.checks, 'questions to ask'],
              [yearsCovered, 'years of incidents'],
            ].map(([n, label]) => (
              <div key={String(label)} className="flex items-baseline gap-2">
                <span className="text-2xl font-bold text-bone">{n}</span>
                <span className="text-sm text-dim">{label}</span>
              </div>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}

function Section({
  eyebrow,
  title,
  lead,
  children,
  bordered,
}: {
  eyebrow: string;
  title: string;
  lead: string;
  children: React.ReactNode;
  bordered?: boolean;
}) {
  return (
    <section className={bordered ? 'border-t border-line bg-raise/30' : ''}>
      <div className="mx-auto w-full max-w-6xl px-6 py-20">
        <Reveal className="max-w-2xl">
          <div className="ir-mono text-[11px] uppercase tracking-[0.16em] text-amber">
            {eyebrow}
          </div>
          <h2 className="mt-3 text-[clamp(1.6rem,3.4vw,2.2rem)] font-semibold leading-tight tracking-tight text-bone">
            {title}
          </h2>
          <p className="mt-4 text-[15px] leading-relaxed text-dim">{lead}</p>
        </Reveal>
        <div className="mt-10">{children}</div>
      </div>
    </section>
  );
}
