# TON: facts and attack classes

Copyright (c) 2026 @AkinAkinsanmi. Free to use — see LICENSE.

**Confidence note — read this first.** This file is the **least verified** of the
four chain references. It is an attack-class taxonomy assembled from public TON
documentation and community security guidance, not a sourced precedent library,
and no entry is tied to a primary incident report. Nothing here is a verified
precedent: confirm every claim against the TON docs, the TEP standards and the
contract's own behaviour before relying on it in a submission. That caveat
applies to this whole file, which is why no individual claim in it is marked.

Read before a TON hunt (verify URLs at hunt time):

- The TON documentation's smart-contract guidelines and security section.
- The TEP standards, especially TEP-74 (jettons) and TEP-62 (NFTs).
- The FunC / Tact language docs on message sending and send modes.

---

## 0. The three things that break EVM habits

TON is not a synchronous single-world-state machine. Three structural differences
cause most of its bug classes:

1. **Everything is asynchronous.** A contract cannot call another contract and
   read the result. It sends a message and the reply, if any, arrives in a later
   transaction. **There is no atomicity across contracts.** A multi-contract
   operation can succeed halfway and stop.
2. **Each contract pays and carries gas explicitly.** Messages carry value, and
   the send mode decides how much. Getting the mode wrong drains or strands funds.
3. **There is no global token ledger.** A jetton balance lives in a *separate
   contract per owner*, so "did this person really pay me" is a question about
   **which contract sent the message**, not about a balance lookup.

The EVM question "is the maths right" matters much less here than
**"what happens if this message never arrives, arrives twice, or arrives from
the wrong contract?"**

---

## A. Message authenticity

### T-A1 Missing sender validation on internal messages
- Pattern: handling an internal message without checking `sender_address` against an expected contract.
- Attack: anyone sends the same message body and triggers privileged logic.
- Target check: for every internal message handler, which address is it supposed to come from, and is that asserted?

### T-A2 Jetton transfer-notification spoofing (the signature TON bug)
- Background: under TEP-74 each (jetton master, owner) pair has its own **jetton wallet** contract at a deterministic address. On a transfer, the recipient's jetton wallet sends a `transfer_notification` to the owner.
- Pattern: a contract credits a user on receiving `transfer_notification` **without verifying the sender is the jetton wallet address derived from the expected jetton master and this contract**.
- Attack: attacker deploys any contract, sends a `transfer_notification` claiming a large deposit, and is credited for tokens that never moved. This is the TON analogue of trusting an arbitrary token contract's `transfer` return.
- Target check: does the handler recompute the expected jetton wallet address (from the master address and owner) and compare it to `sender_address`? Is the jetton master itself an expected one, not attacker-chosen?

### T-A3 External message replay
- Pattern: an externally-originated message authenticated by signature but without a seqno, expiry or query-id uniqueness check.
- Attack: replay the same signed external message repeatedly.
- Note: standard wallet contracts use a `seqno`; high-load designs use a query id plus an expiry window, and both must actually be enforced and stored.
- Target check: what makes each external message single-use, and is the replay record ever pruned in a way that re-opens an old message?

---

## B. Asynchrony and partial failure

### T-B1 No cross-contract atomicity
- Pattern: logic that debits here and assumes the credit over there succeeded.
- Attack / failure: the second message fails (gas, bounce, a failed assertion) and the system is left inconsistent — value destroyed, double-counted, or stuck.
- Target check: for each multi-contract flow, draw the message chain. What is the state if step *n* never completes? Is there a compensating path, and can an attacker force the failure deliberately?

### T-B2 Bounce handling
- Pattern: sending value with a **bounceable** message and not implementing the bounced-message handler; or sending **non-bounceable** where failure means the value is simply gone.
- Attack: force the downstream failure and the sender's accounting never rolls back.
- Target check: is every outgoing message's bounceable flag deliberate? Is there a bounced handler, and does it actually undo the state change that preceded the send?

### T-B3 Message ordering assumptions
- Pattern: assuming two messages sent to different contracts are processed in the order sent, or that a reply arrives before any other message.
- Attack: interleave a second operation while the first is in flight (the TON analogue of reentrancy — not re-entry into the same frame, but **state observed mid-flight**).
- Target check: is there a "pending" flag covering the whole in-flight window, and can a second request start before the first resolves?

---

## C. Gas and send modes

### T-C1 Send-mode misuse
- Modes decide what value a message carries. The dangerous ones:
  - carry the **remaining value of the inbound message** (mode 64),
  - carry the **entire contract balance** (mode 128),
  - pay fees **separately from the value** (mode +1),
  - **ignore errors** on action phase (mode +2).
- Attack: a handler that answers an attacker-sent message with mode 128 forwards the contract's whole balance to an attacker-chosen destination.
- Target check: every send — what mode, chosen why? Any mode-128 send reachable from an unauthenticated message is critical.

### T-C2 Out-of-gas mid-chain
- Pattern: a long message chain where the attacker controls how much gas the first message carries.
- Attack: supply exactly enough gas to complete the debit and not the credit.
- Target check: does the contract assert a minimum incoming value before starting a multi-step flow?

### T-C3 Storage fees and contract freezing
- Pattern: a contract whose balance can be drained to near zero, then accrues storage fees until it is frozen or deleted.
- Target check: is there a reserved minimum balance (a `raw_reserve`-style guard) so the contract cannot send itself below viability?

---

## D. State and upgrade

### T-D1 Manual serialisation drift
- Pattern: storage is a cell tree serialised by hand. A later version reads fields in a different order or width.
- Attack / failure: silent misinterpretation of stored values after an upgrade.
- Target check: is the storage layout versioned, and does the load path assert the version?

### T-D2 `set_code` upgrade paths
- Pattern: a code-update handler reachable by an under-protected message.
- Attack: replace the contract's code entirely. This is the TON analogue of the U-class upgrade precedents, and the most severe single finding available.
- Target check: who can trigger a code update, is it multi-step or delayed, and does the new code's storage layout match?

---

## E. Mapping to the EVM precedent library

| EVM precedent class | TON equivalent |
|---|---|
| Trusting an arbitrary token contract / false-returning tokens | T-A2 jetton notification spoofing |
| Missing access modifier | T-A1 missing sender validation |
| Signature replay (no nonce) | T-A3 external message replay |
| Reentrancy | T-B3 state observed mid-flight |
| Unchecked low-level call success | T-B1 / T-B2 no atomicity, unhandled bounce |
| Unprotected upgrade path | T-D2 `set_code` |
| Gas griefing / 63-64 rule | T-C2 out-of-gas mid-chain |
| Force-sent balance inflating accounting | T-C1 send-mode misuse (inverse: forced drain) |

Run the four `precedents-*.md` files as normal and translate each target check
through this column rather than marking it n/a. Where a precedent has no row
here, say so explicitly in the coverage table instead of leaving it blank.
