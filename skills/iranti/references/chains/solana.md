# Solana / SVM: facts and attack classes

Copyright (c) 2026 @AkinAkinsanmi. Free to use — see LICENSE.

**Confidence note.** This file is an attack-class taxonomy built from well-known
public Solana security material, not a sourced precedent library like
`precedents-*.md`. Entries are not individually tied to a primary report.
Verify a claim against a primary source before relying on it in a submission.

Canonical public references to read before a Solana hunt (verify URLs at hunt time):

- `coral-xyz/sealevel-attacks` — worked examples of the common account-validation bugs, each with an insecure and a secure version.
- Neodyme's Solana security workshop and blog posts.
- The Anchor book's account-constraints chapter.

---

## 0. The one thing that breaks EVM habits

On the EVM, a contract reads its **own** storage: the state it touches is
implicitly trusted. On Solana a program is stateless, and **every account it
operates on is handed to it by the caller**. The caller chooses them. A program
that does not validate each account it was given is the Solana default bug, and
most entries below are a variation of it.

So the first question on any Solana target is never "is the maths right" — it is
**"which of these accounts did the program forget to check?"**

---

## A. Account validation

### S-A1 Missing signer check
- Pattern: an instruction that changes an account's balance, authority or config without asserting `account.is_signer`.
- Attack: anyone passes the victim's account as the "authority" and performs the privileged action, because nothing required them to sign.
- Anchor: `Signer<'info>` enforces it; a bare `AccountInfo` / `UncheckedAccount` does not.
- Target check: for every instruction that moves value or changes authority, which account proves consent, and is `is_signer` asserted on it?

### S-A2 Missing owner check
- Pattern: reading data out of an account without asserting `account.owner == program_id`.
- Attack: attacker creates an account they own, writes whatever bytes make the program's deserialisation produce a favourable state, and passes it in. The program trusts the contents.
- Anchor: `Account<'info, T>` checks owner and discriminator; `UncheckedAccount` checks neither.
- Target check: every account the program *deserialises* — is its owner asserted?

### S-A3 Type confusion / missing discriminator
- Pattern: two account types with compatible layouts, deserialised without checking the 8-byte Anchor discriminator (or an equivalent tag in raw Rust).
- Attack: pass an account of type A where type B is expected; fields line up and the program reads attacker-chosen values.
- Target check: does every account type carry a discriminator, and is it checked on every read path, including manual `try_from_slice` calls?

### S-A4 Account data matching
- Pattern: the program checks an account is the right *type* but never that it is the right *instance* — e.g. a vault account that is not tied to the user passing it.
- Attack: pass another user's (or a self-made) vault and act on it.
- Anchor: `has_one = authority`, `constraint = ...`, or seed derivation.
- Target check: for each account, what binds it to this caller or this parent record?

### S-A5 Duplicate mutable accounts
- Pattern: an instruction takes two accounts of the same type (`from`, `to`) and does not assert `from.key() != to.key()`.
- Attack: pass the same account as both. Reads and writes alias; a transfer can credit without debiting, or double-count.
- Target check: any instruction with two or more same-type mutable accounts — is inequality asserted?

### S-A6 Sysvar and program-id substitution
- Pattern: taking the clock, rent or instructions sysvar — or a "token program" account — as a passed-in `AccountInfo` without checking its key.
- Attack: substitute a fake sysvar with attacker-chosen time, or a fake token program that reports success without moving tokens.
- Target check: is every sysvar and every program account checked against its known address?

---

## B. PDAs and seeds

### S-B1 Non-canonical bump
- Pattern: `create_program_address` with a caller-supplied bump, instead of `find_program_address` (canonical bump) or a stored and re-checked bump.
- Attack: several valid bumps produce several valid PDAs for the same logical seeds, so one logical record gets multiple accounts — defeating "one per user" assumptions, double-claiming rewards, or bypassing an init-once guard.
- Target check: is the bump canonical, or stored at init and compared on every later use?

### S-B2 Seed collision
- Pattern: seeds concatenated from variable-length inputs without a separator or length prefix.
- Attack: two different logical inputs produce the same seed bytes, so two records collide onto one PDA. (The Solana analogue of `abi.encodePacked` collisions, P-class on EVM.)
- Target check: are variable-length seeds length-prefixed or fixed-width?

### S-B3 PDA used as a signer without authority binding
- Pattern: a program signs a CPI with a PDA whose seeds are partly attacker-controlled.
- Attack: steer the PDA to one that authorises moving someone else's funds.
- Target check: are all seeds for a signing PDA derived from program-controlled or caller-verified values?

---

## C. Cross-program invocation

### S-C1 Arbitrary CPI
- Pattern: invoking a program whose id came from the accounts list, unchecked.
- Attack: supply a malicious program in place of, say, the SPL token program; it returns success while doing nothing, or does something else entirely.
- Target check: is every CPI target's program id compared against a constant?

### S-C2 Reentrancy, Solana flavour
- Solana restricts reentrancy (a program cannot be re-entered except as the direct top of the CPI stack), so classic EVM reentrancy is largely structural. The real analogue is **state read before a CPI and acted on after**, where the CPI changed it.
- Target check: is any account's data cached across a CPI boundary and reused afterwards?

---

## D. Lifecycle

### S-D1 Reinitialisation
- Pattern: an `initialize` that does not assert the account is uninitialised.
- Attack: re-initialise an existing account, resetting authority to the attacker. (Direct analogue of U-class `initialize` bugs on EVM.)
- Anchor: `init` enforces it; `init_if_needed` is the dangerous variant and needs a manual guard.
- Target check: can `initialize` be called twice on the same account? Is `init_if_needed` used anywhere, and what stops a second call from overwriting state?

### S-D2 Account revival after close
- Pattern: "closing" an account by draining its lamports only.
- Attack: within the same transaction the attacker refunds the rent, so the account survives with its old data but is treated as closed. Correct close zeroes the discriminator (and ideally the data) and transfers lamports.
- Target check: does close zero the discriminator, or only move lamports?

### S-D3 Rent exemption assumptions
- Pattern: assuming an account persists without being rent-exempt.
- Target check: is every persistent account rent-exempt at creation?

---

## E. Arithmetic and value

### S-E1 Silent wrapping
- Pattern: Rust **release** builds wrap on overflow unless `overflow-checks = true` is set in the `Cargo.toml` release profile. Debug builds panic, so a bug can pass local tests and wrap in production.
- Target check: is `overflow-checks = true` set for the release profile? Is `checked_*` / `saturating_*` arithmetic used on value paths?

### S-E2 Rounding direction
- Same class as the EVM share-math entries: rounding that favours the user on both deposit and withdrawal drains the pool over time.
- Target check: does every rounding step round *against* the user?

### S-E3 SPL token account not bound to the expected mint
- Pattern: accepting a token account without checking `token_account.mint == expected_mint`.
- Attack: pay with a worthless self-minted token that satisfies the type check.
- Target check: is the mint asserted on every token account, and is the mint itself the expected one?

---

## F. Mapping to the EVM precedent library

Many EVM precedents transfer directly; the mechanism differs, the question does not.

| EVM precedent class | Solana equivalent |
|---|---|
| Unprotected `initialize` (U-class) | S-D1 reinitialisation |
| Missing access modifier | S-A1 missing signer, S-A2 missing owner |
| `delegatecall` to user-controlled target | S-C1 arbitrary CPI |
| `abi.encodePacked` seed collision | S-B2 seed collision |
| CREATE2 address squatting | S-B1 non-canonical bump (multiple valid addresses) |
| Accounting from `balanceOf(this)` | S-E3 unbound token account |
| Reentrancy | S-C2 state cached across a CPI |
| Rounding / share inflation | S-E2 rounding direction |

Run the four `precedents-*.md` files as normal, and for each entry ask the
target check through the Solana column above rather than skipping it as "EVM
only".
