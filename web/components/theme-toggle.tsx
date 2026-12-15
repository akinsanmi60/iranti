'use client';

import { useTheme } from 'fumadocs-ui/provider/base';

/**
 * The switch between the two grounds.
 *
 * The palette has always carried both themes, and RootProvider has always
 * resolved one — but with nothing to call setTheme, a reader whose system is
 * dark could never reach the paper ground. This is that control.
 *
 * `useTheme` comes from fumadocs-ui/provider/base rather than from next-themes
 * directly: next-themes is a transitive dependency here, so importing it by
 * name would bind us to a package we never asked for and that a Fumadocs
 * upgrade may move. The re-export is the supported surface. `base` is where it
 * lives; provider/next wraps that same provider, so the context is the one
 * RootProvider in app/layout.tsx already mounts.
 *
 * Which icon shows is decided in CSS, from the class next-themes puts on
 * <html> before first paint, not from React state. Driving it from
 * `resolvedTheme` would mean rendering neither icon until the effect runs —
 * the server cannot know the reader's system setting — so the control would
 * flash empty on every load. The hook is used only to write the choice.
 */
export function ThemeToggle({ variant = 'light' }: { variant?: 'dark' | 'light' }) {
  const { resolvedTheme, setTheme } = useTheme();
  const dark = variant === 'dark';

  return (
    <button
      type="button"
      onClick={() => setTheme(resolvedTheme === 'dark' ? 'light' : 'dark')}
      // Deliberately not "Switch to light theme": the direction is only known
      // after mount, and a label that contradicts the button for one frame is
      // worse than one that simply states what it does.
      aria-label="Switch theme"
      title="Switch theme"
      className={
        'grid size-9 shrink-0 place-items-center rounded-[10px] transition-colors ' +
        (dark
          ? 'text-ir-lt/80 hover:bg-ir-lt/10 hover:text-ir-lt'
          : 'text-ir-dim hover:bg-ir-sunk hover:text-ir-fg')
      }
    >
      {/* Both icons sit in the same cell so the control never changes size.
          In light the moon shows (press it for dark); in dark, the sun. */}
      <span aria-hidden className="relative grid size-[18px] place-items-center">
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="absolute size-[18px] dark:hidden"
        >
          <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79Z" />
        </svg>
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="absolute hidden size-[18px] dark:block"
        >
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
        </svg>
      </span>
    </button>
  );
}
