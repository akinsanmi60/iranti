# Architecture

How Iranti is put together, and why.

## The shape

Iranti is one skill, four reference libraries, four chain files, five slash
commands and five test suites. There is no runtime, no scanner and no service.
The whole thing is text an agent reads, plus the checks that keep that text
honest.

```
skills/iranti/
  SKILL.md                     the method — 7 steps, read top to bottom
  references/
    rules-of-engagement.md     step 0: venues, refusals, scam filter
    attack-classes.md          step 3: the taxonomy, one hypothesis per entry point
    sweep.md                   step 3: the parallel lanes, their schema and the merge
    ledger.md                  steps 1 and 6: what an earlier run still settles
    not-a-finding.md           step 5: the submission gate and the admin rule
    proof-gates.md             steps 3 and 4: the four gates an open lead climbs
    multi-pass.md              step 3: three passes, three organising principles
    fuzzing.md                 steps 3-6: the standing suite, and what it may claim
    output-discipline.md       step 7: what the reply says, and what it never pastes
    precedents-wallets.md      W-01..W-35
    precedents-upgrades.md     U-01..U-32
    precedents-payments.md     P-01..P-40
    precedents-agents.md       D-01..D-35
    chains/{evm,tron,solana,ton}.md    chain semantics + a mapping table
  report/template.html         step 6: the local report page
  VERSION                      generated; the version an installed copy reads
  tools/ledger.py              the cross-run ledger: add, prior, stats
  tools/check_version.py       step 1: is this copy of Iranti stale?
  tools/fuzz_suite.py          steps 3-5: scaffold, calibrate, refuse a decoration
  tools/render_report.py       report.json + template.html -> report.html
commands/                      /iranti:{hunt,scope,recon,sweep,report}
tests/                         validate.py, verify_citations.py, test_ledger.py,
                               test_version.py, test_fuzz_suite.py
tools/build_catalog.py         regenerates the three catalogue pages below
tools/incidents.py             the dated incidents behind the timeline and preview
docs/precedents.md             all 142 with their sources, browsable
docs/checks.md                 every Target check — what the sweep actually asks
docs/index.html                the same data, searchable, self-contained
```

## Step-to-file map

| Step | What happens | Reads |
|---|---|---|
| 0 Rules of engagement | Engagement card filled before any code is read. Stops and asks rather than guessing scope | `rules-of-engagement.md` |
| 1 Workspace | Clone at the pinned commit into a dedicated hunt folder; build; run the target's own tests; read the priors from any earlier hunt; check this copy of Iranti is current | `ledger.md`, `skills/iranti/tools/check_version.py` |
| 2 Recon | Entry points, assets at risk, threat model, written once as the recon pack | `chains/<target chain>.md` |
| 3 Hypotheses | One hypothesis per entry point per class, then all 142 precedents, each with a verdict — fanned out into one lane per library, over one to three blind passes. The standing fuzz suite is scaffolded and started here, because it costs wall-clock | `attack-classes.md`, `sweep.md`, `multi-pass.md`, `proof-gates.md`, `fuzzing.md`, all four `precedents-*.md`, the chain mapping table |
| 4 Exploit | One test per hypothesis in the clone's `iranti/` test dir, driven up the four gates | `proof-gates.md` |
| 5 Confirm and grade | Clean rebuild; grade against the programme's table; re-check scope; run the submission gate; collect and calibrate the fuzz campaign | the engagement card from step 0, `not-a-finding.md`, `fuzzing.md`, `skills/iranti/tools/fuzz_suite.py` |
| 6 Report | `REPORT.md`, `report.json`, `report.html`, `fuzz.json`, `submissions/<ID>.md`, then the run appended to the ledger | `report/template.html`, `ledger.md` |
| 7 Hand back | Plain-words summary under ~20 lines: counts, the submittable findings one line each, coverage as a number, the caveats, the full local path, one next action | `output-discipline.md` |

The ordering is the design. Scope precedes code because an out-of-scope finding
pays nothing; the chain file precedes hypotheses because chain semantics beat
habits from another chain; the exploit precedes the grade because a finding that
has not been run is not a finding.

## Precedent entry format

Every entry in the four libraries has the same seven parts, and the method
depends on each of them:

| Part | Used for |
|---|---|
| **Source** | citation — one or more links, resolved weekly by `verify_citations.py` |
| **Date / loss / severity** | relevance and grading reference |
| **Root cause** | what was actually wrong, not what the headline said |
| **Attack steps** | the reconstruction, numbered |
| **Vulnerable pattern** | the generalised shape, so it transfers to a different codebase |
| **Target check** | the question put to the target — this is what step 3 consumes |
| **PoC available** | a DeFiHackLabs path where one exists, to show the shape. It is never copied |

**Target check** is the load-bearing field. A precedent that only described what
happened to someone else would be trivia; the question is what makes it
testable against code that has never seen that bug. All 132 of them are
published in [`docs/checks.md`](checks.md).

Ten ids are cross-references — the same incident sits in two libraries, so the
id is kept and points at the full entry. `validate.py` checks every one of them
resolves.

## The verdict model

Step 3 forces exactly one of four verdicts per precedent, and each carries a
burden of proof:

| Verdict | Burden |
|---|---|
| confirmed | a passing exploit test, by path |
| ruled out | the specific line or test that stops it |
| open | a precise statement of the missing proof |
| n/a | the named feature the target does not have |

No blanks. 142 rows, counted. This is what stops the common agent failure of
sweeping fast, matching loosely, and reporting whatever looked odd — the two
verdicts that mean "no" both cost something to write, so they cannot be used as
a way to move on.

### The four gates

`open` is the loosest of the four, and left unstructured it collects two things
that are nothing alike: a three-call attack that runs with the damage
un-measured, and something that looked odd on line 212. Both get written as
"needs more work" and read identically in the coverage table.

So every open lead records the first of four gates it did not pass:

| Gate | Question | Passing costs | Failing means |
|---|---|---|---|
| 1 Attack | Is there an attacker and an action? | A named actor, the calls they make, what they hold at the end | Not a lead at all. An observation, recorded as informational or dropped |
| 2 Reachability | Can that actor reach the code from outside, with the permissions they hold? | The entry point as `file:line`, the path, the access check it passes or lacks | `ruled out` if a line stops it; `open` at 2 if the path was not traced |
| 3 Trigger | Can the attacker put the system into the state the bug needs? | Each precondition named, with who controls it | `ruled out` if a line prevents the state; `open` at 3 if unshown |
| 4 Impact | Does it cause harm the severity table recognises? | What is lost, how much, whose. Numbers, not adjectives | `open` at 4: works mechanically, harm unmeasured |

The gates are ordered cheapest first, and a later gate may never be claimed
over an unproven earlier one — "impact: catastrophic" above an untraced call
path is the failure this exists to stop. A gate-1 failure is never `open`:
`open` means unproven, not unformed.

All four plus a passing test that asserts the damage is `confirmed`. The test
is not a fifth gate; it is the evidence for gates 1, 3 and 4 at once.

The number is one digit, and it earns its place three times: the attack queue
sorts by it inside a payout band, the report's open panel shows it so a reader
can see which leads are close, and the ledger's re-ask on a later hunt resumes
at that gate instead of starting over. Full text in
[`proof-gates.md`](../skills/iranti/references/proof-gates.md).

"Looks EVM-only" is explicitly not a reason to mark n/a. Each chain file ends
with a mapping table that translates the precedent classes; a precedent is
translated through it before it can be dismissed, and if it has no row there,
that gets stated rather than skipped.

## The parallel sweep

142 questions read serially means one context holding four libraries, the whole
target and a growing pile of verdicts. Accuracy falls off before the last
library: late precedents get matched loosely against a target the context no
longer remembers in detail. So step 3 fans out — one lane per library (`W`, `U`,
`P`, `D`) plus one for the attack classes, each reading the recon pack written
once in step 2. `precedents-agents.md` is over 500 lines, so its lane splits in
two at a section boundary; six lanes by default.

The lanes read the same 142 entries and answer with the same four verdicts. Three
constraints are what make the split safe rather than just faster:

| Constraint | Why |
|---|---|
| No lane may return **confirmed** | Confirming is a passing exploit test, and lanes do not write tests. A lane's strongest verdict is `open` with a lead. |
| A lane that cannot cite returns `open`, never `ruled out` | Ruling a precedent out is a claim about a specific line. The lead cannot re-read everything, so the citation is the only thing standing between a sweep and a confident blank. |
| The lead audits the citations before merging | Every cited `file:line` is checked to exist; the line itself is re-read for every `ruled out` on a money, authorisation or signature path, plus one in five of the rest. A citation that does not say what the row claims flips the row to `open` and sends that lane back once. |

Lanes overlap on purpose — a missing nonce lands in both `W` and `P` — so the
merge groups leads by (file, function, root cause). One hypothesis per group,
carrying all of its precedent ids, and one test later confirms them all.

With no sub-agent tool the same lanes run one after another, each written out
before the next library is opened. The citation sampling drops, since the reading
was the lead's own; nothing else does. Full protocol in
[`sweep.md`](../skills/iranti/references/sweep.md).

## Three passes, not three repeats

The precedent sweep is one angle: *which known bug shapes does this code have?*
It is the angle the library exists for, and its blind spot is everything nobody
has published yet. Asking the same 142 questions a second time mostly
reproduces the first answer; asking from a different organising principle does
not.

| Pass | Organised by | Finds what the others miss |
|---|---|---|
| 1 Precedents | the library, W/U/P/D | Known bug classes, cited, with a payout history |
| 2 Entry points | the target's own surface | Unguarded doors nobody wrote a precedent about |
| 3 Assets | the things worth taking | Paths crossing several contracts, belonging to no one entry point |

Pass 1 owns the 142-row coverage table and is the only pass that asks the
precedents. Passes 2 and 3 return leads, and hold one power over pass 1: a lead
that contradicts a `ruled out` sends that precedent back, because a guard that
does not cover the path is a bad citation.

**Passes run blind of each other.** A pass shown an earlier pass's verdicts
agrees with itself — the same model that wrote "ruled out, `Vault.sol:41`" will
confirm it when asked. That is an echo, not corroboration, and it is worse than
no second pass because it feels like evidence. Priors from the ledger are the
marked exception: those come from a different hunt at a named commit.

Merging groups leads by (file, function, root cause), the same rule the sweep
uses within one pass. What the extra passes add is **corroboration**: a lead
reached independently by two or three differently-organised blind passes is
attacked before single-pass leads in the same band.

**There is no confidence score**, and that is deliberate. A self-reported
1–100 is a number a model writes about its own output: uncalibrated, movable by
phrasing, and the easiest field in a report to fabricate because nothing checks
it. Worse, it substitutes for the work — a lead marked 85 feels settled where
"gate 3, trigger unshown" does not. The two signals Iranti ranks on are both
observed rather than asserted: the gate is what the lead has been shown to
clear, and the corroboration count is how many blind passes reached it. Neither
can be written without doing something. Full text in
[`multi-pass.md`](../skills/iranti/references/multi-pass.md).

## The standing fuzz suite

All three passes are question-shaped: someone writes a question down and then
goes to look. What that cannot reach is the bug that is not a shape with a name
— eleven legal calls in an order nobody wrote, leaving state that is not legal.
There is nothing on any one line to find, so reading does not find it.

A fuzzer asks nothing and searches instead. It is the one angle here that
spends wall-clock rather than context, which fixes where it sits: scaffolded and
started at the end of step 3, read in step 5. Started at write-up time it is a
campaign that does not finish.

It is deliberately **not** a fourth pass, because what it returns obeys
different rules:

| | A pass returns | The suite returns |
|---|---|---|
| Object | a lead against a precedent or an entry point | a call sequence |
| Strongest verdict | `open` with a gate | `open` with a gate |
| On finding nothing | `ruled out`, citing a line | a campaign, citing nothing |

The third row is the whole point. **A property that held is not a `ruled out`.**
Ten million calls without a counterexample is not a line that stops the attack,
and `ruled out` has always meant a specific line that does. A green campaign is
recorded as a campaign — seed, depth, runs, duration — and never as a verdict
row.

**A counterexample is a lead, not a finding.** It hands over gate 1 for free,
usually gate 2, often gate 3 — and nothing at gate 4, and nothing about scope.
It also arranged the state with whatever powers the handler granted, so a
handler that mints the attacker a million tokens has proved a bug reachable by
someone holding a million tokens, which may be nobody. The sequence is re-written
by hand as a single linear test before anything is confirmed; forty fuzzed calls
are usually three that matter.

### A suite that cannot fail proves nothing

This is the failure that actually happens: a suite compiles, runs six hours,
reports green, and could never have reported anything else — every handler call
reverting on a missing approval, a property true by construction, the fuzzer
pointed at a mock. Green then looks exactly like working, and it reaches the
report as coverage. Two mechanisms stand against it, and the scaffold builds in
both:

- **An unwritten property fails.** Every emitted body asserts false until a
  person writes it. There is no state in which an unfinished suite is green.
- **Calibration.** Each property is proved alive by a mutation it must catch —
  delete a debit, drop a cap check, remove a nonce bump. A property no mutation
  can break is decorative. The result is recorded, and
  `skills/iranti/tools/fuzz_suite.py check` refuses a campaign whose properties were never put
  to that test, along with one where no call landed, where over half reverted,
  or where a broken property carries no gate. Unlike the version check, **that
  tool is meant to fail.**

Calibration is the fuzzing counterpart of the sweep's citation audit: the claim
is not trusted until the thing that is supposed to notice has been seen to
notice.

The suite is *standing* because it outlives the hunt. Re-run at the next
commit, a property that held at A and breaks at B is the best lead this method
produces — dated, with a small diff behind it, found without anyone asking a
question. Catalogue of eight property shapes, the handler rules, campaign
sizing, and the non-EVM translations in
[`fuzzing.md`](../skills/iranti/references/fuzzing.md).

## The ledger

A second hunt on the same target re-derives 142 verdicts the first one settled,
and most have not changed. `skills/iranti/tools/ledger.py` keeps an append-only TSV at the
hunts root — one row per precedent per run, carrying the cited `file:line` —
and decides what a later run may reuse.

The decision is git's, not the agent's. A `ruled out` carries only while the
file it cited is untouched between the commit it was written about and the
commit being hunted now; any change to that file expires it. Each row is diffed
from **its own** commit rather than one baseline for the target, because a
target hunted at A and again at B holds rows of both ages, and judging an A-era
row against `B..C` would carry it over everything `A..B` changed.

Three verdicts never carry off a diff:

| Verdict | Instead |
|---|---|
| `confirmed` | Re-run the recorded test. If it now fails, the project patched it — that is the news, not a saved step |
| `open` | Asked again, with last run's note as context. Unfinished work does not become a standing state |
| `n/a` | Asked again. An `n/a` is a claim about the whole target, not about a line, so no diff can confirm it still holds — and re-asking it is a presence check, which is cheap |

Across *different* targets nothing carries at all. One statistic crosses:
how often a precedent has ever become a confirmed finding, which orders the
attack queue and never closes a precedent.

The ledger names undisclosed bugs by location, so it lives outside every clone,
uncommitted and unpublished, and holds no PoC code or credentials — the same
rule as the report. `tests/test_ledger.py` covers the carry-forward logic,
because a bug there would not look like a bug: it would look like a clean sweep.
Full protocol in [`ledger.md`](../skills/iranti/references/ledger.md).

## The submission gate

A found bug and a payable bug are not the same thing, and the gap between them
is published. Immunefi, Sherlock and Code4rena each list what they refuse, and
the three overlap heavily: gas and style, zero-address checks, event values,
dust and rounding, oracle data the code did not manipulate, re-orgs, sequencer
downtime, known issues and prior audit findings, speculation about future code,
findings that need a careless user. `not-a-finding.md` is those rules with
sources, read 2026-12-18.

The largest single category is admin privilege. Code4rena: "All roles assigned
by the system are expected to be trustworthy", and "Reckless admin mistakes are
invalid." Sherlock: "Admin functions are generally assumed to be used correctly
and not harm users/the protocol." So "a malicious admin can steal everything" is
the trust model written down, not a bug — and reporting it is the most common
way to waste a submission.

It becomes a bug through a named amplifier: a non-admin can reach the path, the
role can be acquired, the admin exceeds the published trust model, the admin is
a contract a user can steer, the harm outlives the admin, or an admin action
amplifies something already user-reachable. The test is one question — *if the
admin key were an honest party following the documented procedure, would this
still happen?*

Two properties keep this from becoming a suppression list:

- **Every row carries the exception that flips it.** A category with no stated
  way back is a category an agent will over-apply.
- **It decides where an answer goes, never whether the question is asked.** The
  sweep still puts all 142 checks to the target, and a finding the gate stops is
  still written into `REPORT.md` as not submittable, with the reason. Only
  `submissions/` is gated. A wrongly kept finding costs a paragraph; a wrongly
  dropped one costs the bug.

The programme's own page overrides all of it — Immunefi says in as many words
that its list is a default and "the actual list of out of scope impacts differ
from program to program", and step 0 has already copied the real one into the
engagement card.

## Chain model

Precedents are written in EVM terms because that is where the incident record
is. Each chain file carries that chain's own semantics plus the mapping table
back to the precedents.

| Chain | Depth |
|---|---|
| EVM | Native. The library is written in its terms |
| TRON / TVM | Verified on-chain, Nov 2026 — `SelfdestructRestriction`, the P-256 precompile at `0x100`, the `0x41` address prefix, USDT's non-reverting `transfer` |
| Solana / SVM | Attack-class taxonomy, not individually sourced |
| TON | Taxonomy, least verified — confirm before relying on it |

That table is a statement of confidence, not marketing. TON is listed last for
a reason.

## Report pipeline

```
hunt workspace/
  REPORT.md            human-readable
  report.json          the record; shape documented in report/template.html
  report.html          template.html with report.json inlined
  fuzz.json            the standing suite's campaign, if one ran
  submissions/<ID>.md  one per submittable finding, programme format
```

`fuzz.json` is beside `report.json` rather than inside it, and the report page
shows no fuzz panel at all. That is deliberate: a counterexample lead appears in
the open panel like any other lead, because that is what it is, while a campaign
that held is not a finding and on a findings page would be the one thing that
looks like progress while being an absence of evidence. It belongs where a
reader is reading the record.

`report.html` is `report/template.html` with **only** the JSON inside
`<script type="application/json" id="report-data">` replaced, every `<` written
as `&lt;` so code inside a finding cannot close the script tag.
`skills/iranti/tools/render_report.py` does it, because as a hand edit it drifted: the
published `examples/report.html` sat several fields behind its own
`report.json`, which made the one artefact people judge the output by the one
least like real output. `validate.py` now re-renders it and fails on a diff.

It is opened from disk and never published. A finding is the programme's to
disclose; a report page on the web is a disclosure. `"example": false`
distinguishes a real run from the sample in `examples/`.

### Four destinations, and the reply is the smallest

The artefacts above hold everything. The reply holds an index to them, under
about twenty lines: counts by severity, each submittable finding on one line,
coverage as a single number with its verdict split, the caveats, the path, one
next action.

The rule that does the work is that **the 142-row coverage table never goes in
the reply.** The pull to paste it is not laziness, it is the opposite — a run
that spent hours tiling 142 precedents wants to show the 142 rows, because the
table is the work. But a wall of rows is the one shape that hides a finding:
the reader scrolls, the two lines that mattered go past, and a hunt that found
a critical bug lands as a status report.

Shortness is not the whole rule, though, and on its own it would be a worse
failure than the wall. Brevity never deletes a caveat: an incomplete sweep,
verdicts carried from an earlier hunt, how many passes ran, a target that did
not build clean, a programme page that could not be read — each keeps its line
in the reply even when nothing else does, because each changes what you do
next. An incomplete sweep reported as a complete one is the worst output this
tool can produce.

And the reply is prose, which nothing validates — so it is where an `open` at
gate 3 quietly becomes "likely exploitable". The verdict in the reply is the
verdict in `report.json`, in the same words. Rules in
[`output-discipline.md`](../skills/iranti/references/output-discipline.md).

## Staying current

A copy-installed skill has no updater. It sits at whatever version it was on
the day it was cloned, and nothing in a hunt mentions a version, so there is no
moment at which the hunter would notice. The part that rots is the precedent
libraries: a target check written against an older dependency keeps being asked
long after the answer changed, and it is asked with the same confidence as a
current one.

`VERSION` is the single place the version is written. `plugin.json` and the
newest CHANGELOG release heading are checked against it in `validate.py` —
which catches the likelier bug, a release tagged with a manifest nobody bumped,
because that one makes every installed copy report the wrong version forever.
`skills/iranti/VERSION` is generated from it by `build_catalog.py` and checked
the same way: an installed skill has nothing above it to read, so without that
copy the one install route that most needs a staleness check cannot run one.

`skills/iranti/tools/check_version.py` runs in step 1 and obeys three rules, each because it
runs *during a hunt*:

1. **It never fails one.** No network, a rate limit, a mangled payload, an
   unwritable cache, a `VERSION` nobody can parse — every path exits 0 and
   most say nothing. A version check that breaks a run is worse than an old
   copy, and `test_version.py` injects each of those failures to prove it.
2. **It sends nothing.** A bare GET to the releases API of one hard-coded
   repository, with a fixed generic User-Agent. No target, no commit, no
   findings, no paths, no identity. The request says someone ran Iranti and
   nothing else. `validate.py` greps the file for any other host.
3. **It checks Iranti, never the target.** The URL is a module constant and no
   argument redirects it — the test asserts argparse refuses one.

It is also quiet by design. Silent when current, one line when behind. Step 1
of a hunt is not where a banner belongs, and the same reasoning as
[`output-discipline.md`](../skills/iranti/references/output-discipline.md)
applies: the reader came for the hunt's output, not the tool's.

## What keeps it honest

| Check | Runs | Covers |
|---|---|---|
| `tests/validate.py` | every push, CI | manifests, SKILL.md frontmatter, all 142 ids with no gaps, every entry has a Target check or is a cross-reference, cross-references resolve, chain files, the template payload parses, licence files, internal links, commands, the catalogue |
| `tests/test_ledger.py` | every push, CI | the carry-forward rules: what expires, what is re-asked, that a damaged ledger is refused rather than guessed at, that a tab in a note cannot break the format |
| `tests/test_version.py` | every push, CI | that the self-update check cannot break a hunt: no network, a dead host, a raising fetch, a corrupt cache and an unparseable `VERSION` all exit 0; the URL is this repo and no argument redirects it; the network is stubbed, never called |
| `tests/test_fuzz_suite.py` | every push, CI | the inverse property: that the fuzz tool **refuses** a decorative campaign. One injected decoration per case — uncalibrated, a property its mutation did not break, nothing landed, most calls reverted, a counterexample with no gate — each asserted to be named and to exit non-zero. Also reads the emitted Solidity: unwritten bodies assert false, the ghosts are declared once, the vacuity guard is not an invariant |
| `skills/iranti/tools/fuzz_suite.py check` | by hand, in step 5 | the campaign in `fuzz.json` before it reaches the report as coverage |
| `skills/iranti/tools/render_report.py --check` | inside `validate.py`, CI | `examples/report.html` is still `examples/report.json` rendered through the current template |
| `tests/verify_citations.py` | weekly, CI | resolves every cited source; separates genuine rot (404/410, dead host) from sites that refuse automated clients (401/403/429) |
| `tools/build_catalog.py` | by hand, checked in CI | regenerates `docs/precedents.md`, `docs/checks.md` and `docs/index.html` from the libraries, so the public catalogues cannot drift |

Citations run weekly rather than per-push on purpose: an external site flaking
should never block a merge, but link rot should never sit undiscovered either.

## Design decisions

**A method, not a scanner.** Iranti performs no automated analysis. A scanner
produces candidates and someone still has to prove each one; the proving is the
expensive part and the part agents are worst at. So the artefact is the
discipline — scope first, one verdict per precedent, no finding without a
passing test.

**Every precedent cited, including the inconvenient ones.** Where a source could
not be established, the entry says what could not be established and why, in
words, rather than carrying a marker. Two entries say plainly that a date could
not be fixed or that the sources hedge themselves. That is more useful than a
confident number, and it is checkable — see
[`docs/precedents.md`](precedents.md).

**Reports stay local.** Not a default, a rule. There is no publish path in the
method at all.

**Everything the method runs lives inside the skill.** `npx skills add
akinsanmi60/iranti` copies `skills/iranti/` and nothing above it, and so does
copying the directory by hand — only a full clone or a plugin install sees the
repository root. So the four scripts a hunt actually runs sit in
`skills/iranti/tools/`, the version an installed copy reports comes from
`skills/iranti/VERSION`, and `SKILL.md` says once that every path it names is
relative to its own directory. `tools/` at the root keeps only what a
maintainer runs and a hunt never does: `build_catalog.py` and `incidents.py`.
`validate.py` enforces the split both ways — every script and data file
`SKILL.md` names must exist inside the skill, no path may climb out with `../`,
and no installed script may import a root-only module. The failure this
prevents is the expensive kind: a skill that installs clean and then dies
mid-hunt on a machine nobody can see.

**A tool that is meant to fail, beside one that never may.**
`skills/iranti/tools/check_version.py` exits 0 through every failure it can have, because a
version check that stops a hunt is worse than an old copy.
`skills/iranti/tools/fuzz_suite.py check` is the opposite and exits non-zero on anything that
would let a campaign be reported as coverage it is not. The two sit next to each
other in `tools/` and the difference is stated in both docstrings, because the
wrong one of those behaviours in the other tool is a silent failure either way.

**The fuzz catalogue exists twice, on purpose.** Eight property shapes as a
table in `fuzzing.md` for a person to read, and as data in `fuzz_suite.py` for
the scaffold to emit. `validate.py` checks the two tile the same ids in both
directions — a shape documented but never emitted is a promise, and one emitted
but never explained is a property nobody knows how to calibrate.

**You submit.** The method writes the submission and stops. Platforms ban
accounts for unreviewed AI output, and the person who carries that risk should
be the person who reads the report.
