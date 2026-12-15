import { Fragment } from 'react';
import Link from 'next/link';

/**
 * One line of markdown, inline only. The precedent libraries and the changelog
 * are markdown, so identifiers arrive wrapped in backticks — `initialize`,
 * `s > n/2`, `clientDataJSON` — and the changelog also carries links, already
 * rewritten to a route or a GitHub blob by `rewrite_links` in the generator.
 *
 * Running a full markdown parser over one line of text would be overkill, so
 * this splits on code spans and links and nothing else. Anything the split
 * does not recognise is printed as written, which is why a stray `**` has to
 * be stripped in the generator rather than here.
 */
const PARTS = /(`[^`]+`|\[[^\]\n]+\]\([^)\s]+\))/g;
const LINK = /^\[([^\]]+)\]\(([^)\s]+)\)$/;

export function CodeText({ children }: { children: string }) {
  return (
    <>
      {children.split(PARTS).map((part, i) => {
        if (part.length > 2 && part.startsWith('`') && part.endsWith('`')) {
          return (
            // Tinted from the text colour rather than from a fixed surface,
            // because these spans appear on paper, inside white cards and on
            // the dark showcase — a hard-coded white ground was invisible on
            // the last of those.
            <code
              key={i}
              // overflow-wrap:anywhere, because these spans hold identifiers
              // with no spaces to break at (spend_permission.period.start).
              // The cards they sit in clip their overflow, so without this a
              // long one is cut off mid-word rather than wrapped.
              className="ir-mono rounded px-1 py-px text-[0.88em] [overflow-wrap:anywhere] [background:color-mix(in_srgb,currentColor_9%,transparent)] [box-shadow:inset_0_0_0_1px_color-mix(in_srgb,currentColor_18%,transparent)]"
            >
              {part.slice(1, -1)}
            </code>
          );
        }

        const link = LINK.exec(part);
        if (link) {
          const [, label, href] = link;
          const className =
            'text-ir-fg underline decoration-ir-line-strong underline-offset-[3px] transition-colors hover:decoration-ir-accent';
          // A site route is a client transition; anything else leaves.
          return href.startsWith('/') ? (
            <Link key={i} href={href} className={className}>
              <CodeText>{label}</CodeText>
            </Link>
          ) : (
            <a key={i} href={href} className={className}>
              <CodeText>{label}</CodeText>
            </a>
          );
        }

        return <Fragment key={i}>{part}</Fragment>;
      })}
    </>
  );
}
