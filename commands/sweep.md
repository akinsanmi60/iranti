---
description: Step 3 — sweep all 142 precedents against the target in parallel lanes and give each one an explicit verdict.
argument-hint: "[library: W | U | P | D | all]"
---

Run the precedent sweep: **$ARGUMENTS** (default: all 142)

Read `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/sweep.md` first. It carries
the lane briefs, the return schema and the merge procedure. What follows is the
short version.

## Before anything

Recon (step 2) must be done and `sweep/brief.md` written in the hunt workspace:
engagement card, clone path, chain, entry points, assets at risk, threat model,
known issues, working build and test commands. Without it each lane re-reads the
target from scratch and the sweep costs more than running it serially. If the
pack is not there, stop and run `/iranti:recon` first.

If this target has been hunted before, add the priors to the pack:

```
python ${CLAUDE_PLUGIN_ROOT}/skills/iranti/tools/ledger.py prior --repo <clone> --to-commit <sha>
```

Carried rows are rows a lane need not re-derive — never rows it must keep. No
ledger means a first hunt, and the sweep runs in full. See
`${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/ledger.md`.

## Fan out

One lane per library, all at once, each reading `sweep/brief.md` and its own
library under `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/`:

| Lane | Library | Range | Covers |
|---|---|---|---|
| `W` | `precedents-wallets.md` | `W-01..W-35` | passkeys, WebAuthn, P-256, RSA verifiers, signature classics |
| `U` | `precedents-upgrades.md` | `U-01..U-32` | initialisation, access control, proxies, factories, admin keys |
| `P` | `precedents-payments.md` | `P-01..P-40` | tokens, fees, accounting, name registries |
| `D` | `precedents-agents.md` | `D-01..D-35` | session keys, limits, allowances, DoS, AI agents |
| `C` | `attack-classes.md` + the chain file | — | the taxonomy against this target's own entry points |

`precedents-agents.md` is over 500 lines, so split lane `D` in two at a section
boundary, each half owning an explicit id range. Six lanes by default.

With a single library in `$ARGUMENTS`, run that lane only and say in the report
which lanes were not run. No sub-agent tool: serial fallback in `sweep.md`, same
lanes, same order.

## Every lane is read-only

No writes into the clone, no installs, no build commands, no network, no exploit
tests. Reading the clone and running its existing suite read-only is all.

## One verdict per id, with its burden of proof

- **confirmed** — an exploit test passes. Record the test path. **No lane may
  return this.** Lanes do not write tests, and nothing else confirms a finding.
  A lane's strongest verdict is `open` with a lead.
- **ruled out** — `file:line` and what that line does to stop it. A lane that
  cannot cite returns `open` instead.
- **open** — `file:line` of the reachable code, plus precisely what proof is
  missing.
- **n/a** — name the feature the target does not have.

Never leave a verdict blank. Never mark `n/a` for looking EVM-only — translate
through the mapping table at the end of the relevant `references/chains/` file
first, and if the precedent has no row there, say so rather than skipping it.
Cross-reference stubs are judged on the entry they point at.

## Merge

1. **Count.** The rows must tile 142 ids: nothing missing, nothing duplicated,
   nothing outside its lane's range.
2. **Audit the citations.** Check every cited `file:line` exists. Re-read the
   line itself for every `ruled out` on a money, authorisation or signature path,
   plus one in five of the rest at random. A citation that does not say what the
   row claims flips the row to `open` and sends that lane back once.
3. **Dedup.** Group leads by (file, function, root cause). One hypothesis per
   group, carrying all its precedent ids — one test later confirms them all.
4. **Rank** by (likely payout × likelihood) against the programme's own severity
   table, lane `C`'s hypotheses in the same list.

## This is pass 1

The precedent sweep owns the 142-row coverage table. Pass 2 walks the target's
own entry points and pass 3 walks the assets at risk; both run **blind** of
this one, return leads rather than precedent rows, and can send a `ruled out`
back here by showing its citation does not cover the path. A lead two passes
found independently is corroborated and is attacked first. Whether to run them
is in `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/multi-pass.md` — one pass
for a first look, two for a programme that pays, three for a contest with a
large pot.

On a contest deadline, stop sweeping at deadline minus one day and write up.
