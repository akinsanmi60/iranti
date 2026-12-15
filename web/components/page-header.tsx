import type { ReactNode } from 'react';

/**
 * The head of every inner page: an eyebrow, a two-line display heading, an
 * intro, then a filled button and an outlined one. Shared so /precedents and
 * /changelog open the same way.
 *
 * One flat 18px gap rather than four different margins, because the design
 * sets the header as a single rhythm: eyebrow, title, intro, actions.
 */
export function PageHeader({
  eyebrow,
  mark = 'square',
  title,
  intro,
  actions,
  flush = false,
}: {
  eyebrow: string;
  /** Each page gets its own mark: a stamped square, a ring, or a solid one. */
  mark?: 'square' | 'ring' | 'solid';
  /** Pass the line break as a <br/>, since the break is a design decision. */
  title: ReactNode;
  intro: ReactNode;
  actions?: ReactNode;
  /** Drop the vertical padding where the parent column already spaces it. */
  flush?: boolean;
}) {
  return (
    <header
      className={
        // The page arrives rather than appearing. One class, because the
        // animation itself is in global.css behind html.js and the
        // reduced-motion switch.
        'ir-rise flex flex-col gap-[18px] ' + (flush ? '' : 'pt-12 pb-10')
      }
    >
      <div className="flex items-center gap-2 text-[13px] font-bold text-ir-accent">
        {mark === 'square' ? (
          <span
            aria-hidden
            className="inline-block size-[18px] rounded-[5px] bg-ir-fg shadow-[4px_4px_0_var(--color-ir-glow)]"
          />
        ) : mark === 'solid' ? (
          <span aria-hidden className="inline-block size-[18px] rounded-[5px] bg-ir-glow" />
        ) : (
          <span
            aria-hidden
            className="inline-block size-[18px] rounded-full border-[3px] border-ir-glow"
          />
        )}
        {eyebrow}
      </div>

      <h1 className="ir-display text-[clamp(2.5rem,5vw,3.75rem)] text-ir-fg">
        {title}
      </h1>

      <div className="max-w-[580px] text-[17px] leading-[1.6] text-ir-dim">
        {intro}
      </div>

      {actions ? <div className="flex flex-wrap gap-2.5">{actions}</div> : null}
    </header>
  );
}
