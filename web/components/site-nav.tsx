'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { repoUrl } from '@/lib/shared';
import { ThemeToggle } from '@/components/theme-toggle';

const LINKS = [
  { text: 'Docs', url: '/docs' },
  { text: 'Precedents', url: '/precedents' },
  { text: 'Changelog', url: '/changelog' },
];

/**
 * One nav in two grounds. On the landing page it sits inside the hero sky, so
 * it is a dark pill with light type; on an inner page the ground is paper, so
 * it is a frosted white pill with ink type. The variant is passed rather than
 * derived from the route, because the hero — not the path — decides which
 * ground is behind it.
 */
export function SiteNav({ variant = 'light' }: { variant?: 'dark' | 'light' }) {
  const path = usePathname();
  const dark = variant === 'dark';

  return (
    <nav
      className={
        'ir-nav mx-auto flex w-full max-w-[600px] items-center gap-1 rounded-2xl px-2.5 py-2 ' +
        (dark ? 'ir-nav-dark' : 'ir-nav-light')
      }
      aria-label="Site"
    >
      <Link href="/" className="flex shrink-0 items-center gap-2 pl-1 pr-2">
        {/*
         * The app-icon tile rather than the bare mark: the pack sets the
         * mark's minimum at 24px and the tiled icon's at 16px, and this slot
         * is 22px.
         *
         * Which tile depends on the pill, and the two pills differ in whether
         * they follow the theme. `.ir-nav-dark` is a dark surface in both
         * themes, so the hero always takes the paper tile. `.ir-nav-light` is
         * white at 0.72 in the light theme but `rgb(var(--ir-ink) / 0.07)`
         * over the dark ground in the dark one, so it has to swap — the ink
         * tile on a dark pill is near-invisible, which is exactly what the
         * first version of this did.
         *
         * The swap is decided in CSS from the class next-themes sets, the
         * same way theme-toggle.tsx picks its icon: reading the theme in JS
         * would show the wrong tile until hydration.
         *
         * Plain <img>s, not inlined <svg>: the mark is made of brand hexes
         * and validate.py refuses colour literals inside components.
         */}
        {dark ? (
          <img
            src="/brand/iranti-app-icon-light.svg"
            alt=""
            aria-hidden
            width={22}
            height={22}
            className="size-[22px] shrink-0"
          />
        ) : (
          <>
            <img
              src="/brand/iranti-app-icon.svg"
              alt=""
              aria-hidden
              width={22}
              height={22}
              className="size-[22px] shrink-0 dark:hidden"
            />
            <img
              src="/brand/iranti-app-icon-light.svg"
              alt=""
              aria-hidden
              width={22}
              height={22}
              className="hidden size-[22px] shrink-0 dark:block"
            />
          </>
        )}
        <span className="sr-only">Iranti, home</span>
      </Link>

      <div className="flex min-w-0 flex-1 items-center gap-0.5 overflow-x-auto">
        {LINKS.map((l) => {
          const active = path === l.url || path.startsWith(`${l.url}/`);
          return (
            <Link
              key={l.url}
              href={l.url}
              aria-current={active ? 'page' : undefined}
              className={
                'shrink-0 rounded-lg px-2.5 py-1.5 text-[13px] transition-colors ' +
                (active ? 'font-bold ' : '') +
                (dark
                  ? 'text-ir-lt/80 hover:text-ir-lt'
                  : 'text-ir-dim hover:text-ir-fg')
              }
            >
              {l.text}
            </Link>
          );
        })}
      </div>

      <ThemeToggle variant={variant} />

      <a
        href={repoUrl}
        className={
          'flex h-9 shrink-0 items-center gap-1.5 rounded-[10px] px-3 text-[13px] font-medium transition-opacity hover:opacity-80 ' +
          (dark
            ? 'bg-ir-lt text-ir-dk'
            : 'bg-ir-fg text-ir-bg')
        }
      >
        <svg viewBox="0 0 16 16" className="size-4 fill-current" aria-hidden>
          <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.4 7.4 0 0 1 2-.27c.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z" />
        </svg>
        {/* On a phone the word would push the last link under the button, so
            the mark carries it alone and the name goes to the label. */}
        <span className="sr-only sm:not-sr-only">GitHub</span>
      </a>
    </nav>
  );
}
