# Attack classes

Copyright (c) 2026 @AkinAkinsanmi. Free to use — see LICENSE.

Write one hypothesis per entry point for each class the target touches. Classes marked (wallet) cover smart accounts, passkeys and signature handling, where this library is deepest.

The classes below are written in EVM terms. On another chain, read the matching
file in `references/chains/` first — `evm.md`, `tron.md`, `solana.md` or `ton.md`
— and add that chain's own classes. Each chain file ends with a mapping table
that translates these classes into its equivalents.

## Access and initialisation
- Unprotected `initialize`, re-initialisation, implementation initialised by a stranger, constructor-vs-initializer mismatch.
- Missing or wrong modifier; role granted by default; `tx.origin` auth; default or unset permission that allows instead of reverts.
- `delegatecall` to user-controlled targets; selector clashes between proxy and implementation; storage collisions and layout drift across upgrades.
- Upgrade paths callable by the wrong party, or to an unvetted implementation.

## Signatures and replay (wallet)
- `ecrecover` returning `address(0)` accepted; high-s malleability; missing nonce, chain id, contract address, deadline or version in the digest.
- Replay across chains, forks, contract versions, wallets or nonces; one signature used twice in one transaction.
- EIP-712 domain cached at deploy (breaks on fork); typehash mismatches; `abi.encodePacked` collisions with dynamic types.
- ERC-1271: `isValidSignature` accepting anything, or confusable with a different signer; nested smart-account signatures.
- P-256/WebAuthn: empty precompile return read as success; challenge not bound to the digest; `type` not `webauthn.get`; UP/UV flags not checked; clientDataJSON parsing tricks; wrong public key in the input.

## Smart accounts (wallet)
- ERC-4337: `validateUserOp` with side effects, wrong `validationData` packing, paymaster draining, prefund griefing, banned opcodes in validation.
- Modules/plugins/session keys: caps checked per tx not cumulatively, bypass by batching or nested calls, expiry off by one, revoke that leaves allowance live, module reaching admin functions.
- Signer management: last signer removed, threshold underflow or above signer count, new signer used before its delay, races in one block.
- Recovery/guardian: guardian moving funds, skipping the wait, cancel that doesn't cancel, replaying a cancelled proposal.
- Spending limits: rolling-window edges, raise without delay, splitting across tokens or fees.

## Money flow
- Reentrancy (classic, cross-function, cross-contract, read-only via view functions used by others); ERC-777/721/1155 callbacks.
- Fee-on-transfer, rebasing, blocklisting, false-returning (TRON USDT) and missing-return tokens; approval race; `permit` front-run DoS.
- Rounding direction in share math; first-depositor/inflation attack on vaults (ERC-4626); precision loss from divide-before-multiply.
- Accounting from `balanceOf(this)` that anyone can inflate by direct transfer or `selfdestruct`-style forced ETH/TRX.
- Unchecked low-level call success; ETH/TRX sends to contracts that revert, locking a withdrawal queue.

## Oracles and pricing
- Spot price from an AMM (flash-loan manipulable); stale Chainlink data (no `updatedAt` / round checks); L2 sequencer down; decimals mismatch.

## Factories and addresses
- CREATE2 address squatting or front-running creation with another config; prediction mismatch (TRON uses the 0x41 prefix, not 0xff).

## Denial of service and griefing
- Unbounded loops over user-growable arrays; a single reverting recipient blocking a batch; dust positions that cannot be liquidated; front-running to make a victim revert.

## Name registries (wallet)
- Front-running registration; homoglyph, zero-width or dotted names; expired name re-registered so payments go to the new holder; checks against only part of a split registry.

## Events and monitoring
- State changes with no event, or wrong event data that off-chain systems rely on.
