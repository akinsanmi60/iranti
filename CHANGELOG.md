# Changelog

All notable changes to Iranti are recorded here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **Slash commands** (`commands/`): `/iranti:hunt` for the whole method, plus
  `/iranti:scope`, `/iranti:recon`, `/iranti:sweep` and `/iranti:report` to run
  any single step. Each one names the reference files it needs.
- `tests/verify_citations.py` — resolves every cited source in the precedent
  libraries and reports dead links, separating genuine rot (404/410, dead host)
  from sites that merely refuse automated clients (401/403/429). Runs weekly in
  CI rather than on every push, so an external site flaking never blocks a merge.
- `tests/validate.py` — 67 structural checks covering the manifests, SKILL.md
  frontmatter, all 142 precedent ids, cross-reference resolution, chain
  references, the report template payload, licence files and internal links.
- `examples/` — a rendered example report, so the output can be seen before
  installing.
- `.github/` — CI running the validation suite, issue templates, and a template
  for submitting a new precedent.
- `CHANGELOG.md`.

## [1.0.0] — 2026-12-14

First release.

### Added
- **The method** (`SKILL.md`): engagement card → workspace → recon → one
  hypothesis per attack class → exploit → grade → report → hand back. A finding
  counts only when a local exploit test shows the attack succeeding and asserts
  the damage.
- **142 cited attack precedents** across four libraries, each entry carrying a
  primary source, root cause, reconstructed attack steps, a generalised
  vulnerable pattern, a target check, and whether a public PoC exists:
  - `W-01..W-35` — passkeys, WebAuthn, P-256, RSA verifiers, signature classics
  - `U-01..U-32` — initialisation, access control, proxies, factories, admin keys
  - `P-01..P-40` — tokens, fees, accounting, name registries
  - `D-01..D-35` — session keys, spending limits, allowances, DoS, AI agents
- **Four chain references** (`references/chains/`) for EVM, TRON, Solana and TON.
  Each ends with a mapping table translating the EVM-written precedents into that
  chain's equivalents, so a precedent is never dismissed as "EVM only" without
  being translated first.
- **Attack-class taxonomy** (`references/attack-classes.md`).
- **Rules of engagement** (`references/rules-of-engagement.md`): venue rules,
  payout rules, disclosure rules, and a scam filter for sourcing targets.
- **Report template** (`report/template.html`): a local report page with a
  142-row precedent coverage table. Opened from disk, never published.

### Notes on confidence
- The EVM and TRON material is the most verified; TRON behaviour was checked
  on-chain in November 2026.
- The Solana and TON files are attack-class taxonomies, not individually sourced
  precedent libraries. TON is the least verified and says so in its own header.
  Confirm either against a primary source before relying on it in a submission.

### Licence
Source-available: free to use, including commercially, with no redistribution,
resale, or use as AI training data. The workflow shape is adapted from
[Strix](https://github.com/usestrix/strix) (Apache-2.0); no Strix code is
included. See `LICENSE` and `NOTICE.md`.

[Unreleased]: https://github.com/akinsanmi60/iranti/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/akinsanmi60/iranti/releases/tag/v1.0.0
