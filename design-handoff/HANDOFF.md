# Handoff spec: Iranti website, v3 ("tasteskill.dev format")

Read with `tokens.css`, the screenshots in `screenshots/`, and the design
sources in `reference/` (`*.dc.html`: self-contained HTML with every exact
style inline; open them for measurements, never copy them as code).

## 0. Ground rules (from the brief: non-negotiable)

1. **No invented evidence.** Every number, id, test name, path and incident
   comes from the repo. All counts below must be **computed** in
   `tools/build_catalog.py` → `web/data/library.json`, never typed into a
   component. CI already fails on a diff; keep it that way.
2. The worked hunt is `examples/report.json` (`example: true`). Every place it
   appears shows an **example** label: hero "Hunt" and "Report" tabs, the
   "verdict" and "proved" feature cards, the Example section. Extend the
   validator to cover all of them.
3. No personal contact details. No "Email the team" link.
4. Never claim a real-world finding. Copy stays at "the method and the library".
5. `prefers-reduced-motion: reduce` turns off **all** motion; motion is CSS gated
   on `html.js`, so the page is complete without JS. No horizontal body scroll at
   390px. AA contrast in both themes (token fixes in §2 exist for this).

## 1. Routes

| Route | Source | Action |
|---|---|---|
| `/` | `app/(home)/page.tsx` | Rebuild to §3 |
| `/docs/*` | Fumadocs MDX (`web/content/docs`) | Restyle the docs layout to §4 (inner-page format) |
| `/precedents` | `app/(home)/precedents` | Rebuild to §5 |
| `/changelog` | **new** | Generate from `CHANGELOG.md` in `build_catalog.py` (content must be generated). Layout §6 |
| `/checks` | `app/(home)/checks` | **Remove** route, nav and footer links. Redirect `/checks` → `/precedents` (each precedent carries its check). The landing search over checks stays |

Nav (all pages): **Docs · Precedents · Changelog**, plus a GitHub button.

## 2. Tokens

See `tokens.css`. Changes against the current system, with reasons:

| Token | Was | Now (light / dark) | Why |
|---|---|---|---|
| `--ir-paper` | — | `249 245 238` / `11 9 6` | background as a triple; dark surfaces derive from it |
| `--ir-dk`, `--ir-lt` | — | `23 16 7`, `249 245 238` both themes | hero sky, nav pill, dark panels and footer stay dark in both themes, as on tasteskill.dev |
| `--ir-faint` | ink/.46 | ink/.60 | .46 = 3.08:1 on paper (fails AA) → 4.81:1 |
| `--ir-accent` | `#a35c08` | `#985506` / `#e8920f` | 4.31:1 on sunk, 3.87:1 on dark paper → 4.85:1 and 8.1:1 |
| `--ir-ok` | `#15733f` | `#15733f` / `#4cc47e` | 3.37:1 on dark paper → 9.0:1 |
| `--ir-panel` dark | unset | `#17120c` | panels read in dark |
| `--ir-sunk`, `--ir-line-strong` | — | ink/.045, ink/.16 | third surface; visible outlines |

Type: Montserrat 700 for h1/h2 (track −0.045em, line-height 1.02), h3 700
−0.035em; body 400–500; JetBrains Mono for ids, paths, commands, code.

## 3. Landing `/`  (screenshots `landing-*.png`, source `reference/Landing.dc.html`)

Section order, each centred in an 880px column unless noted:

### 3.1 Hero (full bleed)
- **Sky**: an absolutely positioned layer, 1120px tall, `linear-gradient(to bottom,
  dk 0%, dk 26%, rgb(92 44 8) 44%, accent-rgb 62%, paper 86%)`. **Sun core**: a
  1200×460 ellipse at top 520px, `radial-gradient(closest-side, rgb(255 196 110/.75), transparent)`.
- **Nav pill**: max-width 600, radius 16, `dk/.82` bg, inset 1px `lt/.1`. Logo
  mark: 22px amber square, radius 7, "ì". Links 13px `lt/.8`. GitHub button: `lt`
  bg, `dk` text, radius 10, height 36. Inner pages use the light variant (§4).
- Badge pill → "ìrántí · Yoruba for memory →" (amber chip inside a `lt/.1` pill).
- **h1** "Your agent has never / seen a hack." `clamp(44px, 6vw, 84px)`, colour `lt`.
- Essence paragraph, max-width 560, 17px, `lt/.82`.
- CTAs: dark install chip (`$ /plugin marketplace add akinsanmi60/iranti` + 40px
  copy button) and white "Read the method →" (to `/docs`), both 50px tall.
- **Gallery tabs**: pill group on `lt/.22` + backdrop blur. Tabs: Hunt · Timeline
  · Record · Report. Active: `lt` bg, `dk` text. Auto-advance every 7s until the
  user picks one.
- **Product shot**: max-width 1000, `dk` bg, radius 18, `--ir-shadow-shot`. Title
  bar: three dots, centred mono title, right **example** chip. Body min-height 330.
  - *Hunt*: rows of `› command` (amber mono, 220px col) + output. Commands:
    `/iranti:scope`, `/iranti:recon`, `/iranti:sweep`, then verdict chips
    (confirmed = solid `ok-bright`; open = 1.5px dashed amber; ruled out / n/a =
    `lt/.08`), then the exploit-test line, then `/iranti:report`. All values come
    from `examples/report.json`. ⚠ The design shows `forge test` as the command
    label: that label is **illustrative** and is not in the repo. Use the test
    path from the report, or source the command from USAGE, or drop the label.
  - *Timeline*: the existing timeline data. Dots sized by loss, major = amber with
    glow; overlapping dots are nudged vertically (beeswarm, 6px steps). Three
    arcs drawn as SVG paths with `pathLength=1` and an animated dash offset.
  - *Record*: the U-05 card (light, rotated −1.5°) beside its `check` text.
  - *Report*: the IR-1 sheet with a rotated EXAMPLE stamp.

### 3.2 Cited from  (tasteskill's "Sponsored by")
Label "Cited from". White card with a featured row (the most-cited domain plus its
record count) and a 5-cell row (the next five domains plus counts). Below it, a pill
reading "{uniqueLinkedSources} linked sources in all · Browse the precedents →".
**Compute** domains, counts and the unique-URL total in `build_catalog.py`
(today: rekt.news 20, github.com 18, code4rena.com 15, SlowMist 13,
halborn.com 11, theblock.co 10; 237 unique linked URLs).

### 3.3 How your agent works with Iranti
h2 is centred, 44px. There are four cards: radius 20, white, card shadow, each split 50/50 and wrapping below about 700px. Alternate the panels: peach on the left (`linear-gradient(160deg, accent-rgb/.42, accent-rgb/.1 75%)`), then dark on the right (`radial-gradient(ellipse 90% 60% at 50% 115%, accent-rgb/.7, dk 70%)`). Each panel has small "+" crosshair marks in its corners and a 340px-wide light UI mock.
1. **A memory of real hacks.** Precedent-library mock: a search field and three records with loss chips and source counts, from the library.
2. **Every precedent gets a verdict.** Sweep mock: five rows (id, short pattern, verdict chip) and a round summary, from report.json.
3. **Proved, or it isn't a finding.** Test mock: three stat tiles (cap, calls, moved), a 10-bar cumulative chart against a dashed cap line, and the test name.
4. **It writes the report.** The submission sheet, rotated −2°, with an EXAMPLE stamp.

### 3.4 Example
"Example", with the subtitle "examples/report.json · a sample hunt, not a real engagement". An engagement-card box (600px) is joined by a branch connector to two columns:
- **Proved · IR-1 High**: a dark pill above a dark terminal card.
- **Open · IR-2**: a dashed pill with a pulsing dot, above a dashed white card showing the missing proof.

### 3.5 Install
A centred card (640px) with route tabs:
- **Claude Code**: the 2 plugin commands.
- **Copy install**: `--list` then `--all`.

Below it, a 4-cell row of harnesses with their install paths, from INSTALL.md. Then the note "EVM exploit tests run in Foundry…".

### 3.6 Questions showcase  (tasteskill's dark "TasteCode" card)
A 920px card with radius 26: a brown radial from the top-right fading to `dk`, plus an ember glow at the bottom.
- **Header**: the title "Ask it what it would ask you" and the buttons "Browse the precedents ↗" and "Source".
- **App window**: a sidebar of the four libraries with counts, and a live client-side search over all checks. While idle it types the README terms (session key, CREATE2, permit, guardian, paymaster) until the user focuses the input. With no query, it shows the first three checks.

### 3.7 Common questions
A two-column white card holding 8 Q&As. The copy is in the design. Check every answer against the README and the library before shipping.

### 3.8 License  (tasteskill's "Support")
"Free to use. Keep your bounties.", then the "Read the license" button. One card holds two groups of chips:
- **You can**: tick chips.
- **You can't**: outlined chips with a ✕ in the accent colour.

### 3.9 Footer (shared)
- **Base**: `dk` background, with an ember glow ellipse (1700×900, centred 520px below the bottom edge) drifting on a 9s cycle.
- **Install**: an "Install Iranti" heading above a light command block with a copy button.
- **Links**: two columns, Resources (Docs, Changelog) and Library (Precedents, GitHub).
- **Bottom row**: a divider, then the licence line.
- **Wordmark**: "iranti" at `clamp(110px, 27vw, 380px)`, cropped by the bottom edge, with a `lt → rgb(255 214 160)` gradient text fill.

## 4. Docs `/docs/*`  (inner-page format · `docs-*.png`, `reference/Docs.dc.html`)
- **Light nav pill**: `white/.72` with backdrop blur and a 1px `ink/.08` ring; the active link is bold.
- **Layout**: a 1040px container with main content flexing from 600px and a 200px sticky "On this page" aside on the right. The active item has a 2px amber left border; the others have `ink/.1`.
- **Header**: an eyebrow (icon + "Docs" in accent, 13px bold), an h1 at `clamp(40px, 5vw, 60px)`, an intro paragraph, then a dark button and an outline button.
- **Sections**: h2 at 30px. Content sits in white radius-18 cards. Code blocks are `dk` with radius 10. Tables are plain `<table>` with a header row tinted `ink/.04`.
- **Fumadocs mapping**: style the Fumadocs DocsLayout and MDX components (`components/mdx.tsx`) to this look rather than hand-writing pages. The content stays in MDX.

## 5. Precedents `/precedents`  (`precedents-*.png`, `reference/Precedents.dc.html`)
- **Header**: h1 "142 real incidents, / each one cited." with the buttons "precedents.md on GitHub" and "How a sweep works".
- **Library cards**: five cards (All 142, W 35, U 32, P 40, D 35) act as tabs. The active card is filled `dk`.
- **List card**: a search input (60px) with a "{n} of 142" count. Each row shows the id in amber mono, the title, a meta line (date · section) and a source-count chip ("source named" when it has none).
  - **Expanding a row** shows "{id} → asked of your code" and the check, then the next row.
  - **Paging**: the list shows 14 rows at first; "Show N more" adds 20 at a time.
- **Sticky aside**: the sections of the current library, clickable as filters.
- **Footnote**: "{unique} linked sources in all. Where a source is not a web page, the record names it instead of linking it."

## 6. Changelog `/changelog`  (`changelog-*.png`, `reference/Changelog.dc.html`)
- **Header**: h1 "What changed, / release by release." with the buttons "CHANGELOG.md" and "Releases on GitHub ↗".
- **Release cards**: one white card per release.
  - **Header line**: the version (26px), the date, and a chip. The chip is "Latest" (amber tint) for the newest release and "Next" (dashed) for Unreleased.
  - **Body**: a bold summary line, then Added / Changed / Fixed in small caps, then bullets with bold lead-ins.
  - **Link**: "Release on GitHub" at the end.
- **Sticky aside**: a list of releases.
- **Generation**: parse `CHANGELOG.md` (Keep a Changelog) in `build_catalog.py`. The summary line is the release's first paragraph, so add one per release in CHANGELOG.md.

## 7. Motion  (all off under reduced motion; CSS only, gated on `html.js`)

| Element | Trigger | Animation | Duration | Easing |
|---|---|---|---|---|
| Hero sky | load | fade in + rise 16% → 0 | 1.6s | `--ir-ease` |
| Sun core | load + loop | scale 1 → 1.08, opacity .85 → 1 | 6s infinite, 1.2s delay | ease-in-out |
| Nav pill | load | drop from −24px | 0.8s | `--ir-ease` |
| Badge, essence, CTAs | load | rise 28px, staggered 150 / 700 / 800ms | 0.9s | `--ir-ease` |
| h1 words | load | rise 60%, blur 8px → 0, 60ms apart from 250ms | 0.9s | `--ir-ease` |
| Gallery + shot | load | rise 120px, scale .96 → 1, after 0.9s | 1.2s | `--ir-ease` |
| Tab change | click / auto | `clip-path: inset(0 0 0 100%)` → 0, with a fade | 0.7s | `--ir-ease` |
| Hunt lines | tab shown | slide 10px left → 0, staggered 280ms | 0.5s | `--ir-ease` |
| Timeline dots / arcs | tab shown | dots pop with a spring; arcs draw via dash offset | 0.6s / 1.4s | spring / `--ir-ease` |
| Sections and cards | scroll | rise 64px + fade, `animation-timeline: view()`, entry 0–30% | scroll-linked | linear |
| Sweep rows, bars, stamp | scroll | staggered view-timeline ranges | scroll-linked | linear |
| Open dot | always | opacity pulse | 1.4s infinite | ease-in-out |
| Footer and showcase ember | always | translate −50 → −47%, scale 1.08 | 9s infinite | ease-in-out |
| Footer wordmark | scroll | rise 55%, opacity .7 → 1 | scroll-linked | linear |

Browsers without scroll-driven animations must show the end state.

## 8. Responsive
- **Wrapping**: every two-column block is `flex-wrap` with `min-width: 0`. Text comes first, then the object.
- **Gutters**: 16–40px (`clamp`). The h1 drops to 44px.
- **Tab rows, timeline (min-width 760px), code blocks and tables**: each scrolls inside its own box, never the body.
- **Inner pages**: the sticky aside moves below the content under 860px. Hide it, or make it a horizontal chip row.
- **Footer**: the wordmark scales on vw and the link columns stack.

## 9. Accessibility
- **Tabs**: real buttons with `role=tab` and `aria-selected`. Arrow keys move between tabs, and auto-advance stops on focus or hover.
- **Rows and copy buttons**: expandable rows are buttons with `aria-expanded`. Icon-only copy buttons need an `aria-label`. If the clipboard is refused, show "select it instead" (keep the current behaviour).
- **Decoration**: glows, crosshairs, the wordmark and quote glyphs get `aria-hidden`.
- **Search inputs**: give each a visually hidden label.
- **Focus order**: nav, hero CTAs, gallery tabs, page sections, footer.

## 10. Edge cases
- **No search result**: "No check mentions that yet. Try a mechanism (approval, nonce, initializer)…".
- **Records with no URL**: the chip says "source named".
- **Records with an empty check** (cross-references): "This record's question lives under the entry it cross-references."
- **Long titles**: wrap, never truncate. Meta lines over about 70 characters get an ellipsis.
- **Library growth**: all counts, ranges and labels come from the data, so nothing is hard-coded.
