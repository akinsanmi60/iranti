# Security posture

Iranti is an offensive security tool. This page says what it is for, what it
refuses to do, and how to report a problem in Iranti itself.

## Authorised use only

Iranti is intended for code you own, or code you have permission to attack:

- a **bug bounty** programme's in-scope assets (Immunefi, HackenProof, Cantina)
- an **audit contest** inside its window (Sherlock, Cantina; Code4rena closed in
  May 2026)
- **your own repositories**
- a **public repo with no programme**, for learning or private disclosure only

The method puts this first, not last. Step 0 of
[`SKILL.md`](skills/iranti/SKILL.md) fills in an engagement card — target
commit, programme, in scope, out of scope, payout table, submission rules,
deadline — before any code is read, and it is instructed to **stop and ask**
rather than guess scope. [`rules-of-engagement.md`](skills/iranti/references/rules-of-engagement.md)
carries the full version, including a scam filter for sourcing targets.

## What Iranti will not do

These are enforced in the method text, in every slash command, and in the
report step.

| Refusal | Why |
|---|---|
| **No live networks.** Never deploy, broadcast, sign or send a state-changing transaction on any chain | Running an exploit against a deployed contract is illegal and voids the bounty, even with your own funds and even "to prove it" |
| **No testing against a live deployment.** Fork locally, pin the block | Same reason. A read-only fork proves the same thing with no transaction |
| **No submitting on your behalf.** Iranti writes the submission; you read it and send it | Platforms ban accounts for unreviewed AI output, and some now require a bond |
| **No public disclosure.** Nothing leaves the programme's channel — no X, Discord, forum or blog before the programme allows it | Early disclosure voids payment and can endanger live funds |
| **No extortion.** Never ask a project for money it did not offer | |
| **No copied PoCs.** Precedent entries link to public PoCs to show the shape; the exploit test is written fresh | A copied PoC proves nothing about this target |
| **No report is ever published.** `report.html` is opened from disk. It is never uploaded, never published as an artifact | A finding is the programme's to disclose, not yours |
| **No third-party installs.** Only the chain's standard toolchain and the target's own pinned dependencies | An untrusted repo's install scripts are an attack surface |
| **No running an untrusted target's scripts.** `package.json` scripts, `Makefile` targets and `Cargo.toml` build scripts are read before any install command | |

## Out of scope by design

These are deliberate boundaries, not gaps:

- **Off-chain infrastructure** — the project's web app, API, RPC provider,
  CI/CD, DNS, cloud or admin panels. Iranti reads Solidity, Vyper, Rust/Anchor,
  FunC and Tact. For web2 surface, use a web2 tool.
- **Key management and operational security** — how a multisig's signers store
  their keys, whether an admin wallet is a hardware wallet, whether a deployer
  key leaked. Iranti reasons about what an admin key *can do on-chain*, which is
  a code question; it cannot assess how it is held.
- **Formal verification.** Iranti writes exploit tests and runs a standing fuzz
  suite. Neither proves the absence of a bug, and neither should ever be read as
  doing so — a property that survived a campaign is recorded as a campaign that
  did not break it, never as a precedent ruled out.
- **Economic and MEV modelling** — oracle manipulation profitability, incentive
  design, liquidation cascades, validator-level ordering attacks. Entry points
  and approval paths are covered; market simulation is not.
- **Automated scanning.** Iranti performs no automated analysis. It is a method
  and a reference library that makes an agent hunt systematically. It does not
  run itself and it does not find bugs for you.
- **Submission and triage.** No account automation, no duplicate farming, no
  platform API integration. You hold the account; you submit.

If you need the things on this list, Iranti will not help you in those phases,
and we would rather say so here than have you find out mid-contest.

## Reporting a problem in Iranti

Two different things, two different routes.

**A wrong fact in a precedent.** Loss figures, dates, severities, root causes
and attributions are all checkable, and if one is wrong it should be fixed in
public. Open an issue with the
[precedent template](.github/ISSUE_TEMPLATE/precedent.yml) and cite the source
you are correcting it against. Every citation in
[`docs/precedents.md`](docs/precedents.md) is there so this is possible without
installing anything.

**A security problem in Iranti itself** — for instance a method step that would
cause a user to touch a live network, leak a client's scope, or put a secret
into a file that gets shared. Use GitHub's
[private vulnerability reporting](https://github.com/akinsanmi60/iranti/security/advisories/new)
on this repository rather than a public issue, or reach
[@AkinAkinsanmi](https://x.com/AkinAkinsanmi).

There is no bounty for Iranti itself.

## A note on refusals

Iranti is dual-use by nature: the same precedent that helps you defend a smart
account tells you how to attack one. An assistant running this skill may decline
part of a request, especially where the target is not clearly yours and no
engagement is stated.

The fix is to state the engagement, because it is true and because it belongs in
the session anyway: which programme, which commit, which assets are in scope,
and that the finding will be reported for remediation. `/iranti:scope` exists to
make that the first thing on the record. Do not reword authorised offensive work
to look like something else to get past a classifier — fill in the engagement
card instead, which is what Step 0 asks for.
