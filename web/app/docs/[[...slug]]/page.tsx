import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';
import { createRelativeLink } from 'fumadocs-ui/mdx';
import { DocsToc, type TocItem } from '@/components/docs-toc';
import { getMDXComponents } from '@/components/mdx';
import { PageHeader } from '@/components/page-header';
import { source } from '@/lib/source';
import { getPageImageUrl, blobUrl } from '@/lib/shared';

export default async function Page(props: PageProps<'/docs/[[...slug]]'>) {
  const params = await props.params;
  const page = source.getPage(params.slug);
  if (!page) notFound();

  const { body: MDX, toc } = await page.data.load();

  // getPages() comes back in file order, which is alphabetical. The reading
  // order is the one meta.json sets, and the page tree is what carries it.
  const pages = source
    .getPageTree()
    .children.flatMap((node) =>
      node.type === 'page' ? [{ url: node.url, title: node.name }] : [],
    );

  return (
    // The same reading column as /precedents and /changelog: 1040 of content
    // with the padding outside the max-width, the aside a sibling of the
    // article so the contents rail starts level with the heading.
    <main className="px-[clamp(1rem,4vw,2.5rem)] pt-16 pb-[120px]">
      <div className="mx-auto w-full max-w-[var(--ir-content)]">
        <div className="flex flex-wrap items-start gap-x-12 gap-y-10">
          <div className="order-1 flex min-w-0 flex-1 basis-[36rem] flex-col gap-7">
            <PageHeader
              flush
              eyebrow="Docs"
              mark="solid"
              title={page.data.title}
              intro={page.data.description ?? ''}
              actions={
                <>
                  <a href={blobUrl(page.data.source)} className="ir-btn ir-btn-dark">
                    Read it on GitHub
                  </a>
                  <a href={`${page.url}.md`} className="ir-btn ir-btn-outline">
                    Plain markdown
                  </a>
                </>
              }
            />

            {/* On paper, not in a card. The design sets docs prose directly
                on the page and makes cards only of the blocks that are
                objects — the method, the refusals, the scope — so a card
                around everything would have put white on white and flattened
                the distinction the design is drawing.

                A timed arrival rather than a scroll-linked one: the body is
                the whole page, so it is already in view at load and a reveal
                keyed to its own entry would never play. */}
            <article
              className="ir-rise"
              style={{ '--d': 160 } as React.CSSProperties}
            >
              <div className="ir-prose">
                <MDX
                  components={getMDXComponents({
                    // Relative file paths in the MDX resolve to page routes.
                    a: createRelativeLink(source, page),
                  })}
                />
              </div>
            </article>
          </div>

          {/* Below the content on a phone, a sticky column from 1024px. */}
          <aside
            className="ir-rise order-2 w-full min-w-0 shrink-0 space-y-7 lg:sticky lg:top-6 lg:w-[200px] lg:grow-0 lg:self-start lg:pt-2"
            style={{ '--d': 200 } as React.CSSProperties}
          >
            <DocsToc items={toc as TocItem[]} />

            <nav aria-label="Documentation">
              <span className="block text-[12px] font-semibold text-ir-faint">
                Documentation
              </span>
              <ul className="mt-1.5">
                {pages.map((p) => (
                  <li key={p.url}>
                    <Link
                      href={p.url}
                      aria-current={p.url === page.url ? 'page' : undefined}
                      className={
                        'block break-words border-l-2 py-[5px] pl-3 pr-0 text-[12.5px] transition-colors ' +
                        (p.url === page.url
                          ? 'border-l-ir-glow font-bold text-ir-fg'
                          : 'border-l-ir-line font-medium text-ir-dim hover:text-ir-fg')
                      }
                    >
                      {p.title}
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
          </aside>
        </div>
      </div>
    </main>
  );
}

export async function generateStaticParams() {
  return source.generateParams();
}

export async function generateMetadata(
  props: PageProps<'/docs/[[...slug]]'>,
): Promise<Metadata> {
  const params = await props.params;
  const page = source.getPage(params.slug);
  if (!page) notFound();

  return {
    title: page.data.title,
    description: page.data.description,
    openGraph: { images: getPageImageUrl(page).url },
  };
}
