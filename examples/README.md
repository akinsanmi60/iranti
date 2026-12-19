# Example output

What a finished hunt looks like, so you can judge the output before installing.

| File | What it is |
|---|---|
| `report.html` | The report page, rendered. Open it in a browser. |
| `report.json` | The data behind it — the permanent record each hunt saves. |

`report.html` is `report.json` run through
`python skills/iranti/tools/render_report.py examples/report.json -o examples/report.html`.
`tests/validate.py` re-renders it on every run and fails on a diff, so the page
cannot drift from the record it claims to show.

**This is sample data.** The target, the finding and the verdicts are invented to
show the shape of a report. The page carries an **"Example data"** badge in its
header for exactly that reason. It is not a real engagement, and `ExampleAccount`
is not a real project.

## What to look at

- **The finding** — severity, the exact `file:line`, root cause, numbered attack
  steps, impact in plain terms, the path to the passing exploit test, and a
  suggested fix. A finding without a passing test never reaches this section.
- **Open** — leads that are not findings yet, each recording *what proof is
  missing* and **which of the four gates it is stuck at** (attack, reachability,
  trigger, impact). A gate-4 lead is one measurement from a finding; a gate-2
  lead may be nothing. Iranti does not promote these to findings to pad a
  report.
- **Ruled out** — each with the specific line that stops the attack. This is the
  part most reports omit, and it is what makes the sweep auditable.
- **Precedent coverage** — every one of the 142 precedents gets an explicit
  verdict: confirmed, ruled out, open, or n/a. The example shows a 20-row slice;
  a real hunt has all 142 rows.

## A note on empty reports

A hunt that finds nothing still produces a full report, with 142 ruled-out and
n/a rows and the reasons for each. That is a successful hunt, not a failed one —
it tells you where the code is actually solid, and it is the honest outcome most
of the time on audited code.

A tool that always finds something is not finding bugs. It is generating them.
