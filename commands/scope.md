---
description: Step 0 — read the rules of engagement and fill in the engagement card before any code is read.
argument-hint: <programme url or "own code">
---

Establish scope for: **$ARGUMENTS**

Read `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/rules-of-engagement.md` in
full, then fill in the engagement card:

| Field | Value |
|---|---|
| Target | repo URL + exact commit |
| Chain(s) | which chains it ships to, and which `references/chains/` file applies |
| Programme | bounty/contest link, or "own code", or "open source, no programme" |
| In scope | contracts/files the programme pays for, copied from the programme page |
| Out of scope | listed exclusions and known issues |
| Payout table | severities and amounts, as published |
| Submission rules | where, format, PoC requirements, KYC, disclosure rules |
| Deadline | contest end date, if any |

Apply the scam filter in that file before trusting any programme link: official
platforms only, never connect a wallet, never pay to submit.

**Stop and ask** if the programme page cannot be read. Never guess scope. If
there is no programme, say so plainly — the hunt is then learning or private
disclosure only, and nobody may be asked for money.

Output the completed card. Do not start reading the target's code in this step.
