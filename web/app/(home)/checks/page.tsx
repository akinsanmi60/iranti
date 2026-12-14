import type { Metadata } from 'next';
import { LibraryBrowser } from '@/components/library-browser';
import { entries, libraries, totals } from '@/lib/library';

export const metadata: Metadata = {
  title: 'Every check',
  description:
    'All 132 questions Iranti puts to a codebase, searchable. Each one comes from ' +
    'a real incident with a cited source.',
};

export default function ChecksPage() {
  return (
    <main className="ir min-h-screen">
      <div className="mx-auto w-full max-w-5xl px-6 py-14">
        <div className="ir-mono text-[11px] uppercase tracking-[0.16em] text-amber">
          The check catalogue
        </div>
        <h1 className="mt-3 text-[clamp(1.9rem,4vw,2.6rem)] font-bold tracking-tight text-bone">
          Every question it asks.
        </h1>
        <p className="mt-4 max-w-2xl text-[15px] leading-relaxed text-dim">
          Each precedent ends with a <strong className="text-bone">Target check</strong> —
          a question, not a pattern. That is what the sweep consumes, and the answer
          becomes one of four verdicts. All {totals.checks} are here; the remaining{' '}
          {totals.crossRefs} ids are cross-references whose checks live under the id
          they point at.
        </p>

        <div className="mt-10">
          <LibraryBrowser entries={entries} libraries={libraries} mode="checks" />
        </div>
      </div>
    </main>
  );
}
