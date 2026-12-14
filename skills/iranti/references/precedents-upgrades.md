# Upgradeability, Initialization, Access Control, Factories, Admin Keys

Precedent library compiled 26 Nov 2026 for defensive self-review. Citations re-verified 2026-12-14. Each entry is drawn from the cited sources, and every claim is either read from one or accompanied by a plain statement of what could not be established and why — there is no "(unverified)" shorthand to scan for. Loss figures are as reported, and sources often disagree; ranges are given where they do. Where a headline figure is the hole in a protocol rather than the attacker's take, the entry distinguishes the two.

DeFiHackLabs PoC base URL: `https://github.com/SunWeb3Sec/DeFiHackLabs/blob/main/` + path shown. PoC paths were checked against the repository file tree on 26 Nov 2026.

Chain note: these precedents are all EVM. Where a target check depends on opcode semantics (SELFDESTRUCT, CREATE2 address derivation, address prefixes), check that chain's VM behaviour separately in `chains/`.

---

## A. Initialization

> TRON behaviour measured on-chain is recorded in `chains/tron.md` and overrides anything below that disagrees with it. That file is the authority for TVM semantics; where this one restates TVM behaviour, it has been reconciled with it as of 2026-12-14.

### U-01 Parity multisig #1: re-callable `initWallet` via library fallback (July 2017)

- Source: http://web.archive.org/web/20231217095011/https://www.parity.io/blog/the-multi-sig-hack-a-postmortem/ (Parity's own postmortem, archived; parity.io now redirects it to the blog index) ; https://medium.com/@raulk/the-latest-ethereum-hack-a-500-word-postmortem-and-summary-7db6c166cb71 | 19 Jul 2017 | Loss ~$34M (ETH)
- Root cause: Wallet stubs forwarded any unknown call via `delegatecall` to a shared WalletLibrary. The library's `initWallet` (which sets owners) was public and had no "already initialized" check, so anyone could re-initialize a live wallet and become its owner.
- Attack steps:
  1. Call victim wallet with `initWallet([attacker], 1, ...)`. The fallback delegatecalls it into the library in the wallet's storage context.
  2. The owner list is overwritten, making the attacker the sole owner.
  3. Call `execute` to transfer out all ETH.
- Vulnerable pattern: `fallback()`/`function()` doing `delegatecall(msg.data)` to a library. `init*`/`initialize*` functions that are `public` with no `initializer`/`initialized` flag.
- Target check: Can any function that sets owner, signers, guardians or entry point on a smart account be reached a second time, directly or through a fallback, delegatecall, or module path?
- PoC available: `src/test/2017-07/Parity_first_hack_exp.sol`
- See also: W-15 (precedents-wallets.md)

### U-02 Parity multisig #2: library contract initialized by a stranger, then self-destructed (Nov 2017)

- Source: https://medium.com/paritytech/a-postmortem-on-the-parity-multi-sig-library-self-destruct-63daca3a4cf7 ; https://hackernoon.com/parity-wallet-hack-2-electric-boogaloo-e493f2365303 ; https://github.com/openethereum/parity-ethereum/issues/6995 (the "anyone can kill your contract" issue filed the day of the freeze) | 6 Nov 2017 | ~513k ETH frozen (reported $150M–$280M)
- Root cause: The redeployed WalletLibrary was itself never initialized. Anyone could call `initWallet` on the library directly, become its owner, then call `kill` (selfdestruct). Every wallet stub that delegatecalled to that library lost its code path, and funds were frozen permanently.
- Attack steps:
  1. Call `initWallet` on the library address itself and become its owner.
  2. Call `kill()` on the library, which selfdestructs.
  3. All dependent wallets now delegatecall into empty code, and funds are locked.
- Vulnerable pattern: An implementation or library that has owner state and an uninitialized owner. `selfdestruct` (or a delegatecall to an arbitrary target) reachable in the implementation. Many proxies pointing at one immutable implementation address.
- Target check: Is every implementation (account, factory, treasury, registry) locked at deploy time, for example by `_disableInitializers()` in the constructor? Can the implementation itself ever execute a delegatecall or self-destruct path? On TVM, `chains/tron.md` records `SelfdestructRestriction` as ON on both Nile and mainnet, so do not assume the EVM's pre-EIP-6780 behaviour either way — read that file before reasoning about a self-destruct path on TRON.
- PoC available: `src/test/2017-11/Parity_kill_exp.sol`
- See also: W-15 (precedents-wallets.md)

### U-03 OpenZeppelin UUPSUpgradeable advisory: uninitialized implementation can be destroyed (CVE-2021-41264)

- Source: https://forum.openzeppelin.com/t/security-advisory-initialize-uups-implementation-contracts/15301 ; https://forum.openzeppelin.com/t/uupsupgradeable-vulnerability-post-mortem/15680 ; https://nvd.nist.gov/vuln/detail/cve-2021-41264 | Sep 2021 (fixed in 4.3.2) | No loss. OZ initialized 150+ exposed implementations | Severity: Critical
- Root cause: In OZ 4.1.0–4.3.1, `upgradeToAndCall` on a UUPS implementation could be called directly on the implementation, not via the proxy. If the implementation was uninitialized, the attacker became owner and passed `_authorizeUpgrade`. The delegatecall in the upgrade path then ran a contract that called SELFDESTRUCT, destroying the implementation and bricking every proxy that used it, because the upgrade logic lives in the implementation.
- Attack steps:
  1. Call `initialize()` on the implementation contract address and become owner.
  2. Call `upgradeToAndCall(evil, selfdestructCalldata)` on the implementation.
  3. Delegatecall into `evil` runs selfdestruct in the implementation's context.
  4. All UUPS proxies now point at empty code and cannot be upgraded again.
- Vulnerable pattern: UUPS implementation without `constructor() { _disableInitializers(); }`. Missing `onlyProxy` / `notDelegated` checks. `_authorizeUpgrade` that relies only on owner state.
- Target check: For every UUPS implementation the target deploys, is it initialized or disabled atomically at deploy? Does `upgradeToAndCall` revert when called on the implementation directly (`onlyProxy`)? Which OZ version is pinned?
- PoC available: none (advisory only)
- See also: W-15 (precedents-wallets.md)

### U-04 Wormhole: uninitialized UUPS implementation after a bugfix reverted initialization ($10M bounty)

- Source: https://immunefi.com/blog/bug-fix-reviews/wormhole-uninitialized-proxy-bugfix-review/ ; https://www.theblock.co/post/148085/wormhole-pays-record-10-million-bug-bounty | Reported and patched 24 Feb 2022 | No loss ($10M bounty) | Severity: Critical
- Root cause: The Ethereum core bridge implementation behind a UUPS proxy, at `0x736d2a394f7810c17b3c6fed017d5bc7d60c077d`, "was uninitialized after a previous bugfix had reverted the original initialization" — so an attacker could pass their own Guardian set and proceed with the upgrade as a Guardian they controlled. Immunefi's bug-fix review read in full, 2026-12-14.
- Attack steps (function names taken from Immunefi's review, not inferred):
  1. Call `initialize()` on the bare implementation to install an attacker-controlled Guardian set.
  2. As a now-valid Guardian, call `submitContractUpgrade(bytes _vm)` — `_vm` being the multi-sig Guardian message naming the contract to upgrade to. Every safety check passes, because the attacker is a legitimate Guardian.
  3. `submitContractUpgrade` calls `upgradeImplementation()`, which `DELEGATECALL`s `initialize()` on the attacker's implementation. That `initialize()` contains `SELFDESTRUCT`, destroying the implementation in the proxy's context.
  4. The proxy is bricked and bridge funds are locked. Patched before exploitation; Wormhole paid a $10M bounty, a record at the time.
- Vulnerable pattern: Upgrade scripts that deploy a new implementation but do not initialize or disable it. "Fix" upgrades that change initializer state layout or flags.
- Target check: After every upgrade (including hotfixes), does the target's deploy script assert that the new implementation's initializer is disabled? Does the target have a post-upgrade test that calls `initialize()` on the bare implementation and expects a revert?
- PoC available: none

### U-05 Nomad bridge: upgrade initialized trusted root to 0x00 ($190M, Aug 2022)

- Source: https://immunefi.com/blog/bug-fix-reviews/hack-analysis-nomad-bridge-august-2022/ ; https://halborn.com/explained-the-nomad-hack-august-2022/ ; https://cloud.google.com/blog/topics/threat-intelligence/dissecting-nomad-bridge-hack | 1 Aug 2022 | ~$190M
- Root cause: A routine upgrade of the Replica contract ran its initializer with `committedRoot = 0x00`, marking the zero root as confirmed. Because an unproven message's root in the mapping also defaults to zero, `process()` accepted every message as proven.
- Attack steps:
  1. Copy any prior valid `process()` calldata.
  2. Replace the recipient with your own address.
  3. Submit. The zero root passes the `acceptableRoot` check, and funds are released.
  4. Hundreds of copycat addresses repeated this until drained.
- Vulnerable pattern: Initializer parameters that write into a "trusted" mapping. Checks like `require(confirmAt[root] != 0)` where an unknown key also returns the default. Upgrade-time initializers with unvalidated arguments.
- Target check: Do any initializers or reinitializers write sentinel or default values (zero address, zero hash, zero limit) into allow-lists, nonce maps, or trusted-signer maps? Does a zero or default value ever mean "allowed"?
- PoC available: `src/test/2022-08/NomadBridge_exp.sol`

### U-06 Ronin bridge (Aug 2024): upgrade ran `initializeV4` but skipped `initializeV3`

- Source: https://rekt.news/roninnetwork-rektII ; https://www.halborn.com/blog/post/explained-the-ronin-network-hack-august-2024 ; https://threesigma.xyz/blog/ronin-network-12m-exploit-analysis | 6 Aug 2024 | ~$12M (returned by whitehat MEV bot)
- Root cause: An upgrade introduced versioned initializers. Only `initializeV4` was called, so `_totalOperatorWeight` (set in V3) stayed 0. The minimum vote weight became 0, which effectively disabled signature verification on withdrawals. Verichains attributed it to a faulty upgrade script.
- Attack steps:
  1. Observe the post-upgrade state where `_totalOperatorWeight == 0`.
  2. Submit a withdrawal with no or insufficient operator signatures. The threshold check passes.
  3. Drain about 4,000 ETH + 2M USDC.
- Vulnerable pattern: Chains of `reinitializer(n)` functions where a step can be skipped. Thresholds computed from storage that defaults to 0. `>=` comparisons against a 0 threshold.
- Target check: For every upgrade, does a single atomic `upgradeToAndCall` run all pending reinitializers in order? Do threshold or limit checks revert when the threshold is 0 (fail-closed)?
- PoC available: none found in DeFiHackLabs

### U-07 Audius: custom proxy's admin slot collided with OZ `Initializable` flags ($6M, Jul 2022)

- Source: https://rekt.news/audius-rekt ; https://blog.audius.co/posts/audius-governance-takeover-post-mortem-7-23-22 ; https://medium.com/chainlight/en-audius-variant-scanner-scanning-storage-collisions-between-ethereum-contracts-4d2d64b77566 | 23 Jul 2022 | ~$6M (18.5M AUDIO)
- Root cause: Audius's custom proxy stored `proxyAdmin` in storage slot 0, the same slot the implementation's OZ `Initializable` used for `initialized`/`initializing`. The non-zero admin address bytes made `initializer` think it was mid-initialization, so `initialize()` could be called again on the governance, staking, and delegation contracts.
- Attack steps:
  1. Call `initialize()` on the governance proxy and set the attacker as guardian.
  2. Re-initialize staking/delegation and delegate a huge fake stake to self.
  3. Lower voting period/quorum, submit a proposal transferring 18.5M AUDIO, vote, execute.
- Vulnerable pattern: Custom proxies storing admin or implementation in low sequential slots (not EIP-1967). Implementation storage beginning at slot 0 without namespaced or ERC-7201 layout. Re-callable `initializer` due to corrupted flags.
- Target check: Do all the target's proxies use EIP-1967 slots exactly? Has the target diffed the storage layout (`forge inspect ... storageLayout`) of proxy and implementation, and across every upgrade pair?
- PoC available: `src/test/2022-07/Audius_exp.sol`

### U-08 DAO Maker: unauthenticated `init` on vesting contracts (Sep 2021)

- Source: https://rekt.news/daomaker-rekt/ ; https://slowmist.medium.com/intelligence-of-slowmist-zone-dao-makers-vesting-system-was-hacked-5825e4828969 | Early Sep 2021 | ~$4M+
- Root cause: The vesting contract's `init` (selector 0x84304ad7) did not authenticate the caller or block re-initialization. The attacker became owner, then called owner-only `emergencyExit`.
- Attack steps:
  1. Call `init(...)` on each vesting contract and become owner.
  2. Call `emergencyExit(attacker)` to withdraw all tokens.
  3. Repeat across 4+ contracts. Swap to DAI.
- Vulnerable pattern: `init`, `setup`, `configure` without `initializer`, and without `onlyOwner`/`onlyFactory`. An owner-only "emergency withdraw" whose safety depends on init being safe.
- Target check: Does the treasury wallet or the treasury factory have an emergency or sweep function? Is the owner of that wallet settable only once, and only by the factory, in the same transaction that creates it?
- PoC available: `src/test/2021-09/DaoMaker_exp.sol`

### U-09 Punk Protocol: `initialize()` missing modifier, re-initialized forge address ($8.95M, Aug 2021)

- Source: https://halborn.com/explained-the-punk-protocol-hack-august-2021/ ; https://alpha.rekt.news/punkprotocol-rekt ; https://medium.com/punkprotocol/punk-compensation-plan-and-the-path-forward-c86b6143c01e | 10 Aug 2021 | ~$8.95M (~$5M recovered by whitehat front-run)
- Root cause: `CompoundModel.initialize()` lacked an initializer/access modifier. The attacker re-initialized it, setting `forgeAddress` to their own contract. Withdrawals guarded by `OnlyForge` then trusted the attacker.
- Attack steps:
  1. Call `initialize(attackerForge, ...)` on deployed pool models.
  2. As "forge", call the withdrawal function and drain underlying cTokens/funds.
- Vulnerable pattern: Access modifiers that check an address set in an unprotected initializer. "Role checks are fine" while the role setter is open.
- Target check: For every `onlyX` modifier, trace where X is written. Is each writer protected and one-shot?
- PoC available: Coinspect learn-evm-attacks `test/Access_Control/PunkProtocol` (https://github.com/coinspect/learn-evm-attacks). Not in DeFiHackLabs.

### U-10 88mph: `init()` callable multiple times on deposit NFT contracts (bug bounty, Jun 2021)

- Source: https://immunefi.com/blog/bug-fix-reviews/88mph-function-initialization-bugfix-review/ | 7–8 Jun 2021 | ~$6.5M at risk, whitehat-rescued, $42,069 bounty | Severity: Critical
- Root cause: `NFT.sol` `init()` had neither `onlyOwner` nor an initializer guard. Anyone could take ownership, then `mint`/`burn` deposit NFTs and seize deposits.
- Attack steps:
  1. Call `init()` and become owner of the deposit NFT.
  2. `burn()` victims' deposit NFTs and `mint()` your own.
  3. Withdraw deposits via the pool.
- Vulnerable pattern: Clone/minimal-proxy-style contracts with `init()` instead of a constructor and no guard.
- Target check: Are any of the target's contracts deployed as clones (EIP-1167) with an `init`? Is the init called in the same transaction as the clone creation, and guarded?
- PoC available: none

### U-11 Initializer front-running: proxy deployed and initialized in separate transactions (audit pattern)

- Source: https://codehawks.cyfrin.io/c/thunder-loan-cmr4q2yws0001jp04778zx4tk/s/6 ; https://codehawks.cyfrin.io/c/2025-05-hawk-high/s/25 ; https://codehawks.cyfrin.io/c/2026-07-battlechain-confidence-pools/s/446 | 2024–2026 contest findings | Severity: High where the deploy script actually leaves a gap. Often judged Invalid when deployment is atomic.
- Root cause: `ERC1967Proxy` deployed with empty `_data` and `initialize()` sent later. A mempool watcher calls `initialize()` first and becomes owner/upgrader. The `initializer` modifier only blocks a second call, not an unauthorized first call.
- Attack steps:
  1. Watch for proxy deployment with empty init data.
  2. Front-run with `initialize(attacker...)`.
  3. As owner, `upgradeToAndCall` to a malicious implementation, or wait for funds to arrive.
- Vulnerable pattern: `new ERC1967Proxy(impl, "")`, or deploy scripts with two transactions. Factory `createAccount` that deploys, then initializes in a separate external call. `initialize` with no `msg.sender == factory/deployer` check.
- Target check: Do the target's factory, treasury factory and deploy scripts always pass init calldata to the proxy constructor (or call init within the same factory call)? On TRON, are deploy and init in one transaction? Whether a TRON relay or node's pending set is front-runnable in practice is an open question this library does not answer — treat it as something to establish for the specific target and deployment path, not as settled either way.
- PoC available: none (contest findings only)
- See also: D-08 (precedents-agents.md)

### U-12 Implementation not locked / reinitializer version misuse (audit pattern)

- Source: https://codehawks.cyfrin.io/c/2025-05-hawk-high/s/484 ; https://evmresearch.io/vulnerability-patterns/re-initialization+vulnerabilities+arise+when+upgrades+inadvertently+reset+initialization+state ; https://scs.owasp.org/SCWE/SCSVS-CODE/SCWE-092/ ; https://reports.immunefi.com/alchemix-v3/56350-sc-insight-implementation-contract-alchemistv3-not-locked-disableinitializers-missing | 2024–2025 | Severity: Insight to High depending on reachable selfdestruct/delegatecall
- Root cause: (a) No `_disableInitializers()` in the implementation constructor, so anyone can initialize the implementation itself (see U-03). (b) Upgrades that reuse `initializer` instead of `reinitializer(n)`, or that reset or skip versions, either fail to run new setup or reopen initialization.
- Attack steps:
  1. (a) Initialize the bare implementation and use any owner-only delegatecall or selfdestruct path.
  2. (b) After an upgrade that reopens init, call `initialize`/`reinitializer` and overwrite owner or config.
- Vulnerable pattern: Implementation constructors lacking `_disableInitializers()`. `reinitializer(n)` with an `n` not strictly greater than the deployed version. Custom `initialized` booleans stored in slots that move between versions.
- Target check: List the `_getInitializedVersion()` of each live proxy. Does each pending upgrade's reinitializer use exactly version+1? Is every implementation's version `type(uint64).max`?
- PoC available: none

---

## B. Proxy / delegatecall bugs

### U-13 Furucombo: delegatecall into an uninitialized Aave proxy ($14M, Feb 2021)

- Source: https://rekt.news/furucombo-rekt ; https://medium.com/furucombo/furucombo-post-mortem-march-2021-ad19afd415e ; https://slowmist.medium.com/slowmist-analysis-of-the-furucombo-hack-28c9ae558db9 | 27 Feb 2021 | ~$14M
- Root cause: Furucombo's proxy delegatecalled into "whitelisted" handlers. Callers and callees shared one registry, which included Aave V2's lending pool proxy. That proxy's `initialize` had never been called in Furucombo's storage context, so the attacker initialized it via delegatecall, set its implementation to an evil contract, and ran the evil code inside Furucombo's proxy, which held user approvals.
- Attack steps:
  1. Call Furucombo proxy `batchExec` targeting the Aave proxy with `initialize(evilImpl, ...)`. The delegatecall writes evilImpl into Furucombo's storage slot.
  2. Call again. Furucombo's proxy now delegatecalls to evilImpl.
  3. evilImpl calls `transferFrom(user, attacker, ...)` for every user who had approved Furucombo.
- Vulnerable pattern: `delegatecall(target, data)` where target comes from an allow-list that includes upgradeable proxies or general contracts. A contract holding user allowances that also delegatecalls.
- Target check: Does any smart-account or module path delegatecall to a target chosen at runtime (batch executor, plugin, "multicall")? If so, are targets immutable, non-proxy and purpose-built? Do users grant unlimited token allowances to a contract that delegatecalls?
- PoC available: Coinspect learn-evm-attacks `test/Business_Logic/Furucombo`. Not found in DeFiHackLabs.

### U-14 Bybit / Safe: signed delegatecall overwrote the Safe proxy's slot-0 masterCopy ($1.4–1.5B, Feb 2025)

- Same incident as **W-34 (precedents-wallets.md)**. The full entry is there; this ID is kept so references to it still resolve.

### U-15 Proxy selector clashing (Nomic Labs) and CVE-2023-30541

- Source: https://medium.com/nomic-labs-blog/malicious-backdoors-in-ethereum-proxies-62629adf3357 ; https://www.openzeppelin.com/news/the-transparent-proxy-pattern ; https://osv.dev/vulnerability/CVE-2023-30541 | 2018 research. CVE 2023 | Severity: High (backdoor class)
- Root cause: If a proxy defines a function whose 4-byte selector equals one in the implementation, the proxy's function runs instead. A malicious or careless admin can hide a backdoor (for example, a clash that triggers an upgrade) behind an innocent implementation function. The transparent proxy routes by caller to avoid this. CVE-2023-30541 shows clashing calls can also revert.
- Attack steps:
  1. Admin or attacker crafts a proxy function whose selector clashes with a common implementation function (for example, a brute-forced name).
  2. Users or integrators calling that function unknowingly execute proxy logic (for example, upgrade or transfer).
- Vulnerable pattern: Custom proxies with public functions besides `fallback`. UUPS proxies with extra external functions. Diamond facets with overlapping selectors.
- Target check: Do any of the target's proxies expose external functions other than the fallback? Has the target run a selector-collision check (for example, `forge inspect <C> methodIdentifiers`) across proxy + implementation + modules?
- PoC available: none
- See also: D-13 (precedents-agents.md)

### U-16 Poly Network: cross-chain call with brute-forced selector replaced the keeper ($611M, Aug 2021)

- Source: https://blocksec.com/blog/the-further-analysis-of-the-poly-network-attack ; https://slowmist.medium.com/the-analysis-and-q-a-of-poly-network-being-hacked-8112a35beb39 ; https://arxiv.org/pdf/2210.16209 | 10 Aug 2021 | ~$611M (returned)
- Root cause: `EthCrossChainManager` executed cross-chain messages by building a selector from `keccak256(abi.encodePacked(_method, "(bytes,bytes,uint64)"))` and calling the target. The manager owned `EthCrossChainData`, so an attacker-chosen `_method` whose truncated hash matched `putCurEpochConPubKeyBytes(bytes)` let a cross-chain message rewrite the keeper public key. The privileged contract was reachable as a message target.
- Attack steps:
  1. Brute-force a method string whose selector equals `putCurEpochConPubKeyBytes(bytes)`.
  2. Send a cross-chain transaction targeting `EthCrossChainData` with the attacker's public key.
  3. The manager (owner of the data contract) executes it, and the keeper is replaced.
  4. Sign withdrawals with the new keeper key and drain the bridges on three chains.
- Vulnerable pattern: Generic `target.call(abi.encodePacked(bytes4(keccak256(userString)), args))`. A privileged contract that can be the target of user-routed calls. No deny-list of sensitive targets/selectors.
- Target check: Can a user-routed call path (smart-account execute, relayer, paymaster, AI-agent spending path) target the target's own factory, treasury, registry or proxy admin, where the router holds privileges on them?
- PoC available: `src/test/2021-08/PolyNetwork_exp.sol`

### U-17 Arbitrary external call drains user approvals: Transit Swap (Oct 2022)

- Source: https://slowmist.medium.com/cross-chain-dex-aggregator-transit-swap-hacked-analysis-74ba39c22020 ; https://alpha.rekt.news/transit-swap-rekt ; https://halborn.com/explained-the-transit-swap-hack-october-2022/ | 2 Oct 2022 | ~$21–23M (~70% returned)
- Root cause: A router forwarded user-controlled parameters into `claimTokens`, which called `transferFrom` on an attacker-chosen token with attacker-chosen `from/to`. Every user who had approved the router could be drained.
- Attack steps:
  1. Call the router with crafted calldata pointing at `claimTokens(token, victim, attacker, amount)`.
  2. Repeat for each victim with outstanding approval.
- Vulnerable pattern: `token.transferFrom(from, ...)` where `from != msg.sender`. Generic `call(target, data)` from a contract that holds approvals.
- Target check: Does any of the target's contracts hold user allowances (payment pull, subscription, treasury fee pull)? If so, is `from` always `msg.sender` or a signature-verified payer?
- PoC available: `src/test/2022-10/TransitSwap_exp.sol` in SunWeb3Sec/DeFiHackLabs. Two more of the same class, both paths and headers checked 2026-12-14: `src/test/2024-01/SocketGateway_exp.sol` (Socket Gateway, ~$3.3M) and `src/test/2024-07/Lifiprotocol_exp.sol` (LI.FI, ~$10M). TransitSwap's own header puts that loss at over $21M. All three are routers or gateways that held user approvals and exposed a call path letting an attacker choose `from`.

---

## C. Access control

### U-18 TempleDAO / Stax: `migrateStake` missing `onlyMigrator` ($2.3M, Oct 2022)

- Source: https://alpha.rekt.news/templedao-rekt ; https://www.coindesk.com/business/2022/10/11/defi-protocol-temple-dao-struck-by-23m-exploit/ ; https://blockworks.com/news/templedao-loses-2-million-in-latest-exploit | 11 Oct 2022 | ~$2.3M
- Root cause: `StaxLPStaking.migrateStake(oldStaking, amount)` had no caller check and trusted the caller-supplied `oldStaking` contract, crediting arbitrary balances.
- Attack steps:
  1. Deploy a fake `oldStaking` whose `migrateWithdraw` does nothing.
  2. Call `migrateStake(fake, hugeAmount)` and receive credited stake.
  3. `withdrawAll` LP, then swap to FRAX/TEMPLE/ETH.
- Vulnerable pattern: Migration/admin helpers added late without modifiers. Functions taking a contract address parameter and trusting its callbacks.
- Target check: Grep every `external`/`public` state-changing function and list its guard. Any without one must be intentionally public. Pay special attention to migrate, sweep, rescue, set*, sync* functions.
- PoC available: `src/test/2022-10/Templedao_exp.sol`

### U-19 `tx.origin` authorization phished: Destroyer Inu MEV bot (Jul 2024)

- Source: https://arxiv.org/pdf/2504.13398 ; https://slowmist.medium.com/intro-to-smart-contract-audit-series-phishing-with-tx-orgin-5bde20f1074f | 1 Jul 2024 | 22 ETH (~$51k)
- Root cause: A closed-source MEV bot contract allowed arbitrary ERC-20 transfers if `tx.origin` was the owner. The attacker made the owner's own transaction pass through attacker code (tx.origin phishing), which met the check.
- Attack steps:
  1. Get the owner EOA to originate a transaction that reaches an attacker contract (for example, via a token callback or bait swap).
  2. Attacker contract calls the victim contract. `tx.origin == owner` passes.
  3. Transfer all tokens out.
- Vulnerable pattern: `require(tx.origin == owner)`, and `tx.origin` used in any auth or allow-list.
- Target check: grep `tx.origin`. With smart accounts, relayers and paymasters, `tx.origin` is the relayer/bundler. Is it ever used for auth or fee attribution?
- PoC available: none

### U-20 Role-admin misconfiguration lets deployer self-grant upgrade rights (Immunefi attackathon findings)

- Source: https://reports.immunefi.com/plume-or-attackathon/50713-sc-high-deployer-s-default-admin-role-enables-self-grant-of-upgrader-role-bypassing-implementa (by @Paludo0x, submitted 27 Jul 2025) ; https://reports.immunefi.com/plume-or-attackathon/50784-sc-high-any-arc-token-creator-can-upgrade-the-implementation (by @jovi, submitted 28 Jul 2025) | Jul 2025 | Severity: High (both). Both target the same file, `arc/src/ArcTokenFactory.sol` in `immunefi-team/attackathon-plume-network`. Report contents read in full, 2026-12-14.
- Root cause: `DEFAULT_ADMIN_ROLE` is `bytes32(0)` and, in OpenZeppelin's `AccessControlUpgradeable`, is the implicit admin of every other role unless `_setRoleAdmin` overrides it. `ArcTokenFactory::createToken()` grants `DEFAULT_ADMIN_ROLE` to `msg.sender` on every token it creates, while granting `UPGRADER_ROLE` to `address(this)` — the factory — in the belief that upgrades stay with the factory. They do not: the token creator holds the admin of `UPGRADER_ROLE`, so they call `grantRole(UPGRADER_ROLE, self)` and then `upgradeTo()` with any implementation, bypassing the factory's `allowedImplementations` whitelist entirely. Report 50713 states the impact as minting an arbitrary number of tokens, or a rug-pull that repoints `yieldToken` at an attacker-owned ERC-20 and "distributes" worthless tokens. Report 50784 adds permanent freezing of funds via a modified `transfer`, arbitrary balance reassignment, and a honeypot: list a token with excessive advertised yield, take the proceeds of the offering, then upgrade to an implementation that claims the yield back. Its recommended fix is `_setRoleAdmin(UPGRADER_ROLE, UPGRADER_ROLE)`, making the role its own admin so `DEFAULT_ADMIN_ROLE` cannot self-assign it.
- Attack steps:
  1. Holder of `DEFAULT_ADMIN_ROLE` calls `grantRole(UPGRADER_ROLE, self)`.
  2. Calls `upgradeToAndCall(arbitraryImpl)`, skipping the intended whitelist or registry.
- Vulnerable pattern: `_grantRole(DEFAULT_ADMIN_ROLE, msg.sender)` in initializers. No `_setRoleAdmin` for sensitive roles. Factories that grant admin roles to the account creator over shared infrastructure. In particular, granting a privileged role to `address(this)` and treating that as containment while someone else holds `DEFAULT_ADMIN_ROLE` on the same contract — the containment is void.
- Target check: For every role, who is its admin (`getRoleAdmin`)? Can any user-created account or treasury obtain a role that touches shared implementations or the factory? Is `DEFAULT_ADMIN_ROLE` held by an EOA? Where a role is deliberately assigned to a contract rather than a person, check whether any account also holds that role's admin.
- PoC available: report 50713 carries a walkthrough of the vulnerable `createToken()` body alongside the `getRoleAdmin`/`grantRole` definitions it relies on, and 50784 gives the four-step sequence; neither ships a runnable Foundry test, so a hunter reproducing this writes their own.

---

## D. Admin key / upgrade abuse / governance

### U-21 Ronin bridge (Mar 2022): 5 of 9 validator keys compromised

- Source: Sky Mavis's own postmortem, "Back to Building: Ronin Security Breach Postmortem", 27 Apr 2022 — http://web.archive.org/web/20260213123553/https://roninchain.com/blog/posts/back-to-building-ronin-security-breach-6513cc78a5edc1001b03c364 (archived; roninchain.com now 404s it), read in full 2026-12-14 ; https://slowmist.medium.com/ronin-exploit-largest-crypto-hack-to-date-8b7c581e38fd ; https://lancershield.github.io/docs/hacks-db/critical/Ronin-Network.html | 23 Mar 2022 | **173,600 ETH and 25.5M USDC** per the postmortem (~$610–624M at the time)
- Root cause: The 5/9 validator threshold was met with 4 Sky Mavis keys plus 1 Axie DAO key — the postmortem states Sky Mavis "controlled 4/9 validators, which would not be enough to forge withdrawals". The fifth came from a stale delegation, and the postmortem is specific about it: in **November 2021** Sky Mavis asked the Axie DAO for help absorbing user load, and "the Axie DAO allowlisted Sky Mavis to sign various transactions on its behalf. This was discontinued in December 2021, but **the allowlist access was not revoked**." The attacker reached that signature through "a backdoor through our gas-free RPC node". Initial access came via Sky Mavis IT infrastructure through an account belonging to someone who no longer works there. The breach was on 23 Mar and went undetected until 29 Mar — six days.
- Attack steps:
  1. Compromise one organization's infrastructure holding 4 keys plus a lingering signing delegation.
  2. Sign two withdrawals (173,600 ETH + 25.5M USDC).
- Vulnerable pattern: Key concentration in one org. Stale delegations. No withdrawal rate limit or monitoring.
- Target check: How many independent parties and devices hold upgrade/admin keys for the target's proxies? Is any temporary delegation still active? Are there rate limits or alerts on treasury outflows and upgrades? (See contract-ops dashboard gap.)
- PoC available: `src/test/2022-03/Ronin_exp.sol`

### U-22 Harmony Horizon bridge: 2-of-5 multisig keys compromised (Jun 2022)

- Source: https://alpha.rekt.news/harmony-rekt ; https://www.theblock.co/amp/post/154029/harmonys-100-million-hacker-took-control-of-its-multi-signature-wallet-analysts-say ; https://www.sophos.com/en-us/blog/harmony-blockchain-loses-nearly-100m-due-to-hacked-private-keys | 23 Jun 2022 | ~$100M
- Root cause: The bridge owner was a multisig with a 2-of-5 threshold. Two keys were compromised, enough to execute arbitrary owner transactions. The theft was announced 14+ hours after funds moved.
- Attack steps:
  1. Compromise 2 signer keys.
  2. Submit and confirm owner transactions that unlock/transfer bridge assets.
- Vulnerable pattern: Low thresholds (2/5). Hot keys. No timelock between owner action and execution.
- Target check: What is the threshold and key custody of the owner that can upgrade the target's contracts and move treasury funds? Is there a delay that gives monitoring time to react?
- PoC available: `src/test/2022-06/Harmony_multisig_exp.sol`

### U-23 Multichain: centralized MPC keys compromised/abused (Jul 2023)

- Source: https://www.certik.com/blog/multichain-collapse-the-private-key-leak-that-drained-usd125m | 6 Jul 2023 | ~$125M+
- Root cause: Bridge custody depended on MPC keys effectively controlled by one person (CEO). Their compromise or abuse let the attacker drain bridge assets. CertiK classes it as out of audit scope, not a code bug.
- Attack steps:
  1. Gain control of the MPC signing capability.
  2. Sign transfers from bridge custody contracts.
- Vulnerable pattern: "Decentralized" custody with a single operational controller. No on-chain limits or delays on privileged movement.
- Target check: If one person's devices are compromised, what can be upgraded or moved immediately? Is the answer "everything"? (Relevant given silent owner upgrades.)
- PoC available: none

### U-24 PAID Network: leaked key, then malicious proxy upgrade that added mint/burn (Mar 2021)

- Source: https://www.certik.com/blog/paid-network-post-mortem ; https://rekt.news/paid-rekt ; https://halborn.com/explained-the-paid-network-hack-march-2021 | 5 Mar 2021 | rekt.news (read 2026-12-14) itemises it as 2,079.60 WETH swapped out for **$3,104,887** realised, **594,717,455.71 PAID** still sitting in the attacker's account at ~$24,313,147, for a **total rugged ~$27,418,034**. The "59.5M PAID minted" figure this entry previously carried is not supported by any of the cited sources and looks like a transcription slip — use rekt's itemisation instead. rekt also relays @n2ckchong's finding that "Paid Network's deployer, an EOA, transferred ownership of a contract to the attacker 30 mins before the mint", which is why this sits in the upgrades/admin library rather than under token bugs.
- Root cause: The proxy admin private key leaked (reportedly via a public repo). The attacker upgraded the token to a new implementation with functions absent from the audited code, burned others' tokens and minted to self.
- Attack steps:
  1. Use the leaked admin key to transfer proxy ownership or upgrade the implementation.
  2. Call the new `burn`/`mint` functions.
  3. Dump on Uniswap.
- Vulnerable pattern: Single EOA as ProxyAdmin owner. Keys in repos or CI. Upgrades with no delay or review.
- Target check: Is the target's upgrade authority an EOA? Where is it stored? Is there a timelock and an on-chain alert on `Upgraded(address)` events?
- PoC available: `src/test/2021-03/PAID_exp.sol`

### U-25 Ankr aBNBc: implementation swapped, unprotected mint path (Dec 2022)

- Source: https://www.ankr.com/blog/after-action-report-the target's-findings-from-abnbc-token-exploit/ ; https://www.theblock.co/research/defi-protocols/rapid-insights-analyzing-ankrs-liquid-staking-protocol-infinite-mint-exploit-191899 ; https://blockworks.com/news/ankr-confirms-5m-crypto-hack-was-an-inside-job | 1–2 Dec 2022 | ~$5M (plus knock-on Helio loss)
- Root cause: The deployer changed the aBNBc implementation shortly before the attack. Ankr later attributed this to an ex-employee's supply-chain attack, while Beosin initially suspected key compromise. The new code exposed a mint path (`mintApprovedTo` per PeckShield) that bypassed `onlyMinter`.
- Attack steps:
  1. Implementation upgraded to a version with a bypassable mint.
  2. Mint trillions of aBNBc, then swap to BNB/stablecoins and bridge out.
- Vulnerable pattern: Upgrades by a single deployer key. Build pipeline or insider can inject code. New functions minting/transferring without the same modifiers.
- Target check: Is the bytecode of each upgrade reproducibly built and diffed against the reviewed commit before the owner signs? Who besides the owner can trigger an upgrade?
- PoC available: none found in DeFiHackLabs

### U-26 UPCX: compromised admin key, malicious ProxyAdmin upgrade, then withdraw from management accounts (Apr 2025)

- Source: https://www.halborn.com/blog/post/explained-the-upcx-hack-april-2025 ; https://multisiginspector.quillaudits.com/hacks/upcx-2025-04 ; https://cointelegraph.com/news/unauthorized-entity-transfers-70-m-out-of-payment-platform-upcx | 1 Apr 2025 | ~$70M (18.4M UPC)
- Root cause: A privileged address (likely key compromise) upgraded the ProxyAdmin-controlled contract to malicious code, then called an admin withdraw function to move tokens out of three management accounts. A payments platform with a single-key upgrader.
- Attack steps:
  1. Obtain the admin key.
  2. Upgrade via ProxyAdmin to a malicious implementation.
  3. Call `withdrawByAdmin` on the management accounts. Halborn names the function exactly: "the attacker executed the `withdrawByAdmin` function that was built into the smart contract", draining 18.4M UPC across multiple management accounts.
- Vulnerable pattern: Single-key ProxyAdmin owner. Admin withdraw functions on accounts that hold user/treasury funds.
- Target check: Does the target claim to have no upgrade or admin-withdraw path? Finding one anyway is Critical. Where a fee or treasury address is a multisig, check its permissions (P-29).
- PoC available: none

### U-27 Beanstalk: governance with no real delay, flash-loaned votes executed `emergencyCommit` ($182M, Apr 2022)

- Source: https://immunefi.com/blog/bug-fix-reviews/hack-analysis-beanstalk-governance-attack-april-2022/ ; https://www.certik.com/blog/revisiting-beanstalk-farms-exploit | 17 Apr 2022 | ~$182M
- Root cause: Voting power was read from current balances (no snapshot), and `emergencyCommit` allowed immediate execution with a 2/3 vote after 24 hours. A flash loan gave the attacker a supermajority in one transaction to execute a malicious BIP (essentially an arbitrary-code "upgrade").
- Attack steps:
  1. Submit malicious BIP-18 (transfer everything to attacker) and wait 24h.
  2. Flash-loan, deposit to gain ~70% Stalk, `emergencyCommit` in the same transaction.
  3. Repay the flash loan in the same transaction and keep the proceeds. Immunefi's analysis puts the attacker's actual take at "around $77m worth of non-Bean assets", noting "the rest was successfully burned by the protocol's team" — so the headline $181–182M figure is the hole in the protocol, not the attacker's net. The flash loans were $1bn of DAI/USDC/USDT from Aave, ~$32m of BEAN from Uniswap V2 and ~$12m of LUSD from SushiSwap.
- Vulnerable pattern: Execution delay shorter than detection time. Voting power without snapshot. Governance able to delegatecall arbitrary init code.
- Target check: If the target ever add governance or "owner = DAO", does upgrade execution have a timelock longer than the target's monitoring and response time? Today, with silent owner upgrades, is there any delay at all?
- PoC available: `src/test/2022-04/Beanstalk_exp.sol`

### U-28 Tornado Cash governance: metamorphic proposal swapped after approval (May 2023)

- Source: http://web.archive.org/web/20240914012230/https://www.coinbase.com/blog/exploiting-governance-with-metamorphic-proposals (archived; the live page returns 404 as of 2026-12-14) ; https://rekt.news/tornado-gov-rekt ; https://www.halborn.com/blog/post/explained-the-tornado-cash-hack-may-2023 | 13–20 May 2023 | ~483k TORN (~$2.2M) drained, plus governance takeover
- Root cause: Governance approved a proposal by address. The proposal contract was deployed by a CREATE2-deployed deployer, and both had a self-destruct path (`emergencyStop`). After the vote passed, the attacker destroyed both, redeployed the deployer at the same CREATE2 address, and used CREATE with the same nonce to put different code at the approved proposal address. Executing that code granted 1.2M fake votes.
- Attack steps:
  1. Deploy deployer via CREATE2 (fixed salt), which CREATE-deploys a benign-looking proposal.
  2. Pass the vote.
  3. `selfdestruct` proposal and deployer. Redeploy deployer via CREATE2 (nonce reset to 1 — per Coinbase write-up), CREATE malicious code at the same proposal address.
  4. Execute the proposal (delegatecall), mint votes and drain locked TORN.
- Vulnerable pattern: Approving or allow-listing contracts by address only (not `extcodehash`). Deployers with selfdestruct. Implementations or modules that can be destroyed and recreated.
- Target check: Does anything (upgrade allow-lists, module registry, factory implementation pointer) trust an address without pinning `extcodehash`? Can any contract in the target's deploy graph self-destruct? On TVM, check it against `SelfdestructRestriction` being ON, as recorded in `chains/tron.md`.
- PoC available: https://github.com/pcaversaccio/tornado-cash-exploit (not in DeFiHackLabs)

---

## E. Factories / CREATE2 / addresses

### U-29 Biconomy smart account (C4 Jan 2023, H-03): attacker deploys victim's counterfactual wallet with own entry point

- Same incident as **W-14 (precedents-wallets.md)**. The full entry is there; this ID is kept so references to it still resolve.

### U-30 Wintermute 20M OP: counterfactual address on another chain claimed by attacker (Jun 2022)

- Same incident as **W-25 (precedents-wallets.md)**. The full entry is there; this ID is kept so references to it still resolve.

### U-31 Wintermute Profanity: vanity admin address private key brute-forced ($160M, Sep 2022)

- Source: https://www.theblock.co/post/171192/experts-blame-a-vanity-address-bug-for-wintermutes-160-million-hack ; https://blockworks.co/news/wintermute-whacked-by-160m-hack-exploiting-known-vulnerability | 20 Sep 2022 | ~$160–162M
- Root cause: The vault's admin was a hot wallet with a vanity prefix generated by Profanity for gas savings, and its key came from a weak seed space. 1inch's disclosure (read 2026-12-14, https://blog.1inch.io/a-vulnerability-disclosed-in-profanity-an-ethereum-vanity-address-tool/) states Profanity "used a random 32-bit vector to seed 256-bit private keys" and describes the generator as: pick 1 of 4 billion seed keys, expand it deterministically to 2 million private keys, derive public keys, then increment until the vanity pattern appears. The break reverses that last step without touching the private keys at all — recover the public key from any transaction signature, expand it to 2 million public keys, then **decrement** until the seed public key falls out. 1inch reports a working PoC that recovers the private key behind any Profanity address in roughly the time it took to generate it, which is why an 8+ character vanity address was no safer than a short one. So the seed space, not the address length, was the whole of the security.
- Attack steps:
  1. Identify Profanity-pattern addresses with privileged roles.
  2. Recover the private key from the public key (weak seed space).
  3. Call admin functions on the vault and transfer assets out.
- Vulnerable pattern: Vanity-generated keys (Profanity, TRON vanity generators) used as owner/admin/deployer. Privileged hot wallets.
- Target check: Were any deployer, owner, treasury or relayer keys made with a vanity generator (common for TRON "T..." vanity addresses)? Rotate any that were.
- PoC available: none

### U-32 CREATE2 address collision / pre-deployed contract at predicted address (audit pattern + drainers)

- Source: https://codehawks.cyfrin.io/c/2024-08-fjord/s/332 ; https://codehawks.cyfrin.io/c/2024-08-tadle/s/1437 ; https://research.checkpoint.com/2024/ethereums-create2-a-double-edged-sword-in-blockchain-security/ | 2024 | Severity: varies; the two CodeHawks submissions linked above are the concrete, checkable instances. A claim that this class was "accepted as Medium/High in some Sherlock contests" was dropped from this entry — no specific contest or finding was ever named behind it, and an unnamed precedent is not a precedent. The work factor for a CREATE2 collision is ~2^80, which is the number to argue severity from.
- Root cause: (a) When the salt is user-supplied, an attacker can grind salts to find a collision between a factory-predicted address and an attacker-deployable address (~2^80 meet-in-the-middle). They deploy an allowance-setting contract there first, wait for tokens to be sent, then drain. (b) Drainers get victims to approve or permit a not-yet-deployed CREATE2 address, which evades wallet warnings, then deploy and drain in one block.
- Attack steps:
  1. Grind salts for (factory, initcode) addresses and attacker EOA/contract addresses until they match.
  2. Deploy attacker code at the collision, set approvals, selfdestruct (pre-Cancun).
  3. Victim or protocol sends funds to the "predicted" address, and the attacker pulls via allowance.
- Vulnerable pattern: User-controlled salt with no binding to `msg.sender`/owner. Sending funds to `predictAddress()` before deploying. Signatures/permits to undeployed addresses.
- Target check: Is the salt derived inside the factory from authenticated inputs (for example, `keccak256(passkeyPubKey, index)`), never raw user input? Does any flow approve or permit tokens to an undeployed address?
- PoC available: none

---

## Top 10 most relevant to a smart-wallet system

1. **U-29 Biconomy counterfactual takeover.** The salt must commit to every control parameter (passkey, entry point, modules). This applies directly to the wallet factory (and the Nile-only treasury factory).
2. **U-03 / U-12 OZ UUPS uninitialized implementation.** Lock every implementation (`_disableInitializers()`) and use `onlyProxy` on the upgrade path.
3. **U-11 Initializer front-running.** Factory and deploy scripts must deploy and initialize in one transaction. Initialize must accept only the factory as caller.
4. **U-14 Bybit delegatecall overwrote implementation slot.** No arbitrary delegatecall from accounts. Signing UX must bind and show the operation type.
5. **U-06 Ronin 2024 skipped reinitializer.** Upgrades must run all reinitializers atomically. Zero thresholds must fail closed.
6. **U-26 UPCX / U-24 PAID: single-key malicious upgrade.** Silent owner upgrades with one key are exactly this risk. Add a multisig, timelock and `Upgraded` alerts.
7. **U-07 Audius storage collision.** Strict EIP-1967/ERC-7201 layout. Storage-layout diff on every upgrade.
8. **U-30 Wintermute OP counterfactual address.** Users hold USDT at undeployed addresses. The address must be owned by the user's key whoever deploys it, and on every network.
9. **U-05 Nomad zero-root init.** Initializer arguments that write trusted or default values. Zero must never mean "allowed".
10. **U-02 Parity library kill.** A shared implementation is a single point of failure for every account. It must be unkillable and unownable.
