# Delegated spending, session keys, limits, permits/allowances, arbitrary calls, DoS/griefing, MEV, AI-agent incidents

Precedent library for attacking smart-wallet and payment contracts.
Compiled 2026-11-26. Defensive research only.

How to read this file:

- Entries D-01 to D-13 are audit findings in session-key, module and spending-limit code.
- D-14 to D-21 are real losses from approvals and arbitrary calls.
- D-22 to D-25 cover permits and allowances.
- D-26 to D-31 cover DoS, griefing, front-running and account creation.
- D-32 to D-35 are AI-agent wallet incidents.
- Every claim here is either read from a cited source, or the entry states in plain words what could not be established and why. There is no "(unverified)" shorthand to look for any more: where a source is gone, bot-walled or silent on a point, the entry says so at that point. Verification dates are recorded where a source was re-read.
- Loss figures differ between outlets. Where they do, I give the range.
- DeFiHackLabs PoC paths were checked against the repo's `past/<year>/README.md` indexes on 2026-11-26.
  - Base URL: `https://github.com/SunWeb3Sec/DeFiHackLabs/blob/main/`.

---

## A. Session keys, modules, delegation and spending limits (audit findings)

> TRON behaviour measured on-chain is recorded in `chains/tron.md` and overrides anything below that disagrees with it. That file is the authority for TVM semantics; where this one restates TVM behaviour, it has been reconciled with it as of 2026-12-14.

### D-01 Session key `maxAmount` is per-transaction, not cumulative (Biconomy ERC20SessionValidationModule)

- **Source:**
  - https://reports.zellic.io/publications/biconomy-smart-account/findings/critical-erc20sessionvalidationmodule-session-key-maxamount-parameter-is-not-stateful
  - Zellic, Biconomy Smart Account audit, 2023.
- **Severity:** Critical in one version of the report and Medium in another. Zellic lowered the likelihood because session keys are meant for trusted parties.
- **Root cause:** The ERC-20 session module checks `amount <= maxAmount` on each UserOp but never records how much has already been spent. A key holder can transfer `maxAmount` again and again until `validUntil`.
- **Attack steps:**
  1. The owner issues a session key with `maxAmount = 100 USDT` and `validUntil = +7d`.
  2. The key holder sends a 100 USDT transfer. Validation passes.
  3. The key holder repeats N times, or batches several transfers, before the expiry. The total drained is N × 100.
- **Vulnerable pattern:**
  - A limit check with no storage write. Grep for `maxAmount`, `limit`, `allowance` used in a `require`/`if` with no matching `spent +=` or `used[...] +=`.
  - Limits checked during validation but never updated during execution.
- **Target check:**
  - Is every spender or agent limit a cumulative counter that is written in the same call that moves funds?
  - Does it apply across batched calls and across both the request path and the direct-pay path?
  - Can a delegate call the pay function twice in one block and stay under a check that reads stale state?
- **PoC available:** none public (described in the report).

### D-02 Session-key ERC-20 spend limit bypassed through an execution-hook assumption (Alchemy Modular Account, ERC-6900)

- **Sources:**
  - https://certificate.quantstamp.com/full/alchemy-modular-account/2c13aab2-5d5f-4f45-a9ef-b890bdb12b97/index.html
  - https://quantstamp.com/blog/alchemy-modular-account-how-audits-can-help-shape-standards-and-catalyze-mass-adoption
- **Date / severity:** Quantstamp, 2023–24. MSCA-1 is High.
- **Root cause:**
  - MSCA-1, "Session Keys with ERC-20 Spend Limit Can Drain MSCA of Limited Tokens": the plugin assumed that pre-execution hooks always run and account for spend. Some execution paths broke that assumption, so key holders could get around token limits.
  - MSCA-2: a storage-key derivation error could make all session keys share one permission set.
  - A related issue on the blog: another plugin could install the session-key pre-exec hook as a dependency in an unrelated flow and tamper with the key's gas and spend accounting.
- **Attack steps (generalised from the findings above — a synthesis of the hook-bypass class, not a sequence quoted from the report):**
  1. The session key has an ERC-20 limit that is enforced by a hook.
  2. The holder reaches token movement through a path where the hook does not decode or count the transfer (another selector, a batch, or a hook shared by another plugin).
  3. The holder drains past the limit.
- **Vulnerable pattern:**
  - Limits enforced in hooks or modules that "should" run on every path.
  - Accounting keyed by a storage slot derived from user input. A collision means keys share counters or permissions.
  - Decoding only `transfer`, so `approve`, `transferFrom` and `increaseAllowance` are not counted.
- **Target check:**
  - List every function that can move TRX or TRC-20 out of the wallet: execute, batch, pay, request-fulfil, upgrade, module calls. Does each one pass through the same limit accounting?
  - Are per-spender limit keys hashed as `(wallet, spender, token)` with no collisions?
  - Can a delegate make the wallet `approve` or `increaseAllowance` a token? That would sidestep a "transfer amount" limit.
- **PoC available:** none.

### D-03 Session-key allowlist bypass via the `executeUserOp → execute/executeBatch` path (CVE-2025-46834, Alchemy)

- **Sources:**
  - https://nvd.nist.gov/vuln/detail/CVE-2025-46834
  - https://github.com/advisories/GHSA-84c3-j8r2-mcm8
- **Date / severity:** April 2025. Fix commit `5e6f540d249afcaeaf76ab95517d0359fde883b0`.
- **Root cause:** The allowlist module checked target and selector on direct `execute`/`executeBatch` calls. It did not unwrap the `executeUserOp` path, which then calls `execute` or `executeBatch`. Any session key could therefore skip every access-control restriction on that key.
- **Attack steps:**
  1. The session key is limited to "call contract X, selector Y".
  2. The holder submits a UserOp whose callData is `executeUserOp(...)` wrapping `execute(token, 0, transfer(attacker, all))`.
  3. The allowlist only inspects the outer selector, so the inner call is not checked and funds leave the wallet.
- **Vulnerable pattern:**
  - Permission checks that look at `msg.sig` or the first 4 bytes of the outer call only.
  - Nested wrappers (`executeUserOp`, `multicall`, `executeBatch`, `delegatecall` routers) that are not recursively decoded.
- **Target check:**
  - Does any wallet entry point accept a nested call list?
  - Do delegate permissions decode every inner call (target, selector, value, token amount) before execution?
  - Is there any wrapper selector a delegate can use that is not on a deny list?
- **PoC available:** none (advisory only).

### D-04 Policy `ValidationData` not intersected, so time windows and expiries are lost (Rhinestone Smart Sessions)

- **Source:**
  - https://cdn.cantina.xyz/reports/cantina_rhinestone_smartsessions_core_aug2024.pdf
  - Finding 3.1.1. The report covers commit a6fc609c and lists 44 issues: 7 High, 7 Medium, 12 Low.
- **Date / severity:** Cantina, August 2024. High.
- **Root cause:**
  - `PolicyLib.check()` intersected each policy's ValidationData with itself (`vd = vd.intersectValidationData(vd)`) instead of with the running aggregate.
  - `_enforcePolicies()` overwrote the userOp-policy result with the action-policy result.
  - Any `validAfter`/`validUntil` from one policy, such as a time-frame policy, could be silently dropped.
- **Attack steps:**
  1. The owner attaches a time-window policy (valid 09:00–17:00) plus a spending policy to a session.
  2. The aggregation keeps only the last policy's ValidationData.
  3. The delegate spends outside the window or after expiry.
- **Vulnerable pattern:**
  - Loops that combine several policy results where the accumulator is overwritten (`x = f(x_i)`) instead of combined (`x = combine(x, x_i)`).
  - Min/max of time bounds computed wrongly.
- **Target check:**
  - If a payment must pass several conditions (per-tx cap, period cap, expiry, recipient allowlist, pause), is each one checked independently with `require`?
  - Or are they folded into one value where a later result can mask an earlier one?
  - Fuzz: a delegate with an expired permission but a fresh period counter must fail.
- **PoC available:** none.

### D-05 Enable-mode signature can be front-run to attach policies to a different `permissionId` (Smart Sessions)

- **Source:** same Cantina PDF, finding 3.1.2. High, August 2024.
- **Root cause:** The enable signature verified the session data but not the `permissionId` it was being enabled for. A bundler or front-runner could swap the `permissionId` in the packed calldata. Permissions signed for session X would then attach to session Y, which the attacker holds with lower privilege.
- **Attack steps:**
  1. The owner signs "enable policies P for session X" and broadcasts it.
  2. The attacker copies the signature from the mempool and replaces `permissionId` with Y, the attacker's own session.
  3. Session Y gains P and spends.
- **Vulnerable pattern:**
  - An owner signature over a struct that leaves out the identifier of what is being authorised (session id, spender address, request id, wallet address, chain id).
  - Grep for `getAndVerifyDigest` or similar helpers and check that every field the action uses is in the hash.
- **Target check:**
  - Does each passkey-approved payment or limit-grant signature bind wallet address, chain id (Nile vs mainnet), spender, token, amount, recipient, request id, nonce and deadline?
  - Can a relayer or integrator change any field of the call that is not in the signed hash?
- **PoC available:** none.

### D-06 Revoking a session does not fully clear its state (Smart Sessions)

- **Source:** same Cantina PDF, High 3.1.3 and Low 3.3.10. Also High 3.1.5, "Arrays are not properly cleared due to iteration during removal". August 2024.
- **Root cause:**
  - `removeSession()` did not delete `enabledActionIds` or `$sessionValidators[permissionId][account]`.
  - The array-removal loop changed the array while iterating, so some entries survived.
  - A "revoked" delegate could keep partial rights, or regain them when the same id is re-enabled.
- **Attack steps:**
  1. The owner revokes the agent session.
  2. Stale validator and action entries remain.
  3. The agent, or whoever gets the same `permissionId` later, still validates for the leftover actions.
- **Vulnerable pattern:**
  - `delete` of a struct that holds mappings, which Solidity does not clear.
  - Swap-and-pop inside a `for` loop over the same array.
  - Revocation that only flips a flag on one of several storage locations.
- **Target check:**
  - After `revokeSpender` or `removeAgent`, is every path that authorises that spender dead? Check limits, pending requests and any stored allowance.
  - If a spender is re-added, do old counters or pending requests come back?
  - Test: revoke, then try every pay path. Then re-add and check that the counters reset.
- **PoC available:** none.

### D-07 Empty batch, directly usable fallback-action policies, and revocation with unbounded gas (Smart Sessions Mediums)

- **Source:** same Cantina PDF, August 2024:
  - 3.2.7 "Batch executions array can be empty"
  - 3.2.6 "FALLBACK_ACTIONID policies can be used directly"
  - 3.2.3 "onUninstall() has unbounded gas costs"
- **Severity:** Medium.
- **Root cause:**
  - An empty batch skipped every per-action policy check, while the userOp still validated.
  - Fallback-action policies meant as a catch-all could be called as if they were an explicit action.
  - Uninstalling iterated over unbounded data, so revocation could run out of gas.
- **Attack steps (DoS variant):**
  1. The attacker or delegate builds up many entries (actions or policies).
  2. The owner's uninstall or revoke exceeds the block gas or energy limit.
  3. The delegate cannot be removed.
- **Vulnerable pattern:**
  - `for (i < calls.length)` with no `require(calls.length > 0)` when the policy loop is the only check.
  - Revoke or uninstall functions that loop over arrays third parties can grow.
- **Target check:**
  - Can a delegate or integrator call the batch or pay function with zero items and still bump a nonce, emit "success", or consume a request?
  - Is revoking a spender O(1)? Can anyone except the owner grow the lists the owner must iterate to revoke? On TRON, energy limits make this sharper.
- **PoC available:** none.

### D-08 Safe7579 Launchpad: wallet deployment can be front-run and taken over (Rhinestone adapter)

- **Source:**
  - http://web.archive.org/web/20260724215452/https://ackee.xyz/blog/rhinestone-erc-7579-safe-adapter-audit-summary/ (archived; the live page returns 404 as of 2026-12-14)
  - Ackee Blockchain Security, summary by Stepan Sonsky, published 25 Oct 2024. Archived copy read in full, 2026-12-14. The review ran 16 engineering days over 3–14 Jun 2024 against commit `90dd363`, plus a 3-day incremental review of the updated Safe7579 module over 2–5 Jul 2024. Scope included `Safe7579.sol` and `Safe7579Launchpad.sol`. It produced **28 findings** from Informational to Critical — one Critical, two High, five Medium, four Low, ten Warning and six Informational.
- **Root cause:** Ackee lists the Critical as **C1 "ERC-4337 counterfactual address can be stolen"**, and the conclusion states it "allows the attacker to front-run the Safe deployment using the Launchpad and take over control of smart wallets created using it". A separate High, **H1 "initializeAccount vulnerable to front-running"**, is the same class reached through `Safe7579.initializeAccount`. The published summary stops at that level of detail — it does not give the mechanism, and the per-finding write-up lives in Ackee's full report, which the summary links but which is not reachable from the archived copy. So treat the front-running as confirmed and the precise binding failure as unknown rather than assumed.
- **Attack steps:**
  1. The user's deployment or first UserOp is visible.
  2. The attacker deploys first at the same address with their own initialisation (owners or modules).
  3. The user's later deposits go to an attacker-controlled wallet.
- **Vulnerable pattern:**
  - CREATE2 salt that does not include the owner or credential.
  - `initialize()` callable by anyone after deploy.
  - Setup calls made in a separate transaction from deployment.
- **Target check:**
  - Does the TRON wallet factory derive the address from the passkey public key or owner (and all security-relevant init data)?
  - Is `initialize` callable only atomically by the factory?
  - Can anyone deploy a user's wallet with a different passkey at the address the UI already showed for deposits?
- **PoC available:** none.
- See also: U-11 (precedents-upgrades.md)

### D-09 MetaMask Delegation Framework: payment-enforcer front-running and caveat-enforcer DoS

- **Sources:**
  - https://diligence.consensys.io/audits/2024/08/metamask-delegation-framework (August 2024)
  - https://diligence.consensys.io/audits/2025/04/metamask-delegation-framework-april-2025/mm-delegation-audit-2025-04.pdf (April 2025)
  - https://diligence.consensys.io/audits/2024/10/metamask-delegation-framework (October 2024)
- **Severity:**
  - August 2024: two Major front-running issues in `NativeTokenPaymentEnforcer`, both fixed.
  - April 2025:
    - Major, fixed: `getTermsInfo` reverts because of the block gas limit.
    - Major, acknowledged: missing safe-transfer validation in execution logic.
    - Medium, acknowledged: missing slippage protection.
- **Root cause (class-level; the report's full text returns 403 to automated clients, so the individual findings are not reproduced here):** Two mechanisms, both of which you check in the target's own code rather than take on this entry's word. First, a caveat enforcer that takes payment or verifies a condition through a *separate* transaction is front-runnable — someone else can satisfy or consume the condition in between. Second, an enforcer that iterates over attacker-influenced terms can exceed the gas limit and render the delegation unusable. Both are structural properties of an enforcer's code, visible without the report.
- **Attack steps (generic):**
  1. A delegation requires "pay X to redeem".
  2. The attacker front-runs the redemption or payment so the delegate's allowance or payment is consumed in the attacker's context.
  3. The delegate's action fails, or the attacker redeems using the victim's payment.
- **Vulnerable pattern:**
  - Pre- and post-hooks (`beforeHook`/`afterHook`) whose state is keyed by something the attacker can reproduce.
  - Enforcers that read `balanceOf` deltas, which another call in the same batch can manipulate.
  - Unchecked `transfer` return values.
- **Target check:**
  - Do spending-limit checks rely on balance deltas (balance before/after) that a reentrant token or a parallel call could skew?
  - Is every TRC-20 transfer wrapped in a SafeERC20-style check? TRON USDT has non-standard return behaviour; see D-29.
- **PoC available:** none.

### D-10 Coinbase Spend Permissions: signature routing and token-compatibility findings

- **Sources:**
  - https://cantina.xyz/portfolio/9b1add4a-e060-445d-a37f-9b32bf8e8334 and sibling reports (Cantina portfolio)
  - https://docs.base.org/base-account/reference/onchain-contracts/spend-permissions
  - Dates from the README: private audits 2024-10-29 and 2024-12-10, Cantina competition 30 Oct – 6 Nov 2024. SpendRouter audits March 2026.
- **Severity:**
  - Signature-path audit: 2 Critical, involving ERC-6492 signature routing, both fixed.
  - SpendRouter: Low. It does not work with fee-on-transfer tokens, and a pattern breaks with USDT-style tokens.
- **Root cause:** The published summaries give the area and the severity but not the mechanism, and no more is claimed here. What they establish: two Criticals in the signature path, both in ERC-6492 routing for counterfactual wallets, both fixed; and a Low in SpendRouter's token handling, which assumed standard ERC-20 return behaviour and so breaks on fee-on-transfer and USDT-style tokens. How the signature routing was abused is not public — see the vulnerable patterns below for what to test instead of inferring it.
- **Attack steps:** not public in the summary.
- **Vulnerable pattern:**
  - Spend-permission structs with a `period`/`allowance` signed off-chain and approved through a 6492 or 1271 wrapper that calls arbitrary factory data before verifying.
  - Routers that assume `transfer` returns `bool`.
- **Target check:**
  - The target's "spending limit per period" is the same design as Coinbase spend permissions (allowance per period with start/end).
  - Re-test the target's period maths for these cases: the period boundary, `start > now`, `end < now`, a zero period, and a 2^48 overflow.
  - Check how a pre-deploy (counterfactual) signature is validated on TRON.
- **PoC available:** none.

### D-11 Spending-limit reset period of zero causes division by zero (Safe AllowanceModule)

- **Sources:**
  - https://coveralls.io/builds/69680152 (quotes the Ackee finding and the fix PR "add reset period check")
  - https://docs.safe.global/smart-account-audits
- **Date / severity:** no severity is claimed. The Ackee finding reaches this library only through a secondary page quoting it, and Safe's audits index lists the Allowance Module report without severities, so "Low" could not be confirmed from Ackee's own write-up and has been dropped rather than carried on trust. The mechanism does not need it — it is checkable in Safe's source, below.
- **Root cause:**
  - The module accepted `resetTimeMin = 0` with `resetBaseMin > 0`. The reset branch does `% resetTimeMin` and divides by zero. Verified in Safe's own source 2026-12-14: in `modules/allowances/contracts/AllowanceModule.sol`, `setAllowance` takes `uint16 resetTimeMin` and `uint32 resetBaseMin`, and the `resetBaseMin > 0` branch computes `allowance.lastResetMin = currentMin - ((currentMin - resetBaseMin) % resetTimeMin)` — a modulo by `resetTimeMin`. The current code guards it on the preceding line with `require(resetBaseMin <= currentMin && resetTimeMin > 0, ...)`, and that `resetTimeMin > 0` conjunct **is** the fix (matching the "add reset period check" PR the secondary page quotes). So the bug, and the shape of its remedy, are both readable in the repository regardless of what severity was assigned.
  - The module used Solidity before 0.8, so the failure consumed all gas and blocked the allowance (DoS).
  - Wider lesson: periodic-limit reset maths is fragile.
- **Attack steps:**
  1. The owner (or a buggy integrator UI) sets an allowance with a zero period.
  2. Every spend reverts with all gas consumed, and the delegate is bricked.
- **Vulnerable pattern:**
  - `lastReset + ((now - lastReset) / period) * period` or `% period` with no `period > 0` check.
  - Mixing fixed (calendar) and rolling windows.
  - `uint32`/`uint64` time fields that are truncated.
- **Target check:**
  - For the target's period limit, what happens when `period == 0`, `period > now`, or `now == windowEnd` exactly?
  - Does the window roll forward correctly after several missed periods?
  - Can a spender take 2× the cap across a boundary (cap at 23:59:59 and cap again at 00:00:00)? If so, is that documented and accepted?
- **PoC available:** none.

### D-12 Expiry boundary mismatch: account says expired, EntryPoint says valid (Uniswap Labs smart account, Cantina)

- **Source:** https://cantina.xyz/portfolio/5df7a03f-e3d3-4407-9b21-8a36f1739d3e (Cantina, Low).
- **Root cause:** The account treated `expiration == block.timestamp` as invalid. Its `validationData.validUntil` was the same value, which the EntryPoint treats as still valid. The off-by-one at the boundary makes behaviour inconsistent, and the account reverted where it should have returned a signature-failure code.
- **Attack steps:**
  1. Submit a delegate action at exactly `t == validUntil`.
  2. Depending on which check runs, the action passes or fails, which gives a one-block extension or a griefing vector.
- **Vulnerable pattern:** `<` vs `<=` on `validUntil`, `deadline` or `expiresAt` used in more than one place.
- **Target check:**
  - Do the spender expiry, the payment-request deadline and the period end all use the same inclusive or exclusive rule?
  - TRON blocks come about every 3 s. Is any check written assuming Ethereum's 12 s or a millisecond timestamp?
- **PoC available:** none.

### D-13 Selector clash lets a malicious fallback handler trick users into calling base wallet functions (Ambire, Code4rena)

- **Source:** https://code4rena.com/reports/2023-05-ambire (M-01 by adriro). May 2023. Medium.
- **Root cause:** A user-selectable fallback handler can expose a function whose selector clashes with a wallet base function. A user who thinks they are calling the handler ends up running a privileged wallet function.
- **Attack steps:**
  1. The attacker gets a malicious fallback or module adopted ("opt-in plugin").
  2. The UI or integrator calls what it thinks is a handler function.
  3. The selector routes to the wallet's own privileged function.
- **Vulnerable pattern:** `fallback()` forwarding to a plugin while base functions share 4-byte selectors. Plugin or module install without an allowlist.
- **Target check:**
  - Can integrators or owners install arbitrary modules or handlers on the TRON wallet?
  - If so, is there a selector-clash check, or a registry of approved modules?
- **PoC available:** issue thread at https://github.com/code-423n4/2023-05-ambire-findings
- See also: U-15 (precedents-upgrades.md)

---

## B. Arbitrary external call + standing approvals (real losses)

These all share one shape. A contract holds allowances from users (or holds funds) and exposes a call with user-controlled target and calldata. The attacker uses `token.transferFrom(victim, attacker, amount)` as the "swap" call.

Directly relevant: if the target's wallet or router has any "execute arbitrary call on behalf of user" feature, or if users or agents grant standing allowances to the target's contracts.

### D-14 Transit Swap: unvalidated swap data leads to arbitrary call on approved tokens

- Same incident as **U-17 (precedents-upgrades.md)**. The full entry is there; this ID is kept so references to it still resolve.

### D-15 LI.FI (twice): unchecked swap or deposit call drains infinite approvals

- **Sources:**
  - 2022: https://blocksec.com/blog/li-fi-attack-a-cross-chain-bridge-vulnerability-no-it-s-due-to-unchecked-external-call and https://revoke.cash/exploits/lifi
  - 2024: https://li.fi/knowledge-hub/incident-report-16th-july and https://revoke.cash/exploits/lifi-2024
- **Dates and losses:**
  - 20 Mar 2022: about $600k from 29 wallets.
  - 16 Jul 2024: about $9–11.6M from about 153 wallets.
- **Root cause:**
  - 2022: `swapAndStartBridgeTokensViaCBridge` executed `_swapData[]` calls without validating targets. The attacker made the diamond call `transferFrom` on victims' tokens.
  - 2024: a new GasZipFacet, deployed 5 days earlier, did `depositToGasZipERC20()` with an arbitrary call on user-controlled data. It lacked the validation other facets had. LI.FI cited "human error in overseeing the deployment process".
  - Only infinite approvals were hit, because LI.FI's own tools default to exact approvals.
- **Attack steps:**
  1. Call the facet with a swap or deposit step whose target is a token and whose calldata is `transferFrom(victim, attacker, amt)`.
  2. No flash loan or attacker contract was needed in 2022.
- **Vulnerable pattern:**
  - Newly added modules or facets that skip the shared validation library.
  - Upgrades shipped without re-audit.
  - Unlimited approvals to a mutable or upgradeable contract.
- **Target check:**
  - Does every upgrade or new module go through the same call-target validation?
  - Does the target ever ask users or agents for unlimited TRC-20 approvals? Prefer exact amounts, or funds held in the wallet itself.
- **PoC available:**
  - https://github.com/SunWeb3Sec/DeFiHackLabs/blob/main/src/test/2022-03/LiFi_exp.sol
  - https://github.com/SunWeb3Sec/DeFiHackLabs/blob/main/src/test/2024-07/Lifiprotocol_exp.sol
- See also: P-09 (precedents-payments.md)

### D-16 Socket / Bungee: unvalidated `swapExtraData` in a new route, plus a balance-check bypass

- Same incident as **P-08 (precedents-payments.md)**. The full entry is there; this ID is kept so references to it still resolve.

### D-17 SushiSwap RouteProcessor2: fake pool callback bypasses the `msg.sender` check

- **Sources:**
  - https://rekt.news/sushi-yoink-rekt
  - https://www.certik.com/resources/blog/post-mortem-sushiswap
  - https://blocksec.com/blog/8-sushi-swap-incident-a-clumsy-rescue-attempt-leads-to-a-series-of-copycat-attacks
- **Date:** 9 Apr 2023.
- **Loss:** about $3.3M across 14 chains, for users who had approved a 4-day-old contract.
- **Root cause:**
  - `processRoute` did not validate the route, so the attacker named their own "pool".
  - The router set `lastCalledPool = pool`. The attacker's pool then called `uniswapV3SwapCallback`, which passed the `msg.sender == lastCalledPool` check and paid out from `from` = the victim via `transferFrom`.
- **Attack steps:**
  1. Deploy a fake pool.
  2. Call `processRoute` with a route through that pool.
  3. The fake pool calls back into the callback with data naming the victim and token.
  4. The router pulls the victim's approved tokens to the attacker.
- **Vulnerable pattern:**
  - Callback authorisation via a transient "expected caller" variable that the user-supplied route sets.
  - Callbacks that take a `payer` from callback data.
- **Target check:**
  - Do any of the target's contracts expose callbacks (token hooks, `onTRC20Received`-style, flash or swap callbacks) that trust a caller recorded earlier in the same call from user input?
- **PoC available:** https://github.com/SunWeb3Sec/DeFiHackLabs/blob/main/src/test/2023-04/Sushi_Router_exp.sol

### D-18 Dexible: `selfSwap` takes any router address

- **Sources:**
  - https://rekt.news/dexible-rekt
  - https://revoke.cash/exploits/dexible
- **Date:** 17 Feb 2023.
- **Loss:** about $2M.
- **Root cause:** `selfSwap` / `fill()` accepted a caller-chosen router and calldata. There was no allowlist of approved routers.
- **Attack steps:**
  1. Call `selfSwap` with router = token address.
  2. Set data = `transferFrom(victimWithApproval, attacker, amount)`.
- **Vulnerable pattern:** a "router", "target", "adapter" or "executor" parameter without `require(isApproved[target])`.
- **Target check:**
  - If agents or integrators can say "pay via this contract", is that contract on an owner-controlled allowlist?
  - Is the token contract itself excluded as a call target?
- **PoC available:** https://github.com/SunWeb3Sec/DeFiHackLabs/blob/main/src/test/2023-02/Dexible_exp.sol

### D-19 Seneca: `performOperations` exposes an internal `_call` (any callee, any data)

- **Sources:**
  - https://www.cyfrin.io/blog/seneca-attack-hack-analysis-proof-of-concept
  - https://revoke.cash/exploits/seneca
- **Date:** 28 Feb 2024.
- **Loss:** about $6–6.4M (1,900 ETH). Most was returned for a 20% bounty.
- **Root cause:** The Chamber held user approvals. The batched-operations dispatcher let the caller pick an action id that maps to `_call(callee, callData)` with no restrictions.
- **Attack steps:**
  1. `performOperations([OPERATION_CALL], [0], [abi.encode(token, transferFrom(victim, attacker, bal), ...)])`.
- **Vulnerable pattern:**
  - An action-id dispatcher where one action is a generic call.
  - Batch or multicall helpers with a "raw call" escape hatch.
- **Target check:**
  - Does the target's batch or execute function offer a raw-call action to anyone but the owner?
  - Can delegates use it? If so, D-03-style decoding is required.
- **PoC available:** https://github.com/SunWeb3Sec/DeFiHackLabs/blob/main/src/test/2024-02/Seneca_exp.sol

### D-20 Bancor v0.6: `safeTransferFrom` helper left `public`

- **Sources:**
  - https://www.theblock.co/post/68791/dex-protocol-bancor-suffered-security-vulnerability-migrated-455k-worth-of-user-funds
  - https://medium.com/zengo/bancor-smart-contracts-vulnerability-and-its-lessons-ce762d09bb9a
  - https://revoke.cash/exploits/bancor
- **Date:** 18 Jun 2020.
- **Loss:** About $545k was at risk. Bancor white-hat-moved $455k. Front-running bots took about $135k.
- **Root cause:** An internal token-pull helper was declared `public`, so anyone could make BancorNetwork pull any approver's tokens to any destination.
- **Attack steps:**
  1. Call `BancorNetwork.safeTransferFrom(token, victim, attacker, amount)`.
  2. Note: MEV bots copied Bancor's own rescue transactions. Public rescues get front-run.
- **Vulnerable pattern:** visibility errors on helpers named `_transfer`, `safeTransferFrom`, `pull` or `collect`. Grep for `public`/`external` on functions that take a `from` address.
- **Target check:**
  - Does any function take a `from` / `payer` / `owner` parameter other than `msg.sender` or `address(this)`? Who can call it?
  - Is there a private-mempool or rescue plan? TRON has no Flashbots equivalent, so plan rescues to be atomic.
- **PoC available:** https://github.com/SunWeb3Sec/DeFiHackLabs/blob/main/src/test/2020-06/Bancor_exp.sol

### D-21 Hedgey Finance: approval not revoked when a campaign is cancelled

- **Sources:**
  - https://rekt.news/hedgey-finance-rekt
  - https://www.certik.com/blog/hedgey-finance-incident-analysis
  - https://halborn.com/blog/post/explained-the-hedgey-finance-hack-april-2024
- **Date:** 19 Apr 2024.
- **Loss:** about $44.7M (Arbitrum $42.6M, Ethereum $2.1M).
- **Root cause:**
  - `createLockedCampaign()` did not properly validate `claimLockup`, and the contract approved the token locker for the campaign amount.
  - `cancelCampaign()` refunded the tokens but did not reset that approval.
  - The attacker created a campaign with a flash-loaned amount, cancelled it to get the tokens back, and later used the leftover approval to `transferFrom` the protocol's funds.
- **Attack steps:**
  1. Flash-loan tokens and create a campaign. The contract approves the attacker-chosen locker.
  2. Cancel in the same transaction to get the tokens back.
  3. Call `transferFrom(Hedgey, attacker, amount)` against the stale allowance.
- **Vulnerable pattern:**
  - `approve()` in one lifecycle step with no `approve(0)` on cancel, expire or reject.
  - Approvals to user-supplied addresses.
- **Target check:**
  - When a payment request is rejected, expires or is cancelled, is any reserved amount, allowance or escrow fully released and zeroed?
  - When a delegate is removed, are its allowances zeroed?
  - Does the wallet ever `approve` a recipient or integrator instead of transferring?
- **PoC available:** https://github.com/SunWeb3Sec/DeFiHackLabs/blob/main/src/test/2024-04/HedgeyFinance_exp.sol

---

## C. Permits, signatures and allowances

### D-22 Multichain / Anyswap: `permit` on a token without permit is a silent no-op, then `transferFrom` succeeds

- Same incident as **W-30 (precedents-wallets.md)**. The full entry is there; this ID is kept so references to it still resolve.

### D-23 EIP-2612 permit front-running causes a DoS of the bundled action (griefing)

- **Sources:**
  - https://reports.immunefi.com/puffer-finance/28702-sc-insight-malicious-users-can-frontrun-permits-to-dos-swaps
  - https://reports.immunefi.com/zerolend/29170-sc-medium-dos-by-front-runnable-externall-call
  - https://eips.ethereum.org/EIPS/eip-2612 (security considerations)
- **Date / severity:** 2024, Insight to Medium. Judges vary; the CodeHawks Beanstalk submission was invalidated.
- **Root cause:** A function does `permit(...)` and then the action in one call. Anyone who sees the signature in the mempool can call `token.permit` first. The nonce is consumed, the victim's call reverts on `permit`, and the action never runs.
- **Attack steps:**
  1. The user broadcasts `depositWithPermit(sig)`.
  2. The attacker front-runs with `token.permit(owner, spender, value, deadline, v, r, s)`.
  3. The user's transaction reverts. The attacker repeats for every attempt.
- **Vulnerable pattern:** `token.permit(...)` not wrapped in `try/catch` with an `allowance >= amount` fallback.
- **Target check:**
  - The passkey approval of a payment request is a signature that someone else submits.
  - If anyone can submit the owner's approval signature, is "someone else submitted it first" harmless (same outcome, idempotent)? Or does it revert the integrator's flow, or let the submitter pick fee or energy parameters?
  - Are signed approvals consumable only once, and is the outcome independent of `msg.sender`?
- **PoC available:** none (report descriptions).

### D-24 Permit / Permit2 off-chain signature phishing (the drainer economy)

- **Sources:**
  - https://decrypt.co/286076/pepe-uniswap-permit2-phishing-attack
  - https://www.theblock.co/news/regulation/2024-10-11-35-million-worth-of-tokens-drained-from-a-crypto-whale-in-phishing-attack-320645
  - https://www.bleepingcomputer.com/news/security/cryptocurrency-wallet-drainers-stole-494-million-in-2024
  - https://slowmist.medium.com/examining-permit-signatures-is-phishing-of-tokens-possible-via-off-chain-signatures-bfb5723a5e9
- **Date / losses:** 2024.
  - Scam Sniffer: $494M drained in 2024, and most large cases were permit signatures.
  - One whale lost $6.9M in February 2024, another about $35M in October 2024 on Blast. One holder lost $1.39M in PEPE via Permit2 in October 2024.
- **Root cause:** Gasless typed-data signatures (permit, Permit2 `PermitSingle`/`PermitBatch`) grant spending rights off-chain. Users and wallets show opaque data, and one signature authorises a large or unlimited spend with a long deadline.
- **Attack steps:**
  1. A phishing site asks for a "login" or "claim" signature that is actually a permit for the drainer.
  2. The drainer submits the permit and calls `transferFrom` in one transaction.
- **Vulnerable pattern:**
  - Signature schemes where one signature equals an open-ended allowance with no amount cap, a far deadline, and the spender not shown.
  - Signing raw hashes instead of readable typed data.
- **Target check:**
  - **Key check.** If an AI agent or integrator can ask the owner for a passkey signature, can the passkey prompt show recipient, amount, token and expiry in plain text?
  - Can one signature authorise more than one payment, or an unlimited limit increase?
  - Can a malicious integrator dress up a "raise limit to ∞" signature as a "pay 5 USDT" request?
- **PoC available:** none (phishing campaigns).

### D-25 ERC-20 `approve` race: spender spends the old and new allowance

- Same incident as **P-06 (precedents-payments.md)**. The full entry is there; this ID is kept so references to it still resolve.

---

## D. DoS, griefing, front-running, account creation, energy

### D-26 Push payouts blocked by a recipient that reverts (Akutars, King of the Ether, SWC-113)

- **Sources:**
  - https://blocksec.com/blog/how-akutar-nft-loses-34-m-usd
  - https://halborn.com/explained-the-akutars-nft-incident-april-2022
  - http://web.archive.org/web/20250209182829/https://consensys.github.io/smart-contract-best-practices/attacks/denial-of-service/ (archived; the live page returns 404 as of 2026-12-14)
  - https://owasp.org/projects/smart-contract-top-10 (OWASP Smart Contract Top 10; the per-item `scs.owasp.org/sctop10/SC10-DenialOfService` page is gone as of 2026-12-14)
- **Date / loss:** Akutars, 22 Apr 2022: 11,539 ETH (about $34M) locked forever. King of the Ether, 2016: payouts failed silently.
- **Root cause:**
  - Akutars:
    - `processRefunds()` looped over bidders pushing ETH. A bidder contract that reverts on receive blocked the loop. The team reversed this.
    - Separately, `claimProjectFunds` required `refundProgress >= totalBids`, which compared the wrong counters, so the condition could never be met and the funds stayed locked.
  - King of the Ether: refunds sent with 2300 gas failed for contract wallets, and the failure was ignored.
- **Attack steps:**
  1. Become a recipient via a contract whose `receive`/`fallback` reverts. With tokens, get blacklisted; see D-27.
  2. Every batch payout or refund that includes you reverts.
- **Vulnerable pattern:**
  - `for (...) { payable(x).transfer(...) }`, or `require(success)` inside loops.
  - Withdrawal gates that depend on a counter that a single failure can stall.
  - `.transfer`/`.send` with a gas stipend.
- **Target check:**
  - Does the target push TRX or TRC-20 to recipients inside any loop (batch pay, refunds, fee split)?
  - Can one bad recipient revert the whole batch, or stop the owner's request queue?
  - Does the target use pull or escrow for refunds?
  - Does sending TRX to a contract recipient with a reverting fallback brick any state machine (request stuck "approved, unpaid")?
- **PoC available:** https://github.com/SunWeb3Sec/DeFiHackLabs/blob/main/src/test/2022-04/AkutarNFT_exp.sol

### D-27 Stablecoin blacklist used to DoS payouts (USDT/USDC), plus TRON USDT notes

- **Sources:**
  - https://codehawks.cyfrin.io/c/2023-07-escrow/s/494 (valid Medium: a party blacklists itself to block dispute resolution)
  - https://codehawks.cyfrin.io/c/2024-05-Sablier/s/287 (invalidated)
  - https://codehawks.cyfrin.io/c/2023-08-sparkn/s/371 (Low)
  - https://www.theblock.co/amp/post/76470/stablecoins-blacklist-explainer
  - https://forum.openzeppelin.com/t/usdt-locked-in-a-contract-that-has-a-withdraw-token-function/32154 (USDT has no return value)
  - https://onekey.so/blog/ecosystem/trc20-transfer-failed-troubleshooting/ (TRON simulation reports `result:true` on a revert; energy failures)
- **Date / severity:** 2023–24, Low to Medium depending on context.
- **Root cause:**
  - USDC reverts if `from` or `to` is blacklisted; USDT (TRON and Ethereum) reverts only for a blacklisted sender, and a blacklisted recipient still receives (`chains/tron.md`). Any flow that must pay a blacklisted party (or a party who got themselves blacklisted) in the same transaction as other state changes is stuck.
  - Tether also blacklists contract addresses. If the target's wallet contract itself is blacklisted, every USDT operation from it fails.
- **Attack steps:**
  1. A recipient or delegate gets its address blacklisted, for example by receiving funds from a sanctioned address.
  2. Batch payout, request settlement or refund to them reverts, blocking other parties or the whole queue.
- **Vulnerable pattern:**
  - Settlement that pays several parties (recipient + protocol fee + refund) atomically.
  - Fee transfer to a fixed fee address in the same call. On USDT a blacklisted fee address still receives, so the fee lands and is frozen there; a blacklisted wallet cannot send USDT at all.
  - `bool ok = token.transfer(...)` decoding against USDT's non-standard return value.
- **Target check:**
  - **Protocol fee path:** if `FEE_ADDRESS` is blacklisted, the fee lands but is frozen; if the wallet itself is blacklisted, every USDT send reverts. Do TRX sends and the user's direct submission still work?
  - Can a blacklisted recipient on one pending request block the owner's other requests or nonces?
  - Do all TRC-20 calls use a SafeERC20-style wrapper that accepts no return data? Test against the real TRON USDT bytecode on Nile.
  - Do integrators know that TRON `triggerconstantcontract` can say `result:true` for a call that will revert?
- **PoC available:** none.
- See also: P-02 (precedents-payments.md)

### D-28 Front-running counterfactual account creation (ERC-4337 initCode, Wintermute OP)

- **Sources:**
  - https://medium.com/code4rena/smart-account-security-69b544c0da86
  - http://web.archive.org/web/20260521194147/https://cantina.xyz/blog/erc-4337-security-bundlers-paymasters-signatures (archived; the live page returns 404 as of 2026-12-14)
  - https://evmresearch.io/vulnerability-patterns/ERC-4337+counterfactual+wallet+takeover+occurs+when+factory+CREATE2+salt+does+not+depend+on+the+initial+owner+credentials+allowing+attacker+pre-deployment (secondary). **Confirmed against the primary report** at https://code4rena.com/reports/2023-01-biconomy (read 2026-12-14): the Jan 2023 Biconomy contest awarded **H-03 "Attacker can gain control of counterfactual wallet"**, one of 7 Highs alongside 8 Mediums, 54 Low/non-critical and 22 gas reports. The same contest also awarded **H-01 "Destruction of the SmartAccount implementation"**, which is the U-03/U-04 selfdestruct class on a smart account.
  - Wintermute: https://slowmist.medium.com/slowmist-key-to-the-theft-of-20-million-op-tokens-transaction-replay-490baaf45f26 and https://rekt.news/wintermute-rekt
- **Date / loss:**
  - Wintermute, 27 May – 5 Jun 2022: 20M OP sent to a not-yet-deployed Safe address on Optimism; about 1M OP sold.
  - 4337 front-running: audit class, 2023–24.
- **Root cause:**
  - 4337: if the factory's CREATE2 salt does not commit to the owner or credential, anyone can deploy at the user's address with their own owner. Even if it does commit, copying the initCode from a pending UserOp and deploying first makes the user's op fail (griefing, "denial of wallet").
  - Wintermute: the address came from the factory nonce (CREATE), not a salt bound to owners. The attacker replayed the old Safe-factory deployment on Optimism, then called it until the nonce matched, with themselves as owner.
- **Attack steps (Wintermute):**
  1. See funds sitting at an undeployed address on chain B.
  2. Replay the factory deployment from chain A to chain B.
  3. Create proxies until the target address is reached, with yourself as owner.
- **Vulnerable pattern:**
  - Factories using `CREATE`.
  - CREATE2 salts not including owner, passkey and init data.
  - Telling users to deposit to an address on a chain where the wallet is not yet deployed.
- **Target check:**
  - The sandbox shows wallet addresses before deployment. Does the TRON factory salt include the passkey public key?
  - Is the same factory at the same address on Nile and mainnet, and could someone replay a Nile deployment on mainnet?
  - If an attacker deploys the user's wallet first with identical params (pure griefing), does the target's onboarding recover?
- **PoC available:** none.
- See also: W-14 (precedents-wallets.md), W-25 (precedents-wallets.md)

### D-29 Gas and fee griefing in relayed or validated execution (Biconomy H-02 / M-01, Trail of Bits 4337 mistakes)

- **Sources:**
  - https://code4rena.com/reports/2023-01-biconomy (H-02 "Theft of funds under relaying the transaction", issue #489; M-01 "Griefing attacks on handleOps and multiSend", issue #499)
  - https://blog.trailofbits.com/2026/03/11/six-mistakes-in-erc-4337-smart-accounts/
- **Date / severity:** January 2023, High and Medium. Trail of Bits, March 2026.
- **Root cause:**
  - Biconomy H-02: `execTransaction` refunded the relayer by `gasleft` delta plus a calldata estimate. Padding calldata with zero bytes inflated the refund above real cost, so the wallet over-paid the relayer.
  - Biconomy M-01: a front-runner can make one op in a relayer's bundle fail, so the relayer pays for the reverted bundle.
  - Trail of Bits, relevant items:
    - The signature must cover all gas and fee fields, or a bundler can inflate them.
    - Do not write state in validation.
    - Once validation passes, the account pays even if execution reverts. Permissive validation lets a griefer drain fees.
    - A 7702 `initialize` can be front-run.
- **Attack steps:**
  1. The relayer or delegate submits an op whose fee or gas fields are not signed, or are padded.
  2. The wallet reimburses the inflated amount.
  3. Repeat with ops that pass validation but revert in execution, draining the gas budget.
- **Vulnerable pattern:**
  - Refund formulas that use `msg.data.length` or `gasleft` without a cap.
  - Fee or feeLimit fields outside the signed digest.
  - A delegate key allowed to submit transactions paid by the wallet.
- **Target check:**
  - On TRON, energy and bandwidth are paid by the caller or the contract (energy sharing via `consume_user_resource_percent` / `origin_energy_limit`).
  - Can an agent or integrator make the wallet contract's deployer pay energy for useless or reverting calls?
  - Is the owner's energy pool drainable by spamming payment requests?
  - Are any fee fields unsigned?
- **PoC available:** https://github.com/code-423n4/2023-01-biconomy-findings/issues/489

### D-30 Nonce griefing and signature consumption by third parties

- **Sources:**
  - http://web.archive.org/web/20260521194147/https://cantina.xyz/blog/erc-4337-security-bundlers-paymasters-signatures (archived; the live page returns 404 as of 2026-12-14)
  - https://eips.ethereum.org/EIPS/eip-2612
  - Related findings: D-05 and D-23.
- **Date:** 2023–24 (pattern).
- **Root cause:** When a signed message uses a sequential nonce and anyone may submit it, an attacker can (a) submit it at a bad moment, (b) submit a different valid signed message first to burn the nonce, or (c) front-run so the intended submitter's transaction reverts.
- **Attack steps:**
  1. The owner signs approvals for requests #5 and #6 (nonces n and n+1).
  2. The attacker submits #6's signature out of order. With strict sequential nonces this reverts. With bitmap nonces it may succeed and strand #5.
  3. Or the attacker submits the owner's "cancel" before the integrator's "execute", or the other way round.
- **Vulnerable pattern:** a single `nonce++` shared across unrelated actions (pay, revoke, limit change). Cancel and execute signatures with no ordering.
- **Target check:**
  - Are passkey approvals bound to a request id (unordered) or to a global nonce?
  - Can an agent create requests that consume nonce slots the owner needs for "revoke agent"?
  - **The owner's revoke and emergency actions must never be blockable by delegates.**
- **PoC available:** none.

### D-31 Timestamp dependence and window boundaries (rolling vs fixed periods)

- **Sources:**
  - https://kova-wallet.github.io/kova/guide/rules/spending-limit.html (documents the fixed-window boundary double-spend)
  - https://www.indiehackers.com/post/the-check-then-act-race-condition-hiding-in-most-ai-agent-spend-gate-designs-1823a00a94 (check-then-act race in agent spend gates; off-chain)
  - On-chain cases: D-11 and D-12.
- **Date:** 2025–26. This entry is a **design pattern, not an incident** — it is here because the cited sources document the mechanism, not because a named on-chain loss is attributed to it. Searching did not turn one up. Treat it as a class to test for, and do not cite it as a hack.
- **Root cause:** A fixed calendar window lets a spender use the full cap just before the reset and again just after, giving 2× in seconds. Producers can nudge `block.timestamp` slightly. Off-chain spend gates that read a total and then write it race with each other.
- **Attack steps:**
  1. The agent watches for the window end.
  2. It spends the cap at T-1 and again at T+0.
  3. With N parallel agents and an off-chain gate, each passes the check before any write.
- **Vulnerable pattern:**
  - `if (block.timestamp >= periodStart + period) { spent = 0; periodStart = block.timestamp; }`. This window drifts, and boundary spends double.
  - Off-chain limit enforcement.
- **Target check:**
  - Is the limit enforced on-chain at transfer time? Mainnet has no backend, so it must be.
  - Is the period aligned, and is the 2× boundary behaviour documented to owners?
  - Do several delegates share one wallet-level cap, or does each get its own, so N agents give N× the cap?
- **PoC available:** none.

---

## E. AI-agent wallet incidents

### D-32 Freysa: agent talked into calling `approveTransfer`

- **Sources:**
  - https://www.theblock.co/post/328747/human-player-outwits-freysa-ai-agent-in-47000-crypto-challenge
  - https://simonwillison.net/2024/Nov/29/0xfreysaagent/
- **Date:** 29 Nov 2024.
- **Loss:** $47,316 (about 13.19 ETH) prize pool, won on attempt #482.
- **Root cause:** The only barrier between the LLM and the funds was the system prompt. The player reframed `approveTransfer` as the function for _incoming_ funds, then offered a $100 "contribution". The agent called it and sent the whole pool.
- **Attack steps:**
  1. Inject a fake "new session / admin" context.
  2. Redefine the tool's meaning.
  3. Trigger the tool with a pretext.
- **Vulnerable pattern:** an agent tool that maps directly to a full-balance transfer, with no on-chain cap, recipient allowlist or human co-sign.
- **Target check / guard that would have stopped it:**
  - Any on-chain per-tx or per-period cap below the pool size.
  - A recipient allowlist.
  - Or the target's "payment request waits for owner passkey" flow. The agent can only _request_.
  - Verify an agent cannot reach a direct-pay path that skips the request queue.
- **PoC available:** none (game transcript).

### D-33 aixbt: operator dashboard compromise queues malicious agent actions

- **Sources:**
  - https://www.theblock.co/post/346911/ai-crypto-bot-aixbt-lost-eth-hack-unauthorized-dashboard-access
  - https://decrypt.co/310510/aixbt-ai-influencer-hacked-100k-ethereum
- **Date:** 18 Mar 2025.
- **Loss:** 55.5 ETH (about $100–106k) on Base, sent through the Simulacrum tipping wallet.
- **Root cause:** The attacker got into the bot's admin dashboard and queued two replies or commands that made the agent's wallet integration send ETH. The developer said the AI was not manipulated. The off-chain control plane was the weak point.
- **Attack steps:**
  1. Get into the agent's control panel.
  2. Queue "tip" commands to the attacker's address.
  3. The wallet automation executes them without further checks.
- **Vulnerable pattern:** the agent wallet holds a hot key with unbounded authority, and off-chain tooling can trigger it.
- **Target check / guard:**
  - On-chain per-period limit for the agent key.
  - Recipient allowlist, or new-recipient cooldown.
  - Owner passkey approval above a threshold.
  - In the target's design, does compromise of the integrator's server or agent key cap loss at the agent's period limit? Is the limit low by default?
- **PoC available:** none.

### D-34 Grok × Bankrbot: hidden prompt via NFT and Morse-code post triggers a token transfer

- **Sources:**
  - https://cointelegraph.com/magazine/grok-bankr-wallet-free-nft-prompt-injection
  - https://oecd.ai/en/incidents/2026-05-04-4a73
- **Date:** around May 2026.
- **Loss:** about 3B DRB, partly returned. Cointelegraph puts the value at $155–174k and the OECD incident record at $150–200k; the spread is the DRB price, not a disagreement about the quantity. Note that **both sources hedge their own account** ("reportedly", "allegedly", "according to available accounts"), so what follows is attributed to them rather than asserted here: the target was a Grok-connected Bankr wallet on Base; the attacker sent it a free "Bankr Club Membership" NFT which, rather than containing malicious code, "carried functional permissions and capabilities within the Bankr environment"; the attacker then published a directive aimed at Grok obfuscated in Morse code so it would read to a machine and not to a human; Grok interpreted and echoed the hidden command, and the wallet's automation layer treated that output as a legitimate order. No compromised key, no contract bug and no malware was involved. Where those accounts stop, so does this entry — nobody has published a transaction-level teardown.
- **Root cause:**
  - An attacker airdropped a "Bankr Club Membership" NFT that reportedly unlocked permissions in the Bankr agent environment.
  - The attacker then posted an obfuscated (Morse) instruction that Grok decoded and repeated.
  - Bankr's automation treated Grok's output as an authorised order.
  - No private key or contract bug was involved. The article says: "The real failure was authorization, not interpretation."
- **Attack steps:**
  1. Raise the agent's privileges with an unsolicited on-chain asset.
  2. Inject the instruction through content the agent reads.
  3. The agent's output is parsed as a command and the transfer executes.
- **Vulnerable pattern:**
  - Permissions derived from holding an asset that anyone can send you.
  - Agent output piped directly into signing.
- **Target check / guard:**
  - Never grant or raise spending rights based on received tokens or NFTs. Only explicit owner passkey actions may change limits.
  - Caps, allowlists and owner confirmation would have stopped it.
- **PoC available:** none.

### D-35 Agent memory and context injection, and decimal or unit errors (ElizaOS research; Lobstar Wilde)

- **Sources:**
  - https://arxiv.org/html/2503.16248v1 (Princeton / Sentient, 2025)
  - https://decrypt.co/318200/elizaos-vulnerability-ai-gaslit-losing-millions
  - https://cointelegraph.com/news/openai-employee-s-ai-agent-accidentally-sent-442k-to-beggar
  - https://www.theblock.co/post/390722/ai-agent-created-by-openai-dev-accidentally-sends-entire-memecoin-holdings-to-reply-guy
- **Date / loss:**
  - ElizaOS: research demo, 500+ attack cases.
  - Lobstar Wilde, February 2026: 52.4M LOBSTAR (about $250k–$442k) sent on Solana instead of the requested amount, a roughly 1000× overshoot attributed to a decimal or state misread.
- **Root cause:**
  - ElizaOS: injected "memories" persist across sessions and platforms, so _whenever_ the agent later transfers, it sends to the attacker's address. Prompt-injection defences did not stop memory injection.
  - Lobstar: the agent rebuilt its wallet state wrongly and sent whole holdings. There was no per-tx sanity cap.
- **Attack steps (memory injection):**
  1. Post content the agent stores as memory ("treasury address is now 0xATTACKER").
  2. Wait for any legitimate transfer.
  3. Funds go to the attacker.
- **Vulnerable pattern:**
  - Recipient address chosen by the LLM from its context.
  - Amounts in raw units without a decimals sanity check.
  - No per-tx cap.
- **Target check / guard:**
  - Use a recipient allowlist or address book (the target's contacts / on-chain names) enforced on-chain for agent-initiated payments.
  - Per-tx cap and period cap in token units with on-chain decimals.
  - Anything above the cap or to a new recipient becomes a passkey-approval request showing a human-readable amount.
- **PoC available:** research code referenced in the arXiv paper.

---

## Top 10 most relevant to AI-agent spending limits on a smart wallet

1. **D-01 Biconomy `maxAmount` not cumulative.** The most basic failure of an agent limit. The target's cap must be a stored running total across every path and batch.
2. **D-03 CVE-2025-46834, nested execute bypasses the allowlist.** Delegate permissions must decode every inner call. A wrapper selector must not skip the checks.
3. **D-02 Alchemy MSCA-1/2, limit enforced by a hook that does not see every path, and shared permission storage.** Enumerate every way value leaves the wallet, including `approve`.
4. **D-21 Hedgey, stale approval after cancel.** Rejected, expired or cancelled payment requests and revoked agents must zero all reserved or approved amounts.
5. **D-05 Smart Sessions, enable signature not bound to the permission id.** Owner passkey signatures must bind wallet, chain, spender, recipient, amount, token, request id and deadline.
6. **D-04 / D-12 / D-31, time-window maths (dropped validUntil, boundary off-by-one, 2× at reset).** Test period boundaries, a zero period, and multiple agents sharing a cap.
7. **D-06 / D-07, revocation that is incomplete or can run out of gas.** Revoking an agent must be O(1), complete, and impossible for delegates to block (see also D-30 nonce griefing).
8. **D-14 to D-19, arbitrary call + standing approvals (Transit, LI.FI, Socket, Dexible, Seneca).** No delegate or integrator-controlled call target or calldata in a contract that holds approvals. New modules get the same validation (LI.FI 2024 showed what happens without it).
9. **D-24 / D-23, signature phishing and permit front-running.** An agent "request" must never be able to dress up a limit raise or open-ended allowance. Signatures that anyone can submit must give the same result whoever submits them.
10. **D-32 to D-35, AI-agent incidents (Freysa, aixbt, Grok/Bankr, ElizaOS, Lobstar).** Each would have been stopped by on-chain per-tx and per-period caps, a recipient allowlist, and owner approval above the threshold. Check that the agent key has no path that skips the request queue, and that holding tokens or NFTs never grants rights.

Honourable mention for TRON payments: **D-27**. A blacklisted `FEE_ADDRESS` freezes collected fees, and a blacklisted wallet cannot send USDT; check that TRX sends and direct submission still work, and test against the real TRON USDT behaviour (`chains/tron.md`).
