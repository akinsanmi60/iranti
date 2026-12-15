import type { ReactNode } from 'react';

/**
 * Marks a section so it arrives as the reader scrolls to it.
 *
 * There is no script here on purpose. §7 asks for motion in CSS only, and the
 * movement is a scroll-linked `animation-timeline: view()` in global.css, so
 * this component's whole job is to carry the attribute that the rule hangs
 * off. Where scroll-driven animations are unsupported the section renders in
 * its end state, which is what §7 asks for; previously an IntersectionObserver
 * set `data-shown`, which meant the content started hidden and stayed hidden
 * if the script never ran.
 *
 * `delay` is kept so call sites read the same, and is exposed to CSS as --d
 * for the few places that still stagger on a time rather than on scroll.
 */
export function Reveal({
  children,
  delay = 0,
  className,
}: {
  children: ReactNode;
  delay?: number;
  className?: string;
}) {
  return (
    <div
      data-reveal
      className={className}
      style={delay ? ({ ['--d' as string]: delay } as React.CSSProperties) : undefined}
    >
      {children}
    </div>
  );
}
