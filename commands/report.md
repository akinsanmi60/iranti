---
description: Step 6 — write REPORT.md, report.json and the local report.html for a finished hunt.
argument-hint: [workspace path]
---

Write up the hunt in: **$ARGUMENTS**

Follow step 6 of `${CLAUDE_PLUGIN_ROOT}/skills/iranti/SKILL.md`.

1. `REPORT.md` in the workspace root, containing the engagement card, the
   findings (severity, title, `file:line`, root cause, attack steps, impact in
   money or control, PoC test path, suggested fix, submittable yes/no), the
   ruled-out items each with its reason, the open leads each with what would
   close them, and the **142-row precedent coverage table**.
2. `report.json` — the permanent record. Shape is documented in
   `${CLAUDE_PLUGIN_ROOT}/skills/iranti/report/template.html`, with
   `"example": false`.
3. Render the page: `python ${CLAUDE_PLUGIN_ROOT}/skills/iranti/tools/render_report.py <workspace>/report.json`. It
   copies the template and replaces **only** the JSON inside
   `<script type="application/json" id="report-data">`, writing every `<` as
   `&lt;` so code in a finding cannot close the script tag. Give each open lead
   a `gate` (1 attack, 2 reachability, 3 trigger, 4 impact — the first it did
   not pass) and the panel will show how close it is.
4. `submissions/<ID>.md` for each finding that passed the submission gate in
   `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/not-a-finding.md`, in the
   programme's own format, with the full test file inline. One vulnerability per
   file. Everything the gate stopped stays in `REPORT.md` with
   `"submittable": false` and the reason in its note — including anything whose
   only attacker is a malicious admin, which every published policy treats as
   the trust model rather than a bug.
5. If a standing fuzz suite ran, paste the section
   `python ${CLAUDE_PLUGIN_ROOT}/skills/iranti/tools/fuzz_suite.py check <workspace>/fuzz.json` prints into
   `REPORT.md`, so the campaign's counts in the report are the counts in
   `fuzz.json`. The campaign stays in `REPORT.md` and `fuzz.json` and gets no
   panel on the page: a counterexample lead belongs in the open panel like any
   other lead, and a campaign that held is not a finding. A property that held
   is never written as a `ruled out`. See
   `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/fuzzing.md`.
6. Record the run: `python ${CLAUDE_PLUGIN_ROOT}/skills/iranti/tools/ledger.py add <workspace>/report.json`. Give
   every precedent row an `evidence` field (`file:line`) — that is what lets a
   later hunt on this target carry the verdict instead of re-deriving it, and a
   row without one never carries. See
   `${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/ledger.md`.

Then open it locally: `start "" "<workspace>\report.html"`.

Hand it back under about twenty lines, following
`${CLAUDE_PLUGIN_ROOT}/skills/iranti/references/output-discipline.md`:
counts by severity, each submittable finding on one line, any critical or high
that is not submittable with the reason, coverage as a single number with its
verdict split, the caveats, the full path, one next action. **The 142-row table
goes in `REPORT.md`, never in the reply** — and neither do attack steps, fixes,
test source or submission text. Give paths instead. Short is not quiet, though:
an incomplete sweep, carried verdicts, how many passes ran, or anything that
could not be read each keep their line.

**Never publish the report** — not as an artifact, not to any host. It is read
from disk. Never put secrets, emails or personal details in it. The ledger is
the same: it names undisclosed bugs by location, so it stays at the hunts root,
outside every clone, uncommitted and unpublished.

**Never claim a payout.** Programmes decide. State what is submittable and what
the published table pays for that severity, nothing more.

An empty report is a real result. If 142 precedents came back ruled out or n/a,
say so plainly — that is a successful hunt on solid code, not a failed one.
