# Install

Three paths. On Claude Code, take the plugin. On any other agent, take
`npx skills`.

## Option A — Claude Code plugin (recommended)

From inside Claude Code:

```
/plugin marketplace add akinsanmi60/iranti
/plugin install iranti@iranti-skills
```

That gives you the skill, the five slash commands namespaced under `iranti:`,
and in-place updates when you bump the plugin version. Nothing is copied into
`~/.claude/`.

Check it took:

```
/iranti:scope
```

It should ask you for a programme link rather than starting to read code. If
nothing resolves, `/plugin` lists what is installed.

## Option B — `npx skills` (Cursor, Codex, OpenCode, and 75 more)

```bash
npx skills add akinsanmi60/iranti
```

That is the [open skills CLI](https://github.com/vercel-labs/skills). It reads
this repository, finds the one skill in it, and installs it where the agent you
pick expects to find it. Non-interactively:

```bash
npx skills add akinsanmi60/iranti --skill iranti -a claude-code -y
npx skills add akinsanmi60/iranti --list      # look before installing
```

It needs Node.js 22.20 or newer, and it writes a `skills-lock.json` recording
the exact commit, so `npx skills install` reproduces the same copy later.

What you get is `skills/iranti/` and nothing else — the skill, its 17 reference
files (13 method references and 4 chain files), the report template, and the
four scripts the method runs.
The five `iranti:` slash commands are a Claude Code plugin feature and do not
come with this route; the skill works without them, because the commands only
ever pointed at the steps in `SKILL.md`.

The CLI sends anonymous install telemetry of its own, which is how
[skills.sh](https://skills.sh) ranks what it indexes. If you would rather it
sent nothing:

```bash
DISABLE_TELEMETRY=1 npx skills add akinsanmi60/iranti
```

Iranti itself sends nothing either way — see [SECURITY.md](SECURITY.md).

## Option C — copy install (air-gapped, or no Node.js)

```bash
git clone https://github.com/akinsanmi60/iranti.git
cd iranti
```

```bash
# macOS / Linux
./scripts/install.sh            # Claude Code
./scripts/install.sh --all      # every path the script knows
./scripts/install.sh --list     # show those paths and their status
```

```powershell
# Windows
./scripts/install.ps1
./scripts/install.ps1 -All
./scripts/install.ps1 -List
```

Both copy `skills/iranti/` into the agent's skills directory. Add `--dry-run`
(`-DryRun`) to see the copies without making them, and `--uninstall`
(`-Uninstall`) to remove them again.

### Where it installs, and how sure we are

`--all` covers four agents. Each row says where the path came from, because
these are not equally well established and you should know which is which.

| Agent | Directory | Where the path comes from |
|---|---|---|
| **Claude Code** | `~/.claude/skills/iranti` | **Verified.** The documented skills directory |
| **OpenCode** | `~/.agents/skills/iranti` | **OpenCode's own docs**, which list `~/.agents/skills/<name>/SKILL.md` as a global skills path. It also reads `~/.claude/skills`, so a Claude Code install may already be visible to it |
| **Codex CLI** | `$CODEX_HOME/skills/iranti`, default `~/.codex/skills/iranti` | **Community guides, corroborated locally.** Guides agree on `$CODEX_HOME/skills`; on a machine with Codex installed, Codex's own skills sit at `~/.codex/skills/.system/<name>/SKILL.md` — same directory, same one-level-deep shape. Not from OpenAI's published docs, which cover the repo-level `.agents/skills` |
| **Hermes** | `~/.hermes/skills/iranti` | **Community guides only.** They agree that each skill is a folder with a `SKILL.md` under `~/.hermes/skills`. Hermes can also take extra directories via `skills.external_dirs` in its `config.yaml` |
| Anything else | `--path <dir>` | Any agent that loads plain Agent Skills should work. We have not tested each one |

Only the Claude Code row is tested end to end. Run `--list` to see the four
paths, their confidence and whether each directory exists on your machine, and
`--dry-run` to see exactly what would be copied before anything is:

```bash
./scripts/install.sh --list
./scripts/install.sh --all --dry-run
```

Two things worth knowing if a harness does not pick the skill up:

- **Codex reads skill names and descriptions at startup** and loads the body on
  demand, so restart it after installing.
- **Some versions do not search nested directories.** The scripts install one
  level deep — `<skills dir>/iranti/SKILL.md` — which is the shape every harness
  here uses for its own skills.

If a path is wrong for your version, `--path` takes any directory, and a
correction to this table is a welcome issue.

### What a copy install does not give you

The five slash commands are a **Claude Code plugin feature**. They use
`${CLAUDE_PLUGIN_ROOT}` and `$ARGUMENTS`, neither of which exists outside the
plugin system, so they are not copied.

On a copy install, drive it in plain English instead — the skill loads from its
description:

```
Hunt the Foo protocol for bugs. Immunefi programme, here's the link,
scope is the contracts/ folder at commit abc1234.
```

Everything in [USAGE.md](USAGE.md) works either way; only the `/iranti:…`
shorthand is plugin-only.

## Requirements

Iranti is a method and a reference library. It installs no tools and has no
dependencies of its own. What it needs is whatever the **target's** chain needs:

| Chain family | You need |
|---|---|
| EVM | [Foundry](https://getfoundry.sh) (`forge`, `cast`, `anvil`) |
| TRON / TVM | Foundry — the TVM differences are applied by hand from `chains/tron.md` |
| Solana / SVM | Rust toolchain, `cargo`, and Anchor if the target uses it |
| TON | the target's own sandbox harness |

The test suites in `tests/` need Python 3 and nothing else.

**No fuzzer is installed either.** The standing fuzz suite (step 3) runs on
Foundry's own invariant testing, which is part of that toolchain. Echidna and
Medusa are third-party installs, so Iranti never adds them — it emits their
config only for a target that already pins one, and writes the properties in the
assertion dialect all three runners read. See
[`fuzzing.md`](skills/iranti/references/fuzzing.md).

## Staying current

```bash
python skills/iranti/tools/check_version.py
```

Silent when this copy is current; one line naming the newer release when it is
not. Step 1 of a hunt runs it.

A copy-installed Iranti has no updater — it sits at whatever version it was on
the day you cloned it, and the part that rots is the precedent libraries: a
target check written against an older dependency keeps being asked long after
the answer changed. Nothing in a hunt mentions a version, so without this there
is no way to notice.

What it does and does not do:

- It asks GitHub for the latest release of **this** repository, hard-coded.
  No argument redirects it.
- It sends nothing about what you are hunting — no target, no commit, no
  findings, no paths. The User-Agent is the fixed string
  `iranti-version-check`, never your name or address.
- It caches for a day in `~/.iranti/version-check.json` (override with
  `IRANTI_CACHE`), which holds a timestamp and a version string and nothing
  else.
- It exits 0 whatever happens. No network, a rate limit, a mangled response —
  all of them are silent. A version check that breaks a run would be worse
  than an old copy.
- `--offline` skips the network and only checks that this copy's own version
  files agree with each other.

## Verify the clone before you trust it

```bash
python tests/validate.py           # structural checks: ids, manifests, links
python tests/test_ledger.py        # the ledger's carry-forward rules
python tests/test_version.py       # the self-update check, network stubbed
python tests/test_fuzz_suite.py    # that the fuzz tool refuses a decoration
python tests/verify_citations.py   # resolves every cited source
```

`validate.py` is the one to run after any edit of your own. `verify_citations.py`
reaches the network and takes a few minutes; it also runs weekly in CI, and it
separates genuine link rot from sites that merely refuse automated clients.

You do not have to install anything to read the library — every precedent and
its sources are in [docs/precedents.md](docs/precedents.md).

## Uninstall

```
/plugin uninstall iranti@iranti-skills
```

or, for a copy install:

```bash
./scripts/install.sh --uninstall
```
