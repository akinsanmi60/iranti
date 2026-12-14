# iranti.dev — the site

Next.js 16 + Fumadocs, deployed on Vercel. One site: a landing page, the two
catalogues, and the docs.

## Nothing here is written twice

Every number, precedent, check and doc page on this site is **generated from the
skill**, not copied into it. `tools/build_catalog.py` at the repo root reads
`skills/iranti/references/` and writes:

| It writes | The site uses it for |
|---|---|
| `web/data/library.json` | all 142 precedents, 132 checks, the attack classes, the timeline |
| `web/content/docs/*.mdx` | the docs section, from the repo's own INSTALL / USAGE / SECURITY / architecture |

So the site cannot claim something the library does not say. Change a
precedent, run the generator, and the homepage counter, the catalogue, the hero
chart and the docs all move together.

The hero chart and `assets/social-preview.png` both read `tools/incidents.py`,
so the page and the link-preview card are the same picture by construction.

**Before editing anything under `data/` or `content/docs/`: don't.** Edit the
library, then run from the repo root:

```bash
python tools/build_catalog.py
```

## Develop

```bash
npm install
npm run dev          # http://localhost:3000
npm run build        # what Vercel runs
npm run types:check
```

Node 22.18+ is what the toolchain asks for. Older 22.x installs and builds, but
npm will warn.

## Deploy to Vercel

The app is in a subdirectory of the Iranti repo, so Vercel needs to be told
where it lives.

1. Import `akinsanmi60/iranti` as a new Vercel project.
2. Set **Root Directory** to `web`. Framework preset: Next.js. Build and output
   settings: leave at the defaults.
3. Add `NEXT_PUBLIC_SITE_URL` as an environment variable once a domain is
   attached, e.g. `https://iranti.dev`. Without it the site falls back to the
   Vercel deployment URL, which is correct for previews and wrong for
   production social cards.
4. Attach the domain.

`turbopack.root` is pinned in `next.config.mjs` so the bundler does not walk up
past the repo looking for a lockfile.

## The animation

All CSS, no library — see the `ir-*` keyframes in `app/global.css`.

Everything that moves is gated on `html.js`, a class set by a one-line inline
script in `app/layout.tsx`. With JavaScript off the page renders in its final
state: no hidden content, no flash of nothing. `animation-fill-mode: backwards`
holds each element in its start state through its delay.

The headline rolls up word by word — each word is wrapped in a clipping span
whose inner span pivots on its bottom-left corner, with the word and line
indices passed to CSS as `--w` and `--l` to stagger the delay. The hero chart
draws itself: the axis and arcs animate `stroke-dashoffset` (with
`pathLength="1"`, so the dash maths is exact regardless of the real path
length), the dots pop in date order, and the dashed Wormhole ring lands last.

`prefers-reduced-motion: reduce` turns all of it off. The page says the same
thing without any of it.
