import type { Metadata } from 'next';
import { LibraryBrowser } from '@/components/library-browser';
import { entries, libraries, totals } from '@/lib/library';

export const metadata: Metadata = {
  title: 'All 142 precedents',
  description:
    'Every incident in the library with its own sources, so the citations can be ' +
    'checked before installing anything.',
};

export default function PrecedentsPage() {
  return (
    <main className="ir min-h-screen">
      <div className="mx-auto w-full max-w-5xl px-6 py-14">
        <div className="ir-mono text-[11px] uppercase tracking-[0.16em] text-amber">
          The precedent catalogue
        </div>
        <h1 className="mt-3 text-[clamp(1.9rem,4vw,2.6rem)] font-bold tracking-tight text-bone">
          {totals.precedents} precedents, {totals.precedents} cited.
        </h1>
        <p className="mt-4 max-w-2xl text-[15px] leading-relaxed text-dim">
          Check the sources before you install anything. Every link here is resolved
          weekly in CI, which reports genuine rot separately from sites that merely
          refuse automated clients. Where a source is not a web page — a PoC file, an
          audit PDF, the entry above it — it is named rather than linked. Losses are as
          reported, and where a headline figure is the hole in a protocol rather than
          the attacker&rsquo;s take, the entry itself distinguishes the two.
        </p>

        <div className="mt-10">
          <LibraryBrowser entries={entries} libraries={libraries} mode="precedents" />
        </div>
      </div>
    </main>
  );
}
