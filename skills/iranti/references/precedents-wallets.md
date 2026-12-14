# Smart wallets, account abstraction, passkeys and signature verification

Precedent library. Compiled 2026-11-26.
Sources are audit reports, advisories, post-mortems and DeFiHackLabs PoCs.
Citations re-verified 2026-12-14. Every claim is either read from a cited source or accompanied by a plain statement of what could not be established and why; there is no "(unverified)" shorthand to scan for.
DeFiHackLabs PoC paths are relative to https://github.com/SunWeb3Sec/DeFiHackLabs/tree/main/src/test/

Sections:

- A. Passkey / WebAuthn / P-256 (W-01 to W-08)
- B. RSA verifiers (W-09 to W-10)
- C. Smart-wallet audits and incidents (W-11 to W-24)
- D. Signature classics: replay, malleability, ecrecover, ERC-1271, domains (W-25 to W-35)
- Top 10 for a passkey smart wallet (end)

---

## A. Passkey / WebAuthn / P-256

> TRON behaviour measured on-chain is recorded in `chains/tron.md` and overrides anything below that disagrees with it. That file is the authority for TVM semantics; where this one restates TVM behaviour, it has been reconciled with it as of 2026-12-14.

### W-01 FreshCryptoLib `ecAff_isOnCurve` accepted non-canonical public keys (x+p, y+p)

- Source: https://github.com/rdubois-crypto/FreshCryptoLib/pull/65 , https://github.com/rdubois-crypto/FreshCryptoLib/pull/66 , https://github.com/rdubois-crypto/FreshCryptoLib/pull/60 | Apr 2024 (PR #60 Feb 2024) | Severity: not rated (found by Base/Coinbase team while building Smart Wallet)
- Root cause: The on-curve check only rejected `(0,0)` and `(p,p)`, and all later maths ran mod p. Coordinates `x+p` or `y+p` (still < 2^256) were accepted as distinct keys equal mod p. An earlier bug (PR #60) used `||` where `&&` was needed in the same check.
- Attack steps:
  1. Attacker generates a normal P-256 key pair and a signature for a message.
  2. Presents public key `(x+p, y)`, `(x, y+p)` or `(x+p, y+p)`. Each passes `ecAff_isOnCurve` and verifies the same signature.
  3. Anything keyed by the raw `(x,y)` (owner registry, "key already registered" check, key-hash ID) treats them as different keys. The PR says one signature yields "up to three additional public keys".
- Vulnerable pattern: on-curve checks that do not require `x < p && y < p`; identity checks like `x == 0 && y == 0` without `% p`; key IDs = `keccak256(x,y)` with no canonical-range check.
- Target check: Where the target stores a passkey `(x,y)` (factory create, add-owner, recovery), does the target reject `x >= p || y >= p` and the point at infinity, and confirm the point is on the curve? Which FCL/Daimo/OZ/Solady version is vendored, and does it include PRs #60/#65/#66?
- PoC available: test inside PR #65 body (`testDuplicatePublicKey`); no DeFiHackLabs PoC.

### W-02 FreshCryptoLib edge cases: Q = -G infinite loop, H = 0 in Shamir-Strauss

- Source: https://github.com/rdubois-crypto/FreshCryptoLib/pull/61 , https://github.com/rdubois-crypto/FreshCryptoLib/pull/56 , https://github.com/rdubois-crypto/FreshCryptoLib/pull/51 | Dec 2023 – Feb 2024 | Severity: not rated (PR #51 by a Safe engineer)
- Root cause: `ecZZ_mulmuladd` mishandled special inputs. With `Q = -G` and `u = v = 1` the MSB search loop never ended. With private key `n-1` (H = 0) the loop skipped needed work, so a valid signature could fail.
- Attack steps:
  1. Attacker registers or supplies the public key `-G` (or crafts inputs reaching `u == v == 0`).
  2. Any verification against it burns all gas (infinite loop), so verification reverts instead of returning false.
  3. In ERC-4337 or batch flows a reverting verifier can grief bundlers, block a batch, or lock a wallet whose only key hits the case.
- Vulnerable pattern: hand-rolled EC loops in assembly; verifier that can revert instead of returning `false`; no Wycheproof vector tests.
- Target check: Does the target's P-256 verifier return `false` (never revert or loop) for `Q = ±G`, `r`/`s` = 0 or >= n, and key `n-1`? Does the target run the Wycheproof secp256r1 vectors in CI against the exact deployed bytecode?
- PoC available: test cases in PR #51 and #61; none in DeFiHackLabs.

### W-03 RIP-7212 P256VERIFY precompile: empty return for "invalid" and for "no precompile"

- Source: https://github.com/ethereum/RIPs/blob/master/RIPS/rip-7212.md , https://ethereum-magicians.org/t/eip-7212-precompiled-for-secp256r1-curve-support/14789/96 , https://eips.ethereum.org/EIPS/eip-7951 | spec changed 25 Apr 2024; EIP-7951 2025 | Severity: design hazard
- Root cause: An invalid signature returns empty data. A `staticcall` to an address with no code also succeeds with empty data. So "chain has no precompile" and "signature invalid" look the same. EIP-7951 also notes the original RIP-7212 did not check whether the recovered point R' is the point at infinity.
- Attack steps:
  1. Contract calls `0x100` and treats `success == true` as valid, or decodes the return without a length check.
  2. On a chain without the precompile (or a different address/ABI), every signature "passes". Or the code falls back to software only when `success == false`, which never happens, so verification silently fails closed for everyone (bricking).
- Vulnerable pattern: `staticcall(gas(), 0x100, ...)` without `returndatasize() == 32 && mload(0) == 1`; precompile-first-then-fallback logic keyed on `success`; hard-coded precompile address assumed on every chain.
- Target check: TVM (TRON Nile and mainnet) — is a P-256 precompile present at all, at what address, with what return format? If the target calls any precompile address, does the target require exactly 32 bytes equal to 1? Is there a software fallback, and what triggers it?
- PoC available: none.

### W-04 P-256 signature malleability (high-s) — precompile and NIST verify accept both s and n−s

- Source: https://hackmd.io/@3uGN6yZhRLWqNJalNI1kig/B1OOHduWxe (quotes an OpenZeppelin finding on Mantle's `p256Verify`), https://github.com/base/webauthn-sol/blob/main/src/WebAuthn.sol , https://github.com/daimo-eth/p256-verifier (`verifySignatureAllowMalleability`) | 2023–2025 | Severity: the OZ finding on Mantle is quoted only through the HackMD note, which does not give its level, so no severity is claimed for it here. The guard itself is verified in source (read 2026-12-14): `WebAuthn.sol` declares `uint256 private constant _P256_N_DIV_2 = FCL_Elliptic_ZZ.n / 2` with the comment "Secp256r1 curve order / 2 used as guard to prevent signature malleability issue", and returns false at `if (webAuthnAuth.s > _P256_N_DIV_2)` before any verification. Its verifier is `address(0x100)` per RIP-7212.
- Root cause: ECDSA over P-256 accepts `(r, s)` and `(r, n−s)`. RIP-7212 and the raw NIST algorithm skip the low-s check on purpose and leave it to wrapper libraries.
- Attack steps:
  1. Observe a valid passkey signature `(r, s)` on-chain or in the mempool.
  2. Submit `(r, n−s)`; it also verifies.
  3. If replay protection is keyed by signature bytes or signature hash (not by a nonce inside the signed message), the second form passes again. See W-27 (TCH) for the secp256k1 version that drained funds.
- Vulnerable pattern: P-256 verify without `s <= n/2`; `usedSignatures[keccak256(sig)]`; calling the precompile directly instead of a wrapper.
- Target check: Does every P-256 path (precompile and software) reject `s > n/2` and `r,s == 0 or >= n`? Is replay protection a nonce inside the challenge, never the signature bytes?
- PoC available: none for P-256; secp256k1 equivalent in `2024-05/TCH_exp.sol`.

### W-05 WebAuthn on-chain verifier scope: what Coinbase/Daimo webauthn-sol does NOT check

- Source: https://github.com/base/webauthn-sol/blob/main/src/WebAuthn.sol (NatSpec, lines ~58–97) ; https://web.dev/articles/webauthn-user-verification ; Daimo audits (0 findings) https://veridise.com/?p=12406 | 2023–2024 | Severity: design assumptions
- Root cause: The library checks: UP flag, UV only if `requireUV`, `"type":"webauthn.get"` at caller-supplied `typeIndex`, challenge at caller-supplied `challengeIndex`, low-s, P-256 signature. It explicitly does NOT check origin, `topOrigin`, `rpIdHash`, backup flags, extensions, signature counter, or attestation. It trusts the authenticator to bind credentials to the right RP. Coinbase Smart Wallet calls it with `requireUV = false`.
- Attack steps (what goes wrong if a port drops more checks):
  1. If `type` is not checked, a registration ceremony (`webauthn.create`) output could be accepted as an assertion.
  2. If the challenge is not checked as the base64url of the exact signed op hash (with a bounded index), a signature over a different challenge (for example another site's login) could authorise a wallet op.
  3. If UV is not required, anyone with brief physical access to an unlocked device with a "presence only" authenticator could approve, with no PIN or biometric.
  4. Since origin and `rpIdHash` are not checked on-chain, a weak RP setup (credential usable on a related origin, iframe use) is trusted.
- Vulnerable pattern: `clientDataJSON` substring search without fixed index/length; no `"type":"webauthn.get"` check; `flags & 0x01` only; challenge compared to raw hash rather than base64url; no UV requirement; no expiry in the signed message.
- Target check: The target's WebAuthn verify — does the target check type, exact base64url challenge = the target's hash (chain, wallet, nonce bound), UP, and UV? Does the target set `requireUV = true`? Which of origin / `rpIdHash` does the target skip, and is that written down? Does the signed challenge include an expiry, as webauthn-sol recommends?
- PoC available: none.

### W-06 ZKsync SSO WebAuthValidator: duplicate JSON keys, one key across many origins, parser behaviour

- Source: https://www.openzeppelin.com/news/zksync-sso-account-abstraction-audit | Mar 2025 | Severity: design limitations 8 and 9 (no severity); documentation issue Low
- Root cause: `JSONParserLib.at` returns the last duplicate key. With two `challenge` (or `origin`) fields, the parsed one depends on order. One public key can be mapped to several origins. Parser revert behaviour on malformed JSON was not specified.
- Attack steps:
  1. Attacker gets a signer (malicious or buggy client) to produce `clientDataJSON` with two `challenge` fields: an honest-looking first one and an attacker one last.
  2. The on-chain parser reads the last one and authorises the attacker's op. OZ and Matter Labs note browsers do not emit duplicate keys, so this needs a non-browser client.
- Vulnerable pattern: full JSON parsing on-chain (`JSONParserLib.at("challenge")`) rather than fixed-position matching; per-origin key maps.
- Target check: If the target parses `clientDataJSON`, what happens with duplicate keys, a `challenge` inside another string, or malformed JSON? Does the target match a fixed prefix `{"type":"webauthn.get","challenge":"` instead?
- PoC available: none.

### W-07 Biconomy passkey module: modexp precompile called with a hard-coded 1,500 gas

- Source: https://reports.zellic.io/publications/biconomy-passkeyregistry-and-sessionkeymanager/findings/high-secp256r1sol-modexp-has-arbitrary-gas-limit | date not established — reports.zellic.io sits behind a Cloudflare challenge that refuses automated clients, and there is no Wayback snapshot, so no publication date is claimed here | Severity: **High**, which the publication's own URL path asserts (`findings/high-secp256r1sol-modexp-has-arbitrary-gas-limit`)
- Root cause: The `Secp256r1` library computes modular inverses via the modexp precompile (0x05) with a fixed gas stipend of 1,500. Pricing changed under EIP-2565, so on chains with different modexp pricing the call fails.
- Attack steps:
  1. Deploy on a chain (or VM) whose modexp costs more than the stipend.
  2. Verification fails for all keys, or only for some keys/signatures depending on input size. Wallets cannot sign, so funds are locked. This is a liveness bug, not theft.
- Vulnerable pattern: `staticcall(1500, 0x05, ...)` or any fixed gas for precompiles; ignoring precompile `success`; gas assumptions copied from Ethereum.
- Target check: TVM energy pricing for precompiles (modexp 0x05, sha256 0x02) differs from EVM gas. Do the target's P-256 and RSA paths pass `gas()` and check `success` and return length? Has the target tested real passkey signatures on Nile, not only on a local EVM?
- PoC available: none.

### W-08 Safe passkey code: unchecked SHA-256 precompile `staticcall`

- Source: https://github.com/hats-finance/Safe-0x2909fdefd24a1ced675cb1444918fa766d76bdac/issues/14 (fix: safe-modules PR #457) | Jul 2024 | Severity: Low
- Root cause: `_sha256()` used `pop(staticcall(... 0x02 ...))`, dropping the success flag, then read the digest from memory. Maintainers agreed it matters for large inputs with too little gas and on non-EVM chains.
- Attack steps:
  1. Force the SHA-256 precompile call to fail (out of gas on large `clientDataJSON`, or a chain where 0x02 behaves differently).
  2. Code continues with stale memory as the "digest". In the worst case this is a predictable value the attacker can pre-compute a signature for. In the usual case it is a false negative.
- Vulnerable pattern: `pop(staticcall(...))`; reading precompile output without checking `success` and `returndatasize`.
- Target check: Every precompile call in the target's verifier (sha256, modexp, ecrecover, P-256): checked success, checked length, enough energy forwarded? Does TVM implement 0x02 with identical semantics?
- PoC available: none.

## B. RSA verifiers

### W-09 ENS DNSSEC oracle: RSA PKCS#1 v1.5 padding not validated (Bleichenbacher e=3 forgery)

- Source: https://osv.dev/vulnerability/GHSA-c6rr-7pmc-73wc (CVE-2026-22866), fix commit ensdomains/ens-contracts c76c5ad ; reference implementation notes https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/utils/cryptography/RSA.sol | 2026 | Severity: CVSS 4.0 2.7 / 3.1 5.3 (impact: claim any .cc / .name ENS name)
- Root cause: `RSASHA256Algorithm` and `RSASHA1Algorithm` only compared the trailing 32 (or 20) bytes of `s^e mod n` with the hash. The `00 01 FF..FF 00 DigestInfo` structure was not checked. With e = 3 an attacker can compute a cube root that yields the right trailing bytes and garbage elsewhere.
- Attack steps:
  1. Pick a DNSSEC zone whose KSK uses e = 3 (.cc, .name).
  2. Build a value whose low bytes equal the target hash; compute an integer cube root so `s^3 mod n` ends in those bytes (Bleichenbacher 2006).
  3. Submit the forged RRSIG to `DNSSECImpl` through `DNSRegistrar` and claim domains without owning them.
- Vulnerable pattern: `result[len-32:] == hash` or `endsWith(hash)`; no check of leading `0x00 0x01`, all-`0xFF` padding with minimum length, `0x00` separator, exact DigestInfo; no `s < n`; small exponents allowed; key size < 2048 accepted. OZ RSA.sol does all of these checks: min 2048-bit, `s < n`, full EMSA-PKCS1-v1_5 layout, fail-closed modexp, and warns the function is replayable and accepts any exponent.
- Target check: Does the target's RSA verifier rebuild the full expected encoded message and compare all bytes (or follow OZ `RSA.pkcs1Sha256` exactly)? Does the target reject `e < 65537` (or at least e = 3), modulus < 2048 bits, `s >= n`? Is replay handled by a nonce in the signed digest, since RSA verify itself is replayable?
- PoC available: none public (reported through Immunefi).

### W-10 ENS RSAVerify / ModexpPrecompile: no length validation on base / exponent / modulus

- Source: https://vulners.com/code423n4/CODE423N4:2023-04-ENS-FINDINGS-ISSUES-161 ; the contest's published report, https://code4rena.com/reports/2023-04-ens (read 2026-12-14) | contest ran 14–28 Apr 2023, report published 31 Aug 2023 | Severity: **not awarded Medium or High.** The report's own tally is "7 unique vulnerabilities … 0 received a risk rating in the category of HIGH severity and 7 received a risk rating in the category of MEDIUM severity", plus 45 Low/non-critical and 8 gas reports, from 65 wardens over 2,022 lines of Solidity. None of the seven Mediums is this modexp length issue, so submission 161 landed in the Low/QA bucket. Treat it as a hardening observation with a named mechanism, not as a judged vulnerability. Worth noting that the same contest did award **M-06, "validateSignature(...) in EllipticCurve mixes up Jacobian and projective coordinates"** — a curve-arithmetic bug in the same ENS cryptography surface.
- Root cause: `rsarecover` passes `S, E, N` straight to `ModexpPrecompile.modexp` with no checks on lengths. Large declared lengths can overflow memory sizing or exhaust gas.
- Attack steps:
  1. Supply a key or signature with huge length fields.
  2. Modexp input building overflows, or the call runs out of gas, so verification reverts or misbehaves (DoS).
- Vulnerable pattern: assembly building `abi.encodePacked(len(b), len(e), len(m), b, e, m)` for 0x05 without bounds; no `sig.length == modulus.length`.
- Target check: Does the target enforce `signature.length == modulus.length`, fixed allowed modulus sizes (2048/3072/4096), small bounded exponent length, and check modexp `success` (TVM energy)?
- PoC available: the submission itself is on vulners; the published contest report does not reproduce it, since the issue was not written up among the Mediums. Assume you write your own.

## C. Smart-wallet audits and incidents

### W-11 Coinbase Smart Wallet H-01: cross-chain replayable `removeOwnerAtIndex` removes the wrong owner, no last-owner guard

- Source: https://code4rena.com/reports/2024-03-coinbase | Mar 2024 (report May 2024) | Severity: High
- Root cause: Owner management calls can be signed once and replayed on every chain through `executeWithoutChainIdValidation`. `removeOwnerAtIndex` used only an index. Owner lists can differ per chain, so the same index points to a different owner. Removing the last owner was allowed.
- Attack steps:
  1. User adds owners in different orders on two chains (one through a chain-specific `execute`).
  2. User signs a cross-chain `removeOwnerAtIndex(i)` meant for owner A.
  3. Anyone replays it on chain 2, where index i is owner B (or the only remaining owner). B is removed; the wallet can end up with zero owners and be locked.
- Vulnerable pattern: cross-chain-replayable admin actions; index-only removal; no `ownerCount > 1` check.
- Target check: Is any owner/role/passkey change signable without chain id (TRON Nile vs mainnet)? Does remove-owner take the owner value and check it? Can the last passkey be removed or recovery leave zero owners?
- PoC available: in the C4 report; none in DeFiHackLabs.

### W-12 Coinbase MagicSpend M-02: one signature valid for two different functions (paymaster validation and `withdraw`)

- Source: https://code4rena.com/reports/2024-03-coinbase | Mar 2024 | Severity: Medium
- Root cause: The same signed withdraw request was accepted by `validatePaymasterUserOp` and by direct `withdraw()`. Whichever consumed the nonce first won.
- Attack steps:
  1. User obtains a paymaster-signed withdraw request and submits a userOp using it.
  2. Before the bundle lands, the user calls `withdraw()` directly with the same signature.
  3. Nonce consumed; the paymaster's validation reverts in the bundle, damaging its bundler reputation (griefing).
- Vulnerable pattern: signed struct without a "purpose"/selector/type-hash field; shared nonce across entry points.
- Target check: Does every signed payload (payment, fee quote, owner change, session) have its own EIP-712 typehash so it cannot be used in another function?
- PoC available: in C4 report.

### W-13 Biconomy H-04: contract signatures (EIP-1271) accepted without checking the signer is the owner

- Source: https://code4rena.com/reports/2023-01-biconomy | Jan 2023 | Severity: High
- Root cause: `checkSignatures`, for contract-signature type, took the signer address from the signature and called its `isValidSignature`, but did not check that address was the wallet owner.
- Attack steps:
  1. Deploy a contract whose `isValidSignature` always returns the magic value.
  2. Submit `execTransaction` with a contract-type signature naming that contract.
  3. Signature passes; run any call (drain, `selfdestruct` via delegatecall, upgrade implementation).
- Vulnerable pattern: `address signer = address(uint160(uint256(r)))` then `ISignatureValidator(signer).isValidSignature(...)` with no `signer == owner`/`isOwner(signer)`.
- Target check: If the target's wallet accepts ERC-1271 (contract) signers or "signer type" bytes, is the signer address taken from storage, not from the signature? Is every signature type checked against the stored passkey/owner set?
- PoC available: in C4 report.

### W-14 Biconomy H-03: counterfactual wallet takeover (EntryPoint not in the CREATE2 salt)

- Source: https://code4rena.com/reports/2023-01-biconomy | Jan 2023 | Severity: High
- Root cause: The factory's deterministic address depended on owner and index but not on the EntryPoint (an init parameter). Anyone could deploy the user's predicted address with a malicious EntryPoint.
- Attack steps:
  1. User receives funds at a counterfactual (not yet deployed) wallet address.
  2. Attacker calls the factory with the same owner/index and their own EntryPoint.
  3. Through the malicious EntryPoint, calls `execFromEntryPoint` and drains the wallet.
- Vulnerable pattern: `salt = keccak256(owner, index)` while other security-critical init args are free; `initialize(...)` params not in salt.
- Target check: The target's factory — is every init argument (passkey x,y, RSA key, guardian, entry/relayer, fee config, implementation) inside the CREATE2 salt or fixed? Can anyone deploy a user's predicted address with different args before the user does? TRON CREATE2 address formula (0x41 prefix) is that the formula the prediction uses?
- PoC available: in C4 report.
- See also: D-28 (precedents-agents.md)

### W-15 Implementation destruction / uninitialised implementation (Biconomy H-01, Ambire M-05, OZ UUPS advisory, Parity 2017)

- Source: https://code4rena.com/reports/2023-01-biconomy ; https://code4rena.com/reports/2023-05-ambire ; https://github.com/OpenZeppelin/openzeppelin-contracts/security/advisories/GHSA-5vp3-v4hc-gx76 ; DeFiHackLabs Parity entries | 2017–2023 | Loss: Parity July 2017 153,037 ETH (~$30M); Parity Nov 2017 ~514k ETH frozen | Severity: High / Critical
- Root cause: The shared implementation (or library) was left uninitialised or kept privileges set in its constructor. Anyone could take ownership of the implementation itself and `delegatecall` into `selfdestruct`, breaking every proxy that points to it. Parity July 2017: `initWallet` reachable through the fallback `delegatecall`, so anyone could re-init a wallet.
- Attack steps:
  1. Call `initialize`/`initWallet` on the implementation (or on a live wallet, Parity #1) to become owner.
  2. Execute a `delegatecall` to a contract that calls `selfdestruct` (or `kill()` in Parity #2).
  3. All proxies now delegate to empty code: funds frozen (or stolen in Parity #1).
- Vulnerable pattern: implementation without `_disableInitializers()` in constructor; `initialize` public without `initializer`; privileged constructor on a delegated-to contract; `delegatecall` available to owners.
- Target check: Do the target's wallet, factory and verifier implementations call `_disableInitializers()`? Can any initialiser be called twice or on the implementation? Does TVM still honour `SELFDESTRUCT` semantics that could brick an implementation?
- PoC available: `2017-07/Parity_first_hack_exp.sol`, `2017-11/Parity_kill_exp.sol`.
- See also: U-01 (precedents-upgrades.md), U-02 (precedents-upgrades.md), U-03 (precedents-upgrades.md)

### W-16 Startale ERC-7579 account: transient-storage "initialisable" flag lives for the whole transaction

- Source: DeFiHackLabs `2026-09/Startale_exp.sol` (header analysis) | Sep 2026 | Loss: ~$2,876 USDC+USDT across ~41 batches
- Root cause: The account proxy constructor did `tstore(INIT_SLOT, 1)` and the account's `initializeAccount` only checked `tload(INIT_SLOT)`. Transient storage lasts for the whole transaction, not the constructor frame, and there was no "already initialised" guard. `initializeAccount` delegatecalled a caller-supplied bootstrap.
- Attack steps:
  1. In one transaction, call the factory to deploy a pre-funded counterfactual account (legit init runs).
  2. In the same transaction, call `initializeAccount` again with a malicious bootstrap address.
  3. Flag still set, so the bootstrap runs via `delegatecall` as the account and sweeps USDC. Repeat for many accounts in one tx.
- Vulnerable pattern: `TSTORE` used as a constructor-only flag; init gated only by a transient flag; caller-chosen delegatecall target in init.
- Target check: TVM may not support EIP-1153 at all — does the target rely on transient storage anywhere? Is the target's account init one-shot by persistent storage and restricted to the factory? Can a factory-deployed account be re-initialised in the same tx?
- PoC available: `2026-09/Startale_exp.sol`.

### W-17 UniPass (ERC-4337 module): empty signature + zero-weight default lets anyone replace the EntryPoint

- Source: https://fireblocks.com/blog/fireblocks-researchers-uncover-first-account-abstraction-wallet-vulnerability/ | Oct 2023 | Loss: none (white-hat rescue of several hundred wallets)
- Root cause: Three bugs chained: `validateSignature` returned success for an empty signature with zero role weight; `getRoleOfPermission` returned 0 for selectors with no permission set; enabling the 4337 module never called `addPermission` for `setEntrypoint`, so it needed zero weight.
- Attack steps:
  1. Send a userOp with an empty signature calling `setEntrypoint(attacker)`.
  2. Zero weight meets zero requirement; EntryPoint replaced.
  3. As the "EntryPoint", call the execute function and drain.
- Vulnerable pattern: permission lookups that default to 0/none instead of reverting; signature validation that "succeeds" on empty input; trusted EntryPoint/relayer address settable by self-call.
- Target check: Does any selector or role have a default that is permissive when unset? Does the target's verifier return failure (not success-with-zero) for an empty or short signature? Who can change the trusted EntryPoint/relayer/factory address?
- PoC available: none public (Tenderly simulation described).

### W-18 Ambire 2023 M-03: recovery signature replayable after cancellation

- Source: https://code4rena.com/reports/2023-05-ambire | May 2023 | Severity: Medium (mitigation incomplete)
- Root cause: The nonce only increased when a bundle executed, not on cancel. A recovery-start signature stayed valid after the owner cancelled. The attempted fix put `nonce++` on a path later overwritten, so it did nothing.
- Attack steps:
  1. Recovery key (or attacker who saw it) starts recovery; owner cancels.
  2. Attacker resubmits the original recovery bundle; recovery restarts with the same signature.
- Vulnerable pattern: cancel paths that do not burn the nonce or mark the hash used; timelocked actions keyed only by hash.
- Target check: For the target's recovery/guardian/owner-change flows: does cancel invalidate the signature (nonce bump or used-hash)? Can a signature from before an owner change still be used after it?
- PoC available: in C4 report.

### W-19 Ambire 2021 H-04: ERC-1271 singleton manager trusted an attacker-supplied identity address

- Source: https://code4rena.com/reports/2021-10-ambire | Oct 2021 | Severity: High
- Root cause: `QuickAccManager.isValidSignature` decoded an `id` address from the signature and asked `Identity(id).privileges(address(this))`. The attacker controlled `id`.
- Attack steps:
  1. Deploy a fake identity whose `privileges()` returns the hash of an empty QuickAccount (what failed recovery produces).
  2. Call the victim `Identity.execute()` with a SmartWallet-mode signature pointing to `QuickAccManager` and the fake identity.
  3. Manager returns the magic value; victim executes attacker calls (drain).
- Vulnerable pattern: shared validator/manager contract that reads "which account" from signature data instead of `msg.sender`; ERC-1271 assumes one contract = one wallet.
- Target check: If passkey/RSA verification lives in a shared singleton verifier, does it bind to `msg.sender` (the wallet) and never to an address from calldata/signature?
- PoC available: in C4 report.

### W-20 Safe bounties: Safe as its own owner, duplicate owners, unbounded signature padding, allowance-module nonce overflow

- Source: https://docs.safefoundation.org/security/past-bounties | 2019–2023 | Severity: Medium ($5,000; $2,500; $30,000) / Low ($1,000)
- Root cause: (a) A Safe could be added as its own owner; its contract-signature path then lets anyone produce a valid "owner signature", effectively threshold − 1. (b) `setupOwners` allowed adjacent duplicates, making threshold unreachable. (c) `checkNSignatures` had no max signature length, so a relayer could pad signatures and make 4337 users pay extra gas. (d) Allowance Module delegate nonce was 16-bit and overflowed after 65,536 transfers, re-enabling old signed transfers.
- Attack steps (a): 1. Owners (mistakenly or via a malicious tx) add the Safe address as an owner. 2. Anyone submits a contract-signature claiming the Safe itself as signer; the self-check passes. 3. With threshold 1, anyone executes.
- Vulnerable pattern: owner/guardian lists that can contain `address(this)`, `address(0)`, sentinel, duplicates; small-width nonces (`uint16`); signature length not bounded.
- Target check: Can the wallet, factory, or zero address be registered as owner/guardian/RSA-key holder? Are the target's nonces `uint256`? Does the target bound signature/clientDataJSON length (energy griefing by relayers)?
- PoC available: none.

### W-21 Biconomy H-06 / H-07 and Brahma: fields that affect money left out of the signed hash

- Source: https://code4rena.com/reports/2023-01-biconomy (H-06 `tokenGasPriceFactor`, H-07 `batchId`) ; https://code4rena.com/reports/2023-10-brahma ; https://blog.trailofbits.com/2026/03/11/six-mistakes-in-erc-4337-smart-accounts/ (mistake #2) | 2023–2026 | Severity: High
- Root cause: The signed struct omitted parameters that change payout or replay scope: refund multiplier (H-06), batch id used with the nonce (H-07), Safe refund params in Brahma's trusted validator, and gas fields in custom 4337 validation (ToB).
- Attack steps:
  1. Take a valid signed transaction from the mempool.
  2. Change the unsigned field (raise the refund factor, switch `batchId` to reuse a nonce, set refund receiver/gas price).
  3. Submit; signature still valid; attacker drains via gas refund or replays the tx.
- Vulnerable pattern: `encodeTransactionData` / typehash missing any parameter of the executing function; validating over `callData` instead of `userOpHash`.
- Target check: List every parameter of the target's pay/execute function (to, token, amount, fee, fee recipient, deadline, nonce, chain, wallet, relayer refund). Is each one in the passkey challenge / EIP-712 struct?
- PoC available: in C4 reports.

### W-22 ZKsync SSO: auxiliary data appended to the signature is not signed (session period ids, validator)

- Source: https://www.openzeppelin.com/news/zksync-sso-account-abstraction-audit | Mar 2025 | Severity: Medium (acknowledged)
- Root cause: `periodIds` and the `validator` selector live in `transaction.signature` but are not part of the signed transaction hash.
- Attack steps:
  1. A session-key tx fails validation and sits in the mempool.
  2. Observer resubmits with different `periodIds`, spending allowance from periods the owner did not intend.
- Vulnerable pattern: `signature = abi.encode(sig, validatorAddr, extraData)` where only `sig` is bound to the hash.
- Target check: The target's signature blob probably carries `(authenticatorData, clientDataJSON, indexes, r, s, keyId/verifier type)`. Which of those are not covered by the passkey signature, and can changing them (e.g. picking a different verifier or key slot) change behaviour?
- PoC available: none.

### W-23 ZKsync SSO High: unchecked `EnumerableSet.add/remove` results can lock the account

- Source: https://www.openzeppelin.com/news/zksync-sso-account-abstraction-audit | Mar 2025 | Severity: High (resolved)
- Root cause: Owner/validator/hook managers ignored the boolean returned by `add`/`remove`, assuming a revert. Removing a non-existent hook still ran `onUninstall`; duplicates still emitted events and ran install hooks.
- Attack steps:
  1. Owner (or a misled UI) removes a hook with the wrong flag; set unchanged but module uninstalled.
  2. Hook now rejects validation/execution; account locked.
- Vulnerable pattern: `owners.add(x);` without `require(...)`; events emitted regardless.
- Target check: Do the target's add/remove passkey/role functions revert on duplicate/non-existent entries? Do indexers rely on events that can be emitted for no-op changes?
- PoC available: none.

### W-24 Argent-style wallet (2026): relayed signatures with no nonce, unchecked/overflowing deadline, recovery period overflow

- Source: DeFiHackLabs `2026-10/Argent_exp.sol` header; attack tx hash https://etherscan.io/tx/0xbfed8d33561ed5f9cbd0f4e62a5bbd20187a64f3e22180148dcb58ed6ebaa795 (SlowMist reported) | 19 Oct 2026 | Loss: ~$59.8K
- Root cause: The relay `execute(...)` checked owner/guardian ECDSA signatures but never consumed a nonce or stored the hash. The signed deadline was not enforced and overflowed. A recovery-deadline setter took an attacker-supplied period that wrapped the deadline into the past.
- Attack steps:
  1. Collect owner/guardian signatures already public on-chain since 2020–2021.
  2. Replay the old guardian signature to start recovery; set the period so the deadline wraps; finalize recovery in the same tx (owner changed).
  3. Replay an old swap signature 19 times to make the wallet buy a thin-pool token while trading around it; repeat on a second wallet.
- Vulnerable pattern: no `usedHashes[hash] = true` / nonce; `deadline` in struct but `block.timestamp <= deadline` missing; `unchecked { now + period }`.
- Target check: Is every relayed/meta signature single-use? Is the deadline enforced? Can any time/period input overflow? Are old signatures dead after owner/passkey rotation?
- PoC available: `2026-10/Argent_exp.sol`.

## D. Signature classics

### W-25 Wintermute / Optimism: replay of a non-EIP-155 factory deployment on another chain

- Source: https://rekt.news/wintermute-rekt ; https://slowmist.medium.com/slowmist-key-to-the-theft-of-20-million-op-tokens-transaction-replay-490baaf45f26 | 8 Jun 2022 | Loss: 20M OP (17M returned per DeFiHackLabs)
- Root cause: OP was sent to a Safe address that existed on Ethereum but not yet on Optimism. Old Safe factory deployment txs had no chain id (pre-EIP-155), so anyone could replay them on Optimism, recreating the same factory at the same address. The attacker then deployed proxies until one landed on the expected address with themselves as owner.
- Attack steps:
  1. Replay the Gnosis deployer's L1 txs on Optimism to recreate the ProxyFactory at the same address.
  2. Call `createProxy` repeatedly (nonce-based CREATE) until reaching the expected Safe address, with attacker setup.
  3. Take the 20M OP held there.
- Vulnerable pattern: funds sent to counterfactual addresses on a chain where the factory isn't deployed; factories using CREATE (nonce) not CREATE2 with owner in salt; deterministic deployment txs without chain id.
- Target check: Are the target's wallet addresses derivable by anyone with a different owner? Is the owner key inside the salt? Are users ever shown an address on a network where the factory is not deployed yet?
- PoC available: `2022-06/Optimism_exp.sol`.
- See also: D-28 (precedents-agents.md)

### W-26 Omni Bridge on EthereumPoW: chain id read from storage, not `block.chainid`

- Source: https://blocksec.com/blog/reveal-the-message-replay-attacks-on-ethereum-po-w | Sep 2022 | Loss: 200 ETHW
- Root cause: The bridge checked chain id, but against a value in storage (`unitStorage`) set at deployment. After the ETHW fork, the stored value was the same on both chains.
- Attack steps:
  1. Bridge 200 WETH through Omni on Gnosis chain (legit message).
  2. Replay the same signed message on the ETHW copy of the bridge; it passes; get 200 more ETHW.
- Vulnerable pattern: `DOMAIN_SEPARATOR` or `chainId` cached in storage/immutable without rebuilding when `block.chainid` changes (OZ `EIP712` rebuilds; custom code often doesn't).
- Target check: Is the target's EIP-712 domain / passkey challenge built from live `block.chainid` and `address(this)` (the wallet, not the implementation)? On TVM, what does `block.chainid` return on Nile vs mainnet — confirm they differ?
- PoC available: none in DeFiHackLabs. Checked 2026-12-14 — the ETHW fork was 15 Sep 2022, and `src/test/2022-08`, `src/test/2022-09` and `src/test/2022-10` contain no Omni or ETHW bridge-replay case. A hunter reproducing this writes their own.

### W-27 ECDSA malleability used as replay: OpenZeppelin CVE-2022-35961 and TCH token (2024)

- Source: https://github.com/OpenZeppelin/openzeppelin-contracts/security/advisories/GHSA-4h98-2769-gh6h ; DeFiHackLabs `2024-05/TCH_exp.sol` ; https://x.com/DecurityHQ/status/1791180322882629713 | Aug 2022 / 16 May 2024 | Loss (TCH): ~$18K | Severity (OZ): High 7.9
- Root cause: OZ `ECDSA.recover` accepted both 65-byte and 64-byte (EIP-2098) forms, so one signature had two byte encodings. GHSA-4h98-2769-gh6h / CVE-2022-35961 gives the affected range as `>= 4.1.0, < 4.7.3`, patched in 4.7.3, rated High with CVSS 3.1 score 7.9 (`AV:N/AC:H/PR:L/UI:R/S:C/C:H/I:H/A:L`) — advisory read from the GitHub advisory API, 2026-12-14. TCH `burnToken(amount, nonce, signature)` accepted the same signature again when its last byte (`v`) was changed from 27/28 to 0/1; the PoC's own comment states it replaces `0x1c` with `0x01` or `0x1b` with `0x00`. Replay protection was keyed on the signature bytes and not on the nonce — the PoC replays each call with its **original** nonce and only the final byte altered, which a nonce-keyed guard would have rejected.
- Attack steps (TCH):
  1. Collect `burnToken` signatures from past legit txs.
  2. Change `v` byte 0x1b→0x00 or 0x1c→0x01; the contract normalises `v` and recovers the same signer, but sees a "new" signature.
  3. Burn TCH from the pair repeatedly to move the price; swap for profit.
- Vulnerable pattern: `mapping(bytes => bool) usedSig`; `v < 27 ? v + 27 : v`; accepting 64- and 65-byte sigs; no low-s check.
- Target check: Is any "used" tracking keyed by signature bytes rather than by nonce or message hash? For the target's ECDSA paths (if any owner/relayer uses secp256k1 on TRON), does the target enforce low-s and a single length?
- PoC available: `2024-05/TCH_exp.sol`.

### W-28 `ecrecover` returns address(0): Ambire 2021 H-01, LegendaryMoneyMon 2026, Lixir 2026

- Source: https://code4rena.com/reports/2021-10-ambire (H-01) ; DeFiHackLabs `2026-05/LegendaryMoneyMonNft_exp.sol` (https://x.com/SlowMist_Team/status/2060205558687486441) ; DeFiHackLabs `2026-06/LixirPermitDrain_exp.sol` | 2021 / 28 May 2026 / 25 Jun 2026 | Loss: ~$85.5K (LegendaryMoneyMon); 2.6 ETH + ~8.1K USDC/USDT + 24K LIX (Lixir) | Severity (Ambire): High
- Root cause: `ecrecover` returns `address(0)` for malformed signatures (e.g. r = s = 0). Ambire gave privileges to `address(0)` if it was in the constructor list. LegendaryMoneyMon's `admin` had been set to `address(0)` via `changeadmin`, and `recoverSigner` never rejected 0. Lixir permits accepted a dummy signature as long as recovery gave a nonzero address (not checked against the owner, per PoC note).
- Attack steps (LegendaryMoneyMon):
  1. Notice `admin == address(0)` on-chain.
  2. Call `cliamRewred(...)` with a 65-byte signature `r=0, s=0, v=27`.
  3. `ecrecover` → 0 == admin → transfer the whole MON balance; swap to USDT.
- Vulnerable pattern: raw `ecrecover` with no `!= address(0)`; signer variables that can be zero; `recovered != address(0)` used as "valid" without comparing to the owner.
- Target check: Any raw `ecrecover` in the target's code (TRON relayer/operator signatures, fee signer)? Can any signer/admin/fee-signer slot be zero or unset? Does the target compare to the stored owner, not just nonzero?
- PoC available: `2026-05/LegendaryMoneyMonNft_exp.sol`, `2026-06/LixirPermitDrain_exp.sol`.

### W-29 ERC-1271 cross-account replay when one owner controls several smart accounts

- Source: https://alchemy.com/blog/erc-1271-signature-replay-vulnerability ; https://eips.ethereum.org/EIPS/eip-7739 ; https://code4rena.com/reports/2024-03-coinbase (`replaySafeHash` design) ; ToB mistake #4 | found Oct 2023, published Mar 2024 | Loss: none reported (CowSwap orders replayable)
- Root cause: `isValidSignature(hash, sig)` only checked that `sig` came from the owner. Two accounts with the same owner both accepted it, so an app that didn't bind the account in its own message (CowSwap) let a signature for account A be used for account B.
- Attack steps:
  1. Owner controls accounts A and B (same passkey/EOA).
  2. Owner signs an ERC-1271 message for A in some dapp.
  3. Attacker submits the same signature claiming it is from B; B's `isValidSignature` returns magic value; B's funds/permits used.
- Vulnerable pattern: `isValidSignature` doing `recover(hash) == owner` with no rehash over `address(this)` + `block.chainid` (EIP-712 / ERC-7739 wrapper).
- Target check: Does `isValidSignature` wrap the hash with the wallet address and chain id before passkey/RSA verification? Can one key own two wallets, where the factory allows the same key with a different salt?
- PoC available: none.

### W-30 Multichain (Anyswap) phantom `permit`: WETH has no permit, its fallback accepts the call

- Source: DeFiHackLabs `2022-01/Anyswap_exp.sol`, `2025-07/AnyswapWETHPermit_exp.sol` ; https://dedaub.com/blog/phantom-functions-and-the-billion-dollar-no-op/ | 18 Jan 2022; repeated 29 Jul 2025 | Loss: $1.4M (2022, per DeFiHackLabs; other sources differ); 200 WETH (2025)
- Root cause: `anySwapOutUnderlyingWithPermit` called `permit` on the token's underlying, then `transferFrom(victim)`. WETH has no `permit`, but its fallback (deposit) does not revert, so a fake permit "succeeded". The token address was attacker-supplied, with `underlying()` returning WETH.
- Attack steps:
  1. Deploy a fake AnySwap token whose `underlying()` returns WETH.
  2. Call `anySwapOutUnderlyingWithPermit(from=victim, token=fake, ...)` with junk v/r/s.
  3. `WETH.permit` hits the fallback (no revert); router `transferFrom`s the victim's WETH using their existing unlimited approval.
- Vulnerable pattern: calling `permit` and trusting no-revert as success; caller-supplied token addresses; users with standing unlimited approvals to a router.
- Target check: TRON USDT (TRC-20) has no `permit`. Does the target ever call `permit` or any "signature on token" path for USDT? Does the target accept caller-supplied token addresses, or only the pinned USDT contract?
- PoC available: both files above.

### W-31 ODOS limit-order router: ERC-6492 signature check made arbitrary calls (allowSideEffects)

- Source: DeFiHackLabs `2025-01/ODOS_exp.sol` ; https://x.com/Phalcon_xyz/status/1882630151583981787 | 23 Jan 2025 | Loss: ~$50K
- Root cause: Public `isValidSigImpl(signer, hash, signature, allowSideEffects)` handled ERC-6492 wrapped signatures (suffix `0x6492…`) by calling an arbitrary `(target, calldata)` from the signature — meant for deploying counterfactual wallets — from the router's own context.
- Attack steps:
  1. Build signature = `abi.encode(USDC, transfer(attacker, routerBalance), 0x01) ++ 6492 suffix`.
  2. Call `isValidSigImpl(0x04, 0x0, signature, true)`.
  3. Router executes `USDC.transfer` as itself; balance drained.
- Vulnerable pattern: ERC-6492 "prepare" calls from a contract that holds funds or approvals; public signature-checking functions that can make external calls.
- Target check: Does the target support ERC-6492 or any "deploy-then-verify" signature? Can any verify function make external calls with caller-chosen target/data? Do the target's verifiers stay `view`/`staticcall` only?
- PoC available: `2025-01/ODOS_exp.sol`.

### W-32 TrustedVolumes RFQ: permissionless signer registry checked against the wrong party

- Source: https://rekt.news/trustedvolumes-rekt ; DeFiHackLabs `2026-05/TrustedVolumes_exp.sol` | 7 May 2026 | Loss: ~$5.87M
- Root cause: `registerAllowedOrderSigner(signer, allowed)` had no access control and wrote `_allowedOrderSigner[msg.sender][signer]`. Fill checked `_allowedOrderSigner[order.taker][recovered]` (attacker field) but pulled funds from `order.maker` using the maker's unlimited approval.
- Attack steps:
  1. Attacker contract (taker) registers attacker EOA as its signer.
  2. Signs orders with maker = victim resolver, taking assets for ~nothing.
  3. Fill passes (lookup on taker) and transfers maker's tokens via standing approval.
- Vulnerable pattern: delegated-signer maps keyed by an attacker-controlled field; authorisation party ≠ fund-source party.
- Target check: For session keys / delegated signers / "allowed spenders" in the target's wallet, is authorisation keyed on the wallet whose funds move? Can anyone add a delegate for someone else?
- PoC available: `2026-05/TrustedVolumes_exp.sol`.

### W-33 Wormhole (Solana) 2022: signature verification read from a spoofed sysvar account

- Source: https://halborn.com/explained-the-wormhole-hack-february-2022/ ; https://kudelskisecurity.com/research/quick-analysis-of-the-wormhole-attack | 2 Feb 2022 | Loss: 120,000 wETH (~$320–338M; replaced by Jump)
- Root cause: `verify_signatures` used the deprecated `load_instruction_at`, which did not check that the passed "instructions sysvar" account was the real one. The attacker passed a fake account showing a prior secp256k1 verification that never happened.
- Attack steps:
  1. Create an account mimicking the instructions sysvar with a fake successful secp256k1 verify.
  2. Call `verify_signatures` with it; guardian signature set marked valid.
  3. Post a VAA for 120k wETH and mint via `complete_wrapped`; bridge out.
- Vulnerable pattern: verifier trusting "proof of verification happened elsewhere" from an input it doesn't authenticate (EVM analogue: verifier address taken from calldata, unchecked precompile/verifier contract address, `staticcall` to a user-chosen verifier).
- Target check: Is the P-256/RSA verifier address fixed (immutable or admin-set with timelock), never caller-chosen? Does the wallet ever accept "already verified" flags/results from another contract without checking that contract's address?
- PoC available: none (Solana; not in DeFiHackLabs).

### W-34 Bybit (Safe{Wallet}): signers blind-signed a `delegatecall` that replaced the masterCopy

- Source: https://www.nccgroup.com/research/in-depth-technical-analysis-of-the-bybit-hack/ ; https://blocksec.com/blog/bybit-incident-a-web2-breach-enables-the-largest-crypto-hack-in-history ; DeFiHackLabs `2025-02/Bybit_exp.sol` | 21 Feb 2025 | Loss: ~$1.4–1.5B
- Root cause: Safe UI (JavaScript on Safe{Wallet}'s S3) was compromised; three signers approved what looked like a normal transfer but was `operation = DELEGATECALL` to an attacker contract, which wrote slot 0 (masterCopy). Contracts behaved as designed; the gap was signers being unable to verify what they signed.
- Attack steps:
  1. Compromise a Safe{Wallet} developer machine, inject JS targeting Bybit's Safe.
  2. Signers see a normal transfer, sign a delegatecall tx.
  3. Delegatecall overwrites masterCopy with attacker logic; attacker calls sweep functions and drains ETH/stETH.
- Vulnerable pattern: wallets that allow owner-signed `delegatecall`; signed payloads not human-readable on the signing device; implementation pointer in a slot any delegatecall can write.
- Target check: Can a passkey-signed op perform `delegatecall` or change the implementation? Does the passkey challenge show the user something meaningful (WebAuthn shows only the RP), or is the UI the only defence? Should upgrades require a separate, timelocked path?
- PoC available: `2025-02/Bybit_exp.sol`.

### W-35 Safe module confused deputy: caller self-attests that the module is enabled (FlashLoopAdapter 2026)

- Source: DeFiHackLabs `2026-10/FlashLoopAdapter_exp.sol` header | 1 Oct 2026 | Loss: 114.1 WETH (~$305K)
- Root cause: The module authenticated its caller by asking the caller `ISafe(msg.sender).isModuleEnabled(address(this))`, then made an unrestricted call to a caller-supplied router with caller data.
- Attack steps:
  1. Fake "Safe" contract returns true from `isModuleEnabled`.
  2. Fake Safe drives the module with `router = real victim Safe`, `data = execTransactionFromModule(...)`.
  3. Victim Safe trusts the enabled module and runs attacker calls as itself; collateral drained.
- Vulnerable pattern: authentication by asking `msg.sender` about itself; arbitrary `target.call(data)` from a privileged module/executor.
- Target check: Any helper/module/executor in the target's system that has power over wallets — does it authenticate wallets via factory registry (`factory.isWallet(msg.sender)`), not self-report? Does it make arbitrary calls?
- PoC available: `2026-10/FlashLoopAdapter_exp.sol`.

---

## Related items seen but not given full entries

- Biconomy M-03 / OZ EIP-4337 incremental audit: verifying-paymaster hash missing chain id and `address(this)` (https://code4rena.com/reports/2023-01-biconomy , https://www.openzeppelin.com/news/eip-4337-ethereum-account-abstraction-incremental-audit).
- Biconomy H-05: paymaster signature replay via an account with no nonce check (same report).
- Ambire 2023 M-01: fallback-handler selector clash with privileged functions (https://code4rena.com/reports/2023-05-ambire).
- OZ GHSA-4g63-c64m-25w9: `SignatureChecker` may revert on invalid EIP-1271 signers; GHSA-g4vp-m682-qqmp: ERC2771 zero-valued `_msgSender`.
- Trail of Bits "Six mistakes in ERC-4337 smart accounts": state written in `validateUserOp`, paymaster `postOp` reverts, 7702 init front-running (https://blog.trailofbits.com/2026/03/11/six-mistakes-in-erc-4337-smart-accounts/).
- AzukiDAO 2023 (`2023-07/AzukiDAO_exp.sol`, ~$69K): same signature replayed 200 times, no used-signature tracking.
- Nimiq 2026 (`2026-09/Nimiq_exp.sol`, ~$50K): GSN forwarder `execute` discarded the signature and nonce entirely.
- SafeApprovalSquat 2026 (`2026-10/SafeApprovalSquat_exp.sol`, ~$7.45M): standing approvals to a deterministic CREATE address that anyone could occupy.
- Daimo P256Verifier and WebAuthn audits by Veridise: 0 findings (scope assumed other files correct).

---

## Top 10 most relevant to a passkey smart wallet

1. **W-05 WebAuthn verifier scope**: type, exact base64url challenge bound to wallet/chain/nonce, UP+UV, documented origin/rpIdHash assumptions, expiry.
2. **W-01 / W-02 FCL P-256 bugs**: non-canonical keys (x+p), Q=-G infinite loop, H=0; pin a patched verifier and run Wycheproof on TVM.
3. **W-03 / W-07 / W-08 Precompile assumptions on TVM**: RIP-7212 empty-return ambiguity, modexp fixed gas, unchecked sha256 staticcall. TRON energy and precompile set differ from EVM.
4. **W-04 / W-27 Malleability as replay**: low-s on P-256 and secp256k1; never key replay protection on signature bytes.
5. **W-09 / W-10 RSA PKCS#1 v1.5**: full padding check, s < n, e ≥ 65537, ≥ 2048-bit, bounded modexp lengths, nonce in digest (RSA verify is replayable).
6. **W-14 / W-25 Factory counterfactual takeover**: every init arg in the CREATE2 salt; no deploy-at-address with different owner; Nile vs mainnet addresses.
7. **W-11 / W-26 Cross-chain replay of owner changes**: chain id from live `block.chainid`; owner removal by value; no zero-owner state.
8. **W-29 / W-19 ERC-1271 binding**: rehash with `address(this)` + chain id; shared verifier binds to `msg.sender`.
9. **W-21 / W-22 / W-12 Incomplete signed payload**: amount, fee, fee recipient, token, deadline, nonce, verifier/key slot, function typehash all inside the passkey challenge.
10. **W-15 / W-16 / W-17 Init and default-permission bugs**: `_disableInitializers`, one-shot persistent init (no transient flags on TVM), empty signature must fail, unset permission must revert.
