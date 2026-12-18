# The standing fuzz suite

Copyright (c) 2026 @AkinAkinsanmi. Free to use — see LICENSE.

Every pass in this method is question-shaped. The precedent sweep asks which
known shapes this code has. Pass 2 asks what each door does with a hostile
caller. Pass 3 asks how each asset could be taken. All three work by someone
writing a question down and then going to look.

What none of them reach is the bug that is not a shape with a name: eleven
calls in an order nobody wrote, each of them legal, the state they leave
behind illegal. A reviewer does not find that by reading, because there is
nothing on any one line to find.

A fuzzer asks nothing. It searches. That is a fourth angle on the same target,
and it is the only one here that does not spend a context window — it spends
wall-clock. So it starts at the end of step 3, before the first exploit test,
and it is read in step 5 with everything else. A campaign started at write-up
time is a campaign that does not finish.

It is **not** a fourth pass. Passes 2 and 3 return leads into the same merge;
this returns counterexamples, which are a different object with different
rules, below.

## Three rules

Each of these is the opposite of what the output tempts you to write.

### 1 — A counterexample is a lead, not a finding

A broken property hands you a call sequence that did it. That is gate 1 for
free (there is an actor and an action), usually gate 2 (the sequence called
real entry points), and often gate 3 (the fuzzer arranged the state itself).

It hands you **nothing** at gate 4, and it knows nothing about scope.

It also arranged that state with whatever powers the handler granted. A handler
that mints the actor a million tokens in `setUp` has proved a bug reachable by
someone holding a million tokens. So a counterexample enters the attack queue
as an `open` lead at the first gate the handler's own powers do not justify,
and it is **re-written by hand as a single linear exploit test** before it can
be `confirmed`. A fuzzer's sequence is typically forty calls of which three
matter; the shrunk, hand-written version is both the proof and the thing that
tells you which three.

### 2 — A property that held is not a `ruled out`

Ten million calls without a counterexample is not a line that stops the
attack, and `ruled out` in this method has always meant a specific line that
does. Nothing about a green campaign changes that, and a coverage table that
absorbed one would be the loosest possible claim wearing the strictest
notation.

A campaign that held is recorded as a campaign — seed, depth, runs, duration,
what it covered — in `fuzz.json`, and summarised in `REPORT.md`. It never
becomes a verdict row. The honest sentence is "the suite did not break it in
four hours", and that sentence is worth writing; "ruled out" is not.

### 3 — A suite that cannot fail proves nothing

This is the failure that actually happens. A suite compiles, runs for six
hours, reports green, and was never able to report anything else: every
handler call reverted on a missing approval, the properties asserted something
true by construction, or the fuzzer was pointed at a contract that is not the
one under attack. Green is then indistinguishable from working, and it is more
dangerous than no suite at all because it gets reported as coverage.

Two mechanisms stand against it, and both are cheap:

**An unwritten property fails.** The scaffold's property bodies assert false
until they are written. There is no state in which an unfinished suite reports
green — if it is green, every property in it was written by a person.

**Calibration: break the code and watch it fail.** For each property, apply one
mutation to a local copy of the target that the property is supposed to catch —
delete the subtraction in a debit, drop a cap check, remove a nonce bump — and
confirm the property breaks. A property no mutation can break is decorative.
This is the fuzzing equivalent of the citation audit in `sweep.md`: the claim
is not trusted until the thing that is supposed to notice has been seen to
notice.

Record the mutation and its result. `tools/fuzz_suite.py check` refuses a
campaign whose properties are uncalibrated, so an unproven suite cannot reach
the report by being quiet.

## The catalogue

Eight property shapes, derived from what the four precedent libraries keep
breaking. They are not a checklist of eight things to write — pick the ones
the target's own state machine admits, and say which you skipped and why.

| Id | Property | Ghost state it needs | A mutation that must break it | From |
|---|---|---|---|---|
| `F-01` | Conservation — accounted balances sum to what is actually held, or less by a named slack | running sum of every credit and debit | delete the debit in a transfer-out path | `P` |
| `F-02` | Monotonicity — a nonce never decreases, a consumed signature hash never becomes unconsumed, total minted never falls | last-seen value per key | remove the nonce bump, or clear the used-hash entry | `W`, `P` |
| `F-03` | Authority — no sequence of non-owner calls changes the owner, the signer set, the threshold or the module list | snapshot of the authority set after `setUp` | make an owner-only setter public | `W`, `U` |
| `F-04` | Limits — spend inside a window never exceeds the cap, however the attacker splits or times it | per-window spend total, advanced with the clock | check the cap per call instead of per window | `D` |
| `F-05` | Solvency — every accounted creditor can still withdraw what they are accounted | per-actor accounted balance | round a share calculation the wrong way | `P`, `U` |
| `F-06` | Upgrade and init — the implementation slot and the initialised flag change only on the documented path | the slot value after `setUp` | make `initialize` callable twice | `U` |
| `F-07` | Pair accounting — what one side debits equals what the other credits plus the fee; no sequence creates value | both sides' totals and the fee total | drop the fee from one side of the books | `P`, `D` |
| `F-08` | Liveness — no sequence leaves a withdrawal or exit path permanently reverting | a flag set when an exit call reverts for an actor who is accounted | let a pause set a state nothing can clear | `W`, `P` |

Three that are usually written wrong:

**`F-01` with the wrong slack.** A contract that can receive native coin or
tokens by direct transfer is not insolvent when it holds more than it accounts.
`P-37` is the force-feed case — a plain TRX transfer runs no code at all — and
`P-17` and `P-16` are the donation case, where reading `balanceOf(this)` was
itself the bug. The property is `held >= accounted`, with equality only where a
sweep function exists and is supposed to reconcile. Written as equality it
produces a counterexample on the first donation and buries the real one; written
over `balanceOf(this)` instead of the ghost it reproduces the Hundred Finance
bug inside the test.

**`F-04` against the clock.** A period cap is a function of time, so the handler
has to move time — `vm.warp` by a bounded amount between calls — and the ghost
total has to reset on the same boundary the contract uses. A suite that never
advances the clock cannot see the bug where the window resets early, which is
most of what `D` is about.

**`F-08` as an assertion about reverts.** A revert inside the fuzzer is not a
failure; most of them are the contract working. The property is narrower: an
actor the contract still accounts for, whose exit reverted, after a sequence
containing no act of their own that should have forfeited it.

## The handler is where suites lie

The properties are the easy part. Nearly every dishonest green campaign is a
handler problem.

- **Bound the actors.** Fuzzing `msg.sender` across the whole address space
  means most sequences are strangers doing nothing, and the occasional run that
  "steals the funds" turns out to have been the owner's own address. Use a fixed
  array of three or four named actors — attacker, user, second user, keeper —
  and index into it with `bound()`.
- **`bound()`, never `vm.assume`.** An `assume` that rejects throws the whole
  run away; at a 90% rejection rate the campaign is a tenth of the size it
  reports. Clamp instead.
- **Ghosts, not re-reads.** A property that re-reads the state the bug corrupts
  compares a corrupted number against itself and holds forever. The handler
  maintains the ghost total; the property compares the ghost to the contract.
- **Count what landed.** Every handler function records whether the call
  succeeded or reverted. The suite's vacuity guard reads those counters.
- **The guard is not an invariant.** Foundry evaluates `invariant_*` after every
  call, including the first; an invariant asserting that calls have landed fails
  on a single reverting first call. It belongs in `afterInvariant()`, which runs
  once a sequence is complete.
- **Target one thing.** Without `targetContract`, Foundry targets every contract
  deployed in `setUp` — including mocks, which the fuzzer will happily spend the
  campaign calling. Target the handler, and nothing else.

A handler whose calls revert more than about half the time is not a campaign,
it is a doorbell. Find the missing approval or the bad bound and fix it before
believing any result.

## Runners, and what may be installed

| Runner | Status here |
|---|---|
| Foundry invariant testing | **Default.** Part of the toolchain the method already requires. Always available |
| Echidna | Only if the target already pins it — an `echidna.yaml`, a `crytic` config, a CI job that runs it |
| Medusa | Same condition |
| `cargo`/`proptest` (Solana) | Default on that chain; `trdelnik`/`honggfuzz` only if the target pins them |

Iranti's "Never" list forbids installing third-party tools beyond the chain's
standard toolchain and the target's own pinned dependencies, and Echidna and
Medusa are both third-party installs. That rule does not bend for a better
fuzzer. What it costs is nothing, because the properties are written in the
**assertion dialect** — a function that asserts rather than returning a bool —
and Foundry, Echidna in assertion mode and Medusa all read the same file. A
target that already pins one gets its config emitted too; a target that does
not gets Foundry, which is enough.

**Read the target's own properties first.** A project that already fuzzes has
already thought about those invariants, and a bug under a property it tests is
unlikely. The interesting object is the gap: an asset or a cap the project
wrote no property about is a place its own team was not looking.
`fuzz_suite.py scaffold` lists what it finds.

## Sizing a campaign

Record the seed. A counterexample from an unrecorded seed is not reproducible,
and the first thing anyone reading the report will ask for is the sequence.

| Target | Runs | Depth | Wall-clock |
|---|---|---|---|
| One contract, small state | 256 | 50–100 | minutes |
| A protocol, several contracts | 1,000+ | 100–500 | an hour or more |
| Your own code before a freeze | until it stops finding things | 500+ | overnight |

Depth matters more than runs for sequence bugs: a cap that resets early needs
the window to pass inside one sequence, and at depth 20 it never does.

Stop when the campaign stops being informative — the same property breaking the
same way, or hours of green after a calibration that works. Then say in the
report how long it ran. "Four hours, no counterexample" and "twenty minutes, no
counterexample" are different claims and only one of them is worth much.

## What is recorded

`fuzz.json`, beside `report.json` in the hunt workspace. Shape and field rules
are in `tools/fuzz_suite.py`; what matters here is what it is for:

- `campaign` — seed, runs, depth, duration, calls landed, revert rate. Enough
  for someone else to run the same campaign.
- `properties` — one row per shape written, each `held`, `broken` or `notRun`,
  each with its calibration and the mutation used.
- a `broken` row carries its counterexample: the call count, the lead, the gate,
  and the path of the hand-written test once it exists.

`python tools/fuzz_suite.py check <workspace>/fuzz.json` is the gate. Unlike
the version check, **this one is meant to fail**: it exits non-zero on an
uncalibrated property, a campaign with no landed calls, a revert rate over
half, a `broken` row with no gate, or an unknown shape id. A suite that cannot
pass that check does not go in the report as coverage.

**The report page gets no fuzz panel, deliberately.** A counterexample lead
appears in the open panel like any other lead, because that is what it is. A
campaign that held is not a finding and would be the one thing on a findings
page that looks like progress while being an absence of evidence. It lives in
`REPORT.md` and `fuzz.json`, where a reader is already reading the record
rather than the news.

## Across hunts

This is the part that makes the suite *standing* rather than a one-off. Keep
the suite in the workspace, and on the next hunt of the same target re-run it
at the new commit before swapping any property.

A property that held at commit A and breaks at commit B is the best lead this
method can produce: the regression is dated, the diff that caused it is small,
and the fuzzer found it without anyone asking a question. Treat it as a
corroborated lead and attack it first.

The reverse is also information. A property that no longer compiles against
commit B says the shape it was written about has changed, and that is a place
to re-read rather than a maintenance chore to silence.

## Other chains

The catalogue translates; the scaffold does not. `tools/fuzz_suite.py`
emits Solidity for a Foundry-compatible EVM or TVM target and nothing else,
and says so rather than emitting something that looks like Rust.

- **Solana** — `proptest` over a strategy that produces instruction sequences,
  run against LiteSVM. The ghosts live in the test harness; the properties are
  the same eight. Account-model equivalents are in `chains/solana.md`.
- **TON** — the target's own sandbox harness, with sequences of internal
  messages. `F-08` matters more here than anywhere, because a stuck bounce
  handler is a liveness bug by construction.
- **TVM** — Foundry, with the differences in `chains/tron.md` applied by hand.
  Energy and the `transfer` return-value difference both change what a handler
  has to tolerate.

## What it cannot do

It cannot confirm a finding — only a hand-written passing test does that. It
cannot rule anything out. It cannot be reported as coverage of the precedent
libraries, which it does not touch. It cannot replace recon: a handler written
without the recon pack calls the wrong functions with the wrong powers, and
produces a clean campaign about nothing.

And it is not a reason to skip the sweep. A fuzzer searches the state space of
the code that is there; the precedents ask whether the right code is there at
all. No campaign finds a missing check nobody told it to look for.
