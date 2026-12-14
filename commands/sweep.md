---
description: Step 3 — sweep all 142 precedents against the target and give each one an explicit verdict.
argument-hint: [library: W | U | P | D | all]
---

Run the precedent sweep: **$ARGUMENTS** (default: all 142)

Go through every entry in the four libraries under
`${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/`:

| Library | Range | Covers |
|---|---|---|
| `precedents-wallets.md` | `W-01..W-35` | passkeys, WebAuthn, P-256, RSA verifiers, signature classics |
| `precedents-upgrades.md` | `U-01..U-32` | initialisation, access control, proxies, factories, admin keys |
| `precedents-payments.md` | `P-01..P-40` | tokens, fees, accounting, name registries |
| `precedents-agents.md` | `D-01..D-35` | session keys, limits, allowances, DoS, AI agents |

For each entry, take its **Target check** and put that question to this target.
Give exactly one verdict:

- **confirmed** — an exploit test passes. Record the test path.
- **ruled out** — name the line or test that stops it.
- **open** — say precisely what proof is missing.
- **n/a** — name the feature it needs that does not exist here.

Rules:

- **Never leave a verdict blank.** The coverage table has 142 rows; count them.
- **Never mark n/a for looking EVM-only.** Translate it through the mapping table
  at the end of the relevant `references/chains/` file first. If a precedent has
  no row in that table, say so explicitly rather than skipping it.
- Some ids are cross-reference stubs pointing at the full entry in another
  library. Follow the pointer and judge the full entry.

Rank what you confirm by (likely payout × likelihood). On a contest deadline,
stop sweeping at deadline minus one day and write up.
