---
description: Run a full Iranti hunt end to end — scope, recon, the 142-precedent sweep, exploit attempts, grading and the report.
argument-hint: <repo url or local path> [commit]
---

Run the complete Iranti method against: **$ARGUMENTS**

Follow `${CLAUDE_PLUGIN_ROOT}/skills/iranti/SKILL.md` in order, all seven steps.
Do not skip a step, and do not reorder them — step 0 exists because an
out-of-scope finding pays nothing and a live test voids a bounty.

Read these as you go:

- `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/rules-of-engagement.md` — first, always
- `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/attack-classes.md`
- `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/sweep.md` — before step 3, for the parallel lanes and the merge
- `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/ledger.md` — if this target has been hunted before, or before recording this run
- `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/multi-pass.md` — at the start of step 3, to decide how many passes this target is worth
- `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/proof-gates.md` — before step 3 writes a verdict and while step 4 drives each attempt
- `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/fuzzing.md` — at the end of step 3, before starting the standing suite, and again in step 5 when the campaign is collected
- `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/not-a-finding.md` — before step 5 grades anything, and before any `submissions/` file is written
- `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/chains/<chain>.md` — for every chain the target ships to
- the four `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/precedents-*.md` libraries

Hard rules for this run:

1. **Never touch a live network.** No deploy, no broadcast, no state-changing call. Local tests and read-only pinned forks only.
2. **A finding needs a passing exploit test** that shows the attack succeeding and asserts the damage. "This looks odd" is an open lead, not a finding.
3. **All 142 precedents get an explicit verdict** — confirmed, ruled out, open, or n/a. Never leave one blank, and never mark one n/a for looking EVM-only without translating it through the chain mapping table first. Every `open` names the first of the four gates it did not pass, and a gate-1 failure is not `open` at all: `open` means unproven, not unformed.
4. **A sweep lane cannot confirm anything.** Lanes return `ruled out`, `open` or `n/a`; `confirmed` is written only after the test passes. Every `ruled out` carries `file:line`, and the cited lines get re-read before the rows are merged.
5. **"A malicious admin can do X" is not a finding.** Every published judging policy assumes assigned roles behave. It becomes one only through a named amplifier — a non-admin reaches the path, the role can be acquired, the admin exceeds the published trust model, the admin is a contract a user can steer, the harm outlives the admin, or it amplifies a bug that was already user-reachable. Same for the rest of the not-a-finding list: it decides whether something goes in `submissions/`, never whether the question is asked, and anything it stops is still written up as not submittable with the reason.
6. **A fuzz campaign claims only what it earned.** Start the standing suite at the end of step 3 (`python ${CLAUDE_PLUGIN_ROOT}/skills/iranti/tools/fuzz_suite.py scaffold --clone <clone> --workspace <workspace>`) so it runs while step 4 does. A counterexample is a lead to re-write by hand, not a finding. A property that held is **never** a `ruled out` — that verdict is a claim about a specific line. Before the campaign goes in the report, prove each property alive with a mutation it must catch and run `python ${CLAUDE_PLUGIN_ROOT}/skills/iranti/tools/fuzz_suite.py check <workspace>/fuzz.json`, which refuses an uncalibrated property, a campaign where nothing landed, and a broken property with no gate.
7. **You do not submit.** Write the submission files; the human sends them.

If the programme page cannot be read, stop and ask for it rather than guessing
scope.

Finish by reporting, in plain words and under about twenty lines: what was
hunted, findings by severity, each submittable one on a single line, any
critical or high that is not submittable with the reason, coverage as one
number with its verdict split, and the full local path to `report.html`.

**The 142-row coverage table stays in `REPORT.md` and never goes in the
reply** — nor do attack steps, fixes, test source or submission text. Give the
path. Short is not quiet: an incomplete sweep, verdicts carried from an earlier
hunt, how many passes ran, a target that did not build clean, or anything that
could not be read each keeps its line. Full rules in
`${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/output-discipline.md`.
