---
name: iranti
description: Use when asked to hunt for bugs in a smart-contract codebase on any supported chain (EVM, TRON, Solana or TON) — your own code, an open-source repo, a bug bounty programme on Immunefi / HackenProof / Cantina, or an audit contest on Sherlock / Cantina — or when someone says "/iranti", "go hunting", "find bugs in X". Proves every finding with a local exploit test, checks 142 real-world precedents, and writes a report page opened locally in the browser (never published). Never touches a live network.
---

# Iranti

Copyright 2026 @AkinAkinsanmi. Licensed under the Apache License, Version 2.0 — see LICENSE and NOTICE.md.

A standalone bug-hunting method for smart contracts. It works on any repo, on any
supported chain. It finds bugs by attacking the code the way a real attacker would,
and it counts a bug only when a test proves it.

Method adapted from Strix (Apache-2.0, see `NOTICE.md`): recon, one hypothesis per
attack class, an exploit attempt, a reproducible proof. **No third-party skills,
plugins or scanners are installed.** Reading other projects' text is fine.

Every path below — `references/…`, `report/…`, `tools/…` — is relative to **this
skill's own directory**, the folder holding this `SKILL.md`, never the target's
working directory. Everything the method runs ships inside that folder, so the
skill works whether it arrived by plugin, by `npx skills add`, or by copying the
directory.

## Chains and toolchains

| Chain family | Languages | Test tool | Chain reference |
|---|---|---|---|
| EVM (Ethereum, L2s, sidechains) | Solidity, Vyper | Foundry | `references/chains/evm.md` |
| TRON / TVM | Solidity | Foundry (TVM differences applied by hand) | `references/chains/tron.md` |
| Solana / SVM | Rust, Anchor | `cargo test` / `anchor test` / LiteSVM | `references/chains/solana.md` |
| TON | FunC, Tact | the target's own sandbox harness | `references/chains/ton.md` |

The precedent libraries are written in EVM terms. Each chain file ends with a
mapping table that translates the precedent classes into that chain's equivalents.
**Never mark a precedent "n/a" because it looks EVM-only — translate it first.**

## Step 0: rules of engagement (always first, never skip)

Read `references/rules-of-engagement.md` and fill in the **engagement card** before touching code:

| Field | Value |
|---|---|
| Target | repo URL + exact commit |
| Chain(s) | which chains it is deployed to, and which chain file(s) apply |
| Programme | bounty/contest link, or "own code", or "open source, no programme" |
| In scope | contracts/files the programme pays for (copy from the programme page) |
| Out of scope | listed exclusions and known issues |
| Payout table | severities and amounts, as published |
| Submission rules | where, format, PoC requirements, KYC, disclosure rules |
| Deadline | contest end date, if any |

- If the programme page cannot be read, stop and ask for it. Never guess scope.
- If there is no programme, the hunt is learning or private disclosure only. Never ask a project for money it did not offer.
- A target you do not own is never deployed to, called, or transacted with. Local tests and read-only forks only.

## Step 1: set up the workspace

- Work in a dedicated hunt folder, `<hunts-root>/<target>-<YYYY-MM-DD>/`, never inside one of your own product repos (unless the target **is** that repo, in which case use a detached git worktree in a scratch directory).
- `git clone` the target at the exact commit. Build it and run the target's own tests first: a hunt on code that doesn't build proves nothing.
- If an EVM target is Hardhat-only, add a minimal `foundry.toml` beside it, or a Foundry project that imports its sources. Never change the target's source.
- Put every exploit test in an `iranti/` directory inside the clone's test tree.
- Forks of live state are allowed for read-only state (EVM: `vm.createSelectFork(rpc, block)`). Pin the block or slot. Use a public RPC; never paste an API key into a test file.
- Untrusted repo: never run its scripts, install hooks or Makefile targets beyond the build and test commands. Read `package.json` scripts, `Makefile` and `Cargo.toml` build scripts before any install command.
- **Check for priors.** `python tools/ledger.py prior --repo <clone> --to-commit <sha>` prints what an earlier hunt on this target settled and which of it survives the diff. No ledger means a first hunt: it says so and the sweep runs in full. Read `references/ledger.md` before trusting a carried verdict.
- **Check this copy is current.** `python tools/check_version.py` prints nothing when it is, and one line naming the newer release when it is not. The precedent libraries are what rots: a target check written against an older dependency keeps being asked. It asks GitHub about Iranti's own repo and nothing else, sends nothing about the target, caches for a day, and exits 0 whatever happens — a version check never stops a hunt. Offline or air-gapped, `--offline` checks only that this copy's own version files agree.

## Step 2: recon

1. Read the README, docs, previous audit reports and known-issues list in the repo or programme page. A bug already in a published audit or known-issues list pays nothing.
2. Map every externally reachable entry point: caller, state changed, money moved, signature or time checks, external calls or messages.
3. List the assets at risk: tokens, native coin, ownership/roles, signer sets, limits, nonces, allowances, oracle prices, names, fee addresses.
4. **Note the chain(s) and read the matching file(s) in `references/chains/`.** Chain semantics beat habits from another chain, every time.
5. Write a one-paragraph threat model: who are the attackers (outsider, user, malicious token, keeper, admin, front-runner, sequencer) and what does each want?
6. Save all of the above as `sweep/brief.md` in the workspace — the engagement card, clone path, chain, entry points, assets, threat model, known issues and the build/test commands that work. Step 3's lanes read that one file instead of reconstructing the target each. Shape in `references/sweep.md`.

## Step 3: hypotheses

- For each class in `references/attack-classes.md` that the code touches, write one hypothesis per entry point: "an attacker can X by Y".
- Add the chain-specific classes from the relevant `references/chains/` file.
- **Precedents (every run):** go through every entry in the four `references/precedents-*.md` files (142 IDs: W-01..W-35, U-01..U-32, P-01..P-40, D-01..D-35). Each entry ends with a **Target check** — apply that question to this target, translated through the chain mapping table where needed.
- Each precedent gets exactly one verdict: **confirmed** (exploit test passes), **ruled out** (the line or test that stops it), **open** (what proof is missing, and the gate it is stuck at), or **n/a** (the feature it needs doesn't exist, named).
- **Every `open` names its gate.** The four gates in `references/proof-gates.md` — attack, reachability, trigger, impact — are ordered cheapest first, and a lead records the first one it did not pass. A lead that fails gate 1 (no actor, no sequence, just something that looked odd) is **not** `open`: `open` means unproven, not unformed. Never claim a later gate over an unproven earlier one.
- **Run it in parallel.** Read `references/sweep.md` and fan the sweep out into one lane per library (`W`, `U`, `P`, `D`) plus one for the attack classes, each reading the recon pack written once in step 2 and any priors from step 1. A carried prior is a row the lane need not re-derive, never one it must keep: a lane that disagrees re-derives and says so. No lane may return **confirmed** — the strongest verdict a lane can reach is **open** with a lead, because only a passing test confirms anything. Then merge: check the rows tile 142 ids, re-read the cited line for every `ruled out` on a money, authorisation or signature path, and group the leads into one hypothesis per (file, function, root cause). With no sub-agent tool, the same file's serial fallback applies.
- **More than one pass, organised differently.** The precedent sweep is pass 1 and owns the 142-row coverage table. Pass 2 walks the target's own entry points, pass 3 walks the assets at risk; both return leads, not precedent rows, and a lead from either that contradicts a pass-1 `ruled out` sends that precedent back. Passes run **blind** of each other — a pass shown an earlier pass's verdicts agrees with itself, and that echo is worse than no second pass. Merge by (file, function, root cause): a lead reached independently by two or three passes is corroborated, and is attacked before single-pass leads. How many passes to run, and when to stop, in `references/multi-pass.md`.
- **Start the standing fuzz suite now, before the first exploit test.** Read `references/fuzzing.md`. Every pass above is question-shaped; a fuzzer asks nothing and searches instead, which is the only way to reach a bug that is eleven legal calls in an order nobody wrote. It costs wall-clock rather than context, so it runs while step 4 does and is read in step 5 — started at write-up time it is a campaign that does not finish. `python tools/fuzz_suite.py scaffold --clone <clone> --workspace <workspace>` writes the properties, the handler and the Foundry entry into the clone's `iranti/` tree, and lists what the target already fuzzes. Then write the properties: **every emitted body asserts false until you do**, so an unfinished suite is red rather than quietly green.
- Rank hypotheses by (likely payout × likelihood) and attack the top ones first; inside a band, by corroboration, then gate descending. Rank down anything on the `references/not-a-finding.md` list that hits no flip — it cannot pay, so it is attacked last. **It is still asked**: the list decides where an answer goes, never whether the question is put. In a contest with a deadline, stop the precedent sweep at the deadline minus one day and write up.

## Step 4: exploit

- Write one test per hypothesis in the clone's `iranti/` test directory. Name it `test_<Severity>_<ShortName>`.
- The test shows the attack **succeeding** on the current code and asserts the damage (balance stolen, funds locked, invariant broken). Log the amounts.
- Use fuzzing where inputs are large (Foundry: `--fuzz-runs 10000`+; Rust: `proptest`). That is fuzzing **one hypothesis**, and it is not the standing suite from step 3 — the suite searches for a hypothesis nobody wrote, this searches the inputs of one you already have.
- A counterexample from the standing suite is a **lead, not a finding**: it gives you an actor and a sequence for free, nothing at gate 4, and it arranged the state with whatever powers the handler granted. Re-write it by hand as a single linear test — the fuzzer's forty calls are usually three that matter — and only that hand-written test can confirm anything.
- Drive each attempt up the gates in `references/proof-gates.md`: trace the path from an external entry point (gate 2), arrange the state the bug needs and name who controls each precondition (gate 3), then measure the damage in numbers rather than adjectives (gate 4). Where you stop is the lead's gate.
- A test that only shows "this looks odd" is not a finding. Keep going, or mark it open at the gate you reached.

## Step 5: confirm and grade

- Re-run each confirmed test on a clean build (EVM: `forge clean && forge test --match-path '**/iranti/**'`; Solana: `cargo clean && cargo test`).
- Grade with the **programme's** severity table, not your own. Without one, use Immunefi's v2.3 classification (Critical: direct theft or permanent freezing of funds; High: theft of unclaimed yield, temporary freezing; Medium: griefing, contract fails to deliver promised returns; Low: everything else).
- Check scope and known issues again. Out-of-scope or known = drop it from the submission list (keep it in the report as "not submittable").
- **Run the submission gate in `references/not-a-finding.md`** — what the platforms refuse, and the admin rule. Four questions: in scope and not known; a passing test that asserts the damage; if an admin is anywhere in the trace, would an honest admin following the documented procedure still produce it; and is it off the list or does it hit a named flip. A no at any step keeps the finding in the report and out of `submissions/`.
- **"A malicious admin can do X" is not a finding** — every published policy assumes assigned roles behave. It becomes one only through a named amplifier: a non-admin reaches the path, the role can be acquired, the admin exceeds the published trust model, the admin is a contract a user can steer, the harm outlives the admin, or an admin action amplifies a bug that was already user-reachable.
- **Collect the fuzz campaign.** Prove each property alive with a mutation that it must catch — delete a debit, drop a cap check — and record it (`python tools/fuzz_suite.py calibrate <workspace>/fuzz.json --property <name> --mutation "..." --failed`). A property no mutation can break is decorative. Then `python tools/fuzz_suite.py check <workspace>/fuzz.json`: unlike the version check, **this one is meant to fail**, and it refuses an uncalibrated property, a campaign where nothing landed or most calls reverted, or a broken property with no gate. A property that held is **never** a `ruled out` — that verdict is a claim about a specific line, and a green campaign is not one.
- Be honest about preconditions. A finding that fails the gate is still written up, marked not submittable, with the reason — a wrongly-kept finding costs a paragraph, a wrongly-dropped one costs the bug.

## Step 6: report (markdown + local page)

1. Write `REPORT.md` in the workspace root:
   - heading `Bug hunt — <target> — <commit> — <date>`;
   - the engagement card;
   - **findings** (severity, title, file:line, root cause, attack steps, impact in money or control, PoC test path, suggested fix, submittable yes/no);
   - **ruled out** (each with its reason), **open** (each with its gate and what would close it);
   - **precedent coverage** table, one row per ID, 142 rows (count them). Say how many passes ran, and if any verdict was carried from an earlier run, how many and from which commit.
   - **the standing fuzz suite**, if one ran: paste the section `fuzz_suite.py check` prints, so the counts in the report are the counts in the record. The campaign belongs in `REPORT.md` and `fuzz.json`, deliberately not on the report page — a campaign that held is not a finding, and on a findings page it would be the one thing that looks like progress while being an absence of evidence.
2. Save this hunt's data as `report.json` in the workspace root (shape documented in `report/template.html`, `"example": false`). It is the permanent record. Then render the page: `python tools/render_report.py <workspace>/report.json`. It copies `report/template.html` and replaces **only** the JSON inside `<script type="application/json" id="report-data">`, writing every `<` as `&lt;` so code in a finding cannot close the script tag. Never put secrets, emails or personal details in it.
3. **Local view only: never publish the report as an Artifact or upload it anywhere.** Open it from disk: `start "" "<workspace>\report.html"` (PowerShell: `Start-Process "<path>"`). Give the full path. Re-hunts of the same target overwrite the same file.
4. For each finding that passed step 5's gate, write `submissions/<ID>.md` in the programme's format (title, severity, description, impact, PoC steps, the full test file inline, fix). One vulnerability per file, and nothing that leaves a required section to an external link. Every other finding stays in `REPORT.md` with `"submittable": false` and the gate's reason in its note. **You submit, never the agent.**
5. Record the run: `python tools/ledger.py add <workspace>/report.json`. Append-only, kept at the hunts root outside every clone, never committed and never published — it names undisclosed bugs by location. Each precedent row's `evidence` (`file:line`) is what lets a later hunt carry it; a row without one never carries. See `references/ledger.md`.

## Step 7: hand back

Read `references/output-discipline.md`. In plain words, under about twenty
lines: what was hunted, how many findings by severity, each submittable one in a
single line, any critical or high that is **not** submittable with the reason,
coverage as one number with its verdict split, the full local path of
`report.html`, and one next action.

**The 142-row coverage table never goes in the reply** — it is a number here and
a table in the file. Nor do attack steps, fixes, test source or submission text:
give the path. Never claim or estimate a payout; programmes decide.

Brevity never deletes a caveat. An incomplete sweep, verdicts carried from an
earlier hunt, how many passes ran, a target that did not build clean, a fuzz
campaign still running or never calibrated, anything that could not be read —
each gets its line even when nothing else does. And the
verdict in the reply is the verdict in `report.json`, in the same words.

## Never

- Deploy, broadcast, sign or send on any network, or call a live contract with a state-changing transaction.
- Test against a programme's live deployment, even "harmlessly". Fork locally instead.
- Disclose a finding publicly, or to anyone except through the programme's channel.
- Submit on someone else's behalf, or use their accounts.
- Copy a public PoC into a test; write your own (the precedent PoCs show the shape only).
- Install third-party tools beyond the chain's standard toolchain and the target's own pinned dependencies.
