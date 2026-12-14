# Payments, Fees, Name Registries and TRON/TVM: precedent library

Compiled 2026-11-26, citations re-verified 2026-12-14. Defensive research only. Every entry is tied to a source, and every claim is either read from one or accompanied by a plain statement of what could not be established and why. There is no **(unverified)** shorthand to scan for.

Area covered: token and payment handling, reentrancy in payment flows, fee and accounting bugs, name registries, and TRON/TVM-specific issues.

Legend: "Target check" is a question to put to the target's contracts (smart wallet, payment requests, protocol fee to treasury, name registry, USDT-TRC20, Nile then mainnet).

---

## A. Token handling

> TRON behaviour measured on-chain is recorded in `chains/tron.md` and overrides anything below that disagrees with it. That file is the authority for TVM semantics; where this one restates TVM behaviour, it has been reconciled with it as of 2026-12-14.

### P-01 TRON USDT `transfer()` returns `false` on success (verified on mainnet, read-only)

- Source: Read-only `triggerconstantcontract` simulation on TRON mainnet against TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t (run 2026-11-26 via https://api.trongrid.io/wallet/triggerconstantcontract). JustLend production code special-cases it: https://github.com/justlend/justlend-protocol/blob/master/contracts/CErc20.sol (`USDTAddr` constant, `doTransferOut`) | Date: long-standing (contract deployed 2019) | Loss: n/a | Severity: High for integrators
- Root cause: The TRON USDT ABI declares `transfer(address,uint256) returns (bool)`, and the call really returns 32 bytes. On a successful transfer (the simulation emitted a `Transfer` event for 1 USDT) those 32 bytes are `0x00…00`, which decodes as `false`. `approve()` in the same simulation returned `0x…01` (true). JustLend's `doTransferOut` skips the return-value check only when the token is USDT (`if(address(token) == USDTAddr){ return; }`), while its `doTransferIn` (`transferFrom`) still requires `success`. That suggests `transferFrom` returns true. I did not simulate `transferFrom`, so that part is inference.
- Attack steps:
  1. A protocol uses OpenZeppelin `SafeERC20.safeTransfer` or `require(token.transfer(...))` for USDT on TRON.
  2. Every outbound USDT transfer reverts because the call returns `false`. Withdrawals, payouts and fee sweeps are bricked (a DoS that locks funds).
  3. Alternatively, a developer "fixes" it by ignoring the return value for all tokens. Real failures from other tokens, like the ForceDAO case in P-04, then go unnoticed.
- Vulnerable pattern: `safeTransfer(`, `require(IERC20(x).transfer(`, `bool ok = token.transfer(`. Also any helper that decodes returndata as bool for USDT on TRON.
- Target check: How does every outbound USDT path (payment, refund, fee to treasury, withdrawal) handle a `false` return? Is there a test on a Nile fork or the mainnet USDT bytecode, not a mock ERC20, that proves the transfer succeeds and the balance-delta check passes? Is the special case keyed to the USDT address per network (Nile USDT differs, see JustLend's comment `nile:0xECa9bC…`)? Is success confirmed by checking the balance before and after rather than by the return value?
- PoC available: none public. Reproduce with `wallet/triggerconstantcontract` (`transfer(address,uint256)` from any holder; `constant_result` = 0).
- Independent re-check 2026-11-26: re-ran the simulation from a different holder (TKHuVq1oKVruCGLvqVexFs6dawKv6fQgFs -> TJCo98saj6WND61g1uuKwJ9GMWMT9WkJFo, 1 USDT): `transfer` returned 0x00..00 with result true and 1 Transfer log; `approve` returned 0x00..01. Confirmed. JustLend CErc20.sol line 12/187 USDT special case confirmed. `transferFrom` still not simulated.

### P-02 USDT blacklist, `destroyBlackFunds` and pause on TRON USDT

- Source: TRON USDT ABI from Tronscan (`https://apilist.tronscanapi.com/api/contracts/code?contract=TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t`) exposes `addBlackList`, `isBlackListed`, `getBlackListStatus`, `destroyBlackFunds`, `pause`, `deprecate`, `upgradedAddress`, `basisPointsRate`, `maximumFee`, `calcFee`. Blacklist-DoS audit precedents: https://codehawks.cyfrin.io/c/2023-07-escrow/s/419 , https://codehawks.cyfrin.io/c/2023-10-SteadeFi/s/247 , https://codehawks.cyfrin.io/c/2023-08-sparkn/s/110 | Date: 2023 audits | Severity: Medium (valid in Escrow and SteadeFi)
- Root cause: Tether can blacklist any address, including the target's wallet contract, treasury or a payee. It can burn a blacklisted balance (`destroyBlackFunds`), pause the token, or deprecate it and forward calls to `upgradedAddress`. A push-payment flow that sends to several parties in one transaction reverts entirely if one leg is blocked.
- Attack steps:
  1. A recipient (or the fee treasury) gets blacklisted, or an attacker deliberately uses a blacklisted address as payee or fee recipient.
  2. The batched or atomic payment that includes a transfer to or from it reverts.
  3. Funds sit stuck in escrow or request state, or a whole batch is DoSed.
- Vulnerable pattern: loops of `transfer` to several recipients; atomic "pay merchant + pay fee" without a fallback; a fee-to-treasury transfer inside the user payment path.
- Target check: If the treasury address is blacklisted, can users still pay, or does every payment revert? Can a payee's blacklisting lock a payer's escrowed funds forever? Is there a pull path or a skip path? Does the target read `deprecated`/`upgradedAddress`, or assume the USDT address is immutable? TRON USDT reverts only for a blacklisted sender; a blacklisted recipient still receives (verified, `chains/tron.md`).
- PoC available: none.
- See also: D-27 (precedents-agents.md)

### P-03 USDT fee switch (`basisPointsRate` / `maximumFee`) makes USDT fee-on-transfer

- Source: same Tronscan ABI as P-02. Live values read 2026-11-26: `basisPointsRate = 0`, `maximumFee = 0`, `paused = false`, `deprecated = false`. Fee-on-transfer precedent: P-05 | Severity: Medium (latent)
- Root cause: Tether can switch on a transfer fee at any time. The recipient then gets less than `amount`. Any accounting that credits `amount` rather than the measured balance change becomes insolvent.
- Attack steps: 1. Fee is enabled. 2. The contract credits `amount` for deposits or payments. 3. Later withdrawals of the credited amount drain other users or fail.
- Vulnerable pattern: `balances[x] += amount` right after `transferFrom(..., amount)` with no `balanceOf` delta.
- Target check: Does any payment or request settlement credit or emit `amount` rather than `balanceAfter - balanceBefore`? Does the protocol fee calculation assume the payee received the full amount?
- PoC available: none.

### P-04 ForceDAO — unchecked `transferFrom` that returns `false`

- Source: https://halborn.com/explained-the-forcedao-hack-april-2021 ; https://thedefiant.io/forcedao-was-hacked-for-183-eth | Date: Apr 2021 | Loss: 183 ETH (~$367K)
- Root cause: The xFORCE vault (a fork of xSUSHI) assumed a failed transfer reverts. The FORCE token returned `false` instead, so deposits that moved no tokens still minted xFORCE.
- Attack steps: 1. Call deposit with more FORCE than you hold (or have approved). 2. `transferFrom` returns false and the vault ignores it. 3. xFORCE is minted. 4. Redeem xFORCE for real FORCE belonging to other users.
- Vulnerable pattern: `token.transferFrom(...)` with the return value ignored; an interface declared `returns (bool)` but never checked.
- Target check: After P-01 forces a USDT special case, does the target still check return values or balance deltas for every other token the wallet can move? Can a wallet accept an arbitrary token address in a payment request?
- PoC available: none found (DeFiHackLabs has none for ForceDAO).

### P-05 Balancer STA pool — deflationary (fee-on-transfer) token drain

- Source: https://slowmist.medium.com/detailed-analysis-of-balancer-hack-de8bd86020de ; https://rekt.news/balancer-rekt ; DeFiHackLabs "20200628 Balancer Protocol - Token Incompatible" | Date: 28 Jun 2020 | Loss: ~$500K (per rekt/SlowMist)
- Root cause: The pool recorded the nominal transfer amount while STA burned 1% on every transfer. Repeated swaps desynced internal balances from real balances.
- Attack steps: 1. Flash-loan WETH. 2. Swap repeatedly against the STA pool, so the internal balance overstates real STA. 3. Call `gulp` or swap out the other assets at a manipulated price. 4. Repay the loan.
- Vulnerable pattern: accounting with the requested amount instead of the measured amount.
- Target check: Same as P-03, so that USDT's latent fee switch cannot desync wallet or escrow accounting.
- PoC available: DeFiHackLabs `src/test/2020-06/Balancer_20200628_exp.sol` (reference only; do not run) (https://github.com/SunWeb3Sec/DeFiHackLabs)

### P-06 ERC-20 `approve` front-running race (and USDT approve quirks)

- Source: EIP-20 spec note on `approve` (https://eips.ethereum.org/EIPS/eip-20), read 2026-12-14. The spec states it directly: "To prevent attack vectors like the one described here and discussed here, clients SHOULD make sure to create user interfaces in such a way that they set the allowance first to 0 before setting it to another value for the same spender", adding that "the contract itself shouldn't enforce it, to allow backwards compatibility with contracts deployed before". The race is therefore acknowledged in the standard and deliberately left for clients to handle — which is why it keeps recurring. The write-up EIP-20 links as "described here" is Vladimirov and Khovratovich's "ERC20 API: An Attack Vector on Approve/TransferFrom Methods"; the spec's own note is cited here instead, as the primary and more durable statement. | Severity: Low to Medium
- Root cause: Changing an allowance from N to M with `approve` lets the spender front-run and spend N, then also spend M. Ethereum USDT additionally reverts when moving from a non-zero allowance straight to another non-zero value, which is why integrators hit "approve failed" against it.
- Attack steps: 1. Owner sends approve(M) over an existing N. 2. Spender front-runs with transferFrom(N). 3. After approve(M) lands, spender takes M.
- Vulnerable pattern: wallet modules that set allowances to arbitrary values; an `approve` with no zero-reset; an allowance left lingering after a payment.
- Target check: Does the wallet ever grant ERC-20 allowances to a payment-request contract or router? If yes, are they exact-amount, consumed in the same transaction, and reset to 0? Does any function set allowance from user input? On a chain other than Ethereum, read the target token's own `approve` before assuming either behaviour — do not carry Ethereum USDT's non-zero-to-non-zero revert across chains on the assumption that a port kept it. `chains/tron.md` records TRON mainnet USDT's `approve()` return value; the revert rule is not recorded there, so confirm it against the deployed contract rather than inferring it.
- PoC available: none.

### P-07 Transit Swap — arbitrary call drains users' infinite approvals

- Same incident as **U-17 (precedents-upgrades.md)**. The full entry is there; this ID is kept so references to it still resolve.

### P-08 Socket Gateway — calldata injection drains approvals

- Source: https://rekt.news/socket-rekt ; DeFiHackLabs "20240112 SocketGateway - Lack of calldata validation" | Date: 16 Jan 2024 (DeFiHackLabs lists it under 2024-01-12) | Loss: ~$3.3M
- Root cause: A newly added route passed user calldata to an external call without validation. The attacker encoded `transferFrom(victim, attacker, amt)` against tokens users had approved to the gateway.
- Attack steps: 1. Read on-chain allowances to the gateway. 2. Call the route with calldata = `token.transferFrom(victim, attacker, allowance)`. 3. Repeat.
- Vulnerable pattern: `target.call(userData)` in any contract that holds approvals; newly added modules or routes that skip review.
- Target check: Does the smart wallet's execute or batch function allow arbitrary `target.call(data)`? Who can call it (owner only, after passkey verification)? Can a payment-request module be added later and inherit allowances?
- PoC available: `forge test --match-contract SocketGateway_exp` (DeFiHackLabs)

### P-09 LI.FI (Jul 2024) — arbitrary call through a diamond facet drains infinite approvals

- Source: DeFiHackLabs "20240716 Lifiprotocol - Incorrect input validation" (https://github.com/SunWeb3Sec/DeFiHackLabs) | Date: 16 Jul 2024 | Loss: ~$10M
- Root cause: A new facet allowed arbitrary calls to user-specified targets. Users with infinite approvals to the diamond were drained, the same class as P-07 and P-08.
- Attack steps: as P-08.
- Vulnerable pattern: as P-08. Also upgradeable modules added without a full re-audit.
- Target check: Is adding or upgrading a wallet module gated, timelocked and reviewed? Do user wallets ever approve infinite USDT to a shared contract?
- PoC available: `forge test --match-contract Lifiprotocol_exp` (DeFiHackLabs)
- See also: D-15 (precedents-agents.md)

### P-10 Multichain/Anyswap — `permit` fallback on tokens without `permit`

- Same incident as **W-30 (precedents-wallets.md)**. The full entry is there; this ID is kept so references to it still resolve.

### P-11 The DAO — classic reentrancy on withdraw

- Source: https://ethereum.org/en/history/#dao-fork (DAO fork history) | Date: Jun 2016 | Loss: ~3.6M ETH
- Root cause: `splitDAO` sent ETH before updating the balance. The recipient's fallback re-entered and withdrew again.
- Attack steps: 1. Contract calls withdraw. 2. Its fallback re-enters before the balance is zeroed. 3. Repeat until gas runs out.
- Vulnerable pattern: external call (value transfer, token with hooks, callback) before the state update; no `nonReentrant`.
- Target check: TRX sent with `.call{value:}` or `transfer` to a contract recipient runs its fallback, which is a reentry point; TRC-10 `transferToken` and TRC-20s with hooks are others. Is checks-effects-interactions followed in pay, refund and withdraw?
- PoC available: none in DeFiHackLabs (2016).

### P-12 Lendf.Me — ERC-777 `tokensToSend` hook reentrancy

- Source: DeFiHackLabs "20200419 LendfMe - ERC777 Reentrancy" | Date: 19 Apr 2020 | Loss: $25M
- Root cause: imBTC is ERC-777. Its sender hook let the attacker re-enter `supply()` after the balance was read and before it was written, double-counting collateral.
- Attack steps: 1. Register an ERC-1820 hook. 2. `supply(imBTC)`, then inside the hook call `withdraw`. 3. The outer supply writes a stale-plus-amount balance. 4. Borrow everything against the inflated collateral.
- Vulnerable pattern: token transfer in the middle of a state update; hook-bearing tokens (ERC-777, ERC-677 `transferAndCall`, ERC-1155 or ERC-721 safe-transfer callbacks).
- Target check: If the name registry mints an NFT using `_safeMint`/`onERC721Received`, or the wallet accepts token callbacks, can a callback re-enter payment or registration logic?
- PoC available: `src/test/2020-04/LendfMe_exp.sol`

### P-13 Cream Finance (AMP) — ERC-777-style hook reentrancy

- Source: https://rekt.news/cream-rekt-2 ; DeFiHackLabs "20210830 Cream Finance - Flashloan Attack + Reentrancy" | Date: 30 Aug 2021 | Loss: ~$18M
- Root cause: The AMP token's transfer hook let the borrower re-enter `borrow` before the debt was recorded.
- Attack steps: flash loan, supply, borrow AMP, re-enter through the hook to borrow ETH, repeat.
- Vulnerable pattern: a borrow or pay function that transfers before recording.
- Target check: same as P-12.
- PoC available: `src/test/2021-08/Cream_exp.sol`

### P-14 Fei/Rari Fuse — cross-function reentrancy through ETH send

- Source: https://rekt.news/fei-rari-rekt ; DeFiHackLabs "20220430 Rari Capital/Fei Protocol" | Date: 30 Apr 2022 | Loss: ~$80M
- Root cause: `borrow()` sent ETH with `call` before updating borrow state, and `exitMarket` was not protected by the same guard. The attacker re-entered and withdrew collateral.
- Attack steps: 1. Supply collateral. 2. Borrow ETH. 3. In the fallback, `exitMarket`, then redeem collateral. 4. Keep both.
- Vulnerable pattern: `nonReentrant` on some functions but not on sibling functions that read the same state.
- Target check: Is the reentrancy guard shared across all functions touching payment or request state (pay, cancel, refund, fee sweep, registry transfer)?
- PoC available: `src/test/2022-04/Rari_exp.sol`

### P-15 Read-only reentrancy (dForce / Sentiment / Conic via Curve)

- Source: https://rekt.news/dforce-network-rekt ; DeFiHackLabs "20230210 dForce - Read-Only-Reentrancy" (~$3.65M), "20230405 Sentiment" ($1M), "20230721 Conic Finance" (~$3.25M) | Date: Feb–Jul 2023
- Root cause: A `view` function (Curve `get_virtual_price`) was read during a callback, while the pool was mid-update, giving a manipulated price to a third protocol.
- Attack steps: 1. Remove liquidity from Curve so ETH is sent before the state update. 2. In the fallback, call the victim protocol, which reads the stale or inflated view. 3. Borrow or liquidate at the bad price.
- Vulnerable pattern: consuming another contract's view while it may be mid-execution; no reentrancy-lock check on view reads.
- Target check: Does any off-chain indexer or on-chain contract (fee calculation, limits, name resolution) read the target's wallet's views during a callback? Do the target's views guard against being read mid-payment?
- PoC available: `src/test/2023-02/dForce_exp.sol`, `src/test/2023-04/Sentiment_exp.sol`, `src/test/2023-07/Conic_exp.sol`

## B. Fees, rounding and accounting

### P-16 Euler — donation breaks solvency invariant

- Source: https://rekt.news/euler-rekt ; DeFiHackLabs "20230313 EulerFinance - Business Logic Flaw" | Date: 13 Mar 2023 | Loss: ~$197M (DeFiHackLabs: ~$200M)
- Root cause: `donateToReserves` lowered a user's eToken balance without a health check, allowing self-made bad debt that the attacker then liquidated at a discount.
- Attack steps: flash loan, deposit, mint leverage, donate to reserves to go underwater, liquidate yourself through a second contract, withdraw.
- Vulnerable pattern: any balance-reducing function with no invariant or health check.
- Target check: Is there any function that changes a payer's or wallet's accounted balance (donate, sweep, fee skim) without re-checking invariants such as spend limits?
- PoC available: `src/test/2023-03/Euler_exp.sol`

### P-17 Hundred Finance (2023) — empty-market donation and rounding

- Source: https://rekt.news/hundred-rekt2 ; DeFiHackLabs "20230415 HundredFinance" | Date: 15 Apr 2023 | Loss: $7M
- Root cause: A Compound-fork market with near-zero supply. Donating underlying inflated the exchange rate, and rounding in `redeemUnderlying` let the attacker withdraw almost everything while burning 1 wei of shares.
- Attack steps: 1. Mint 1 wei share in an empty market. 2. Donate a large amount directly to the contract. 3. Borrow against it. 4. Redeem with rounding in the attacker's favour.
- Vulnerable pattern: `balanceOf(address(this))` used in share price or accounting; division rounding toward the user.
- Target check: Does any accounting read `USDT.balanceOf(address(this))` (donatable) rather than internal bookkeeping? Do fee or share divisions round in the protocol's favour?
- PoC available: `src/test/2023-04/HundredFinance_2_exp.sol`

### P-18 Raft / Wise Lending / Onyx — precision-loss and donation inflation

- Source: https://rekt.news/raft-rekt ; DeFiHackLabs "20231110 Raft_fi" (~$3.2M), "20231013 WiseLending" (~$260K), "20231101 OnyxProtocol" (~$2M) | Date: Oct–Nov 2023
- Root cause: The same class as P-17. The share or index rate was manipulable by donation, and integer division rounded in the attacker's favour, repeated in a loop.
- Attack steps: inflate the rate, mint or redeem dust repeatedly so each round leaks a rounding unit, repeat N times.
- Vulnerable pattern: `mulDiv` without explicit rounding direction; loops allowing many tiny operations.
- Target check: For the fee `amount * bps / 10_000`, which way does it round, and can a user split payments to pay zero fee (see P-19)?
- PoC available: `src/test/2023-11/Raft_exp.sol`, `src/test/2023-10/WiseLending_exp.sol`, `src/test/2023-11/OnyxProtocol_exp.sol`

### P-19 Fee rounds to zero — fee bypass by splitting payments

- Source: Codehawks findings tagged "Fee can be bypassed": https://codehawks.cyfrin.io/c/2025-07-orderbook/s/318 ; Sablier https://codehawks.cyfrin.io/c/2024-10-sablier/s/295 ; Swan https://codehawks.cyfrin.io/c/2024-10-swan-dria/s/266 | Date: 2024–2025 | Severity: Low (as judged)
- Root cause: `fee = amount * rate / denom` rounds down to 0 for small amounts. Users split one large payment into many small ones and pay no protocol fee.
- Attack steps: 1. Find `amount < denom / rate` (for example 33 units at 3%). 2. Pay in many sub-threshold chunks. 3. Fee is zero.
- Vulnerable pattern: no minimum fee; no minimum payment size; fee computed per call.
- Target check: With USDT at 6 decimals and the target's fee bps, what is the largest payment that pays 0 fee? On TRON, does energy cost per transaction make splitting uneconomic, or can a batch-pay function split for free? Is there a minimum fee or `ceilDiv`?
- PoC available: none (contest findings).

### P-20 Fee recipient and fee config manipulation (governance or setter abuse)

- Source: DeFiHackLabs "20261025 Yapeswap" — zero-quorum DAO moved `feeToSetter`, then re-pointed the registry to drain pairs (https://github.com/SunWeb3Sec/DeFiHackLabs, README) | Date: 25 Oct 2026 | Loss: see DeFiHackLabs **(amount not extracted)**
- Root cause: The fee-setter role was reachable through weak governance (quorum 0). With it the attacker re-pointed where funds flowed.
- Attack steps: 1. Buy dust governance tokens. 2. Pass a proposal setting `feeToSetter` to the attacker. 3. Re-point the registry or vault. 4. Force a rebalance into an attacker vault.
- Vulnerable pattern: a mutable fee recipient or fee rate with weak access control; no timelock or bound on fee bps; fee recipient set per call by user input.
- Target check: Who can change the treasury address and fee bps? Is there a hard cap on bps and a timelock? Can a payment's caller supply the fee recipient? Can the fee be set above 100% so it reverts payments (DoS), or set to the payee to skip the fee?
- PoC available: in DeFiHackLabs `src/test/2026-10/` **(file name not verified)**

### P-21 Dust and griefing on payment requests

- Source: TRM Labs on TRON dusting, showing near-free micro-transactions are cheap at scale: https://www.trmlabs.com/resources/blog/understanding-address-poisoning-on-the-tron-blockchain | Date: 22 Oct 2025 | Severity: Low to Medium (design)
- Root cause: Cheap bandwidth on TRON lets attackers create very large numbers of tiny on-chain objects such as requests, dust payments and fake events.
- Attack steps: 1. Spam `requestPayment` to a victim or merchant with lookalike memos or names. 2. Victim UI or indexer floods; unbounded arrays make the victim's functions run out of energy.
- Vulnerable pattern: unbounded per-user arrays (`pendingRequests[user].push`), loops over them, no minimum amount or anti-spam deposit.
- Target check: Can anyone create a payment request to any wallet? Is there a per-wallet cap, minimum amount, or allowlist? Does any on-chain function iterate over a victim's requests?
- PoC available: none.

## C. Name registries

### P-22 ENS — commit-reveal not bound to owner (front-running registration)

- Source: ConsenSys Diligence ENS Permanent Registrar audit, issue 3.3 (Critical, fixed in ensdomains/ethregistrar#18): https://github.com/ConsenSys/ens-audit-report-2019-02 | Date: Feb–Mar 2019 | Severity: Critical
- Root cause: `makeCommitment(name, secret)` did not include `owner`. Once `register(name, owner, secret)` was in the mempool, anyone could reuse the revealed secret with their own address.
- Attack steps: 1. Alice commits. 2. Alice broadcasts `register(..., Alice, secret)`. 3. Eve copies the secret and calls `register(..., Eve, secret)` with higher fee. 4. Eve gets the name.
- Vulnerable pattern: commitment hash missing `owner`/`msg.sender`/resolver data; no minimum commitment age; registration in one transaction with no commit.
- Target check: How does the target's name registry stop front-running or sniping of a name? TRON has no public mempool auctions like Ethereum, but transactions are visible to SRs and nodes before inclusion. Does the commitment bind name + owner + secret, with min and max age?
- PoC available: example in the audit text.

### P-23 ENS — price oracle overflow allows free registration

- Source: same ConsenSys report, issue 3.2 (Critical): https://github.com/ConsenSys/ens-audit-report-2019-02 | Date: 2019 | Severity: Critical
- Root cause: `price = duration * rentPrice` with no overflow check (pre-0.8 Solidity). A large `duration` wraps to a price of 0.
- Attack steps: call register with `duration = 2**256 / rentPrice`.
- Vulnerable pattern: price or fee math in `unchecked {}` blocks or with old compilers; user-controlled `duration`.
- Target check: Any `unchecked` arithmetic in name pricing, fee or expiry (`block.timestamp + duration`) math? Is the TRON solc version 0.8+ with checked math?
- PoC available: none.

### P-24 ENS — silent failure instead of revert in `register`

- Source: same report, issue 3.14 (Minor) | Date: 2019 | Severity: Minor
- Root cause: An invalid or expired commitment refunded and returned silently. Callers such as other contracts or wallets could not tell that registration failed.
- Attack steps: n/a (integration bug: a payer thinks a name was registered or paid).
- Vulnerable pattern: `if (bad) { refund; return; }` in a payable function.
- Target check: Do registry or payment functions ever return silently on failure? Combined with P-01, is any "success" inferred from no revert alone?
- PoC available: none.

### P-25 ENS NameWrapper — reentrancy and fuse bypasses (Code4rena 2022-07)

- Source: https://code4rena.com/reports/2022-07-ens (H-01, H-02, H-03, M-05, M-13) | Date: Jul 2022 | Severity: 3 High, 13 Medium
- Root cause: H-01: the `onERC1155Received` callback in `_transferAndBurnFuses` re-entered before owner and fuses were set, letting the attacker fake a wrapped subdomain. H-03 / M-07: parent unwrap-and-rewrap reset child protections. M-05: DNSSEC suffix check ignored label boundaries (forged trust chain). M-13: a resolver callback in `register` let the caller mint extra records free.
- Attack steps (H-01): 1. Wrap a name to the attacker's contract. 2. In `onERC1155Received`, change ENS owner or fuses. 3. The wrapper's state now disagrees with the registry, so the attacker controls a name the wrapper believes is locked.
- Vulnerable pattern: callbacks (`_safeMint`, `onERC1155Received`) before final state writes; string or label comparisons not on label boundaries; arbitrary resolver `call` during registration.
- Target check: Does the target's registry mint NFTs or invoke resolver or receiver callbacks during register or transfer? Do label comparisons and parent/child checks respect boundaries? Can `register` call an arbitrary user contract?
- PoC available: in the C4 report text.

### P-26 Homoglyphs, zero-width characters and normalization (ENSIP-15)

- Source: https://discuss.ens.domains/t/zero-width-characters-pose-a-security-risk-and-existential-threat-to-ens/476 (17 Apr 2021); ENSIP-15 normalisation spec https://docs.ens.domains/ensip/15/ (the `adraffy/ensip-15` bug-bounty-program.md file is gone; the repo itself is still at https://github.com/adraffy/ensip-15) ; SEAL guidance https://frameworks.securityalliance.org/ens/name-handling-normalization.html ; ENS audit-competition medium finding (validators accept homoglyphs and bidi or control characters): https://immunefi.com/audit-competition/audit-competition-ens/scope/ | Severity: Medium (design)
- Root cause: Names with invisible (ZWJ/ZWNJ) or confusable characters render identically to legitimate names. ENS cannot revoke them because it has no admin. Spoofs of vitalik.eth, visa.eth and others were registered.
- Attack steps: 1. Register `alice` + U+200C, or Cyrillic "а". 2. Share it. 3. Payer resolves the spoof and pays the attacker.
- Vulnerable pattern: the registry accepts any UTF-8 bytes; normalization done only in the UI; on-chain and off-chain normalization differ.
- Target check: Does the on-chain registry enforce a strict charset (for example `[a-z0-9-]`, length bounds, no leading or trailing hyphen) so every client agrees? If Unicode is allowed, is normalization enforced on-chain or only in the app? Can two visually identical names exist?
- PoC available: none.

### P-27 ENS label containing a dot — subdomain spoofing in metadata/marketplaces

- Source: Hacxyk, "How we spoofed ENS domains for $15k" — http://web.archive.org/web/20250421092052/https://medium.com/@hacxyk/how-we-spoofed-ens-domains-52acea2079f6 (archived copy read 2026-12-14; medium.com returns 403 to automated clients) | Date: **16 Apr 2022** | Bounty: **$15K**, stated in the article's own title and TL;DR ("We found a flaw that allowed us to spoof Ethereum domain names and received a $15k bounty")
- Root cause: A label could itself contain "." so `a.b.eth` (one label) looked like subdomain `a` of `b.eth`. The metadata service did not flag it.
- Attack steps: register a dotted label that impersonates a subdomain of a trusted name, then list or sell or receive payments.
- Vulnerable pattern: no on-chain label character validation; off-chain display joins labels with ".".
- Target check: Does the target's registry reject "." and other separators inside a label? If the target supports subnames, is the parent/child relationship stored, not inferred from the string?
- PoC available: none.

### P-28 Expired-name re-registration (dropcatching) — payments to stale names

- Source: Muzammil, Wu, Balasubramanian and Nikiforakis (Stony Brook University), "Panning for gold.eth: Understanding and Analyzing ENS Domain Dropcatching", IMC '24, 4–6 Nov 2024, DOI 10.1145/3646547.3689009, https://www.securitee.org/files/ens_domains_imc2024.pdf ; ENS `.eth` registrar docs on expiry and the grace period https://docs.ens.domains/registry/eth/ (the support article on recovering a name after a wallet hack has been withdrawn and is not archived) | Date: Nov 2024 | Loss: from a dataset of 3.1M ENS names and 9.7M Ethereum transactions, 241K names were re-registered by a new owner after expiry. By the paper's own conservative method, **2,633 transactions** (1,617 counting non-custodial senders only) appear to have been intended for the previous owner and went to the new one, from 201 unique senders, **averaging 1,877 USD each** (1,944 USD across the non-custodial subset). Separately — and this is a different number that is easy to conflate with the one above — 91% of addresses that re-registered an expired name profited, and the **average profit per dropcatched name was 4,700 USD**; that figure is the attacker's gain per domain, not the amount per misdirected payment. Pre-expiry income averaged 69,980 USD for re-registered names against 21,400 USD for expired-but-not-re-registered controls (Table 1). Figures read from the paper directly, 2026-12-14.
- Root cause: Names expire and anyone can re-register them. Payers and integrations keep resolving the name and pay the new owner. Old address records or approvals can linger.
- Attack steps: 1. Watch for expiring names that receive payments. 2. Register at expiry. 3. Set address to attacker. 4. Receive incoming payments.
- Vulnerable pattern: expiry with no grace period or premium; resolver records not cleared on re-registration; clients caching name→address. For contrast, ENS itself has both brakes and the losses above happened anyway: a 90-day grace period in which only the old owner may renew, then a temporary premium starting at 100M USD that decays to 0 over 21 days (a Dutch auction). So a grace period plus a premium raises the attacker's cost — it does not close the hole, because the misdirection comes from senders who never learn the name changed hands.
- Target check: Do the target's names expire? If so, is there a grace period (ENS uses 90 days as a benchmark), are records wiped on re-registration, and does the app warn when a name changed owner recently? Can a payment request store a name rather than the resolved address at creation time? Does any integration cache name→address without a TTL tied to the expiry?
- PoC available: none.

## D. TRON/TVM-specific incidents and issues

### P-29 TRON "malicious multisig" — account-permission takeover

- Source: SlowMist https://slowmist.medium.com/beginners-guide-to-web3-security-risk-of-wallet-being-maliciously-multi-signed-fb5a9269ed87 ; Cointelegraph (AMLBot data) https://cointelegraph.com/magazine/tron-addresses-risk-silent-hijacking | Date: Q4 2024 wave, reported 21 Jan 2025 | Loss: 2,130 wallets compromised in Q4 2024 holding ~$31.5M; ~14,545 wallets at risk (AMLBot)
- Root cause: TRON accounts have native Owner/Active/Witness permissions. With a leaked key or a phished signature, an attacker sends `AccountPermissionUpdateContract` (100 TRX fee), adding their key or moving Owner/Active to themselves with threshold 1. Deposits still arrive, but the victim cannot spend.
- Attack steps: 1. Obtain the key or a signature over a permission-update transaction (phishing dApp). 2. Update permissions. 3. Wait for the balance to grow. 4. Drain.
- Vulnerable pattern: (off-contract) wallet UIs signing raw TRON transactions without decoding `AccountPermissionUpdateContract`. On-contract: any trust in an EOA "owner" key that can be silently re-permissioned.
- Target check: The target's smart wallet is a contract, so it has no native permissions. Do the deployer, owner, admin or treasury EOAs have multisig permissions set, and are they monitored for permission changes? Does the target's relayer or app ever ask users to sign raw TRON transactions that could be permission updates?
- PoC available: none (protocol feature).

### P-30 TRON native multisig verification bug (0d / dWallet Labs)

- Source: https://crypto.news/security-firm-exposes-500m-vulnerability-in-trons-multisig-accounts/ | Date: reported to bounty 19 Feb 2023; disclosed 30–31 May 2023 | Loss: none ($500M+ at risk) | Severity: Critical (protocol)
- Root cause: Multisig verification counted signatures, not distinct signer addresses. One signer could produce several valid ECDSA signatures over the same message with different nonces and meet the threshold alone. Fixed by checking against the address list.
- Attack steps: 1. Be one signer of an M-of-N account. 2. Sign the same transaction M times with different random nonces. 3. Submit, and the threshold is met.
- Vulnerable pattern: in the target's contracts, `require(sigs.length >= threshold)` with no dedupe of recovered signers and no sorted-unique check; ECDSA malleability (high-s) not rejected.
- Target check: Any guardian, recovery or multi-signer check: are recovered signers required to be unique (strictly increasing addresses)? Is `s` restricted to the lower half? Does the target use precompile 0x0a `ValidateMultiSign` or 0x09 `BatchValidateSign`, and does the target understand their semantics?
- PoC available: none.

### P-31 Address poisoning on TRON (dust TRX, lookalike vanity addresses)

- Source: TRM Labs https://www.trmlabs.com/resources/blog/understanding-address-poisoning-on-the-tron-blockchain | Date: 22 Oct 2025 | Loss: campaign-level; example dust address ~920 transactions. The ~$50M Dec 2025 poisoning loss reported by SlowMist was on Ethereum, not TRON (https://cointelegraph.com/news/address-poisoning-copy-paste-mistake-50m-usdt-loss)
- Root cause: Users copy addresses from history. Bots send dust from vanity addresses matching first and last characters within seconds (~18 s in TRM's example) of real activity.
- Attack steps: 1. Watch USDT transfers. 2. Generate a vanity address matching the counterparty prefix and suffix. 3. Dust the victim. 4. Victim copies the wrong address.
- Vulnerable pattern: UI showing truncated addresses; history lists including unsolicited transfers.
- Target check: The name registry is a mitigation. Does the app hide or flag unsolicited inbound transfers and payment requests from unknown senders? Does the target display full addresses or names on confirm?
- PoC available: none.

### P-32 TRC-20 `transferFrom` zero-amount transfer scam

- Source: SlowMist, "Be Wary of the TransferFrom Zero Transfer Scam" https://slowmist.medium.com/slowmist-be-wary-of-the-transferfrom-zero-transfer-scam-c64ba0e3bc4d (archived copy read 2026-12-14 at http://web.archive.org/web/20250811225033/ , medium.com being 403 to automated clients) | Date: **1 Dec 2022** | Loss: n/a (enables P-31)
- Root cause: Standard TRC-20s, including USDT, let anyone call `transferFrom(victim, lookalike, 0)` with zero allowance. That emits a genuine `Transfer` event from the victim, polluting the victim's own history with the attacker's lookalike as recipient.
- Attack steps: 1. Call `USDT.transferFrom(victim, lookalike, 0)`. 2. The victim sees an "outgoing" 0 USDT to the lookalike and later copies it.
- Vulnerable pattern: indexers or UIs treating any `Transfer` event as user-initiated; the target's contracts emitting payment events for zero amounts.
- Target check: Do the target's contracts reject zero-amount payments and requests? Does the target's indexer or Postgres history filter 0-value and third-party-initiated `transferFrom` events?
- PoC available: none.

### P-33 TRON approval phishing — "address" that is a URL, and fake TronLink

- Source: SlowMist https://slowmist.medium.com/new-scam-alert-beware-of-phishing-urls-disguised-as-transfer-addresses-95f094427364 ; SlowMist fake TronLink extension https://slowmist.medium.com/threat-intelligence-analysis-of-a-fake-tronlink-chrome-extension-phishing-campaign-768e8c0e8fb6 | Date: 2024–2025 | Loss: example drain address received >3,827 USDT (per SlowMist)
- Root cause: The victim is led to a site where "Confirm" signs a USDT `approve` (or `increaseApproval`) to the attacker, who then drains with `transferFrom`.
- Attack steps: 1. Lure with a fake payment page. 2. Get `approve(attacker, max)`. 3. `transferFrom` all USDT.
- Vulnerable pattern: wallet UIs that don't decode approve; infinite approvals.
- Target check: Can the target's smart wallet sign or execute an arbitrary `approve` from a dApp request? Does the passkey prompt decode the call (spender, amount)? Is there a per-spender allowance limit or deny-list in the wallet?
- PoC available: none.

### P-34 Chainflip TRON USDT vault — memo-handling double payout

- Source: https://crypto.news/chainflip-loses-736442-usdt-in-tron-exploit/ ; https://cryptoslate.com/chainflip-to-reset-tron-usdt-provider-balances-to-zero-following-736000-exploit/ | Date: ~12–13 Sep 2026 | Loss: 736,442.17 USDT
- Root cause: Per Chainflip, a malformed TRON memo in its deposit handling (not TRON or the USDT contract) caused six withdrawals to be paid twice. Reports say the same deposit was repeated about 8 times in ~90 minutes with altered memos. Full post-mortem pending.
- Attack steps (per reports): 1. Deposit USDT on TRON with a crafted memo. 2. The off-chain witnessing logic treats variants as distinct deposits or payouts. 3. Duplicate payouts drain the vault.
- Vulnerable pattern: off-chain watchers keyed on memo or `data` text instead of (txid, log index); no idempotency on payouts.
- Target check: Does the target's sandbox backend, Postgres indexer or any relayer credit or act on TRON transfers keyed by memo or by anything other than (tx hash, event index)? Are request settlements idempotent on-chain (request ID marked paid before transfer)?
- PoC available: none.

### P-35 Smart-wallet signature replay — Argent-style module without nonce (2026)

- Same incident as **W-24 (precedents-wallets.md)**. The full entry is there; this ID is kept so references to it still resolve.

### P-36 Energy cost model — deployer energy drain and caller DoS

- Source: TRON docs https://developers.tron.network/docs/paying-for-resources ; Dwellir USDT energy note https://www.dwellir.com/blog/tron-energy-usdt-transfers | Date: current docs | Severity: Medium (design)
- Root cause: With `consume_user_resource_percent < 100`, the deployer pays part of every call's energy, up to `origin_energy_limit`, from its staked energy. The protocol default when unset is 0 (deployer pays all); TronWeb fills in 100. Dynamic Energy multiplies cost up to 4.4x for heavily used contracts. A USDT transfer to an address with no USDT costs much more energy. The target's simulation showed `energy_used` 64,285 with `energy_penalty` 49,635. If energy or `fee_limit` runs out, the transaction reverts with `OUT_OF_ENERGY` and energy is still charged.
- Attack steps: 1. Spam cheap calls on a contract whose deployer subsidizes energy to burn the deployer's energy. 2. Or push payees to fresh addresses so payouts exceed a fixed `fee_limit` and revert.
- Vulnerable pattern: deploy scripts not setting `userFeePercentage` and `originEnergyLimit` explicitly; hard-coded `fee_limit` in relayers; loops whose cost depends on attacker-controlled recipients.
- Target check: What `consume_user_resource_percent` and `origin_energy_limit` did the target deploy with on Nile, and what will mainnet use? Does a relayer or sponsor pay energy for user operations, and can an attacker make it burn TRX at will?
- PoC available: none.

### P-37 TRX transfers that bypass `receive`/`fallback` (forced balance)

- Source: https://developers.tron.network/docs/tvm-vs-evm ("TransferContract bypasses the contract's fallback function"); https://developers.tron.network/docs/migrating-eth-contracts-to-tron ("Do not rely solely on events from receive or fallback…") | Severity: Medium (design)
- Root cause: A plain TRX `TransferContract` to a contract runs no code, like EVM `selfdestruct` force-feeding but available to anyone at any time. Accounting based on `address(this).balance` or on receive events is wrong.
- Attack steps: 1. Send TRX directly to the wallet or escrow. 2. Balance-based invariants (`balance == sum(deposits)`) break, or strict-equality checks DoS.
- Vulnerable pattern: `require(address(this).balance == x)`, crediting deposits only in `receive()`.
- Target check: Does any TRX accounting rely on `address(this).balance` or `receive()` events? Same question for TRC-10 (`CALLTOKENVALUE`), and for USDT `balanceOf(this)` (donations, P-17).
- PoC available: none.

### P-38 CREATE2 prefix 0x41 — wrong counterfactual wallet address

- Source: https://developers.tron.network/docs/tvm-vs-evm ; https://developers.tron.network/docs/migrating-eth-contracts-to-tron ("Do not use the Ethereum @openzeppelin/contracts/utils/Create2.sol implementation to predict a TRON CREATE2 address") | Severity: High if funds are sent to predicted addresses
- Root cause: TVM CREATE2 is `keccak256(0x41 ++ deployer ++ salt ++ keccak256(init_code))[12:]`, not `0xff`. OpenZeppelin `Create2.computeAddress` and ethers `getCreate2Address` return addresses nobody controls. Plain `CREATE` addresses also use a different derivation (root transaction ID plus an internal nonce), so EVM-formula predictions are wrong.
- Attack steps: 1. Factory or SDK predicts a wallet address with the 0xff formula. 2. Users fund it. 3. The deployed wallet lands elsewhere, so funds are stuck at an address with no code and no key. Or, if the salt is not bound to the owner, an attacker deploys first at the real address (front-run wallet creation).
- Vulnerable pattern: `Create2.computeAddress`, `bytes1(0xff)` in assembly, off-chain `getCreate2Address`; salt not including owner or passkey public key.
- Target check: Does the wallet factory or SDK predict addresses? Is the prediction tested on Nile against the actual deployed address? Is the salt bound to the owner credential so nobody else can claim it?
- PoC available: none.

### P-39 Fake USDT and fake TRC-20 tokens, and token-name phishing on TRON

- Source: TRM Labs (fake tokens with phishing links in names or memos) https://www.trmlabs.com/resources/blog/understanding-address-poisoning-on-the-tron-blockchain ; Bitquery listing of a "USDT (Flash USDT)" token on TRON: https://dexrabbit.bitquery.io/tron/token/TJTpR5bsnex31wuX1NKNCajyRDPQJZe1Tr | Severity: Medium (integration)
- Root cause: Any contract can call itself "Tether USD / USDT". Integrations that whitelist by symbol or name, or accept any token in a payment request, can be fooled.
- Attack steps: 1. Deploy a token named USDT. 2. Pay a merchant or request with the fake. 3. A UI or indexer shows "USDT received", and goods or credit are released.
- Vulnerable pattern: token identity by `symbol()`/`name()`; payment requests storing a token address supplied by the payer.
- Target check: Is the USDT address hard-pinned per network (Nile vs mainnet) in contracts and backend? Can a payment request be satisfied in a token other than the pinned one?
- PoC available: none.

### P-40 `chainid` and TIP-712 domain on TRON — replay between Nile and mainnet

- Source: https://developers.tron.network/docs/tvm-vs-evm (CHAINID governed by chain parameter #71; Mainnet 728126428, Shasta 2494104990, Nile 3448148188); migration guide ("mismatched Chain IDs break signature verification in TIP-712-style schemes… signatures may replay across networks"); TIP-712 https://github.com/tronprotocol/tips/blob/master/tip-712.md (address type encoded as uint160 without the 0x41 prefix) | Severity: High if unbound
- Root cause: TVM `CHAINID` is derived from the genesis block ID rather than a registry constant. TIP-712 address encoding drops 0x41. An off-chain signer that uses a different chainId or address encoding from `block.chainid` produces signatures that either never verify (DoS) or verify on the wrong network.
- Attack steps: 1. Take a signed operation from Nile (or the sandbox). 2. Submit on mainnet if the domain lacks chainid or `verifyingContract`, or if both deployments share a domain.
- Vulnerable pattern: hard-coded chainId constants; domain separator cached at deploy without re-checking; address encoded as 21 bytes in the struct hash.
- Target check: Does the wallet's signature domain use `block.chainid` and `address(this)`? Is there a test proving that a Nile signature fails on a local deployment under `vm.chainId(728126428)`? Does the frontend or SDK encode addresses as uint160 (no 0x41)?
- PoC available: none.

---

## TVM vs EVM differences that matter for security

- **TRON USDT `transfer` returns `false` on success.** This is token behaviour rather than VM behaviour, but it is the biggest practical difference for a USDT-TRC20 wallet: OpenZeppelin `SafeERC20.safeTransfer` reverts on it. Evidence: P-01 (mainnet simulation, 2026-11-26) and JustLend `CErc20.sol` special case. https://github.com/justlend/justlend-protocol/blob/master/contracts/CErc20.sol
- **TRX `TransferContract` bypasses `receive`/`fallback`.** Contracts can receive TRX with no code running, so don't do accounting from `receive` or `address(this).balance`. https://developers.tron.network/docs/tvm-vs-evm
- **CREATE2 uses prefix `0x41`, not `0xff`.** OpenZeppelin `Create2.sol` predicts wrong TRON addresses. `CREATE` addresses are derived from the root transaction ID plus an internal nonce, not the EVM sender and nonce. https://developers.tron.network/docs/migrating-eth-contracts-to-tron
- **CHAINID is set by chain parameter #71.** Mainnet 728126428, Shasta 2494104990, Nile 3448148188. Without the gate, the full genesis block ID is returned. Bind signatures to `block.chainid` and verify that client and contract values match. https://developers.tron.network/docs/tvm-vs-evm
- **Addresses are 20 bytes in the VM and 21 bytes (0x41 prefix, Base58Check) outside it.** TIP-712 encodes `address` as uint160 with no prefix. Off-chain/on-chain mismatch breaks signature verification or name→address mapping. https://github.com/tronprotocol/tips/blob/master/tip-712.md
- **No account nonce.** Replay protection for native transactions is TAPOS plus a ~60 s expiration. Contracts must keep their own nonces for meta-transactions and passkey operations (see P-35). https://developers.tron.network/docs/tvm-vs-evm
- **`block.difficulty`/`PREVRANDAO` and `GASLIMIT` return 0, and the blob opcodes return 0.** No randomness from these. https://developers.tron.network/docs/tvm-vs-evm
- **`GASPRICE` and `BASEFEE` both return `energyPrice` (100 sun on mainnet).** There is no EIP-1559 and no priority fee. https://developers.tron.network/docs/migrating-eth-contracts-to-tron
- **`SELFDESTRUCT` doesn't delete code or storage when the restriction gate is on.** It only moves the balance, and it reverts under some staking conditions. Never use it for upgrades or cleanup. https://developers.tron.network/docs/tvm-vs-evm
- **Precompile differences.** 0x09 is `BatchValidateSign` (not Blake2F); calls expecting Blake2F fail. 0x03 legacy "Ripemd160" is not RIPEMD-160; the real one is `EthRipemd160` at 0x00020003, gated by chain parameter #60. 0x0a is `ValidateMultiSign`. https://developers.tron.network/docs/migrating-eth-contracts-to-tron . Two things this entry used to leave open have since been measured on-chain and are recorded in `chains/tron.md`, which supersedes what follows from the docs page alone. **`ecrecover` (0x01):** the docs page says nothing about it, but there is a real difference — it returns the correct signer while the 32-byte word holds `0x41` at byte 11 (`…0041<20-byte address>`), so raw-assembly ECDSA code comparing `mload(0)` to an address without masking to 160 bits fails. It also accepts high-s, and on `r=s=0` returns success with empty returndata. **P-256 at 0x100:** it is **present** on both Nile and mainnet, not absent — a valid signature returns `…01`. It does not enforce low-s, and on a wrong message or short input returns success with empty returndata, so a wrapper must require `returndatasize() == 32 && mload == 1` rather than trusting `success`. Do not repeat the older reading that the precompile has to be confirmed before use.
- **Energy instead of gas.** There is an 80 ms CPU-time cap per execution: `OUT_OF_TIME` even with energy left, so heavy loops and on-chain P-256 math are at risk. `OUT_OF_ENERGY` still charges the energy used. https://developers.tron.network/docs/tvm-vs-evm ; https://developers.tron.network/docs/paying-for-resources
- **Deployer and caller energy split (`consume_user_resource_percent`, `origin_energy_limit`).** The protocol default when unset is 0 (deployer pays); TronWeb defaults to 100. Set it explicitly. https://developers.tron.network/docs/paying-for-resources
- **Dynamic Energy.** Popular contracts get an energy multiplier of up to 4.4x (parameters #72–#75), which breaks fixed `fee_limit` budgets. https://developers.tron.network/docs/paying-for-resources
- **Account activation.** A direct transfer to an unactivated address costs 1 TRX (via a transaction), or adds 25,000 energy when a contract activates it. A USDT transfer to an empty holder carries a large energy penalty (observed 49,635). https://developers.tron.network/docs/paying-for-resources
- **TRC-10 opcodes** (`CALLTOKEN` 0xd0, `TOKENBALANCE` 0xd1, `CALLTOKENVALUE` 0xd2, `CALLTOKENID` 0xd3). A payable function can receive TRC-10 value that the code does not account for. https://developers.tron.network/docs/tvm-vs-evm
- **Native account permissions** (Owner/Active/Witness, `AccountPermissionUpdateContract`). EOAs used as admin or treasury can be silently re-permissioned (P-29). Earlier native multisig verification had a duplicate-signature bug (P-30). https://slowmist.medium.com/beginners-guide-to-web3-security-risk-of-wallet-being-maliciously-multi-signed-fb5a9269ed87
- **Hardfork-gated opcodes** (Constantinople/Istanbul/London/Shanghai/Cancun gates). Until a gate is enabled, the opcodes are `ILLEGAL_OPERATION`, so compile with the TRON solc and pin the EVM version (for example avoid `PUSH0`/`MCOPY` unless the gate is confirmed on Nile and mainnet). https://developers.tron.network/docs/tvm-vs-evm
- **Simulation caveat.** `triggerconstantcontract` can report `result: true` for calls that would revert. Check `constant_result`, logs and `ret`, not just `result`. https://www.dwellir.com/docs/tron/trc20-transfer

---

## Top 10 most relevant to a TRON USDT payments wallet

1. **P-01** TRON USDT `transfer()` returns false: SafeERC20 bricks payouts; ignoring return values for every token reopens P-04.
2. **P-35** Smart-wallet signature replay (no nonce, deadline overflow): bind every passkey operation to nonce, wallet, chainid and deadline.
3. **P-40** chainid and TIP-712 domain: Nile↔mainnet replay and 0x41 address encoding.
4. **P-02** USDT blacklist, pause and deprecate: treasury or payee blacklisting DoSes atomic "pay + fee" flows.
5. **P-07 / P-08** (Transit, Socket) arbitrary call or `transferFrom(from≠msg.sender)` against standing approvals: the wallet `execute` and payment-pull paths.
6. **P-19** Fee rounds to zero or fee bypass by splitting, plus **P-20** fee recipient or bps setter abuse.
7. **P-22 / P-26 / P-27** Name registry front-running, homoglyph or zero-width and dotted-label spoofing: charset enforced on-chain, commitment bound to owner.
8. **P-38** CREATE2 0x41 prefix: wrong counterfactual wallet addresses, plus salt not bound to the owner.
9. **P-37 + P-17** Forced TRX or USDT donations break balance-based accounting: use internal bookkeeping only.
10. **P-34** Chainflip TRON USDT double payout: idempotent settlement keyed by (tx hash, log index) in the backend and indexer, and on-chain "mark paid before transfer".

(Close runners-up: P-03 latent USDT fee switch, P-29 TRON permission hijack of admin/treasury EOAs, P-36 energy-sponsor drain, P-28 expired-name re-registration.)
