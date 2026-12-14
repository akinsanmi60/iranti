<div align="center">

<img src="assets/social-preview.png" alt="A timeline of real smart-contract incidents from 2017 to 2026, each dot sized by its loss, with arcs joining the ones that share a root cause: Parity to Nomad (uninitialised implementation), Ronin to UPCX (key or delegation left live), Transit to LI.FI (router holds the approvals). Headline: the same root causes, for a decade." width="100%">

# Iranti

**ìrántí** · Yoruba: *memory*

### The security skill for AI coding agents.

**Your agent has never seen a hack. Iranti remembers 142.**

`EVM` · `TRON` · `Solana` · `TON`

```
/plugin marketplace add akinsanmi60/iranti
/plugin install iranti@iranti-skills
```

Built by [@AkinAkinsanmi](https://x.com/AkinAkinsanmi)

</div>

---

## Why it exists

Most agents hunt for bugs by pattern-matching against a vague memory of "common
vulnerabilities", then reporting whatever looks suspicious. That produces noise, and
noise gets accounts banned from bounty platforms.

Iranti does three things differently:

1. **It remembers 142 specific real incidents.** Each one carries a cited source, a
   reconstructed attack, and a generalised vulnerable pattern. Every precedent gets an
   explicit verdict — confirmed, ruled out, open, or n/a. Nothing is skipped silently.
2. **It refuses to call anything a finding without a passing exploit test.** "This looks
   odd" is not a finding. The test must show the attack succeeding and assert the damage.
3. **It reads the rules before it reads the code.** Scope, payout table, known issues and
   disclosure terms are filled in first — because an out-of-scope finding pays nothing,
   and a live test voids the bounty entirely.

## Commands

Run the whole method, or any step on its own.

| Command | Step | What it does |
|---|---|---|
| `/iranti:hunt <target>` | all | The full workflow, end to end |
| `/iranti:scope <programme>` | 0 | Reads the rules, fills the engagement card. Refuses to guess scope |
| `/iranti:recon [target]` | 1–2 | Clones, builds, maps the attack surface, writes the threat model |
| `/iranti:sweep [W\|U\|P\|D]` | 3 | Puts all 142 precedents to the target, one explicit verdict each |
| `/iranti:report [workspace]` | 6 | Writes `REPORT.md`, `report.json` and the local `report.html` |

## See the output first

Open [`examples/report.html`](examples/report.html) to see what a finished hunt
produces: the finding with its passing test, the open leads with what proof is
missing, the ruled-out items each with the line that stops them, and the
precedent coverage table. Sample data, clearly badged.

## What's inside

| Path | What it is |
|---|---|
| `skills/iranti/SKILL.md` | The method: engagement card → recon → hypotheses → exploit → grade → report |
| `references/attack-classes.md` | The taxonomy — one hypothesis per entry point per class |
| `references/rules-of-engagement.md` | Legal rules, payout rules, and a scam filter for sourcing targets |
| `references/precedents-wallets.md` | **W-01..W-35** passkeys, WebAuthn, P-256, RSA verifiers, signature classics |
| `references/precedents-upgrades.md` | **U-01..U-32** initialisation, access control, proxies, factories, admin keys |
| `references/precedents-payments.md` | **P-01..P-40** tokens, fees, accounting, name registries |
| `references/precedents-agents.md` | **D-01..D-35** session keys, spending limits, allowances, DoS, AI-agent incidents |
| `references/chains/` | Per-chain semantics: `evm.md`, `tron.md`, `solana.md`, `ton.md` |
| `report/template.html` | The local report page. Opened from disk, never published |
| `examples/` | A rendered example report — see the output before installing |
| `commands/` | Slash commands for the whole method or any single step |
| `tests/validate.py` | 67 structural checks: all 142 ids, manifests, commands, links |
| `tests/verify_citations.py` | Resolves every cited source, so link rot is caught early |

## Where it is deepest

Smart accounts and wallet infrastructure. Most public vulnerability lists are DeFi-heavy —
reentrancy, oracles, vaults. Iranti is wallet-heavy:

- **ERC-4337** — validation side effects, paymaster draining, prefund griefing
- **Passkey / WebAuthn / P-256** — non-canonical public keys, precompile empty-return
  ambiguity, high-s malleability, `clientDataJSON` parsing tricks
- **Session keys and spending limits** — caps checked per-transaction instead of
  cumulatively, rolling-window edges, revokes that leave allowances live
- **Social recovery** — guardians that can move funds, cancels that do not cancel
- **Factories** — counterfactual address takeover, salts that omit control parameters

## Chain coverage

| Chain family | Test tool | Reference | Depth |
|---|---|---|---|
| EVM | Foundry | `chains/evm.md` | The precedent library is native to this |
| TRON / TVM | Foundry | `chains/tron.md` | Verified on-chain, Nov 2026 |
| Solana / SVM | `cargo` / `anchor` | `chains/solana.md` | Attack-class taxonomy, not individually sourced |
| TON | target's sandbox | `chains/ton.md` | Taxonomy, least verified — confirm before relying on it |

Precedent entries are written in EVM terms. Each chain file ends with a **mapping table**
that translates them. Iranti is instructed never to mark a precedent "n/a" for looking
EVM-only without translating it first.

## Honest scope

Iranti is a **method and a reference library**, not a scanner. It does not run itself, it
does not find bugs for you, and it performs no automated analysis. What it does is make an
agent hunt systematically instead of impressionistically, and refuse to let unproven
findings through. The judgement is still yours.

## Rules it will not break

- Never deploy, broadcast, sign or transact on any live network
- Never test against a live deployment — fork locally
- Never disclose a finding outside the programme's channel
- Never submit on your behalf — you submit
- Never copy a public PoC into a test — it writes its own

## Licence

**Source-available. Free to use, including commercially. Not open source.**

Install it, use it to hunt paid bounties, keep everything you earn, modify your own copy.
You may not redistribute it, sell it, repackage it, or use it as AI training data.
See [LICENSE](LICENSE).

The workflow shape is adapted from [Strix](https://github.com/usestrix/strix) (Apache-2.0)
— see [NOTICE.md](NOTICE.md). No Strix code is included. Everything else is original work.

---

<div align="center">

Copyright © 2026 [@AkinAkinsanmi](https://x.com/AkinAkinsanmi)

</div>
