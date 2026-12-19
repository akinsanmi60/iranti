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

On any other agent — Cursor, Codex, OpenCode and 75 more:

```
npx skills add akinsanmi60/iranti
```

[Install](INSTALL.md) · [Usage](USAGE.md) · [All 142 precedents](docs/precedents.md) · [Every check it runs](docs/checks.md) · [Architecture](docs/architecture.md) · [Security posture](SECURITY.md)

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

You can check the first claim without installing anything:
[**docs/precedents.md**](docs/precedents.md) lists all 142 with their sources, and
`tests/verify_citations.py` resolves every one of those links weekly in CI.

## Scope

### What Iranti is for

| | |
|---|---|
| **Bug bounty hunting** | Immunefi, HackenProof, Cantina — in-scope assets only, local forks only |
| **Audit contests** | Sherlock, Cantina, inside the window (Code4rena closed May 2026) |
| **Reviewing your own contracts** | Any repo you own, including pre-deployment |
| **Private disclosure** | Public repos with no programme — learning, or a report to the project's security contact |
| **Languages** | Solidity, Vyper, Rust/Anchor, FunC, Tact |
| **Chains** | EVM and L2s, TRON/TVM, Solana/SVM, TON |

### Out of scope — by design, not by omission

| | |
|---|---|
| **Off-chain infrastructure** | The project's web app, API, RPC, CI/CD, DNS, cloud, admin panels. Different surface, different tool |
| **Key management and opsec** | How signers hold keys, whether a deployer key leaked. Iranti reasons about what an admin key *can do on-chain* — a code question — not how it is stored |
| **Formal verification** | It writes exploit tests and runs a standing fuzz suite. Neither proves a bug absent: a property that held is recorded as a campaign that did not break it, never as a `ruled out` |
| **Economic and MEV modelling** | Oracle profitability, incentive design, liquidation cascades, validator ordering. Entry points and approval paths are covered; market simulation is not |
| **Automated scanning** | No automated analysis at all. It is a method and a reference library that makes an agent hunt systematically. It does not run itself |
| **Submission and triage** | No account automation, no platform APIs, no duplicate farming. You hold the account, you submit |

If you need the right-hand column, Iranti will not help you in those phases — and we
would rather say so here than have you find out mid-contest. The full posture, including
every refusal the method enforces, is in [SECURITY.md](SECURITY.md).

## Commands

Run the whole method, or any step on its own.

| Command | Step | What it does |
|---|---|---|
| `/iranti:hunt <target>` | all | The full workflow, end to end |
| `/iranti:scope <programme>` | 0 | Reads the rules, fills the engagement card. Refuses to guess scope |
| `/iranti:recon [target]` | 1–2 | Clones, builds, maps the attack surface, writes the threat model |
| `/iranti:sweep [W\|U\|P\|D]` | 3 | Puts all 142 precedents to the target, one explicit verdict each |
| `/iranti:report [workspace]` | 6 | Writes `REPORT.md`, `report.json` and the local `report.html` |

Slash commands are a Claude Code plugin feature. On a copy install, ask in plain English
instead — the skill loads from its description. See [USAGE.md](USAGE.md) for a worked hunt.

## See the output first

Open [`examples/report.html`](examples/report.html) to see what a finished hunt
produces: the finding with its passing test, the open leads with what proof is
missing, the ruled-out items each with the line that stops them, and the
precedent coverage table. Sample data, clearly badged.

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

## Documentation

| Doc | Contents |
|---|---|
| [README.md](README.md) | This file — what it is, scope, commands, coverage |
| [INSTALL.md](INSTALL.md) | Plugin install, `npx skills add`, copy install for other agents, requirements, how to verify the clone |
| [USAGE.md](USAGE.md) | A worked hunt from scope to submission · which command when · picking a target |
| [docs/precedents.md](docs/precedents.md) | **All 142 precedents with their sources** — readable without installing anything |
| [docs/checks.md](docs/checks.md) | **Every question Iranti puts to a target** — the attack classes, then all 132 Target checks. Search it for what your target does: `session key`, `CREATE2`, `permit`, `guardian`, `paymaster` |
| [docs/index.html](docs/index.html) | The same data with a search box and filters. Self-contained — open it from a clone, no server and no network |
| [docs/architecture.md](docs/architecture.md) | Step-to-file map · precedent entry format · the verdict model · report pipeline · design decisions |
| [SECURITY.md](SECURITY.md) | Authorised-use posture · every refusal the method enforces · out of scope · reporting a problem |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to send a precedent · the generated files you must not edit · the checks to run before pushing |
| [CHANGELOG.md](CHANGELOG.md) | What changed, and what was corrected |
| [LICENSE](LICENSE) · [NOTICE.md](NOTICE.md) | Apache-2.0 terms · attribution and Strix notice |

## Repository map

| Path | What it is |
|---|---|
| `skills/iranti/SKILL.md` | The method: engagement card → recon → hypotheses → exploit → grade → report |
| `references/attack-classes.md` | The taxonomy — one hypothesis per entry point per class |
| `references/sweep.md` | The parallel sweep — lanes, the return schema, the citation audit, the merge |
| `references/ledger.md` | The cross-run ledger — what an earlier hunt still settles, and what expires |
| `references/not-a-finding.md` | The submission gate — what Immunefi, Sherlock and Code4rena refuse, and the admin rule |
| `references/proof-gates.md` | The four gates — attack, reachability, trigger, impact — and which one an open lead is stuck at |
| `references/multi-pass.md` | Three blind passes — precedents, entry points, assets — and what corroboration between them means |
| `references/fuzzing.md` | The standing fuzz suite — eight property shapes, why a green campaign is not a `ruled out`, and how a suite is proved able to fail |
| `references/output-discipline.md` | What goes in the reply and what stays in the file — and the caveats brevity never deletes |
| `references/rules-of-engagement.md` | Legal rules, payout rules, and a scam filter for sourcing targets |
| `references/precedents-wallets.md` | **W-01..W-35** passkeys, WebAuthn, P-256, RSA verifiers, signature classics |
| `references/precedents-upgrades.md` | **U-01..U-32** initialisation, access control, proxies, factories, admin keys |
| `references/precedents-payments.md` | **P-01..P-40** tokens, fees, accounting, name registries |
| `references/precedents-agents.md` | **D-01..D-35** session keys, spending limits, allowances, DoS, AI-agent incidents |
| `references/chains/` | Per-chain semantics: `evm.md`, `tron.md`, `solana.md`, `ton.md` |
| `report/template.html` | The local report page. Opened from disk, never published |
| `examples/` | A rendered example report — see the output before installing |
| `commands/` | Slash commands for the whole method or any single step |
| `scripts/` | Copy-install for agents without a plugin system — Claude Code, OpenCode, Codex CLI, Hermes, or any Agent Skills directory |
| `web/` | The website — Next.js + Fumadocs, live at [iranti-rose.vercel.app](https://iranti-rose.vercel.app). Builds from the generated data, never from hand-copied text |
| `VERSION` | The one place this copy's version is written; `plugin.json` and the CHANGELOG are checked against it |
| `tools/build_catalog.py` | Regenerates the catalogue pages, the site data and the site's docs from the libraries |
| `skills/iranti/tools/check_version.py` | Says when this copy is behind the latest release. Asks about this repo only, sends nothing about the target, never fails a hunt |
| `skills/iranti/tools/fuzz_suite.py` | Scaffolds the standing fuzz suite, records what proved each property alive, and refuses a campaign that could not have found anything |
| `tests/validate.py` | Structural checks: all 142 ids, manifests, commands, links, catalogue, version, the fuzz catalogue |
| `tests/test_version.py` | That the self-update check cannot break a hunt — network stubbed |
| `tests/test_fuzz_suite.py` | That the fuzz tool refuses a decorative campaign — one injected decoration per case |
| `tests/verify_citations.py` | Resolves every cited source, so link rot is caught early |

## Rules it will not break

- Never deploy, broadcast, sign or transact on any live network
- Never test against a live deployment — fork locally
- Never disclose a finding outside the programme's channel
- Never submit on your behalf — you submit
- Never copy a public PoC into a test — it writes its own

## Licence

**Apache License 2.0. Open source, free to use, including commercially.**

Install it, use it to hunt paid bounties, keep everything you earn, fork it, modify it,
ship it inside your own tools. If you redistribute it, keep [NOTICE.md](NOTICE.md) with it
and say what you changed. "Iranti" is a name, not a licensed trademark.
See [LICENSE](LICENSE).

The workflow shape is adapted from [Strix](https://github.com/usestrix/strix) (Apache-2.0)
— see [NOTICE.md](NOTICE.md). No Strix code is included. Everything else is original work.

---

<div align="center">

Copyright © 2026 [@AkinAkinsanmi](https://x.com/AkinAkinsanmi)

</div>
