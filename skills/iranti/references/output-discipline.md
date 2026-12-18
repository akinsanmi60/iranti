# Output discipline

Copyright (c) 2026 @AkinAkinsanmi. Free to use — see LICENSE.

A finished hunt holds a 142-row coverage table, every ruled-out citation, every
open lead with its gate, the findings, the tests and the submission drafts. All
of it is worth keeping. Almost none of it belongs in the reply.

The pull is real and it is not laziness — it is the opposite. A run that spent
hours tiling 142 precedents wants to show the 142 rows, because the table *is*
the work. But a wall of rows is the one shape that hides a finding: the reader
scrolls, the two lines that mattered go past, and the hunt lands as a status
report rather than a decision.

**The reply is an index to the artefacts, not a copy of them.**

## Four destinations

| Goes to | Holds | Read by |
|---|---|---|
| The reply | counts, the submittable findings one line each, the caveats, the path, the next action | you, once, to decide what to do |
| `REPORT.md` | every finding in full, every ruled-out with its line, every open with its gate, the 142-row table | you, when you want the detail |
| `report.json` → `report.html` | the same as a structured record and a browsable page | you, and the next hunt's ledger |
| `submissions/<ID>.md` | one bug, in the programme's format | the programme, after **you** send it |

A thing lands in exactly one of these as its home. The reply may name it; the
reply never reproduces it.

## What the hand-back says

Under about twenty lines, plus at most one table — and the table lists
findings, never precedents. In order:

1. **What was hunted.** Target, commit, chain, programme. One line.
2. **The count by severity**, and how many are submittable.
3. **Each submittable finding, one line**: severity, what an attacker gets,
   `file:line`. Not the attack steps, not the fix, not the test.
4. **Any critical or high that is *not* submittable**, with the reason in a
   clause — out of scope, already known, admin-only with no amplifier. A
   high-severity bug the programme will not pay for is still something you want
   to know in the reply.
5. **Coverage as one number**, with the verdict split: `142 covered — 2
   confirmed, 11 ruled out, 2 open, 5 n/a`. That is the whole coverage report.
6. **The caveats below**, if any apply.
7. **The full absolute path** of `report.html`, and the command to open it.
8. **One next action.**

### The shape

> Hunted `<target>` at `<commit>` on <chain>, `<programme>`.
>
> **2 findings — 1 high, 1 medium. 1 submittable.**
>
> - **High · submittable** — a session key spends the whole balance past its
>   stated daily cap, `src/modules/SpendLimit.sol:112`.
> - **Medium · not submittable** — griefing on `claim()`, already in the
>   programme's known-issues list.
>
> 142 precedents covered — 1 confirmed, 118 ruled out, 2 open, 21 n/a. Two
> passes. 14 verdicts carried from the 2026-11-30 hunt at `a1b2c3d`.
>
> Report: `C:\hunts\target-2026-12-18\report.html`
>
> Next: the high is drafted at `submissions/IR-1.md` — read it and send it.

Example shape, not real numbers.

## Never in the reply

- **The precedent coverage table**, or any slice of it. Not the confirmed rows,
  not the open rows, not "here are the 21 that were n/a". It is a number in the
  reply and a table in the file.
- **A finding's full write-up.** Attack steps, root cause, suggested fix and
  PoC walkthrough are what `REPORT.md` is for.
- **Test source.** Not the exploit test, not a snippet of it. Give the path.
- **The submission draft's text.** Give the path; you read it before it goes.
- **A list of what was checked.** Coverage is the number. "I examined
  reentrancy, access control, oracle…" is the method describing itself.
- **Reasoning about leads that went nowhere.** A ruled-out precedent earned one
  line in the file and zero in the reply.

## What brevity never removes

Cutting length is not the same as cutting the things that change what you do
next. Each of these goes in the reply, short, even when nothing else does:

- **The sweep did not tile 142.** A lane failed, a deadline cut it, a library
  went unread. Say which rows are missing and why. An incomplete sweep reported
  as a complete one is the worst output this tool can produce.
- **Verdicts were carried from an earlier hunt** — how many, from which commit.
  Carried ground was not re-derived today.
- **How many passes ran.** One pass and three passes are different products.
- **The target did not build clean**, or its own tests were already failing
  before the hunt touched it.
- **Something could not be read** — the programme page, the known-issues list,
  a previous audit. Name it; scope was then assumed, not known.
- **A finding depends on forked live state**, and the block it was pinned to.
- **A fuzz campaign is still running, or was never calibrated.** A suite nobody
  proved alive is not coverage, and one still running has not reported yet.
  Either way the hunt is not finished, and the reply is the only place that can
  say so — `fuzz.json` will just look like a record. One line: how long it has
  run and what is outstanding.
- **Nothing was proven.** See below.

## Never round up in the reply

The reply is prose, and nothing validates prose. It is where an `open` at gate
3 quietly becomes "likely exploitable" and a single unmeasured path becomes
"critical". The verdict in the reply is the verdict in `report.json`, in the
same words. If the file says gate 3, the reply says gate 3 or says nothing.

Never state or estimate a payout. Programmes decide, and a number in the reply
becomes an expectation.

## A hunt that found nothing

Zero findings is a result and gets the same shape, at half the length: what was
hunted, `0 findings`, the coverage split, the open leads as a count with the
highest gate reached, the caveats, the path, the next action.

It is never padded. Not with the near-misses, not with informational
observations, not with a list of everything that turned out to be safe. A clean
target reported cleanly is worth something — it is the ruled-out citations in
the file, and the ledger entry that saves the next hunt the same ground.

## Nothing exists only in the reply

The reply scrolls away; the artefacts are the record. So anything the reply
asserts must already be in `REPORT.md` or `report.json` — if a caveat is worth
saying out loud, it is worth a line in the file first.

This runs one way only. The file holds a great deal the reply never mentions,
and that is the point.
