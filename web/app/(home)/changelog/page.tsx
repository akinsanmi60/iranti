import type { Metadata } from 'next';
import { CodeText } from '@/components/code-text';
import { DocsToc } from '@/components/docs-toc';
import { LeadIn } from '@/components/lead-in';
import { PageHeader } from '@/components/page-header';
import { SiteNav } from '@/components/site-nav';
import { changelog } from '@/lib/library';
import { blobUrl, repoUrl } from '@/lib/shared';

export const metadata: Metadata = {
  title: 'Changelog',
  description:
    'What changed in Iranti, release by release, generated from CHANGELOG.md.',
};

/** Unreleased has no date and is not a release yet, so "Latest" skips it. */
const latest = changelog.find((r) => r.date)?.version;

const CARD = 'ir-card scroll-mt-24 p-[clamp(1.25rem,3vw,2rem)]';

function anchor(version: string) {
  return `release-${version.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`;
}

export default function ChangelogPage() {
  return (
    <main className="ir">
      <div className="mx-auto w-full max-w-[var(--ir-measure)] px-[clamp(1rem,4vw,2.5rem)] pt-5">
        <SiteNav />
      </div>

      {/* The design's reading column: 1040 of content, with the padding
          outside the max-width so the number means the column and not the
          column minus its gutters. The releases rail is a sibling of the
          cards, so it starts level with the heading. */}
      <div className="px-[clamp(1rem,4vw,2.5rem)] pt-16 pb-[120px]">
        <div className="mx-auto w-full max-w-[var(--ir-content)]">
          <div className="flex flex-wrap items-start gap-x-12 gap-y-10">
            <div className="order-1 flex min-w-0 flex-1 basis-[36rem] flex-col gap-7">
              <PageHeader
                flush
                eyebrow="Changelog"
                mark="ring"
                title={
                  <>
                    What changed,
                    <br />
                    release by release.
                  </>
                }
                intro={
                  <>
                    Generated from{' '}
                    <code className="ir-mono text-[0.92em] text-ir-fg">
                      CHANGELOG.md
                    </code>{' '}
                    in the repo, so this page and the file cannot drift. Dates are
                    the day the tag went up.
                  </>
                }
                actions={
                  <>
                    <a href={blobUrl('CHANGELOG.md')} className="ir-btn ir-btn-dark">
                      CHANGELOG.md
                    </a>
                    <a href={`${repoUrl}/releases`} className="ir-btn ir-btn-outline">
                      Releases on GitHub ↗
                    </a>
                  </>
                }
              />

              {changelog.map((release, index) => (
                <article
                  key={release.version}
                  id={anchor(release.version)}
                  // The first card rides in behind the header. The rest arrive
                  // on scroll rather than on a timer: a release ten entries
                  // down would otherwise play while nobody was looking at it.
                  {...(index === 0
                    ? {
                        className: CARD + ' ir-rise',
                        style: { '--d': 120 } as React.CSSProperties,
                      }
                    : { className: CARD, 'data-reveal': true })}
                >
                <div className="flex flex-wrap items-baseline gap-x-4 gap-y-2">
                  <h2 className="ir-display text-[26px] text-ir-fg">
                    {release.version}
                  </h2>
                  {release.date ? (
                    <span className="ir-mono text-[12.5px] text-ir-faint">
                      {release.date}
                    </span>
                  ) : null}
                  {release.version === latest ? (
                    <span className="ir-tag rounded-full bg-ir-glow/16 px-2.5 py-1 text-[10.5px] text-ir-accent">
                      Latest
                    </span>
                  ) : !release.date ? (
                    <span className="ir-tag rounded-full border border-dashed border-ir-line-strong px-2.5 py-1 text-[10.5px] text-ir-faint">
                      Next
                    </span>
                  ) : null}
                </div>

                <p className="mt-3 max-w-[40rem] text-[15px] font-medium leading-relaxed text-ir-fg">
                  <CodeText>{release.summary}</CodeText>
                </p>

                {release.groups.map((group) => (
                  <section key={group.name} className="mt-7">
                    <h3 className="ir-tag text-[11px] text-ir-faint">{group.name}</h3>

                    {group.note ? (
                      <p className="mt-3 text-[14px] leading-relaxed text-ir-dim">
                        <CodeText>{group.note}</CodeText>
                      </p>
                    ) : null}

                    {group.items.length > 0 ? (
                      <ul className="mt-3 space-y-3">
                        {group.items.map((item, i) => (
                          <li
                            key={i}
                            className="relative pl-5 text-[14px] leading-relaxed text-ir-dim"
                          >
                            <span
                              aria-hidden
                              className="absolute left-0 top-[0.62em] size-1.5 rounded-full bg-ir-glow/55"
                            />
                            <LeadIn>{item}</LeadIn>
                          </li>
                        ))}
                      </ul>
                    ) : null}
                  </section>
                ))}

                {release.date ? (
                  <a
                    href={`${repoUrl}/releases/tag/v${release.version}`}
                    className="ir-mono mt-7 inline-block text-[12.5px] text-ir-accent underline underline-offset-4 hover:opacity-70"
                  >
                    Release on GitHub ↗
                  </a>
                ) : null}
              </article>
            ))}
            </div>

            {/* Below the cards on a phone, a sticky column beside them from
                1024px. The same rail the docs pages use, so the release you
                are reading is marked as you scroll. */}
            <div
              className="ir-rise order-2 w-full min-w-0 shrink-0 lg:sticky lg:top-6 lg:w-[200px] lg:grow-0 lg:self-start lg:pt-2"
              style={{ '--d': 200 } as React.CSSProperties}
            >
              <DocsToc
                label="Releases"
                items={changelog.map((release) => ({
                  title: release.version,
                  url: `#${anchor(release.version)}`,
                  depth: 2,
                }))}
              />
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
