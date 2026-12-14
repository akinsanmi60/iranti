# Install

Two paths. On Claude Code, take the plugin.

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

## Option B — copy install (no plugin system, or another agent)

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

| Agent | Directory | Confidence |
|---|---|---|
| Claude Code | `~/.claude/skills/iranti` | Verified |
| OpenCode | `~/.agents/skills/iranti` | OpenCode's own docs list `~/.agents/skills/<name>/SKILL.md` as a global skills path (it also reads `~/.claude/skills`) |
| Anything else | `--path <dir>` | Any agent that loads plain Agent Skills should work; we have not tested each one |

For Codex CLI, the documented repo-level location is `.agents/skills` inside
the project. Its global path is reported by third-party tooling as
`~/.codex/skills`, which we have not verified — use `--path` and check against
your own version's docs rather than trusting that number here.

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

The two test suites in `tests/` need Python 3 and nothing else.

## Verify the clone before you trust it

```bash
python tests/validate.py           # structural checks: ids, manifests, links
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
