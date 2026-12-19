---
description: Steps 1-2 — set up the workspace, build the target, map its attack surface and write the threat model.
argument-hint: [repo url or path]
---

Recon for: **$ARGUMENTS**

Follow steps 1 and 2 of `${CLAUDE_PLUGIN_ROOT}/skills/iranti/SKILL.md`.

1. Clone at the exact commit into a dated hunt workspace, outside any of your
   own product repos. Build it and run the target's own tests first — a hunt on
   code that does not build proves nothing. Run `python ${CLAUDE_PLUGIN_ROOT}/skills/iranti/tools/check_version.py`
   while you are there: silent if this copy of Iranti is current, one line if a
   newer release exists. It asks about Iranti's own repo only, sends nothing
   about the target, and exits 0 whatever happens.
2. Read the README, docs, previous audit reports and the known-issues list. A
   bug already in a published audit pays nothing.
3. Map every externally reachable entry point: caller, state changed, money
   moved, signature or time checks, external calls or messages.
4. List the assets at risk: tokens, native coin, ownership and roles, signer
   sets, limits, nonces, allowances, oracle prices, names, fee addresses.
5. Read the matching `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/chains/` file
   for every chain the target ships to. Chain semantics beat habits from another
   chain, every time.
6. Write a one-paragraph threat model: who are the attackers — outsider, user,
   malicious token, keeper, admin, front-runner, sequencer — and what does each
   want?

Safety: never run the target's scripts, install hooks or Makefile targets beyond
the build and test commands. Read `package.json`, `Makefile` and `Cargo.toml`
build scripts before any install command.
