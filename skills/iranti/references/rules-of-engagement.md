# Rules of engagement

Read before every hunt. These rules protect the owner legally and keep payouts valid.

## Where hunting is allowed

| Venue | What it is | Rule that matters most |
|---|---|---|
| Bug bounty (Immunefi, HackenProof, Cantina bounties) | A project invites reports on its live code and pays by severity | Only in-scope assets; PoC on a local fork; never touch mainnet or the live testnet deployment |
| Audit contest (Code4rena, Sherlock, Cantina) | Fixed window, fixed code, prize pool split by findings | Submit before the deadline; duplicates share the reward; don't discuss findings before results are public |
| Own code | Your own repos | Use a detached worktree; the repo's own security rules and CLAUDE.md still apply there |
| Open source, no programme | Public repos without a bounty | Learning, or private disclosure to the project's security contact. Never ask for payment |

## Never

- **Live attacks.** Running an exploit against a deployed contract, even with own funds or "to prove it", is illegal and voids every bounty.
- **Extortion.** Asking a project for money for a bug when it has no programme, or threatening disclosure.
- **Early disclosure.** Talking publicly (X, Discord, forums, TBL thread) about a bug before the programme allows it.
- **Out-of-scope reporting** as if it were in scope.
- **Duplicate farming:** re-submitting known issues, previous audit findings or the programme's known-issues list.
- **AI slop.** Every submission has a passing PoC test and was read by the owner before it goes. Platforms ban accounts for low-quality reports, and some now require bonds (e.g. Safe's 1337 SAFE bond).

## Scam filter (sourcing targets)

A real programme pays you; a fake one takes from you. Before trusting any target:

- **Official platforms only.** Reach programmes by typing the platform in yourself — `immunefi.com`, `audits.sherlock.xyz`, `cantina.xyz`, `code4rena.com` (closed May 2026), or the project's own `/security` / `docs` page. Never a link from a tweet, DM, Telegram, Discord, or a shortened/forwarded URL. A viral list (e.g. an X post of "8 live bounties") is a lead to re-find on the official platform, never a destination to click.
- **Never connect a wallet or sign anything on a bounty site.** Reading scope needs no wallet. A "connect wallet to verify / claim / register" prompt on a bounty page is an attack. Submitting a report is done by email or the platform's own form, never by a signature.
- **No pay-to-submit, ever.** A legitimate programme never charges an upfront fee to submit, "unlock", "verify", or "prioritise" a report. Sites like `vigilbounties.com` or any unproven aggregator asking for money are red flags — walk away. (A refundable submission *bond* posted **with** a report on a known platform, e.g. Safe's SAFE bond or a Sherlock stake, is different and only on the official site.)
- **Verify the programme is the project's own.** Cross-check the bounty from the project's official site or verified social, not the other way round. A real payout range, named scope assets, and a named platform are the minimum; vague "up to $X million" with no scope is a lure.
- **Keep the owner's details private.** Never enter the owner's email, name, or wallet into an unknown site to "register"; use only the official platform account.

## Before submitting (owner does this)

1. Read the programme's terms in full (KYC, eligibility, country restrictions, payout token).
2. Confirm the commit/deployment in scope matches the one hunted.
3. Run the PoC once more on a clean clone.
4. Submit only through the programme's channel. Keep a copy of the report and the timestamp.

## Choosing targets

This library's depth is in smart accounts and wallet infrastructure: 142 wallet
and payment incidents, with the strongest coverage of ERC-4337, wallet modules,
session keys, passkey/P-256 and WebAuthn verifiers, social recovery and spending
limits. Best expected value is therefore smart accounts, wallet modules,
signature handling, and projects on the less-hunted chains in `references/chains/`.

Avoid huge DeFi codebases in early hunts: they draw the most hunters, so the
chance of being first on a finding is lowest there. Prefer a target where the
precedent library has coverage the average hunter does not.
