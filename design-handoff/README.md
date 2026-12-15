# Iranti website redesign: handoff for Claude Code

Put this folder at the root of the repo as `design-handoff/`.

| File | What it is |
|---|---|
| `HANDOFF.md` | The spec: routes, tokens, every section, motion, responsive behaviour, accessibility, edge cases |
| `tokens.css` | Drop-in CSS variables and Tailwind v4 `@theme` for `web/app/global.css` |
| `screenshots/` | How each page should look (landing, docs, precedents, changelog) |
| `reference/*.dc.html` | The design sources, with every exact style inline. Use them for measurements; don't copy them as code |

## Prompt to paste into Claude Code

```
Read design-handoff/README.md and design-handoff/HANDOFF.md, look at every image
in design-handoff/screenshots/, and use design-handoff/reference/*.dc.html for
exact measurements.

Implement the redesign in web/ (Next.js 16 App Router, Fumadocs 16, Tailwind v4):
1. Merge design-handoff/tokens.css into web/app/global.css. Every colour must be
   one of these variables. Use no literals in components.
2. Extend tools/build_catalog.py so every count on the new pages is computed:
   cited-source domains and counts, the number of unique linked sources, and
   changelog releases parsed from CHANGELOG.md. Regenerate web/data/library.json.
3. Rebuild / (HANDOFF §3), restyle the Fumadocs docs layout (§4), rebuild
   /precedents (§5), add /changelog (§6), remove /checks and redirect it to
   /precedents, and set the nav to Docs · Precedents · Changelog.
4. Motion per §7: CSS only, gated on html.js, all of it off under
   prefers-reduced-motion.

Hard rules: no invented evidence (everything comes from the repo); everything
taken from examples/report.json is labelled as an example; no personal contact
details; never claim a real-world finding; no horizontal scroll at 390px; AA
contrast in light and dark. The "forge test" label in the hero's Hunt tab is
not in the repo, so replace it with real data or drop it.

Work one route at a time. Run tests/validate.py and the build after each one,
and show me a screenshot of each page at 1440px and 390px before moving on.
```
