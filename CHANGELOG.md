# Changelog

All notable changes to Iranti are recorded here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

Relicensed to Apache-2.0. The precedent sweep now runs in parallel lanes over
up to three blind passes, a standing fuzz suite searches for the sequence no
pass thought to ask about, a ledger carries what an earlier hunt settled into
the next one, four gates say how close an open lead is, a sourced submission
gate separates a found bug from a payable one, and the hand-back is an index
to the report rather than a copy of it. A copy that has fallen behind now says
so. The website, the slash commands, and a weekly check that every cited
source still resolves.

### Changed
- **Licence: now Apache License 2.0.** Iranti 1.0.0 shipped under a bespoke
  source-available licence that forbade redistribution. That blocked the
  channels this tool needs — the open-source tool directories, grant
  programmes, and contribution by fork-and-pull-request, which the old
  `CONTRIBUTING.md` asked for and the old `LICENSE` forbade in the same
  breath. Apache-2.0 keeps what the restriction was really protecting:
  attribution survives redistribution (section 4), and the name "Iranti" is
  not licensed with the work (section 6). `NOTICE.md` now carries Iranti's own
  copyright line alongside the Strix attribution, so redistributors keep both.

### Added
- **`npx skills add akinsanmi60/iranti`, and a skill that survives being
  installed on its own.** The open skills CLI reaches 78 agents, and it copies
  `skills/iranti/` and nothing above it. Iranti's four runtime scripts sat in
  `tools/` at the repository root, so that install produced a skill whose own
  instructions named scripts it had not been given: `render_report.py` would
  have crashed looking for a template two directories above where it had been
  put. The scripts a hunt runs now live in `skills/iranti/tools/`, the version
  an installed copy reports comes from a generated `skills/iranti/VERSION`, and
  `SKILL.md` states once that every path it names is relative to its own
  directory. `tools/` at the root keeps only what a maintainer runs and a hunt
  never does. `validate.py` holds the split in place both ways — every script
  and file `SKILL.md` names must exist inside the skill, no path may climb out
  with `../`, and no installed script may import a root-only module — because
  the failure it prevents is a skill that installs clean and then dies
  mid-hunt on a machine nobody can see.
- **A standing fuzz suite, and a tool that refuses a decorative one.** Every
  pass in the method is question-shaped: the precedent sweep asks which known
  shapes this code has, pass 2 asks what each door does with a hostile caller,
  pass 3 asks how each asset could be taken. All three work by someone writing
  a question down and going to look, and what none of them reach is the bug
  that is not a shape with a name — eleven legal calls in an order nobody
  wrote, leaving state that is not legal. There is nothing on any one line to
  find, so reading does not find it. A fuzzer asks nothing and searches
  instead. It is the one angle here that spends wall-clock rather than context,
  which fixes where it sits: `skills/iranti/references/fuzzing.md` is read and
  `tools/fuzz_suite.py scaffold` runs at the end of step 3, so the campaign
  runs while step 4 writes exploit tests, and it is collected in step 5. A
  campaign started at write-up time is a campaign that does not finish. It is
  deliberately not a fourth pass, because what it returns obeys different
  rules, and both of them are the opposite of what the output tempts you to
  write. **A counterexample is a lead, not a finding**: it hands over gate 1
  for free, usually gate 2, often gate 3 — and nothing at gate 4, nothing about
  scope, and it arranged that state with whatever powers the handler granted,
  so a handler that mints the attacker a million tokens has proved a bug
  reachable by someone holding a million tokens, which may be nobody. The
  sequence is re-written by hand as one linear test before anything is
  confirmed; forty fuzzed calls are usually three that matter. **A property
  that held is not a `ruled out`**: that verdict has always meant a specific
  line that stops the attack, and ten million clean calls is not one, so a
  green campaign is recorded as a campaign — seed, depth, runs, duration — and
  never as a verdict row. The third rule is the one that makes the other two
  worth anything, because it is the failure that actually happens: **a suite
  that cannot fail proves nothing.** A suite compiles, runs six hours, reports
  green, and could never have reported anything else — every handler call
  reverting on a missing approval, a property true by construction, the fuzzer
  pointed at a mock rather than the contract under attack. Green then looks
  exactly like working, and it reaches the report as coverage. Two mechanisms
  stand against that and the scaffold builds in both. Every emitted property
  body asserts false until a person writes it, so there is no state in which an
  unfinished suite is green. And each property is proved alive by calibration —
  one mutation to a local copy of the target that the property must catch,
  recorded with `fuzz_suite.py calibrate`, including when it *fails* to catch
  it, which is the alarm rather than something to leave out. `fuzz_suite.py
  check` is then the gate, and unlike the version check it is **meant to
  fail**: it exits non-zero on an uncalibrated property, a property its
  mutation did not break, a campaign where no call landed or over half the
  calls reverted, a broken property with no gate, and an unknown shape id. The
  suite itself is eight property shapes drawn from what the four libraries keep
  breaking — conservation, monotonicity, authority, limits, solvency, upgrade
  and init, pair accounting, liveness — emitted as a handler with a bounded
  actor set that uses `bound()` rather than `vm.assume`, ghosts declared in one
  place so no property reads a copy nothing updates, and a vacuity guard in
  `afterInvariant()` rather than as an invariant, where a single reverting
  first call would fail it. Echidna and Medusa are third-party installs and are
  never added; the properties are written in the assertion dialect all three
  runners read, and a target that already pins one gets its config emitted too.
  The campaign lives in `fuzz.json` beside `report.json` and gets no panel on
  the report page, deliberately: a counterexample lead shows up in the open
  panel like any other lead, while a campaign that held is not a finding and on
  a findings page would be the one thing that looks like progress while being
  an absence of evidence. 96 checks in `tests/test_fuzz_suite.py`, each
  injecting one specific decoration, plus 21 in `validate.py` that keep the
  catalogue in the doc and the catalogue in the tool from drifting apart.
- **`VERSION`, and a self-update check that cannot break a hunt.** A
  copy-installed skill has no updater: it sits at whatever version it was on
  the day it was cloned, and nothing in a hunt mentions a version, so there is
  no moment at which the hunter would notice. The part that rots is the
  precedent libraries — a target check written against an older dependency
  keeps being asked long after the answer changed, with the same confidence as
  a current one. `VERSION` is now the single place the version is written, and
  `validate.py` checks `.claude-plugin/plugin.json` and the newest CHANGELOG
  release heading against it, which catches the likelier bug: a release tagged
  with a manifest nobody bumped makes every installed copy report the wrong
  version forever. `tools/check_version.py` runs in step 1 and obeys three
  rules, each because it runs *during a hunt*. **It never fails one** — no
  network, a rate limit, a mangled payload, an unwritable cache or a `VERSION`
  nobody can parse all exit 0, and `tests/test_version.py` injects every one
  of those failures to prove it rather than asserting it in a comment. **It
  sends nothing** — a bare GET to the releases API of one hard-coded
  repository with the fixed generic User-Agent `iranti-version-check`, never
  the user's name or address; no target, commit, finding or path goes with it,
  and `validate.py` greps the file for any other host. **It checks Iranti,
  never the target** — the URL is a module constant and no argument redirects
  it, which the tests assert by confirming argparse refuses one. The day-long
  cache at `~/.iranti/version-check.json` holds a timestamp and a version
  string and nothing else, so unlike the ledger it is not sensitive. Output is
  silent when current and one line when behind: step 1 of a hunt is not where
  a banner belongs.
- **Output discipline: the coverage table goes in the file, not the reply.** A
  finished hunt holds 142 precedent rows, every ruled-out citation, every open
  lead and every finding, and until now nothing said which of it belonged in
  the hand-back. The pull to paste the whole table is not laziness but the
  opposite — a run that spent hours tiling 142 precedents wants to show the
  142 rows, because the table is the work. It is also the one shape that hides
  a finding: the reader scrolls, the two lines that mattered go past, and a
  hunt that found a critical bug lands as a status report. The reply is now an
  index to the artefacts and not a copy of them — under about twenty lines,
  counts by severity, each submittable finding on one line, any critical or
  high that is **not** submittable with the reason, coverage as a single
  number with its verdict split, the full path, one next action. Attack steps,
  fixes, test source and submission text are paths, never pastes. Shortness is
  not the whole rule and on its own would be the worse failure, so brevity
  never deletes a caveat: an incomplete sweep, verdicts carried from an
  earlier hunt, how many passes ran, a target that did not build clean, a
  programme page that could not be read — each keeps its line even when
  nothing else does, because each changes what the reader does next, and an
  incomplete sweep reported as a complete one is the worst output this tool
  can produce. The reply is also the one place nothing validates, being prose,
  so the verdict in it is the verdict in `report.json` in the same words: an
  `open` at gate 3 never becomes "likely exploitable" on the way out, and no
  payout is ever stated or estimated. A hunt that found nothing gets the same
  shape at half the length and is never padded with near-misses. Rules in
  `skills/iranti/references/output-discipline.md`, wired into step 7, both
  slash commands and `validate.py`.
- **Three passes, organised differently, run blind.** The precedent sweep asks
  one question — which known bug shapes does this code have — and its blind
  spot is everything nobody has published yet. Asking the same 142 questions
  twice mostly reproduces the first answer, so the second and third passes are
  organised around something else: **pass 2** walks the target's own entry
  points, **pass 3** walks the assets at risk. Pass 1 still owns the 142-row
  coverage table and is the only pass that asks the precedents; passes 2 and 3
  return leads, and can send a `ruled out` back by showing its cited guard does
  not cover the path. Passes run blind of each other, because a pass shown an
  earlier pass's verdicts agrees with itself and that echo is worse than no
  second pass — it feels like evidence. Merging groups leads by (file,
  function, root cause) as before, and what the extra passes buy is
  **corroboration**: a lead reached independently by two or three blind passes
  is attacked before single-pass leads in the same band. One pass for a first
  look, two for a programme that pays, three for a contest with a large pot;
  the stopping rule is a pass that adds no new deduped lead above gate 2.
  `report.json` gained `passes` and the report prints it beside the commit and
  the date, on every view, because a one-pass hunt and a three-pass hunt are
  different products and the coverage table is 142 rows either way. **There is deliberately no confidence score**:
  a self-reported 1–100 is uncalibrated, moves with phrasing, is the easiest
  field in a report to fabricate because nothing checks it, and substitutes for
  the work. The two signals Iranti ranks on are both observed — the gate is
  what a lead has been shown to clear, the corroboration count is how many
  blind passes reached it. Protocol in
  `skills/iranti/references/multi-pass.md`.
- **Four gates, so an open lead says how close it is.** `open` is the loosest
  verdict in the method and it collected two things that are nothing alike: a
  three-call attack that runs with the damage un-measured, and something that
  looked odd on line 212. Both got written as "needs more work" and read
  identically in the coverage table. Every open lead now records the first of
  four gates it did not pass — **1 attack** (is there an actor and a sequence),
  **2 reachability** (can that actor reach the code from outside with the
  permissions they hold), **3 trigger** (can they arrange the state the bug
  needs), **4 impact** (does it cause harm the severity table recognises, in
  numbers). The gates are ordered cheapest first and a later one may never be
  claimed over an unproven earlier one; a gate-1 failure is not `open` at all,
  because `open` means unproven, not unformed. All four plus a passing test
  that asserts the damage is `confirmed` — the test is not a fifth gate, it is
  the evidence for gates 1, 3 and 4 at once. The digit earns its place three
  times: the attack queue sorts by it inside a payout band, the report's open
  panel shows it in place of a badge that said "Open" on every row, and the
  ledger's re-ask resumes at that gate instead of starting over. Protocol in
  `skills/iranti/references/proof-gates.md`, with a worked example showing one
  line of code as five different things depending on where it stopped.
- **`tools/render_report.py`, and `examples/report.html` un-drifted.** Step 6
  described rendering the report page as a hand edit — copy the template,
  replace only the JSON, escape every `<` — and as a hand edit it drifted: the
  published example page was several fields behind its own `report.json`,
  which made the one artefact people judge the output by the one least like
  real output. It is a command now, and `validate.py` re-renders the example on
  every run and fails on a diff.
- **A submission gate: what the platforms refuse, and the admin rule.** A found
  bug and a payable bug are not the same thing, and the gap is published.
  `skills/iranti/references/not-a-finding.md` collects what Immunefi, Sherlock
  and Code4rena each say they will not pay for — gas and style, zero-address
  checks, event values, dust and rounding, oracle data the code did not
  manipulate, re-orgs, sequencer downtime, known issues and prior audit
  findings, speculation about future code, findings that need a careless user —
  with every claim quoted and sourced, read 2026-12-18. The largest category is
  admin privilege: every published policy assumes assigned roles behave, so "a
  malicious admin can steal everything" is the trust model written down rather
  than a bug. It becomes a bug through a named amplifier — a non-admin can reach
  the path, the role can be acquired, the admin exceeds the published trust
  model, the admin is a contract a user can steer, the harm outlives the admin,
  or an admin action amplifies something already user-reachable — and the test
  is one question: if the admin key were an honest party following the
  documented procedure, would this still happen? Two properties stop the list
  becoming a suppression list: every row carries the exception that flips it,
  and the list decides where an answer goes rather than whether the question is
  asked. The sweep still puts all 142 checks to the target, and anything the
  gate stops is still written into `REPORT.md` as not submittable with the
  reason. Only `submissions/` is gated. The programme's own page overrides all
  of it. `verify_citations.py` now checks these sources weekly, since Sherlock's
  human-readable judging page is already a stub and the text had to be read from
  their `llms-full.txt`.
- **A cross-run ledger, so a re-hunt does not re-derive what the last one
  settled.** `tools/ledger.py` keeps an append-only TSV at the hunts root — one
  row per precedent per run, carrying the cited `file:line` — and decides what a
  later run may reuse. The decision is git's, not the agent's: a `ruled out`
  carries only while the file it cited is untouched between the commit it was
  written about and the commit being hunted now, and each row is diffed from its
  own commit rather than one baseline, since a target hunted at A and again at B
  holds rows of both ages. Three verdicts never carry off a diff — a `confirmed`
  is re-proved by running its test (if it now fails, the project patched it,
  which is the news), an `open` is asked again, and an `n/a` is a claim about the
  whole target rather than about a line. Across different targets nothing carries
  at all; the one thing that crosses is how often a precedent has ever confirmed,
  which orders the attack queue and never closes a precedent. The ledger names
  undisclosed bugs by location, so it lives outside every clone, uncommitted and
  unpublished, and holds no PoC code or credentials. `tests/test_ledger.py` (31
  checks, in CI) covers the carry-forward rules, because a bug there would not
  look like a bug — it would look like a clean sweep. `report.json`'s precedent
  rows gained an `evidence` field, which is what makes a row carryable.
  Protocol in `skills/iranti/references/ledger.md`.
- **The precedent sweep runs in parallel.** Step 3 used to put all 142 questions
  to the target in one context holding four libraries, the whole target and a
  growing pile of verdicts; accuracy fell off before the last library. It now
  fans out into one lane per library (`W`, `U`, `P`, `D`) plus one for the attack
  classes, each reading a recon pack that step 2 writes once as `sweep/brief.md`.
  The lane that cannot start sub-agents runs the same lanes serially instead.
  Three constraints keep the split honest: no lane may return **confirmed**
  (that takes a passing exploit test, which lanes do not write), a lane that
  cannot cite `file:line` returns `open` rather than `ruled out`, and the lead
  re-reads the cited line for every `ruled out` on a money, authorisation or
  signature path before merging. Lanes overlap deliberately, so the merge groups
  leads by (file, function, root cause) and one test can confirm several
  precedents at once. Protocol in `skills/iranti/references/sweep.md`.
- **`web/` — the website.** Next.js 16 and Fumadocs, one site for the landing
  page, the precedent catalogue, the changelog and the docs. Deployed on Vercel
  at [iranti-rose.vercel.app](https://iranti-rose.vercel.app) with the project's
  root directory set to `web` and the repository connected, so a push to `main`
  rebuilds it. A custom domain is still to come. Nothing on it is written twice:
  `tools/build_catalog.py` emits `web/data/library.json` (every precedent,
  check, attack class and the timeline) and `web/content/docs/*.mdx` (from the
  repo's own INSTALL, USAGE, SECURITY and architecture), so the site cannot
  claim something the library does not say. The hero chart and
  `assets/social-preview.png` both read `tools/incidents.py`, so the page and
  the link-preview card are the same picture by construction. The landing page
  carries a live search over all 132 checks, so the library can be tried before
  anything is installed. Every animation is CSS gated on `html.js` — with
  JavaScript off the page renders in its final state — and
  `prefers-reduced-motion: reduce` turns all of it off.
- **`design-handoff/`** — the reference pages, the palette (`tokens.css`) and
  the screenshots the site is built and measured against, in the repo so a later
  visual change can be checked rather than argued about. `tokens.css` is the
  handoff's copy of the palette and is merged into `web/app/global.css`, which
  is what the site compiles and what `validate.py` resolves token names
  against; it rejects a colour literal or an undefined `var(--…)` in a
  component, neither of which a build would catch.
- **[`CONTRIBUTING.md`](CONTRIBUTING.md)** and a pull request template — what
  qualifies as a precedent and what does not, the entry format, the six
  generated paths that must never be hand-edited and what each is generated
  *from*, every counter the generator does not write — two of which fail the
  build — and the checks to run before pushing, in the order that works. The
  precedent issue template has invited submissions since the repo went public
  with nothing to point them at.
- **Slash commands** (`commands/`): `/iranti:hunt` for the whole method, plus
  `/iranti:scope`, `/iranti:recon`, `/iranti:sweep` and `/iranti:report` to run
  any single step. Each one names the reference files it needs.
- `tests/verify_citations.py` — resolves every cited source in the precedent
  libraries and reports dead links, separating genuine rot (404/410, dead host)
  from sites that merely refuse automated clients (401/403/429). Runs weekly in
  CI rather than on every push, so an external site flaking never blocks a merge.
- `tools/incidents.py` — the dated incidents and the recurring root causes,
  extracted so the image generator reads one definition instead of two copies.
  Verified to produce a byte-identical social preview.
- `tests/validate.py` — the structural checks covering the manifests, SKILL.md
  frontmatter, all 142 precedent ids, cross-reference resolution, chain
  references, the report template payload, licence files, internal links across
  every document, the three generated catalogue pages, and the website's data,
  generated docs and palette.
- `examples/` — a rendered example report, so the output can be seen before
  installing.
- `.github/` — CI running the validation suite, issue templates, and a template
  for submitting a new precedent.
- `CHANGELOG.md`.
- **[`docs/precedents.md`](docs/precedents.md) — the full catalogue.** All 142
  precedents with their own sources, readable without installing anything.
  Generated from the libraries by `tools/build_catalog.py`, so it cannot drift
  from them; `validate.py` checks every id appears and that no row has an empty
  source. Where an entry's source is not a web page — a DeFiHackLabs PoC file,
  an audit PDF, the entry above it — the source is named instead of linked.
- **[`docs/checks.md`](docs/checks.md) — the check catalogue.** Every question
  Iranti puts to a target's code: the nine attack classes, then all 132 Target
  checks grouped by library and section, each next to the incident it came from.
  This is the page to search for what a target actually does — `session key`,
  `CREATE2`, `permit`, `guardian`, `paymaster`, `blacklist` — and the ten ids
  that do not appear are the cross-references, whose checks live under the id
  they point at.
- **[`docs/index.html`](docs/index.html) — the same data with a search box.**
  Full-text search across ids, incidents, checks and sources, with per-library
  filters and match highlighting. Self-contained: the data is embedded in the
  page, so it runs from a clone with no server and no network, which is the same
  rule the hunt reports follow. Every `</` in the payload is escaped so a source
  cannot close the script tag.
- **[`SECURITY.md`](SECURITY.md)** — the authorised-use posture at the repo
  root: the venues Iranti is for, every refusal the method enforces, what is out
  of scope by design, and how to report a wrong fact in a precedent (public
  issue) versus a security problem in Iranti itself (private advisory).
- **[`INSTALL.md`](INSTALL.md)** and **[`USAGE.md`](USAGE.md)** — the plugin and
  copy installs, the per-chain toolchain requirements, and a worked hunt from
  scope through submission.
- **[`docs/architecture.md`](docs/architecture.md)** — step-to-file map, the
  precedent entry format, the four-verdict model, the report pipeline, and the
  design decisions behind them.
- **`scripts/install.sh` and `scripts/install.ps1`** — copy-install for agents
  without a plugin system. Installs to `~/.claude/skills` by default; `--all`
  covers four harnesses — Claude Code, OpenCode (`~/.agents/skills`), Codex CLI
  (`$CODEX_HOME/skills`, default `~/.codex/skills`) and Hermes
  (`~/.hermes/skills`) — and `--path` takes any other Agent Skills directory.
  `--list` prints each path with where it came from and whether it exists;
  `--dry-run` shows the copies without making them. Only the Claude Code path is
  tested end to end, and INSTALL.md says so per row rather than claiming four
  supported harnesses: OpenCode's path is from its own docs, Codex's is from
  community guides corroborated against a local install (Codex ships its own
  skills one level deep in the same directory), and Hermes' is from community
  guides alone. The slash commands use `${CLAUDE_PLUGIN_ROOT}` and `$ARGUMENTS`,
  so they are Claude Code plugin features and are deliberately not copied; both
  scripts say so on exit.

### Changed
- **New social preview.** `assets/social-preview.png` is now a timeline of the
  library's own incidents, positioned by date and sized by loss, with arcs
  joining the ones that repeat a root cause — Parity (2017) to Nomad (2022),
  Ronin (2022) to UPCX (2025), Transit (2022) to LI.FI (2024). Wormhole is the
  one dashed ring: the single entry here that was caught before anyone lost
  money. `assets/social-preview.py` generates it, so the image can be rebuilt
  when the library grows; the old `assets/social-preview.html` is retired.
- **README split.** It had been carrying installation, usage and architecture
  all at once. Those moved to their own documents, linked from a documentation
  table, and the README gained an explicit **Scope** section stating what Iranti
  is for and — in the same table shape, deliberately — what is out of scope by
  design: off-chain infrastructure, key management and opsec, formal
  verification, economic and MEV modelling, automated scanning, and submission
  or triage automation.

### Fixed
- Repaired the ten dead citations the new verifier found. Six now point at a
  Wayback snapshot of the original page (Ackee's Rhinestone adapter summary in
  D-08, the ConsenSys DoS best-practices page in D-26, Cantina's ERC-4337
  write-up in D-28 and D-30, Parity's own July-2017 postmortem in U-01, and
  Coinbase's metamorphic-proposals post in U-28). Four are re-pointed at a live
  primary source: the OWASP Smart Contract Top 10 index (D-26), the ENSIP-15
  normalisation spec on `docs.ens.domains` (P-26), the `.eth` registrar docs on
  expiry and the grace period (P-28), and the `openethereum/parity-ethereum`
  issue filed the day of the November-2017 freeze (U-02). Where a page is gone
  with no archive — the withdrawn ENS support article in P-28 and Immunefi
  report 29175 in U-20 — the entry says so instead of carrying a broken link.
  The verifier now reports `dead 0` across 251 citations.
- **P-28 loss figure was wrong.** The entry credited "an average ~$4,700
  mistakenly sent to new owners" to the IMC 2024 dropcatching paper, taken from
  a search summary rather than the paper. Having now read the paper, 4,700 USD
  is the *attacker's average profit per dropcatched name*; the average
  *misdirected payment* is 1,877 USD across 2,633 transactions (1,944 USD across
  the 1,617 non-custodial-sender subset). The entry now carries both numbers,
  says which is which, the dataset size behind them, the paper's authors and its
  DOI, and the Table 1 income comparison. The `Vulnerable pattern` and
  `Target check` lines now also name ENS's real parameters — a 90-day grace
  period and a premium decaying from 100M USD to 0 over 21 days — since the
  losses happened despite both.
- **Every unverified claim in the precedent libraries is now resolved** (43
  `(unverified)` markers at the start of the pass, 0 claims remaining). Each was
  either read from its primary source, corrected, converted into a `Target
  check` the hunter answers against the target, or cut. Verified from source:
  U-04 Wormhole's real call chain (`initialize` → `submitContractUpgrade` →
  `upgradeImplementation` → delegatecall to a `SELFDESTRUCT` initializer),
  U-21 Ronin (Sky Mavis's own postmortem: 173,600 ETH and 25.5M USDC, with the
  Nov 2021 Axie DAO allowlist never revoked after Dec 2021), U-31 Profanity's
  32-bit seed and the decrement attack that reverses it, U-26's `withdrawByAdmin`,
  W-04's `s > _P256_N_DIV_2` guard in Base's `WebAuthn.sol`, W-27's OZ advisory
  (GHSA-4h98-2769-gh6h / CVE-2022-35961, `>= 4.1.0 < 4.7.3`, CVSS 7.9), the
  Safe allowance reset bug and its fix in `AllowanceModule.sol`, a Code4rena
  Biconomy High (H-03), and exact dates for the ENS-spoofing and SlowMist
  write-ups via Wayback.
- **Corrected facts, not just citations.** U-20's date was wrong (Jul 2025, not
  2024–2025). U-27 conflated the protocol's $181–182M hole with the attacker's
  ~$77M take. The PAID Network entry's "59.5M PAID minted" is unsupported by any
  cited source and is replaced with rekt.news's itemisation. P-32 told readers
  to doubt the TRON P-256 precompile at `0x100`, which `chains/tron.md` has since
  measured as present on both Nile and mainnet — the stale text asserted the
  opposite of the verified data it was supposed to defer to.
- **Retired the `(unverified)` convention.** With no claim marked, a legend
  telling readers to look for the marker misleads. All five library headers now
  state the standard directly: every claim is read from a source, or the entry
  says at that point what could not be established and why.

## [1.0.0] — 2026-12-14

First release.

### Added
- **The method** (`SKILL.md`): engagement card → workspace → recon → one
  hypothesis per attack class → exploit → grade → report → hand back. A finding
  counts only when a local exploit test shows the attack succeeding and asserts
  the damage.
- **142 cited attack precedents** across four libraries, each entry carrying a
  primary source, root cause, reconstructed attack steps, a generalised
  vulnerable pattern, a target check, and whether a public PoC exists:
  - `W-01..W-35` — passkeys, WebAuthn, P-256, RSA verifiers, signature classics
  - `U-01..U-32` — initialisation, access control, proxies, factories, admin keys
  - `P-01..P-40` — tokens, fees, accounting, name registries
  - `D-01..D-35` — session keys, spending limits, allowances, DoS, AI agents
- **Four chain references** (`references/chains/`) for EVM, TRON, Solana and TON.
  Each ends with a mapping table translating the EVM-written precedents into that
  chain's equivalents, so a precedent is never dismissed as "EVM only" without
  being translated first.
- **Attack-class taxonomy** (`references/attack-classes.md`).
- **Rules of engagement** (`references/rules-of-engagement.md`): venue rules,
  payout rules, disclosure rules, and a scam filter for sourcing targets.
- **Report template** (`report/template.html`): a local report page with a
  142-row precedent coverage table. Opened from disk, never published.

### Notes on confidence
- The EVM and TRON material is the most verified; TRON behaviour was checked
  on-chain in November 2026.
- The Solana and TON files are attack-class taxonomies, not individually sourced
  precedent libraries. TON is the least verified and says so in its own header.
  Confirm either against a primary source before relying on it in a submission.

### Licence
Source-available: free to use, including commercially, with no redistribution,
resale, or use as AI training data. The workflow shape is adapted from
[Strix](https://github.com/usestrix/strix) (Apache-2.0); no Strix code is
included. See `LICENSE` and `NOTICE.md`.

[Unreleased]: https://github.com/akinsanmi60/iranti/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/akinsanmi60/iranti/releases/tag/v1.0.0
