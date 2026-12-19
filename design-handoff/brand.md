# The mark

Delivered as `iranti-logo-pack.zip` on 19 December 2026. Every file is plain
SVG with the text converted to outlines, so it needs no fonts and renders the
same everywhere. This page is the part that has to survive the download folder:
what the mark is, where each file is used, and what may not be changed.

## What it is

A Solidity contract, audited line by line.

- **Code lines** are indented like a contract: `contract {`, nested lines, then
  the closing `}`.
- **One line is amber** — a finding.
- **The tick on the third line** — checked.
- **The gutter spells `i`**: the amber marker beside the finding is the dot,
  the bar below it is the stem. In a code editor that margin is exactly where
  findings and breakpoints are marked.

All ends are square-cut, in step with the pixel blocks of the Bidness family.

It is the method drawn rather than described, which is why it is worth keeping
intact: a tick on a line that was actually read is the whole claim Iranti makes.

## Colours

They are the design tokens, not a second palette — checked against
`tokens.css` when the pack landed.

| Name | Hex | Token | Role |
|---|---|---|---|
| Ink | `#170F07` | `--ir-ink` (23 16 7) | Code lines, gutter stem, name, icon tile |
| Amber | `#E8920F` | `--ir-accent-rgb` (232 146 15) | The finding, the gutter dot, the tick |
| Amber on dark | `#F2A63A` | — | Amber lifted slightly for dark grounds |
| Paper | `#F9F5EE` | `--ir-paper` (249 245 238) | Lines and name on dark, the light tile |

## Where the files are

Served from `web/public/brand/`, and consumed by the site through two Next.js
App Router conventions, which emit the `<link>` tags themselves:

| Path | From the pack | Used for |
|---|---|---|
| `web/app/icon.svg` | `favicon/favicon.svg` | the favicon browsers actually use |
| `web/app/favicon.ico` | generated from `png/iranti-app-icon-512.png` | `/favicon.ico`, for clients that request it blindly rather than reading the `<link>`. Holds 16, 32 and 48px |
| `web/app/apple-icon.png` | `favicon/apple-touch-icon.png` | the iOS home-screen icon |
| `web/public/brand/iranti-app-icon{,-light}.svg` | `icon/` | the site nav, light and dark grounds |
| `web/public/brand/iranti-mark*.svg` | `mark/` | the symbol alone, incl. mono |
| `web/public/brand/iranti-lockup*.svg` | `lockup/` | mark + name, with or without tagline, stacked |
| `web/public/brand/iranti-wordmark*.svg` | `wordmark/` | the name alone |
| `web/public/brand/iranti-avatar.svg` | `icon/` | round avatar, GitHub and X |

The `png/` folder of the pack (32 to 1024, plus a 400px avatar) is not in the
repo: nothing here needs a raster copy, and the SVGs regenerate one at any
size. Keep the original zip somewhere durable if a platform ever demands PNG.

**Never inline these into a component.** `tests/validate.py` refuses colour
literals in components, and the mark is made of brand hexes — reference the
file instead, as `site-nav.tsx` does.

## Rules

- **Clear space:** at least the height of two code lines on every side.
- **Minimum size:** the bare mark down to 24px; the tiled app icon down to 16px.
  That difference is why the 22px nav slot uses the tile.
- **Do not** reorder or re-indent the lines, move the tick or the amber line,
  round the corners, or set the name in another typeface.

## The two lines, which are not in conflict

The pack's tagline lockups read *"Your agent has never seen a hack."* That is
the site's hero headline word for word (`web/app/(home)/page.tsx`), so the
lockup and the page already agree.

`appTagline` in `web/lib/shared.ts` is a different and shorter line — *"The
security skill for AI coding agents."* — and it does a different job: it is
what goes after the name in `<title>` and in the social card, where the hero
headline would say nothing to someone who has not landed on the page yet.

The tagline lockups are currently unused, not unresolved: nothing on the site
needs a lockup yet, because the nav takes the tile and the wordmark is set in
live type.

## Before it is registered

Run a trademark search — USPTO and WIPO both have free ones — and a reverse
image search.
