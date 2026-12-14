# EVM: baseline facts and per-chain variations

Copyright (c) 2026 @AkinAkinsanmi. Free to use — see LICENSE.

**Confidence note.** The four `precedents-*.md` libraries are EVM-native, so this
file is not a second precedent list. It records the VM and per-chain facts that
change whether a precedent applies, plus the deployment hazards that only show up
when the same bytecode meets a different chain. Fork and EIP activation dates move;
re-verify against the chain's own docs at hunt time.

---

## 0. The habit this file exists to break

"EVM" is not one machine. The same Solidity, compiled once, behaves differently on
Ethereum mainnet, an OP-stack L2, Arbitrum, zkSync Era and a sidechain. Most of the
findings below are not logic bugs in the source — they are **assumptions that were
true on the chain the developer tested on**.

So on any multi-chain target, ask early: **which chains is this deployed to, and
which of its assumptions are chain-specific?**

---

## A. Opcode and EIP semantics that moved

### E-A1 SELFDESTRUCT after EIP-6780 (Cancun)
- Since Cancun, `SELFDESTRUCT` only deletes the account if the contract was **created in the same transaction**. Otherwise it just sends the balance.
- What survives: **force-sending ETH to any address is still possible**, so `address(this).balance` can always be inflated by an outsider.
- What mostly died: "brick the contract by destroying it" and metamorphic-contract tricks via destroy-then-CREATE2-redeploy.
- Target check: does any accounting read `address(this).balance` or `token.balanceOf(address(this))` as a source of truth? Does any logic still assume a contract can be destroyed?

### E-A2 PUSH0 (EIP-3855, Shanghai)
- `solc` ≥ 0.8.20 emits `PUSH0` by default. Chains that have not activated Shanghai reject that bytecode.
- Failure mode is deployment-time or runtime revert, not a logic bug, and it is a common cause of "works on mainnet, broken on chain X".
- Target check: what `evm_version` is pinned in `foundry.toml` / hardhat config, and does every target chain support it?

### E-A3 Transient storage (EIP-1153, Cancun)
- `TSTORE`/`TLOAD` persist for the whole **transaction**, not the call. A transient reentrancy guard therefore stays set across the entire transaction.
- Hazard: a guard that is set and never cleared on an early return blocks later legitimate calls in the same transaction; and a guard shared across functions can be stricter than intended.
- Target check: is every `TSTORE` guard cleared on every exit path, including reverting branches handled with `try`/`catch`?

### E-A4 EIP-7702 set-code EOAs (Pectra) — verify activation per chain
- An EOA can delegate to contract code, so an address can have **both** a private key and code.
- This breaks two very common checks:
  - `msg.sender.code.length == 0` as "is an EOA" — now false for a delegated EOA.
  - `tx.origin == msg.sender` as "not a contract" — now passes while executing contract code.
- Target check: does the codebase use either check as a security control (anti-flashloan, anti-contract, allowlisting)? Both are now bypassable.

### E-A5 Gas stipend assumptions
- `.transfer()` and `.send()` forward 2300 gas. Opcode repricings (EIP-1884 and later) and differing L2 gas schedules mean a recipient that worked before can start reverting.
- Target check: is value ever sent with `.transfer()`/`.send()` to an address that may be a contract? Does a single reverting recipient block a queue or batch?

### E-A6 The 63/64 rule (EIP-150)
- A call keeps 1/64 of remaining gas. A caller can supply just enough gas that an inner call runs out while the outer frame survives to observe it.
- Target check: is a failed external call ever treated as a normal business outcome rather than a revert? Can an attacker choose the gas to force that path?

---

## B. Per-chain differences that invalidate precedents

### E-B1 Arbitrum
- `block.number` approximates the **L1** block number, not an L2 count. Any "X blocks have passed" timing uses the wrong clock.
- `block.timestamp` is L2 time and has its own drift bounds.
- **Address aliasing:** an L1 contract calling into L2 appears as `L1address + 0x1111000000000000000000000000000000001111`. Access control that expects the raw L1 address silently fails open or closed.
- Target check: any block-count-based delay, and any cross-chain sender check.

### E-B2 OP Stack (Optimism, Base and friends)
- Cross-domain messages arrive from the `CrossDomainMessenger`; the real sender is `xDomainMessageSender()`, not `msg.sender`.
- Target check: does an L1→L2 permissioned path compare `msg.sender` directly instead of reading the messenger's recorded sender?

### E-B3 zkSync Era
- **`CREATE2` address derivation differs:** it hashes the **bytecode hash**, not the init code, so the standard `keccak256(0xff ++ deployer ++ salt ++ keccak256(initcode))` formula gives the wrong address. Counterfactual-address designs (wallet factories especially) break here.
- Contract deployment requires factory dependencies to be declared; `new X()` inside a contract behaves differently.
- Some low-level assumptions around `.call` gas and account abstraction differ natively.
- Target check: does anything predict an address before deployment, and was that prediction tested on zkSync specifically?

### E-B4 L2 sequencer liveness
- If the sequencer is down, price feeds go stale while the chain still accepts queued transactions. Liquidations can fire on stale prices.
- Chainlink publishes an L2 sequencer uptime feed for this.
- Target check: does the target read an oracle on an L2 without a sequencer-uptime check and a grace period?

### E-B5 Precompiles and chain params
- Precompile sets are not identical across chains (and TRON's differ substantially — see `chains/tron.md`).
- Target check: does the code `staticcall` a fixed precompile address, and is the return length checked rather than just `success`?

### E-B6 Block time and reorg depth
- `block.timestamp` manipulability varies: ~12s granularity on Ethereum PoS, far looser on some sidechains. Reorg depth and finality also vary.
- Target check: does any randomness, deadline, or TWAP window assume mainnet block times?

---

## C. Deployment-surface checks

### E-C1 Same bytecode, several chains
- A contract deployed by the same deployer with the same nonce lands on the **same address** on every EVM chain. That is a feature for consistency and a hazard for anyone who assumes an address is unique to one chain.
- Combined with chain-id-less signatures, this is the classic cross-chain replay setup (see the W-class signature entries).
- Target check: is `block.chainid` inside every signed digest, and is the EIP-712 domain separator computed at call time rather than cached in the constructor?

### E-C2 Constructor vs initializer
- Immutables set in a constructor are baked into runtime bytecode and are **not** set for a proxy's implementation when used via `delegatecall`.
- Target check: does any proxy-backed contract read an immutable that was only set on the implementation?

### E-C3 Compiler version footguns
- `solc` 0.8.x reverts on overflow by default, but `unchecked` blocks opt out; older targets and inline assembly do not get the checks at all.
- Target check: every `unchecked` block and every assembly block — is the invariant that makes it safe actually enforced nearby?

---

## D. How to use this file

The four precedent libraries assume mainnet-Ethereum semantics. Before marking a
precedent **n/a**, check this file: a precedent that looks inapplicable on paper
(for example anything resting on `SELFDESTRUCT`, `.transfer()` gas, block counts,
or counterfactual addresses) may apply on one of the target's other chains and not
on the one you read first.

Chains covered elsewhere: `chains/tron.md`, `chains/solana.md`, `chains/ton.md`.
