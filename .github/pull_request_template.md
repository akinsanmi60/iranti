<!--
Read CONTRIBUTING.md first if you have not. The two things that fail a PR most
often: editing a generated file by hand, and forgetting to commit the
regenerated output.
-->

## What this changes

<!-- One or two sentences. Why, not what — the diff already says what. -->

## Type

- [ ] A precedent (new entry, or a correction to one)
- [ ] The method (`skills/iranti/`, `commands/`)
- [ ] The site (`web/`)
- [ ] Docs or tooling
- [ ] Something else:

## Checks

From the repo root, generator **before** validator:

- [ ] `python tools/build_catalog.py` ran, and `git status` is clean afterwards
- [ ] `python tests/validate.py` passes
- [ ] No generated file was edited by hand — `docs/precedents.md`,
      `docs/checks.md`, `docs/index.html`, `web/data/library.json`,
      `web/content/docs/*.mdx`, `web/content/docs/meta.json`
- [ ] No count is typed into a site component or a generated page

If `web/` changed — from `web/`, not the repo root:

- [ ] `npm install`, then `npm run types:check` and `npm run build` pass
- [ ] No colour literal and no undefined `var(--…)` in a component. Tokens are
      defined in `web/app/global.css`; a new one goes there **and** in
      `design-handoff/tokens.css`
- [ ] Checked in both themes, and at 390px with no horizontal body scroll
- [ ] Any departure from `design-handoff/` is named below, with the reason

## For a precedent

- [ ] The incident is **public and not under embargo**
- [ ] The source is a **primary** one — audit report, advisory, post-mortem or
      PR, not a news summary
- [ ] I read the source, or the entry states plainly what could not be confirmed
      and why
- [ ] All six bullets are present, the first carrying source, date, loss and
      severity, and **Target check** is a question about a *new* target rather
      than a description of the original incident
- [ ] The counters that fail the build are bumped: `EXPECTED` in
      `tests/validate.py`, `var TOTAL` in `skills/iranti/report/template.html`,
      and the guard plus literals in `tools/build_catalog.py`
- [ ] The prose counts are updated: `.claude-plugin/plugin.json`,
      `.claude-plugin/marketplace.json`, `skills/iranti/SKILL.md` (description,
      id ranges, row count), `README.md`, `web/README.md`,
      `docs/architecture.md`
- [ ] `CHANGELOG.md` has an entry under `## [Unreleased]`

## Notes for the reviewer

<!--
Anything that needs judgement rather than checking: a departure from the design
handoff, a source that refuses automated clients, a claim you could not fully
verify, a decision you want a second opinion on.
-->
