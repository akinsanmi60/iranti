'use client';

import { useEffect, useRef, type ReactNode } from 'react';

/**
 * Marks a section as "shown" once it has been scrolled to, so the sections
 * below the fold arrive the same way the hero did. The CSS does the moving;
 * this only sets an attribute, and it unobserves itself afterwards so nothing
 * re-animates on the way back up.
 *
 * If IntersectionObserver is unavailable the section is simply shown.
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
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;

    if (typeof IntersectionObserver === 'undefined') {
      el.setAttribute('data-shown', '');
      return;
    }

    const io = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue;
          entry.target.setAttribute('data-shown', '');
          io.unobserve(entry.target);
        }
      },
      { rootMargin: '0px 0px -12% 0px', threshold: 0.08 },
    );

    io.observe(el);
    return () => io.disconnect();
  }, []);

  return (
    <div
      ref={ref}
      data-reveal=""
      style={{ ['--d' as string]: delay }}
      className={className}
    >
      {children}
    </div>
  );
}
