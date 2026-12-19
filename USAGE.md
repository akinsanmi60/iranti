# Usage

What a hunt actually looks like, end to end.

Before anything else: open [`examples/report.html`](examples/report.html) in a
browser. That is the artefact the whole method exists to produce. Sample data,
clearly badged, but the shape is real.

## Which command

| You want to | Run |
|---|---|
| The whole method, start to finish | `/iranti:hunt <target>` |
| Just read the rules and fill the engagement card | `/iranti:scope <programme>` |
| Clone, build, map the attack surface | `/iranti:recon [target]` |
| Put all 142 precedents to a target you have already reconned | `/iranti:sweep [W\|U\|P\|D]` |
| Write up a workspace that already has findings | `/iranti:report [workspace]` |

On a copy install there are no slash commands — say the same thing in plain
English and the skill loads from its description. See
[INSTALL.md](INSTALL.md#what-a-copy-install-does-not-give-you).

## A worked hunt

### Step 0 — scope, before any code

```
/iranti:scope https://immunefi.com/bug-bounty/<programme>/
```

It fills an engagement card: target repo and **exact commit**, chains, programme
link, in scope, out of scope and known issues, payout table, submission rules,
deadline.

Two things it will do that feel obstructive and are the point:

- **It stops if it cannot read the programme page.** It will ask you to paste
  the scope rather than guess it. An out-of-scope finding pays nothing, and the
  guess is where that starts.
- **It refuses "just have a look first".** The known-issues list is read before
  the code, because a bug already in a published audit pays nothing either.

If there is no programme, say so. The hunt becomes learning or private
disclosure, and Iranti will not let you ask the project for money it never
offered.

### Steps 1–2 — workspace and recon

```
/iranti:recon
```

- Clones the target at the pinned commit into
  `<hunts-root>/<target>-<YYYY-MM-DD>/`, never inside one of your own repos.
- **Builds it and runs the target's own tests first.** A hunt on code that does
  not build proves nothing, and this catches a wrong commit early.
- Maps every externally reachable entry point: caller, state changed, money
  moved, signature and time checks, external calls.
- Lists assets at risk: tokens, native coin, roles, signer sets, limits, nonces,
  allowances, oracle prices, names, fee addresses.
- Reads the matching file in `references/chains/`. Chain semantics beat habits
  from another chain, every time — this is where TRON's `0x41` address prefix or
  Solana's account model stops you writing an EVM-shaped finding that cannot
  happen.
- Writes a one-paragraph threat model: outsider, user, malicious token, keeper,
  admin, front-runner, sequencer — and what each wants.
- Saves all of that as `sweep/brief.md` in the workspace. Step 3's lanes read
  that one file; without it each lane reconstructs the target from scratch.
- Runs `python skills/iranti/tools/check_version.py`. It prints nothing if your copy of
  Iranti is current and one line if a newer release exists — the precedent
  libraries are what goes stale, and a target check written against an older
  dependency keeps being asked. It asks about Iranti's own repo and nothing
  else, sends nothing about your target, and exits 0 whatever happens. See
  [Staying current](INSTALL.md#staying-current).

### Step 3 — hypotheses and the precedent sweep

```
/iranti:sweep
```

This is the part that is hard to do by hand and the reason the library exists.
Every one of the 142 precedents has a **Target check** — a question, not a
pattern — and each one is put to this target and given exactly one verdict:

| Verdict | Means | Must carry |
|---|---|---|
| **confirmed** | an exploit test passes | the test path |
| **ruled out** | the code stops it | the line or test that stops it |
| **open** | might be real, not proven | precisely what proof is missing |
| **n/a** | the feature it needs is not here | the named feature |

Four rules that keep the sweep honest:

- **No verdict is ever left blank.** The coverage table has 142 rows and they
  get counted.
- **"Looks EVM-only" is not a reason to mark n/a.** Each chain file ends with a
  mapping table; a precedent is translated through it before it can be dismissed.
  If it has no row in that table, that gets said out loud instead of skipped.
- **Cross-reference ids are followed, not skipped.** A few ids point at the full
  entry in another library.
- **Ruling something out costs a citation.** `file:line`, and what that line does
  to stop it. Without one the verdict is `open`, not `ruled out`.

The sweep runs in parallel: one lane per library, each reading the recon pack
and its own library, so no lane carries another lane's reading. No lane can
return **confirmed** — only a passing exploit test does that, and lanes do not
write tests — so the strongest thing a lane hands back is an `open` with a lead.
Lanes overlap on purpose, and the merge groups the leads by (file, function, root
cause) so one test can confirm several precedents at once. Before merging, the
cited lines get re-read: every `ruled out` on a money, authorisation or signature
path, plus one in five of the rest. The protocol is
[`sweep.md`](skills/iranti/references/sweep.md), and it has a serial fallback for
agents that cannot start sub-agents.

Sweep one library at a time with `/iranti:sweep W` (wallets), `U` (upgrades),
`P` (payments) or `D` (delegation and agents).

#### One pass, or three

The precedent sweep is **pass 1**, and it asks one question: which known bug
shapes does this code have? Its blind spot is everything nobody has published
yet. Asking the same 142 questions again mostly reproduces the first answer —
asking from a different organising principle does not:

| Pass | Organised by | Finds what the others miss |
|---|---|---|
| 1 Precedents | the library | Known bug classes, cited, with a payout history |
| 2 Entry points | the target's own surface | Unguarded doors nobody wrote a precedent about |
| 3 Assets | the things worth taking | Paths crossing several contracts, belonging to no one entry point |

Pass 1 owns the 142-row coverage table and is the only pass that asks the
precedents. Passes 2 and 3 return leads, and can send a `ruled out` back by
showing its cited guard does not cover the path.

**Passes run blind of each other.** A pass shown an earlier pass's verdicts
agrees with itself, and that echo is worse than no second pass because it feels
like evidence. What the extra passes buy is **corroboration**: a lead reached
independently by two or three differently-organised passes is attacked before
single-pass leads.

One pass for a first look, two for a programme that pays, three for a contest
with a large pot or your own code before a freeze. Three passes costs roughly
two to three times one, so the report records how many ran. Stopping rule and
the reason there is no confidence score in
[`multi-pass.md`](skills/iranti/references/multi-pass.md).

#### The standing fuzz suite starts here

Every pass above is question-shaped — someone writes a question down and goes
to look. The bug that is eleven legal calls in an order nobody wrote has nothing
on any one line to find, so reading never finds it. A fuzzer asks nothing and
searches instead.

It costs wall-clock rather than context, which is why it is scaffolded at the
end of step 3 and read in step 5:

```bash
python skills/iranti/tools/fuzz_suite.py scaffold --clone <clone> --workspace <workspace>
```

That writes the properties, the handler and the Foundry entry into the clone's
`iranti/` test tree, lists any fuzzer the target already pins, and lists the
properties the project already fuzzes — read those first, because the gap
between them and the catalogue is where its own team was not looking.

Then write the properties. **Every emitted body asserts false until you do**, so
an unfinished suite is red rather than quietly green. Two rules decide what the
result may claim, and both are the opposite of what the output tempts you to
write:

- **A counterexample is a lead, not a finding.** It hands you an actor and a
  sequence for free, nothing at gate 4, and it arranged the state with whatever
  powers your handler granted. Re-write it by hand as one linear test — forty
  fuzzed calls are usually three that matter — and only that test confirms
  anything.
- **A property that held is not a `ruled out`.** That verdict is a claim about a
  specific line. Ten million clean calls is not one.

Eight property shapes, the handler rules, and why Echidna is never installed:
[`fuzzing.md`](skills/iranti/references/fuzzing.md).

### Step 4 — exploit

One test per hypothesis, in an `iranti/` directory inside the clone's test tree,
named `test_<Severity>_<ShortName>`.

The bar: **the test shows the attack succeeding on the current code and asserts
the damage** — balance stolen, funds locked, invariant broken — and logs the
amounts. Fuzz where the input space is large (`--fuzz-runs 10000`+, or
`proptest` on Solana), with invariant handlers acting as the attacker. That is
fuzzing one hypothesis you already have, and it is not the standing suite, which
searches for one nobody wrote.

A test that only shows "this looks odd" is not a finding.

#### The four gates

Each attempt climbs four gates, cheapest first, and where you stop is what the
lead is worth:

| Gate | Question | What passing costs |
|---|---|---|
| 1 **Attack** | Is there an attacker and an action? | A named actor, the calls they make, what they hold at the end |
| 2 **Reachability** | Can that actor reach the code from outside, with the permissions they hold? | The entry point as `file:line`, the path, the access check it passes or lacks |
| 3 **Trigger** | Can the attacker put the system into the state the bug needs? | Every precondition named, with who controls it |
| 4 **Impact** | Does it cause harm the severity table recognises? | What is lost, how much, whose — numbers, not adjectives |

An open lead records **the first gate it did not pass**, and that number is
"what proof is missing" made mechanical: whatever the named gate requires is
exactly what is needed. A gate-4 lead is one measurement from a finding; a
gate-2 lead may be nothing. The report's open panel shows it, the attack queue
sorts by it, and a later hunt resumes there instead of starting over.

Two rules keep it honest. **A later gate may never be claimed over an unproven
earlier one** — "impact: catastrophic" written above an untraced call path is
the failure this exists to stop. And **a gate-1 failure is never open**: `open`
means unproven, not unformed. Something that merely looked odd is an
observation, not a lead.

All four plus a passing test that asserts the damage is a **confirmed** finding.
The test is not a fifth gate; it is the evidence for gates 1, 3 and 4 at once.
Worked example in [`proof-gates.md`](skills/iranti/references/proof-gates.md),
which shows the same line of code as five different things depending on where
it stopped.

### Step 5 — confirm and grade

- Re-run on a clean build: `forge clean && forge test --match-path '**/iranti/**'`.
- Grade with **the programme's** severity table, not your own. With no table,
  Immunefi v2.3 is the fallback.
- Re-check scope and known issues. Out-of-scope or known means it drops off the
  submission list — it stays in the report marked "not submittable", because you
  still want the record.
- Run the **submission gate**. Four questions, and a no at any one of them keeps
  the finding in the report and out of `submissions/`: is it in scope and not
  already known; does a passing test assert the damage; if an admin is anywhere
  in the trace, would an honest admin following the documented procedure still
  produce it; and is it off the not-a-finding list, or does it hit a flip you
  can name?
- **Collect the fuzz campaign.** Prove each property alive with a mutation it
  must catch, record it, then gate the campaign:

  ```bash
  python skills/iranti/tools/fuzz_suite.py calibrate <workspace>/fuzz.json \
    --property property_conservation --mutation "deleted the debit in _withdraw()" --failed
  python skills/iranti/tools/fuzz_suite.py check <workspace>/fuzz.json
  ```

  A property no mutation can break is decorative, and a suite of those reports
  green forever. `check` refuses an uncalibrated property, a campaign where no
  call landed or most calls reverted, and a broken property with no gate — this
  tool is **meant** to fail, unlike the version check in step 1. On success it
  prints the section to paste into `REPORT.md`, so the counts in the report are
  the counts in the record.

#### "A malicious admin can do X" is not a finding

Every published judging policy starts from the same assumption. Code4rena: "All
roles assigned by the system are expected to be trustworthy", and "Reckless
admin mistakes are invalid." Sherlock: "Admin functions are generally assumed to
be used correctly and not harm users/the protocol." Immunefi excludes impacts
"requiring access to privileged addresses (governance, strategist)".

It becomes a finding through a named amplifier — a non-admin can reach the path,
the role can be acquired, the admin exceeds the published trust model, the admin
is a contract a user can steer, the harm outlives the admin, or an admin action
amplifies a bug that was already user-reachable. The test: *if the admin key
were an honest party following the documented procedure, would this still
happen?*

The same gate covers the rest of what platforms refuse — gas and style, zero-
address checks, event values, dust and rounding, oracle data the code did not
manipulate, re-orgs, sequencer downtime, known issues, future code, user-mistake
findings. Each row has the exception that flips it, because a blanket "do not
report" list is how a real bug gets suppressed. Tables and sources in
[`not-a-finding.md`](skills/iranti/references/not-a-finding.md).

Two things the gate deliberately does not do. It never shortens the sweep: all
142 precedents are still asked. And it never deletes anything — a finding it
stops is still written up, marked not submittable, with the reason. A wrongly
kept finding costs a paragraph; a wrongly dropped one costs the bug.

### Step 6 — report

```
/iranti:report
```

Three artefacts in the workspace root:

| File | What it is |
|---|---|
| `REPORT.md` | findings with root cause, attack steps, impact, PoC path, fix, submittable yes/no; plus ruled-out, open, and the 142-row coverage table |
| `report.json` | the permanent machine-readable record |
| `report.html` | the local page, opened from disk — rendered with `python skills/iranti/tools/render_report.py <workspace>/report.json` |
| `submissions/<ID>.md` | one per submittable finding, in the programme's format, test file inline |

**The report is never published.** It is opened from disk with
`Start-Process "<path>"` or `start "" "<path>"`. It is not uploaded, not posted,
not published as an artifact. A re-hunt of the same target overwrites the same
file.

Then the run goes into the ledger:

```
python skills/iranti/tools/ledger.py add <workspace>/report.json
```

#### What you actually get told

The files above hold everything. What comes back in the chat is deliberately
small — under about twenty lines, and **never the 142-row coverage table**:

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

Coverage is a number in the chat and a table in the file. Attack steps, fixes,
test source and submission text are paths, not pastes.

What short does **not** mean is quiet. An incomplete sweep, verdicts carried
from an earlier hunt, a target that did not build clean, or a programme page
that could not be read each keep their line even when nothing else does — they
are the things that change what you do next. And the verdict you are told is
the verdict in `report.json`, word for word: nothing gets rounded up to
"likely exploitable" on the way out. Rules in
[`output-discipline.md`](skills/iranti/references/output-discipline.md).

### Hunting the same target twice

The second hunt on a target re-derives 142 verdicts the first one settled, and
most have not changed. The ledger — an append-only TSV at the hunts root — says
which of them still hold:

```
python skills/iranti/tools/ledger.py prior --repo <clone> --to-commit <sha>
```

It prints three lists. **Carried**: ruled out on a file this commit did not
touch, so the lane need not re-derive them. **Expired**: the cited file changed,
or nothing was cited — back into the sweep. **Re-ask**: a confirmed finding (run
its test again; if it now fails, the project patched it, which is the news), an
open lead, or an `n/a`, which is a claim about the whole target rather than
about a line.

A prior is never a verdict a lane must keep. A lane that disagrees re-derives
and says so, and the report states how many rows were carried and from which
commit.

Across *different* targets nothing carries. The one thing that crosses is
`python skills/iranti/tools/ledger.py stats` — how often each precedent has ever become a
confirmed finding, which orders what you attack first and never closes anything.

The ledger names undisclosed bugs by location, so it stays where the report
stays: at the hunts root, outside every clone, uncommitted and unpublished.
Details in [`ledger.md`](skills/iranti/references/ledger.md).

### Step 7 — you submit

Iranti writes `submissions/<ID>.md`. **You read it and you send it.** It will
not submit on your behalf and it will not claim a payout — programmes decide
that.

Before you send, the rules-of-engagement checklist: read the programme's terms
in full (KYC, eligibility, country restrictions, payout token), confirm the
commit in scope matches the one you hunted, run the PoC once more on a clean
clone, and submit only through the programme's own channel.

## Picking a target

The library is deepest in smart accounts and wallet infrastructure: ERC-4337,
wallet modules, session keys, passkey/P-256 and WebAuthn verifiers, social
recovery, spending limits. Best expected value is a target in that shape, or one
on a less-hunted chain in `references/chains/`.

Avoid huge DeFi codebases in early hunts. They draw the most hunters, so the
chance of being first on a finding is lowest there. Prefer a target where this
library has coverage the average hunter does not.

And source targets from the platform itself — `immunefi.com`,
`audits.sherlock.xyz`, `cantina.xyz` typed in by hand, or the project's own
`/security` page. Never a link from a DM or a forwarded URL, never connect a
wallet to read scope, and never pay to submit. The full scam filter is in
[`rules-of-engagement.md`](skills/iranti/references/rules-of-engagement.md).

## What it will not do for you

Iranti performs no automated analysis. It does not run itself, and it does not
find bugs for you. What it does is make an agent hunt systematically instead of
impressionistically, and refuse to let an unproven finding through. The
judgement stays yours — see [SECURITY.md](SECURITY.md) for the full boundary.
