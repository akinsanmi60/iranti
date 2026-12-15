import type { ReactNode } from 'react';

/**
 * The three blocks the docs landing page builds out of lists rather than
 * prose: the numbered method, the refusals, and the scope.
 *
 * They are MDX components, not page markup, because the content that fills
 * them is generated into `web/content/docs/index.mdx` by
 * `tools/build_catalog.py` along with the rest of that page. The generator
 * writes the words; this file decides what they look like.
 *
 * Each one is a white card on paper, which is why the docs article is not
 * itself a card — see app/docs/[[...slug]]/page.tsx.
 */

/** The method, 0 through 7. A card, with one ruled row per step. */
export function Steps({ children }: { children: ReactNode }) {
  return <div className="ir-card my-6 rounded-[18px] px-[22px] py-2">{children}</div>;
}

export function Step({
  n,
  title,
  children,
}: {
  /** The step number, or a span of them: the design pairs 1 and 2. */
  n: string;
  title: string;
  children: ReactNode;
}) {
  return (
    // The last row keeps no rule: the design draws one under every step, which
    // leaves a line floating 8px above the card's bottom edge.
    <div className="flex gap-[18px] border-b border-ir-line py-4 last:border-b-0">
      <span className="ir-mono w-11 shrink-0 pt-[3px] text-[12px] text-ir-accent">
        {n}
      </span>
      <div className="flex min-w-0 flex-col gap-1">
        <span className="text-[15px] font-bold text-ir-fg">{title}</span>
        {/* A div, not a span: MDX parses these children as markdown and hands
            back a <p>, which a <span> may not contain. .ir-flat is what stops
            that paragraph bringing a prose margin in with it. */}
        <div className="ir-flat text-[14px] leading-[1.55] text-ir-dim">
          {children}
        </div>
      </div>
    </div>
  );
}

/** What it will not do: a wrapping row of small cards, two up on a screen. */
export function Refusals({ children }: { children: ReactNode }) {
  return <div className="my-6 flex flex-wrap gap-3">{children}</div>;
}

export function Refusal({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="flex flex-1 basis-[260px] flex-col gap-1.5 rounded-[14px] bg-ir-panel p-4 px-[18px] shadow-[0_0_0_1px_var(--ir-line)]">
      <span className="text-[14.5px] font-bold text-ir-fg">
        {/* A refusal, so the mark is the accent rather than an alarm red:
            nothing here has gone wrong. */}
        <span className="text-ir-accent" aria-hidden>
          ✕{' '}
        </span>
        {title}
      </span>
      <div className="ir-flat text-[13.5px] leading-[1.5] text-ir-dim">{children}</div>
    </div>
  );
}

/** Honest scope: the paragraph, the boundaries as pills, then the caveat. */
export function Scope({
  items,
  note,
  children,
}: {
  /** The boundaries, one pill each. */
  items: string[];
  note: string;
  children: ReactNode;
}) {
  return (
    <div className="ir-card my-6 flex flex-col gap-3.5 rounded-[18px] p-[22px]">
      <div className="ir-flat text-[15px] leading-[1.6] text-ir-fg">{children}</div>
      <div className="flex flex-wrap gap-2 text-[13px]">
        {items.map((item) => (
          <span
            key={item}
            className="rounded-full px-[11px] py-1.5 text-ir-fg shadow-[inset_0_0_0_1px_var(--ir-line-strong)]"
          >
            {item}
          </span>
        ))}
      </div>
      <span className="text-[13px] text-ir-faint">{note}</span>
    </div>
  );
}
