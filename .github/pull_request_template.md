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

Run from the repo root:

- [ ] `python tests/validate.py` passes
- [ ] `python tools/build_catalog.py` ran, and `git status` is clean afterwards
- [ ] No generated file was edited by hand — `docs/precedents.md`,
      `docs/checks.md`, `docs/index.html`, `web/data/library.json`,
      `web/content/docs/*.mdx`
- [ ] No count is typed into a page; every number comes from the data

If `web/` changed:

- [ ] `npm run types:check` and `npm run build` pass
- [ ] No colour literal and no undefined `var(--…)` in a component — the palette
      is `design-handoff/tokens.css` and nowhere else
- [ ] Checked in both themes, and at 390px with no horizontal body scroll
- [ ] Any departure from `design-handoff/` is named below, with the reason

## For a precedent

- [ ] The incident is **public and not under embargo**
- [ ] The source is a **primary** one — audit report, advisory, post-mortem or
      PR, not a news summary
- [ ] I read the source, or the entry states plainly what could not be confirmed
      and why
- [ ] All seven fields are present, and **Target check** is a question about a
      *new* target rather than a description of the original incident
- [ ] `EXPECTED` in `tests/validate.py` is bumped
- [ ] The prose counts are updated: `.claude-plugin/plugin.json`,
      `.claude-plugin/marketplace.json`, `skills/iranti/SKILL.md`, `README.md`
- [ ] `CHANGELOG.md` has an entry under `## [Unreleased]`

## Notes for the reviewer

<!--
Anything that needs judgement rather than checking: a departure from the design
handoff, a source that refuses automated clients, a claim you could not fully
verify, a decision you want a second opinion on.
-->
