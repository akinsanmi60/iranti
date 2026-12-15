'use client';

import { useEffect, useState } from 'react';

export type TocItem = { title: React.ReactNode; url: string; depth: number };

/**
 * A rail of in-page anchors, with the one you are reading marked.
 *
 * Fumadocs ships a TOC of its own, but it belongs to the sidebar layout this
 * site does not use, so this is the same job in 40 lines with the design's own
 * 2px amber marker. The observer watches the targets themselves; one counts as
 * current from the moment its top passes the band 96px below the viewport top,
 * which is where a reader's eye actually is.
 *
 * `label` is what makes this the changelog's Releases rail as well: the two
 * rails are the same thing pointed at different anchors, so they are one
 * component rather than two that drift apart.
 */
export function DocsToc({
  items,
  label = 'On this page',
}: {
  items: TocItem[];
  label?: string;
}) {
  const [active, setActive] = useState<string>('');

  useEffect(() => {
    const ids = items
      .map((i) => i.url.replace(/^#/, ''))
      .filter(Boolean);
    const seen = new Map<string, boolean>();

    const io = new IntersectionObserver(
      (records) => {
        for (const r of records) seen.set(r.target.id, r.isIntersecting);
        // The first visible heading in document order wins, so scrolling back
        // up does not leave the marker on a heading below the fold.
        const first = ids.find((id) => seen.get(id));
        if (first) setActive(first);
      },
      { rootMargin: '-96px 0px -70% 0px' },
    );

    for (const id of ids) {
      const el = document.getElementById(id);
      if (el) io.observe(el);
    }
    return () => io.disconnect();
  }, [items]);

  if (items.length === 0) return null;

  return (
    <nav aria-label={label} className="min-w-0">
      <span className="block text-[12px] font-semibold text-ir-faint">{label}</span>
      <ul className="mt-1.5">
        {items.map((item) => {
          const id = item.url.replace(/^#/, '');
          const current = id === active;
          return (
            <li key={item.url}>
              <a
                href={item.url}
                aria-current={current ? 'location' : undefined}
                style={{ paddingLeft: `${0.75 + (item.depth - 2) * 0.6}rem` }}
                className={
                  'block break-words border-l-2 py-[5px] pr-0 text-[12.5px] leading-snug transition-colors ' +
                  (current
                    ? 'border-l-ir-glow font-bold text-ir-fg'
                    : 'border-l-ir-line font-medium text-ir-dim hover:text-ir-fg')
                }
              >
                {item.title}
              </a>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
