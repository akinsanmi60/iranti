import type { Metadata } from 'next';
import { LibraryBrowser } from '@/components/library-browser';
import { PageHeader } from '@/components/page-header';
import { SiteNav } from '@/components/site-nav';
import { citedFrom, entries, libraries, totals } from '@/lib/library';
import { blobUrl } from '@/lib/shared';

export const metadata: Metadata = {
  title: `All ${totals.precedents} precedents`,
  description:
    'Every incident in the library with its own sources, so the citations can be ' +
    'checked before installing anything.',
};

export default function PrecedentsPage() {
  return (
    <main className="ir">
      <div className="mx-auto w-full max-w-[var(--ir-measure)] px-[clamp(1rem,4vw,2.5rem)] pt-5">
        <SiteNav />
      </div>

      {/* The reading column, not the page column. At 1280px the section rail
          ended up a hand's width from the list it filters; at the design's
          1040 the two read as one piece of furniture.

          The padding sits outside the max-width rather than inside it: the
          design's container is content-box, so 1040 there is 1040 of column.
          Inside a border-box wrapper the same number would be 960, and the
          80px it costs is a wrapped line on most rows in the list. */}
      <div className="px-[clamp(1rem,4vw,2.5rem)] pt-16 pb-[120px]">
        <div className="mx-auto w-full max-w-[var(--ir-content)]">
        <LibraryBrowser
          entries={entries}
          libraries={libraries}
          uniqueSources={citedFrom.uniqueSources}
          header={
            <PageHeader
              flush
              eyebrow="Precedents"
              title={
                <>
                  {totals.precedents} real incidents,
                  <br />
                  each one cited.
                </>
              }
              intro={
                <>
                  {/* The design's line is "every record carries its source, a
                      reconstructed attack, a generalised pattern, and the
                      question". The attack steps are written up in 120 of the
                      142, so that clause is dropped; source, pattern and
                      question are present in exactly the 132 that are not
                      cross-references, which is what the count says. */}
                  From Parity in 2017 to Bankr in 2026. Every record carries its
                  source, the pattern behind it, and the question your agent puts
                  to your code — {totals.checks} of them, with the remaining{' '}
                  {totals.crossRefs} pointing at an entry they cross-reference.
                  Read them all without installing anything.
                </>
              }
              actions={
                <>
                  <a href={blobUrl('docs/precedents.md')} className="ir-btn ir-btn-dark">
                    precedents.md on GitHub
                  </a>
                  <a href="/docs/usage" className="ir-btn ir-btn-outline">
                    How a sweep works
                  </a>
                </>
              }
            />
          }
        />
        </div>
      </div>
    </main>
  );
}
