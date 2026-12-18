# Passes

Copyright (c) 2026 @AkinAkinsanmi. Free to use — see LICENSE.

One sweep over 142 precedents is one angle on the target: *which known bug
shapes does this code have?* It is a good angle, and it is the reason the
library exists. It is also the only angle, and it has a blind spot the size of
everything nobody has published yet.

A second pass that asks the same 142 questions again mostly reproduces the
first. A second pass **organised differently** does not. That is what this file
is: three passes with three different organising principles, run blind of each
other, then merged.

## The three passes

| Pass | Organised by | Asks | Finds what the others miss |
|---|---|---|---|
| **1 Precedents** | the library, W/U/P/D | "Does this target have the shape that broke someone else?" | Known bug classes, cited, with a payout history |
| **2 Entry points** | the target's own surface | "For every externally reachable function, who can call it, what does it change, and what happens if the caller is hostile?" | Unguarded doors nobody wrote a precedent about |
| **3 Assets** | the things worth taking | "For each asset at risk, how could it be taken, locked, forged, double-counted or inflated?" | Paths that cross several contracts and belong to no single entry point |

Pass 1 is the sweep in `sweep.md`, unchanged. Passes 2 and 3 fan out the same
way: one lane per contract or per asset group, each reading the same recon pack.

## What each pass owns

**Pass 1 owns the coverage table.** The 142 rows and their verdicts come from
it and only it. Passes 2 and 3 do not re-ask the precedents — they are not
organised around them, and asking again is the duplication that buys nothing.

**Passes 2 and 3 own recall.** They return leads, with gates, in the schema
`sweep.md` already defines. They have one power over pass 1: **a pass-2 or
pass-3 lead that contradicts a pass-1 `ruled out` sends that precedent back.**
A later pass that walks an entry point and finds the guard does not cover the
path pass 1 cited has found a bad citation, which is exactly the failure the
citation audit exists to catch.

## Passes run blind

A later pass must not see an earlier pass's verdicts before forming its own.
Shown them, it reads as confirmation: the same model that wrote "ruled out,
`Vault.sol:41`" will agree with itself when asked. Agreement reached that way
is not corroboration, it is an echo, and it is worse than no second pass
because it feels like evidence.

So each pass's lanes are given the recon pack and nothing else from the other
passes. They are merged afterwards, by the lead, in one step.

Priors from the ledger are the deliberate exception, and they are marked as
priors from a named earlier commit — a different hunt, not this hunt's own
first opinion.

## Dedup, and corroboration

Three passes over one target produce heavily overlapping leads. The same
unchecked return value is a precedent in pass 1, an entry point in pass 2 and
a route to the token balance in pass 3.

Group them the way the sweep already groups: by **(file, function, root
cause)**. One hypothesis per group, carrying every pass and precedent id that
reached it.

Then the useful part. **A lead reached independently by more than one pass is
corroborated**, and that is a real signal rather than noise, because the passes
were organised differently and run blind. Record the count:

- Reached by one pass → ordinary lead, ranked by payout × likelihood, then gate.
- Reached by two passes → rank it above single-pass leads in the same band.
- Reached by all three → attack it first, whatever the band.

Corroboration is **observed**, not asserted. That is the whole reason it is
worth having, and it is why there is no confidence score here — see below.

## When to stop

Pass 1 always. Passes 2 and 3 when the target is worth them.

| Situation | Passes |
|---|---|
| First look at an unknown repo, or a scoping pass | 1 |
| A real hunt on a programme that pays | 1 and 2 |
| A contest with a large pot, or your own code before a freeze | all 3 |
| A deadline inside 24h | finish the pass you are in, then write up |

**The stopping rule**, where there is budget for more: stop when a pass adds no
new deduped lead above gate 2. A pass that produces only gate-1 observations
and leads already found is a pass that has stopped reading. Three is the cap,
not because four would find nothing, but because by then the cost is better
spent driving the best lead up a gate than finding a fourth way to describe it.

## There is no confidence score

A common design gives each finding a confidence from 1 to 100 and reports above
a threshold. Iranti does not, deliberately.

A model's self-reported confidence is a number it writes about its own output.
It is uncalibrated, it moves with phrasing, and it is the easiest field in a
report to fabricate — nothing checks it, so nothing stops it. Worse, it
*substitutes* for the work: a lead marked 85 feels settled in a way that a lead
marked "gate 3, trigger unshown" does not.

The two signals here are both observed:

- **The gate** is what the lead has actually been shown to clear.
- **The corroboration count** is how many independently-organised passes
  reached it.

Neither can be written without doing something. A confidence score can.

## Cost

Three passes is roughly two to three times one sweep. Say so before starting
one, and say in the report how many passes ran — a one-pass hunt and a
three-pass hunt are different products, and a reader cannot tell them apart
from the coverage table, which is 142 rows either way.
