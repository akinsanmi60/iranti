# The four gates

Copyright (c) 2026 @AkinAkinsanmi. Free to use — see LICENSE.

`open` is the loosest verdict in the method, and it collects everything a run
did not finish. Without structure it spans two things that are nothing alike:

- a three-call attack that runs, with the damage un-measured; and
- something that looked odd on line 212.

Both get written as "open — needs more work", and in the coverage table they
read the same. The four gates make the difference visible by making every open
lead say **which gate it is stuck at**.

They answer *is this real?* `not-a-finding.md` answers *is a real one payable?*
Both run, in that order: nothing is worth checking against a payout policy
until it is known to exist.

## The gates

Ordered cheapest to most expensive. **You cannot claim a later gate over an
unproven earlier one** — "impact: catastrophic" written above an untraced call
path is the exact failure this is here to stop.

### Gate 1 — Attack

> Is there an attacker and an action?

**Passing costs:** a named actor (outsider, user, another protocol, a malicious
token, a keeper, an admin), the sequence of calls they make, and what they hold
at the end that they did not hold at the start.

If the actor is an admin, stop and apply the admin rule in `not-a-finding.md`
before spending anything else on it.

**Failing:** there is no lead. "The code does X oddly", "this looks
inconsistent", "no event is emitted here" are observations, not attacks. Record
them as informational if they are worth recording, or drop them.

**A gate-1 failure is never `open`.** `open` means unproven. It does not mean
unformed, and letting it mean that is how a report fills with noise.

### Gate 2 — Reachability

> Can that actor reach the code from outside, at this commit, with the
> permissions they actually hold?

**Passing costs:** the external entry point as `file:line`, the path from it to
the vulnerable code, and the access check that path passes — or the absence of
one, named.

**Failing with a line that stops it** → `ruled out`, citing that line. This is
the same citation the sweep already requires, so a gate-2 failure is a finished
answer rather than an unfinished one.

**Failing because the path could not be traced** → `open` at gate 2. The
missing proof is a call path, and that is a cheap thing to go and get.

### Gate 3 — Trigger

> Can the attacker put the system into the state the bug needs?

**Passing costs:** every precondition named, with who controls it — the branch
taken, the ordering of calls, the balances, the allowance, the block or
timestamp, the state of another protocol.

A precondition nobody controls is not a trigger. A specific block hash, an
unrelated whale happening to withdraw, an oracle happening to be stale — if the
attacker cannot arrange it and cannot wait for it, say so rather than assuming
it. Code4rena rates a hypothetical path at Medium at best, and only "with
stated assumptions".

**Failing with a line that prevents the state** → `ruled out`, citing it.
**Unshown** → `open` at gate 3.

### Gate 4 — Impact

> Does it produce harm the programme's severity table recognises, and can you
> put a number on it?

**Passing costs:** what is lost, locked or broken, how much of it, and whose it
was. Numbers, not adjectives.

"An invariant is broken" with no consequence attached is a gate-4 failure, not
a finding with unclear severity.

**Failing** → `open` at gate 4: it works mechanically, the harm is unmeasured.
Check `not-a-finding.md` before spending more on it — dust, rounding, event
values and view returns all live here, and most of them are refused.

### All four, plus a passing test

A test that shows the attack succeeding and asserts the damage is what turns
the lead into **`confirmed`**. It is not a fifth gate: it is the evidence for
gates 1, 3 and 4 at once, which is why the method will not call anything a
finding without it.

## The same lead at each gate

> "`Router.settle()` credits the caller before the token transfer is checked."

| Stuck at | What is written | What it is worth |
|---|---|---|
| 1 | Nothing yet — there is no actor and no sequence, only a line that looks wrong | An observation. Not a lead |
| 2 | `open`, gate 2. "`settle()` is `external`, but every call path found runs through `onlyRouter`; the path a plain caller would use is not traced yet" | Worth an hour. Either a path exists or the guard rules it out |
| 3 | `open`, gate 3. "Reachable at `Router.sol:88` by any caller. Needs a token whose `transfer` returns false without reverting; whether the supported-token list permits one is unchecked" | Nearly real. One question from a test |
| 4 | `open`, gate 4. "Runs end to end on a mock false-returning token. Credit is granted with no tokens received; the amount a real attacker could extract is not yet measured" | One measurement from a finding |
| — | `confirmed`. Test asserts 1,000 USDT credited against a zero balance change | A finding |

Same code, same line, five different things. The gate number is what separates
them, and it costs one digit to record.

## Recording it

Every `open` row carries `gate`: **the number of the first gate it did not
pass.** That field is "what proof is missing", made mechanical — whatever the
named gate requires is exactly what is needed.

- **Sweep lanes** return it on every `open` row (schema in `sweep.md`).
- **The attack queue** in step 3 sorts by gate descending inside a payout band.
  A gate-4 lead is one measurement away; a gate-2 lead may be nothing.
- **The report's open panel** shows it, so a reader can see which leads are
  close without reading every row.
- **The ledger** re-asks every open lead on a later hunt. The gate number tells
  the next run where to resume instead of starting over.

## What the gates do not do

They do not make anything a finding. A lead can pass all four and still fail the
submission gate — out of scope, already known, admin-only. They do not replace
the exploit test; gate 4 is passed by measurement, `confirmed` by a passing
test. And they never licence a guess: a gate is passed with evidence, in the
same way a `ruled out` is, or it is not passed.
