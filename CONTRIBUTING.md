# Contributing to Iranti

Thank you for looking. The most valuable thing you can send is **a precedent** —
a real incident, tied to a primary source, with the question it leaves behind
for the next codebase. The library is what makes the method work, and it decays
if nobody keeps adding to it.

Before you write any code, read the two sections below. The first will save you
a rejected pull request; the second will save you a failing build.

## Licence, before anything else

Iranti is **source-available, not open source** — see [LICENSE](LICENSE). You may
install, use and modify it, including commercially; you may not redistribute or
repackage it.

By opening a pull request you agree that your contribution may be included in
the work and distributed under that licence, and you confirm that it is yours to
give. If you are not comfortable with that, open an issue instead and describe
the incident — a well-written issue is genuinely useful, and the precedent can
be written from it.

## The one rule: never edit a generated file

Five paths in this repo are **written by a script**. A pull request that edits
one by hand will fail CI, and the fix is never to edit it again.

| Do not edit | Edit this instead |
|---|---|
| `docs/precedents.md` | `skills/iranti/references/precedents-*.md` |
| `docs/checks.md` | the same four libraries |
| `docs/index.html` | the same four libraries |
| `web/data/library.json` | the same four libraries |
| `web/content/docs/*.mdx` | `INSTALL.md`, `USAGE.md`, `SECURITY.md`, `docs/architecture.md` |

After changing a source file, regenerate from the repo root:

```bash
python tools/build_catalog.py
```

Commit the regenerated files together with your change.
[`.github/workflows/validate.yml`](.github/workflows/validate.yml) re-runs the
generator and fails on any diff, so a stale page cannot merge.

The same principle applies to numbers. **No count is ever typed into a page.**
If you find yourself writing "142" into a component or a doc, stop — it comes
from the data, and the data comes from the libraries.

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

Seven parts, in this order, as a flat list under an `### <id> <one-line title>`
heading. Copy the shape of a neighbouring entry:

```markdown
### W-36 One line: what broke, and in what

- Source: <url> , <url> | Mon YYYY | Severity: <as the source rates it, or "not rated">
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

### The two counters you must bump

Adding or removing an entry changes numbers that are not generated:

1. `EXPECTED` in [`tests/validate.py`](tests/validate.py) — the per-library
   totals. Validation fails loudly if you forget, which is the point.
2. The precedent and check counts written in prose:
   `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`,
   `skills/iranti/SKILL.md` (the `description`) and `README.md`. Nothing checks
   these, so they are the ones that go stale. `python tools/build_catalog.py`
   prints the true totals.

## Before you push

Four commands, in this order, from the repo root:

```bash
python tests/validate.py          # structure, ids, manifests, links, tokens
python tools/build_catalog.py     # then: git status should be clean
cd web && npm run types:check
npm run build
```

`validate.py` is strict on purpose. It checks all precedent ids and that every
cross-reference resolves, the plugin manifests, `SKILL.md`'s frontmatter, every
internal link in every document, the report template's payload, and the licence
files.

`tests/verify_citations.py` resolves every cited source. It runs weekly in CI
rather than on every push, because external sites flake and that should never
block a merge — but if you are adding a source, run it locally on your entry:

```bash
python tests/verify_citations.py --workers 8 --timeout 20
```

## Working on the site

The site lives in [`web/`](web/) — Next.js and Fumadocs. See
[`web/README.md`](web/README.md) to run it, and `web/AGENTS.md` for Fumadocs
conventions, whose APIs differ from most training data.

Two rules beyond the generated-file rule:

- **The palette lives only in `design-handoff/tokens.css`.** A colour literal in
  a component is correct in one theme and wrong in the other, and a `var(--…)`
  with no definition resolves to nothing — Tailwind drops an unknown utility
  silently and an SVG `fill` paints black, so neither failure shows up in a
  build. `validate.py` rejects both.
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
