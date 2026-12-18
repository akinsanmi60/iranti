# Not a finding

Copyright (c) 2026 @AkinAkinsanmi. Free to use — see LICENSE.

Sources read 2026-12-18. Immunefi, Sherlock and Code4rena each publish what they
will not pay for, and the three lists overlap heavily. This file is those rules
plus the one that causes the most wasted submissions: *an admin can do something
bad*.

**The programme's own page beats this file, always.** Immunefi says plainly that
its list is "the default impacts recommended to projects" and that "the actual
list of out of scope impacts differ from program to program". Step 0 already
copies the programme's scope and exclusions into the engagement card. Where the
two disagree, the card wins.

## What this list is for

It decides **where an answer goes**, not whether a question gets asked.

- The sweep still puts all 142 Target checks to the target. Nothing here
  shortens it.
- A finding that fails this gate still goes in `REPORT.md`, marked **not
  submittable**, with the reason. The owner of the code may well want to know.
- What it stops is `submissions/<ID>.md`. Platforms close these as invalid, and
  a reporter who sends them repeatedly is read as someone who did not check.
- **When in doubt, write it up as not submittable rather than dropping it.** A
  wrongly-kept finding costs a paragraph. A wrongly-dropped one costs the bug.

## The admin rule

Every published judging policy starts from the same assumption. Code4rena: "All
roles assigned by the system are expected to be trustworthy and to invoke the
relevant privileged functions of the system responsibly", and "Reckless admin
mistakes are invalid. Assume calls are previewed." Sherlock: "Admin functions
are generally assumed to be used correctly and not harm users/the protocol."
Immunefi excludes "impacts caused by attacks requiring access to privileged
addresses (governance, strategist)".

So **"a malicious or careless admin can steal/brick/grief" is not a finding.**
It is the trust model, written down. Reporting it is the single most common way
to waste a submission.

It becomes a finding when the privilege is not really a privilege, or when the
damage outruns the trust that was granted. Six ways, and each is a question to
ask of every admin-reachable function:

| # | The amplifier | What makes it real |
|---|---|---|
| 1 | **A non-admin can reach the path** | Missing or wrong modifier, `delegatecall` landing in an admin function, a signature that replays into one, a race before the guard is set. The privilege is not the bug; the path to it is |
| 2 | **The role can be acquired** | Unprotected `initialize`, an implementation left ownable, a role granted by default, a one-step ownership transfer. Immunefi's own exclusion carves this out: privileged-address attacks are excluded "except in such cases where the contracts are intended to have no privileged access to functions that make the attack possible" |
| 3 | **The admin exceeds the published trust model** | The docs say the admin sets fees; the code lets it move user balances. The gap between stated and actual is the finding. Sherlock makes the programme page authoritative: where it contradicts code comments, "the Bug Bounty Page should be considered the primary source of truth" |
| 4 | **The admin is a contract a user can steer** | A keeper, router, automation hook or module system where an outsider picks the calldata. Then "admin" is a label on a user-reachable path, and it is graded as one |
| 5 | **The harm outlives the admin** | Irreversible state, a contract bricked beyond recovery, a timelock or guardian delay that can be skipped. The trust model says the admin is trusted today; it does not say permanent damage is accepted |
| 6 | **An admin action amplifies a user-reachable bug** | The bug is real without any admin; the admin makes it larger. Grade it at the user-reachable severity. Do not let an admin's presence in the trace argue you out of a finding you already had |

Code4rena allows a narrow middle: privilege escalation "is judged by likelihood
and impact", and a privileged-function scenario that is a vulnerability under
"reasonable assumptions" may reach Medium. Everything else about admin
privilege goes in their QA report, which is not paid as Medium or High.

**The test to apply.** Ask: *if the admin key were an honest party following the
documented procedure, would this still happen?* Yes → it is a finding. No → it
is the trust model, and it goes in the report as not submittable.

## The list

Each row is a category, why it is refused, and the thing that flips it. The
flip is the important column: a blanket "do not report" teaches an agent to
suppress real bugs.

### Judgement and trust

| Category | Why refused | What flips it |
|---|---|---|
| Centralization / admin privilege | Trust model, see above | Any of the six amplifiers |
| Admin calls in the wrong order | Sherlock's example: forgetting `setWithdrawAddress()` before `withdrawAll()` | Nothing in Sherlock's list. Only a programme page that states a narrower trust assumption |
| An admin action breaking an assumption | Sherlock's example: pausing a collateral so users are unfairly liquidated | As above |
| User input validation, user mistakes | "Careless or enter the wrong information" findings are "QA at best, and may be judged invalid" (Code4rena). Phishing included | Sherlock: valid where "a user input could result in a major protocol malfunction or significant loss of funds for other parties" |
| A user harming only themselves — direct transfers, self-blacklisting | A user mistake | It harms the protocol or other users |

### Impact too small, or not shown

| Category | Why refused | What flips it |
|---|---|---|
| Gas optimisation | "The user/protocol ends up paying a little extra gas" (Sherlock). Code4rena scores Gas separately from Medium/High | Gas cost that becomes a denial of service — an unbounded loop that cannot complete |
| Best practice, style, naming, NatSpec, versioning | "Best practice recommendations" (Immunefi). Code4rena calls informational issues "discouraged" | Nothing. These are a QA report at most |
| Zero-address checks | Not valid (Sherlock) | A specific reachable loss that the missing check permits |
| Events: missing, or wrong values | Not valid (Sherlock). Code4rena assesses "broader impact", and failing to show it "will cap the severity to Low" | An off-chain system the protocol relies on acts on the wrong event, and you can show that |
| Dust and rounding losses | QA/Low (Code4rena) | The rounding is directional and repeatable — drained by iteration, not by chance |
| Incorrect view-function returns | "By default considered invalid" (Sherlock) | The view is consumed by a larger function that loses funds |
| Theoretical impact with no demonstration | Immunefi excludes "theoretical impacts without any proof". Code4rena's High requires no "hand-wavy hypotheticals" | A passing exploit test. Iranti requires one before it is a finding at all |
| Missing storage gaps in parent contracts | Not valid (Sherlock) | A real collision you can demonstrate across an upgrade |
| Design decisions with no loss of funds | Informational (Sherlock) | A loss, or a stated invariant actually broken |

### Out of the code's control

| Category | Why refused | What flips it |
|---|---|---|
| Third-party oracle supplying wrong data | Excluded (Immunefi) — but the page's own sub-note says "not to exclude oracle manipulation/flash loan attacks" | You manipulate the oracle. Staleness checks: "invalid" by default per Sherlock, which allows an exception for pull-based oracles such as Pyth |
| 51%, governance and Sybil attacks; lack of liquidity | Excluded (Immunefi) | — |
| Chain re-org and network liveness | Not valid (Sherlock) "unless" an attacker can force a re-org that affects the protocol and users | That forcing |
| Sequencer downtime | Invalid; sequencers are "assumed to operate reliably" (Sherlock) | — |
| Leaked keys or credentials | Excluded (Immunefi) | — |
| External stablecoin depegging | Excluded unless "the attacker does not directly cause the depegging due to a bug in code" (Immunefi) | A bug in the target causes it |
| Solidity version vs network opcode support | Not valid — compiler flags can target older EVM versions (Sherlock) | — |
| Non-standard / weird tokens | Out of scope "unless they're explicitly listed as supported tokens" (Code4rena, which notes USDT is the exception and is in scope). Sherlock: not valid by default unless named, and decimals 6–18 "are not considered weird" | The token is on the supported list. On TRON, USDT's non-reverting `transfer` is in scope by default — see `chains/tron.md` |

### Already known, or not yet real

| Category | Why refused | What flips it |
|---|---|---|
| Known issues and prior audit findings | "Known issues are not eligible for a reward" (Sherlock). Code4rena: prior findings "should generally be considered as known issues and therefore out of scope, especially if they were evaluated as acknowledged/wontfix" | Code4rena: a finding that "can be reasonably expected to have been mitigated" before the audit, or a "substantively distinct or higher-severity attack path". Sherlock requires the protocol to show dated proof that private evidence predates your submission |
| Future code, future integrations | "Any issue that is not exploitable within the scope of the contest is considered to be speculating on future code" (Code4rena). Sherlock excludes integrations "not mentioned in the docs/README" and issues arising from a future fix | Code4rena: the root cause is in scope and the future change is "reasonably likely" |
| Out-of-scope library, root cause inside it | Out of scope (Code4rena) | The in-scope contract "incorrectly implements the inheritance" or misuses the library |
| Front-running an initializer with no irreversible damage | Not valid where "the protocol could just redeploy and initialize again" (Sherlock) | Irreversible damage or loss of funds |
| `approve`/`safeApprove` front-running | "NOT a valid vulnerability" (Code4rena) | — |
| Loss of airdrops or rewards outside the design | Not valid (Sherlock) | The rewards are part of the protocol's own design |
| Test and configuration files | Out of scope "unless stated otherwise in the bug bounty program" (Immunefi) | The programme says otherwise |

## Before anything enters `submissions/`

Four questions, in order. A no at any step keeps the finding in the report and
out of the submission folder:

1. Is it **in scope** on the engagement card, and not on the known-issues list?
2. Does a **passing exploit test** show the attack succeeding and assert the
   damage? Sherlock: "A report that is only a link, or that leaves required
   sections to an external page, is invalid."
3. If an admin is anywhere in the trace, does it survive the **admin test**
   above — would an honest admin following the documented procedure still
   produce it?
4. Is it off **the list**, or does it hit a flip, and can you name which one?

Then grade with the programme's own severity table, never this file's.

## Sources

Read 2026-12-18.

- Immunefi, *Common Vulnerability Exclusion List* —
  <https://immunefi.com/common-vulnerabilities-to-exclude/>
- Immunefi, *Vulnerability Severity Classification System v2.3* —
  <https://immunefi.com/immunefi-vulnerability-severity-classification-system-v2-3/>
- Code4rena, *Severity categorization* —
  <https://docs.code4rena.com/competitions/severity-categorization>
- Code4rena, *Judging criteria* —
  <https://docs.code4rena.com/competitions/judging-criteria>
- Sherlock, *Criteria for Bug Bounty reports validity*. Read from
  <https://docs.sherlock.xyz/llms-full.txt>, because the human-readable page at
  <https://docs.sherlock.xyz/audits/judging/guidelines> currently serves only a
  stub heading with no criteria text. The section read is titled "Criteria for
  Bug Bounty reports validity"; Sherlock's **audit-contest** judging criteria
  could not be read at all, so nothing here is attributed to it.

Platform rules change. Re-read the three pages before a hunt that depends on a
row in these tables, and treat a disagreement with the programme's own page as
the programme winning.
