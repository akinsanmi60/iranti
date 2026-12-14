#!/usr/bin/env sh
# Copy-install Iranti's skill into an agent's skills directory.
#
# This is the fallback install. On Claude Code the plugin install is better,
# because it also gives you the slash commands and it updates in place:
#
#     /plugin marketplace add akinsanmi60/iranti
#     /plugin install iranti@iranti-skills
#
# Usage:
#   ./scripts/install.sh                 install for Claude Code
#   ./scripts/install.sh --all           install for every known agent
#   ./scripts/install.sh --path DIR      install into DIR/iranti
#   ./scripts/install.sh --list          show the paths and whether they exist
#   ./scripts/install.sh --uninstall     remove what this script installed
#
# Add --dry-run to any of the above to print the copies without making them.

set -eu

SRC="$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)/skills/iranti"

# name|directory|how sure we are that this path is right.
# See INSTALL.md for where each path comes from. Codex honours $CODEX_HOME.
AGENTS="claude|$HOME/.claude/skills|verified
opencode|$HOME/.agents/skills|OpenCode docs
codex|${CODEX_HOME:-$HOME/.codex}/skills|guides + local
hermes|$HOME/.hermes/skills|community guides"

DRY=0
MODE=default
CUSTOM=""

while [ $# -gt 0 ]; do
  case "$1" in
    --all)       MODE=all ;;
    --list)      MODE=list ;;
    --uninstall) MODE=uninstall ;;
    --dry-run)   DRY=1 ;;
    --path)      shift; [ $# -gt 0 ] || { echo "--path needs a directory" >&2; exit 2; }
                 MODE=custom; CUSTOM="$1" ;;
    -h|--help)   awk 'NR>1 { if ($0 !~ /^#/) exit; sub(/^# ?/, ""); print }' "$0"; exit 0 ;;
    *)           echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

[ -f "$SRC/SKILL.md" ] || { echo "cannot find $SRC/SKILL.md — run this from the clone" >&2; exit 1; }

say() { printf '%s\n' "$*"; }

do_copy() {
  dest="$1/iranti"
  if [ "$DRY" = 1 ]; then say "would copy  $SRC  ->  $dest"; return; fi
  mkdir -p "$1"
  rm -rf "$dest"
  cp -R "$SRC" "$dest"
  say "installed   $dest"
}

do_remove() {
  dest="$1/iranti"
  [ -d "$dest" ] || return 0
  if [ "$DRY" = 1 ]; then say "would remove $dest"; return; fi
  rm -rf "$dest"
  say "removed     $dest"
}

case "$MODE" in
  list)
    say "source: $SRC"
    say ""
    printf '%-10s %-44s %-18s %s\n' NAME DIRECTORY CONFIDENCE STATUS
    echo "$AGENTS" | while IFS='|' read -r name dir note; do
      if [ -d "$dir/iranti" ]; then st=installed
      elif [ -d "$dir" ];        then st="dir exists"
      else                            st="not present"; fi
      printf '%-10s %-44s %-18s %s\n' "$name" "$dir" "$note" "$st"
    done
    say ""
    say "Any other agent that loads Agent Skills: --path <its skills dir>"
    say "Where each path comes from, and how sure we are: INSTALL.md"
    ;;
  custom)    do_copy "$CUSTOM" ;;
  all)       echo "$AGENTS" | while IFS='|' read -r _n dir _c; do do_copy "$dir"; done ;;
  uninstall) echo "$AGENTS" | while IFS='|' read -r _n dir _c; do do_remove "$dir"; done ;;
  default)   do_copy "$HOME/.claude/skills" ;;
esac

if [ "$MODE" != "list" ] && [ "$DRY" = 0 ]; then
  say ""
  say "The skill is installed. The slash commands (/iranti:hunt and the rest) are"
  say "Claude Code plugin features and are NOT part of a copy install — on a copy"
  say "install, ask in plain English instead and the skill loads by description."
fi
