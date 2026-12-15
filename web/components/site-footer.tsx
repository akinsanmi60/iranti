import Link from 'next/link';
import { CopyButton } from '@/components/copy-button';
import { installCommands, repoUrl, blobUrl } from '@/lib/shared';

const COLUMNS = [
  {
    heading: 'Resources',
    links: [
      { text: 'Documentation', href: '/docs' },
      { text: 'Changelog', href: '/changelog' },
    ],
  },
  {
    heading: 'Library',
    links: [
      { text: 'Precedents', href: '/precedents' },
      { text: 'GitHub', href: repoUrl },
    ],
  },
];

/**
 * The footer every page ends on. It is a dark surface in both themes — see the
 * --ir-dk note in global.css — so its type is pinned to --ir-lt rather than to
 * the page's foreground.
 */
export function SiteFooter() {
  return (
    <footer className="ir-footer relative isolate overflow-hidden">
      <div aria-hidden className="ir-footer-ember" />

      <div className="relative mx-auto flex w-full max-w-[var(--ir-measure)] flex-col gap-11 px-[clamp(1rem,4vw,2.5rem)] pt-24">
        <div className="flex flex-wrap justify-between gap-x-16 gap-y-10">
          <div className="flex min-w-0 flex-1 basis-[380px] flex-col gap-3.5">
            <h2 className="ir-display text-[clamp(34px,4vw,48px)] leading-none tracking-[-0.045em] text-ir-lt">
              Install Iranti
            </h2>
            <p className="text-[15px] text-ir-lt/72">Run these in Claude Code.</p>

            {/* Shrink-to-fit rather than filling the column: the block is as
                wide as the longer command, so it reads as the thing you copy
                rather than as a panel. The copy button sits inside it, on the
                same paper, because it acts on what the block holds. */}
            <div className="flex max-w-full items-center gap-2.5 self-start rounded-xl bg-ir-lt py-1.5 pl-4 pr-1.5 text-ir-dk">
              <pre className="ir-mono ir-scroll-x min-w-0 overflow-x-auto whitespace-nowrap text-[13px] leading-[1.8]">
                {installCommands.map((c) => (
                  <div key={c}>
                    <span className="select-none opacity-45">$ </span>
                    {c}
                  </div>
                ))}
              </pre>
              <CopyButton
                text={installCommands.join('\n')}
                label="Copy the install commands"
                className="grid size-10 shrink-0 place-items-center rounded-[9px] bg-ir-dk/8 text-ir-dk transition-colors hover:bg-ir-dk/15"
              />
            </div>
          </div>

          <div className="flex flex-wrap gap-x-16 gap-y-7 text-[15px]">
            {COLUMNS.map((col) => (
              <div key={col.heading} className="flex min-w-[140px] flex-col gap-3">
                <span className="font-bold text-ir-lt">{col.heading}</span>
                {col.links.map((l) =>
                  l.href.startsWith('/') ? (
                    <Link
                      key={l.text}
                      href={l.href}
                      className="text-ir-lt/72 transition-colors hover:text-ir-lt"
                    >
                      {l.text}
                    </Link>
                  ) : (
                    <a
                      key={l.text}
                      href={l.href}
                      className="text-ir-lt/72 transition-colors hover:text-ir-lt"
                    >
                      {l.text}
                    </a>
                  ),
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="flex flex-wrap justify-between gap-x-6 gap-y-2.5 border-t border-ir-lt/14 pt-6 text-[13px] text-ir-lt/72">
          {/* Both halves of the licence a reader actually needs: it costs
              nothing commercially, and the money you make with it is yours —
              LICENSE puts it as "you keep everything you earn by doing so".
              What it forbids (redistributing it, selling access to it) is one
              link away rather than crammed in here. */}
          <span>
            Source-available. Free to use commercially; keep your bounties.
          </span>
          <span>
            © {new Date().getFullYear()} Iranti ·{' '}
            <a
              href={blobUrl('LICENSE')}
              className="text-ir-lt underline underline-offset-[3px]"
            >
              License
            </a>{' '}
            ·{' '}
            <a
              href={blobUrl('SECURITY.md')}
              className="text-ir-lt underline underline-offset-[3px]"
            >
              Security
            </a>
          </span>
        </div>

        {/* Cropped by the bottom edge on purpose: the word runs off the page
            rather than sitting in it. Decorative — the name is in the nav. */}
        <div
          aria-hidden
          className="ir-wordmark ir-display select-none text-center leading-[0.8]"
        >
          iranti
        </div>
      </div>
    </footer>
  );
}
