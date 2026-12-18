# The parallel sweep

Copyright (c) 2026 @AkinAkinsanmi. Free to use — see LICENSE.

Step 3 puts 142 precedent questions to one target. Read serially, that is one
context holding four libraries (about 2,000 lines), the whole target, and a
growing pile of verdicts. Accuracy falls off long before the last library:
late precedents get matched loosely against a target the context no longer
remembers in detail.

This file splits the sweep into lanes that run at the same time, each holding
one library and the same recon pack. It is the same 142 questions and the same
four verdicts. What changes is that no lane carries another lane's reading, and
that every "no" has to come back with a citation the lead can check.

## When to fan out

| Situation | Do this |
|---|---|
| The agent can start sub-agents, and recon (step 2) is done | Fan out. Default. |
| No sub-agent tool | Serial fallback, below. Same lanes, same order, one after another. |
| Recon not done | Stop. A lane without the recon pack re-reads the target and the saving is gone. |
| Contest deadline inside 24h | Fan out, but cut to the lanes the target actually touches, and say in the report which lanes were not run. |

Fanning out does not reduce what gets read; it reduces what gets read *together*.
Do not use it to read less.

## Step A — write the recon pack

Recon happens once, in the lead context. Write it to `sweep/brief.md` in the hunt
workspace and give each lane that path, rather than pasting it into five prompts:

```
sweep/brief.md
  Engagement card        the table from step 0, verbatim, scope and exclusions included
  Clone path             absolute path; the lane reads from here
  Chain(s)               and which references/chains/*.md file applies
  Entry points           every externally reachable function: caller, state changed, money moved
  Assets at risk         tokens, native coin, roles, signer sets, limits, nonces, allowances, prices, names, fees
  Threat model           the paragraph from step 2
  Known issues           published audit findings and the programme's known-issues list
  Build and test         the commands that already work, so a lane can read test output
  Priors                 carried verdicts from an earlier hunt, if any — see ledger.md
```

A lane that finds the pack wrong or thin says so in its return instead of
guessing. That is a recon bug, not a sweep bug, and it is worth the round trip.

## Step B — the lanes

| Lane | Reads | Owns | Returns |
|---|---|---|---|
| `W` | `precedents-wallets.md` | `W-01..W-35` | 35 verdict rows |
| `U` | `precedents-upgrades.md` | `U-01..U-32` | 32 verdict rows |
| `P` | `precedents-payments.md` | `P-01..P-40` | 40 verdict rows |
| `D` | `precedents-agents.md` | `D-01..D-35` | 35 verdict rows |
| `C` | `attack-classes.md` + the chain file | the taxonomy | hypotheses, one per class per entry point |

Lane `C` returns no verdict rows. It covers what the precedents do not: the
generic classes applied to this target's own entry points, plus the chain's own
classes from the mapping table.

Split a precedent lane in two at a lettered section boundary when its library is
over 500 lines — today that is `precedents-agents.md` only, so the default is six
lanes. Each half owns an explicit id range and returns rows for that range only.
Never split by "the ones that look relevant": the ranges have to tile the library
with no gap, or the coverage table cannot be assembled.

## Step C — the lane brief

Every lane gets the same brief with its own library substituted. Keep it this
short; a lane that is told how to think reports what it was told.

```
Read <workspace>/sweep/brief.md first: engagement card, clone path, entry points,
assets, threat model, known issues, and any priors.

Your lane is <LIBRARY> (<RANGE>). Read
<skill>/references/<library>.md and <skill>/references/chains/<chain>.md.

For every id in your range, take the entry's Target check and put that question
to the code at the clone path. Return exactly one row per id, in the schema below.
Your range has <N> ids; return <N> rows.

You are read-only. Do not write into the clone, do not install anything, do not
run build or install commands, do not touch any network, do not write exploit
tests. Reading the clone and running its existing test suite read-only is all.

You cannot return "confirmed". A finding is confirmed by a passing exploit test
and nothing else, and writing that test is not your job. The strongest verdict
you can return is "open" with a lead.
```

## Step D — the return schema

One JSON object per lane, written to `sweep/<lane>.json`:

```json
{
  "lane": "P",
  "range": ["P-01", "P-40"],
  "rows": [
    {"id": "P-07", "verdict": "ruled out",
     "evidence": "src/Pay.sol:142 — SafeERC20.safeTransfer, reverts on a false return"},
    {"id": "P-12", "verdict": "open", "gate": 3,
     "evidence": "src/Pay.sol:88 — token.transfer(...) return value not read",
     "missing": "whether the supported-token list permits a false-returning token",
     "lead": {"priority": "high",
              "entry": "Pay.settle(address,uint256)",
              "rootCause": "unchecked transfer return",
              "asset": "user credit balance"}},
    {"id": "P-19", "verdict": "n/a",
     "absent": "no vault, no share accounting anywhere in scope"}
  ],
  "packProblems": []
}
```

Required by verdict — a row missing its required field is not a row:

| Verdict | Must carry |
|---|---|
| `ruled out` | `evidence`: `file:line` **and** what that line does to stop it |
| `open` | `evidence`: `file:line` of the reachable code; `gate`: the first of the four gates it did not pass; `missing`: what that gate needs |
| `n/a` | `absent`: the named feature the target does not have |

Four rules do the work:

1. **A lane that cannot cite returns `open`, never `ruled out`.** Ruling a
   precedent out is a claim about a specific line. No line, no ruling.
2. **"Looks EVM-only" is not `n/a`.** Translate through the mapping table at the
   end of the chain file first. If the precedent has no row there, say that in
   `absent` rather than skipping it.
3. **A cross-reference stub is judged on the entry it points at.** Follow the
   pointer into the other library and read the full entry.
4. **An `open` names the gate it is stuck at.** The four gates are in
   `proof-gates.md`: attack, reachability, trigger, impact. A lead that fails
   gate 1 — no actor, no sequence, just something that looked odd — is not
   `open`. `open` means unproven, not unformed, and a lane that uses it for the
   second fills the report with noise.

## Priors from an earlier hunt

A re-hunt may arrive with carried verdicts — rows an earlier run settled on
files this commit did not touch. `references/ledger.md` decides what is allowed
to carry; what matters to a lane is how to treat one:

- A prior is a row the lane **need not re-derive**, not one it must keep.
- A lane that disagrees re-derives from scratch and says so. A prior loses every
  argument with a lane that read the code.
- A carried row whose cited line no longer says what it claims is the same
  failure as a bad citation inside one run: back to `open`, and re-swept.
- The lane returns carried rows in its output like any other row, marked
  `"carried": "<commit>"`, so the report can state the split.

Nothing carries between different targets. A precedent ruled out on someone
else's codebase says nothing about this one.

## Step E — merge, audit, dedup

The lead does this, and does not skip it. A parallel sweep is only worth running
if the lead checks the lanes rather than pasting them together.

**Completeness.** The rows must tile 142 ids exactly: no missing id, no duplicate,
no id outside its lane's range, no blank verdict, no verdict outside the four.
Count them; do not estimate. A carried row counts as covered, and the report
says how many were carried and from which commit.

**Citation audit.** Every `file:line` cited must exist in the clone — that part is
mechanical, so check it mechanically against the file's line count. Then re-read
the actual line for:

- every `ruled out` on a precedent that touches money movement, authorisation or
  signature checking, and
- one in five of the remaining `ruled out` rows, picked at random.

A citation that does not exist, or does not say what the row claims, flips that
row to `open` and sends the whole lane back for one re-sweep. One bad citation is
usually not one bad row; it is a lane that stopped reading.

**Dedup.** Lanes will flag the same bug under different ids — a missing nonce
lands in both `W` and `P`, a cap checked per-call lands in both `D` and `U`.
Group the leads by (file, function, root cause). Each group becomes **one**
hypothesis carrying all of its precedent ids. Step 4 writes one test per
hypothesis, not one per id. When that test passes, every id in the group turns
`confirmed` against the same test path.

**Rank.** Order the hypotheses by (likely payout × likelihood) using the
programme's own severity table, and attack from the top. Inside a band, sort by
corroboration first, then gate descending: a lead two passes found beats one
pass's gate-4, and a gate-4 lead beats a gate-2 lead that may be nothing. Lane
`C`'s hypotheses join the same ranked list; they are not a second pass.

This whole file is **pass 1**, the precedent pass, and it owns the 142-row
coverage table. Passes 2 and 3 are organised around entry points and assets
instead, run blind of this one, and return leads rather than precedent rows.
See `multi-pass.md` for when they are worth running.

## Serial fallback

With no sub-agent tool, run the same lanes in the same order — `W`, `U`, `P`,
`D`, then `C` — one after another, writing each lane's rows to
`sweep/<lane>.json` before starting the next. Finish and write a lane before
reading the next library, so the context carries verdicts rather than four
libraries at once.

The citation audit sampling drops to nothing: the reading was yours. The
completeness check, the evidence requirements and the dedup all stay. So does the
rule that only a passing test gives a `confirmed`.

## What the sweep still cannot do

It cannot confirm anything. It cannot write the report. It cannot decide scope —
the engagement card was settled in step 0 and a lane that wants to widen it is
answered with "no", in the report, as an out-of-scope note. And it cannot be run
instead of recon: five lanes each reconstructing the target from scratch is
slower, costlier and worse than one lane reading a pack that was written once.
