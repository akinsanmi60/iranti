# Contributing to Iranti

Thank you for looking. The most valuable thing you can send is **a precedent** —
a real incident, tied to a primary source, with the question it leaves behind
for the next codebase. The library is what makes the method work, and it decays
if nobody keeps adding to it.

Before you write any code, read the section below on generated files. It will
save you a failing build.

## Licence

Iranti is licensed under the **Apache License, Version 2.0** — see
[LICENSE](LICENSE). Fork it, modify it, redistribute it, ship it inside your own
tools, commercially or not. If you redistribute it, keep [NOTICE.md](NOTICE.md)
with it and state what you changed.

By opening a pull request you agree that your contribution is licensed under
Apache-2.0 (section 5 of the License), and you confirm that it is yours to give.

If you would rather not open a pull request, open an issue and describe the
incident instead — a well-written issue is genuinely useful, and the precedent
can be written from it.

## The one rule: never edit a generated file

Seven paths in this repo are **written by a script**. A pull request that edits
one by hand will fail CI, and the fix is never to edit it again.

| Do not edit | Edit this instead |
|---|---|
| `skills/iranti/VERSION` | the root `VERSION` — the skill ships a copy because an installed skill has nothing above it to read |
| `docs/precedents.md` | `skills/iranti/references/precedents-*.md` |
| `docs/checks.md` | the four libraries, and `references/attack-classes.md` |
| `docs/index.html` | the four libraries |
| `web/data/library.json` | the four libraries, `attack-classes.md`, `examples/report.json`, `CHANGELOG.md`, `tools/incidents.py` |
| `web/content/docs/*.mdx` | `INSTALL.md`, `USAGE.md`, `SECURITY.md`, `docs/architecture.md` |
| `web/content/docs/meta.json` | nothing — the generator writes the page order |

`web/data/library.json` has the widest set of sources, which is easy to forget:
it carries the changelog and the timeline as well as the libraries, so editing
`CHANGELOG.md` alone is enough to make it stale.

One page is a special case. **`web/content/docs/index.mdx` has no source file** —
it is written as a string inside `tools/build_catalog.py`, because it condenses
four documents rather than reproducing one. Change it there.

After changing a source file, regenerate from the repo root:

```bash
python tools/build_catalog.py
```

Commit the regenerated files together with your change.
[`.github/workflows/validate.yml`](.github/workflows/validate.yml) re-runs the
generator and diffs the whole of `web/content/docs`, so a stale page cannot
merge.

The same principle applies to numbers, with one boundary worth stating exactly.
**No count is ever typed into the site's components or into a generated page** —
those read it from the data. A handful of hand-written files *do* carry the
totals in prose, and the next section lists every one of them.

## Adding a precedent

### What qualifies

- A **real, public incident**: an audit finding, advisory, post-mortem, or a pull
  request that fixed a live bug. It has to have actually happened.
- A **primary source**. The audit report, the advisory, the PR — not a news
  article summarising one, and not a thread about one.
- Something that **transfers**. If the lesson only applies to the exact code it
  happened in, it is trivia. The generalised pattern is the point.

### What does not

- Anything **under embargo**, or any unreported vulnerability in live code.
  Report that to the project through its own programme — never here. See
  [SECURITY.md](SECURITY.md).
- **Theoretical bugs.** Those belong in
  `skills/iranti/references/attack-classes.md`, which is a taxonomy and does not
  claim anyone was hit.
- Anything you have not read the source of. If part of it could not be
  confirmed, write that plainly in the entry. There is no `(unverified)`
  shorthand in this repo — the libraries state what could not be established and
  why, in words.

### Where it goes

| File | Prefix | Covers |
|---|---|---|
| `precedents-wallets.md` | `W` | passkeys, WebAuthn, P-256, RSA verifiers, signature classics |
| `precedents-upgrades.md` | `U` | initialisation, access control, proxies, factories, admin keys |
| `precedents-payments.md` | `P` | tokens, fees, accounting, name registries |
| `precedents-agents.md` | `D` | session keys, spending limits, allowances, DoS, AI agents |

Take the next id in that file's sequence. If the incident belongs in two
libraries, write the full entry in one and a cross-reference stub in the other,
keeping the id — `validate.py` checks that every stub resolves.

### The format

Six bullets, in this order, as a flat list under an `### <id> <one-line title>`
heading. The first bullet carries three of the seven fields
[`docs/architecture.md`](docs/architecture.md) describes — source, date and
severity — pipe-delimited on one line, and the generator splits them back apart
for the catalogue's "When / loss" column. Copy the shape of a neighbouring
entry:

```markdown
### W-36 One line: what broke, and in what

- Source: <url> , <url> | Mon YYYY | Loss: ~$X (omit if none) | Severity: <as the source rates it, or "not rated">
- Root cause: What was actually wrong in the code, not what the headline said.
- Attack steps:
  1. …
  2. …
- Vulnerable pattern: The generalised shape — what should a reader grep a new
  codebase for?
- Target check: The question this leaves behind, to put to any new target.
- PoC available: a DeFiHackLabs path where one exists, or "none".
```

**Target check is the load-bearing field.** It is what step 3 of the method
consumes, and the only reason the entry is worth storing. Write it as a question
about *the target*, not about the original victim.

### The counters you must bump

The precedent total is hard-coded in several places that the generator does not
write. **Two of them fail the build**, so a change that misses them cannot
merge:

1. `EXPECTED` in [`tests/validate.py`](tests/validate.py) — the per-library
   totals. Validation fails loudly, which is the point.
2. `var TOTAL = <n>` in `skills/iranti/report/template.html` — `validate.py`
   asserts the report page states the same total.
3. The guard and the literals in [`tools/build_catalog.py`](tools/build_catalog.py)
   — it **exits 1** on any total but the expected one, and prints the number
   into `docs/precedents.md` and `docs/checks.md`. CI runs it unguarded, so a
   missed literal fails the job even when every file was written correctly.
4. The counts written in prose, which nothing checks and which are the ones that
   go stale: `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`,
   `skills/iranti/SKILL.md` (the description, the id ranges, and the row count),
   `README.md`, `web/README.md` and `docs/architecture.md`. That last one
   matters most — it is the source for a generated page, so a stale count there
   reaches the public site.

`python tools/build_catalog.py` prints the true totals.

## Before you push

Four commands. **Order matters**: `validate.py` checks that every id appears in
the catalogue pages, which it cannot until the generator has written them.

```bash
# from the repo root
python tools/build_catalog.py     # then: git status should be clean
python tests/validate.py          # structure, ids, manifests, links, tokens

# from web/ — there is no package.json at the repo root
cd web
npm install                       # Node 22.18+
npm run types:check
npm run build
```

`validate.py` is strict on purpose. It checks all precedent ids and that every
cross-reference resolves, the plugin manifests, `SKILL.md`'s frontmatter, the
report template's payload, the licence files, and relative links in the skill,
`docs/` and the root documents — not `commands/`, `examples/`, `web/` or
`design-handoff/`, so check links there yourself.

`tests/verify_citations.py` resolves every cited source. It runs weekly in CI
rather than on every push, because external sites flake and that should never
block a merge — but if you are adding a source, run it locally. `--library`
narrows it to the one you touched:

```bash
python tests/verify_citations.py --library W --workers 8 --timeout 20
```

## Working on the site

The site lives in [`web/`](web/) — Next.js and Fumadocs. See
[`web/README.md`](web/README.md) to run it, and `web/AGENTS.md` for Fumadocs
conventions, whose APIs differ from most training data.

Two rules beyond the generated-file rule:

- **Every colour is a token, and the tokens live in `web/app/global.css`.** That
  is the stylesheet the site compiles, and the only file `validate.py` resolves
  token names against. `design-handoff/tokens.css` is the handoff's copy of the
  palette — it is *merged into* `global.css`, not imported by it, so a token
  added only there is defined nowhere the build can see. Change both: the
  handoff is the reference, `global.css` is what runs.
- A colour literal in a component is correct in one theme and wrong in the
  other, and a `var(--…)` with no definition resolves to nothing — Tailwind
  drops an unknown utility silently and an SVG `fill` paints black, so neither
  failure shows up in a build. `validate.py` rejects both.
- **`design-handoff/` is the reference.** The pages, tokens and screenshots the
  site is measured against are in the repo so a visual change can be checked
  rather than argued about. If a change departs from it, say so in the PR and
  why.

Everything that animates is gated on `html.js` and off under
`prefers-reduced-motion: reduce`. The page must say the same thing with
JavaScript disabled and with motion off.

## Commits and pull requests

- One subject line, imperative mood, no trailing full stop: *Add the W-36
  precedent*, not *Added W-36.* or *W-36*.
- Wrap the body at 72 columns. Explain **why**, not what the diff already shows.
- Keep one concern per pull request. A precedent and a site refactor in the same
  branch are two reviews, and the slower one holds up the faster.
- Fill in the pull request template. The checklist is short and every line of it
  is something CI or a reviewer will otherwise catch later.

## Reporting a problem

- A bug in Iranti itself, or a precedent that is wrong: open an issue.
- A vulnerability in Iranti: use
  [Security advisories](https://github.com/akinsanmi60/iranti/security/advisories/new),
  not a public issue.
- A vulnerability in someone else's live code: **not here.** Report it to that
  project's programme.
