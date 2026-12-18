# The hunt ledger

Copyright (c) 2026 @AkinAkinsanmi. Free to use — see LICENSE.

A second hunt on the same target re-derives 142 verdicts the first hunt already
settled, and most of them have not changed. The ledger is the record that makes
the second run cheaper without making it dishonest.

Dishonest is the easy failure. A verdict carried forward from an older commit
is a "ruled out" written about code that may no longer exist, and in the
coverage table it reads exactly like one checked this morning. So carry-forward
is decided by git, not by judgement.

## What it is

One append-only TSV at the hunts root, beside the hunt folders and **outside
every clone**:

```
<hunts-root>/
  ledger.tsv
  safe-modules-2026-12-07/
  some-vault-2026-12-18/
```

Columns, in this order: `date target commit chain id verdict file line ref note`.

`target` is the repo URL, not the folder name, so the same project tracked
across two hunt folders is one target. `file` and `line` are the cited
evidence. `ref` is the proof path for a confirmed row. One row per precedent
per run.

## The three operations

```
python tools/ledger.py add <workspace>/report.json
python tools/ledger.py prior --repo <clone> --to-commit <sha> [--target URL]
python tools/ledger.py stats [--all]
```

`--ledger PATH` overrides the location, as does `IRANTI_LEDGER`.

**`add`** runs at the end of step 6, from the run's own `report.json`. That
file is already the permanent record, so the ledger is derived from it rather
than written alongside it, and the two cannot disagree. It refuses a report
still carrying `"example": true`, and drops any row whose verdict is not one of
the four.

**`prior`** runs in step 1, before the sweep. It prints three lists for the
lane briefs. Nothing else reads the ledger.

**`stats`** runs when ranking. It is the only thing in the ledger that crosses
targets, and it never produces a verdict.

## What carries, and what does not

| Prior | What happens | Why |
|---|---|---|
| `ruled out`, cited file untouched since that run's commit | **Carries** as a prior | The line that stopped it is the line that is still there |
| `ruled out`, cited file changed | Expires | The ruling was about code that moved |
| `ruled out`, no `file:line` | Expires | The sweep schema requires a citation; a row without one was never a ruling |
| `n/a` | Re-asked | An `n/a` is a claim about the whole target — "there is no signature verification here" — and no diff can confirm that still holds. Re-asking is a presence check, which is cheap |
| `open` | Re-asked, with last run's note | Unfinished work does not become a standing state |
| `confirmed` | Re-proved by running its test | The test exists and running it is cheap. If it now fails, the project patched it — that is the news, not a saved step |
| Any row whose run recorded no commit | Expires | Nothing to diff against |
| Range where no source file changed at all | Everything carries | Same commit, or a docs-only bump |

Each row is diffed from **the commit it was written about**, not from one
baseline for the target. A target hunted at A and again at B carries rows of
both ages, and judging an A-era row against `B..C` would silently carry it over
everything `A..B` changed.

## How a lane uses a prior

Carried rows go into the lane brief under **Priors**, as rows the lane does not
have to re-derive. They are not verdicts the lane inherits in silence:

- A lane that **agrees** keeps the verdict and the original citation, and the
  report says which ids were carried and from which commit.
- A lane that **disagrees** re-derives from scratch and says so. A prior loses
  every argument with a lane that actually read the code.
- A carried row whose cited line no longer says what the row claims is the same
  failure as a bad citation inside one run: the row goes back to `open` and the
  lane re-sweeps.

The report states the split plainly — "17 of 142 carried forward from the
2026-12-01 run at `a1b2c3d`, 125 swept". A reader who distrusts the carry can
see exactly how much of the sweep it covers.

## Across different targets

Nothing carries. A precedent that was `ruled out` on someone else's codebase
says nothing about this one, and a ledger that let it would be the loosest
possible matching dressed up as experience.

What does cross targets is one statistic: how often each precedent has ever
become a confirmed finding. `stats` prints it, and step 3 uses it to order the
attack queue — which hypothesis to attack first, never which to skip. A
precedent that has never paid anywhere is still asked in full.

## Rules

1. **Append-only.** Never edit or delete a row. A changed verdict is a new row
   with a later date; the newest row for a target and id wins.
2. **Never inside a clone.** A ledger committed to a target's repo leaks every
   other target it holds. Keep it at the hunts root, and never commit or
   publish it.
3. **It records locations, not exploits.** Id, verdict, `file:line`, a proof
   path and one line of text. No PoC code, no credentials, no RPC keys, no
   personal details, nothing from a programme's private channel.
4. **It holds undisclosed findings.** A confirmed row names a live bug in
   somebody's code. Treat the file the way the report is treated: local, not
   shared, not published. If the machine is shared, it does not belong on it.
5. **A damaged ledger is refused, not guessed at.** A wrong header or a
   truncated row stops the tool. Rebuild it from the `report.json` files, which
   are the real record.
6. **No ledger is a valid state.** A first hunt has none, and `prior` on a
   missing file prints "nothing to carry forward" and the sweep runs in full.
   The ledger is never a prerequisite for hunting.
