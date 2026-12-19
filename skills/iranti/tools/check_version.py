# -*- coding: utf-8 -*-
"""Is this copy of Iranti current?

A skill installed by `git clone` or by copying a directory has no updater.
It sits at whatever version it was on the day it was installed, and the
precedent libraries are the part that rots: a target check written against
OpenZeppelin 4.9 keeps being asked long after 5.x changed the answer. The
hunter has no way to notice, because nothing in a hunt mentions a version.

So this prints one line when the local copy is behind the latest release,
and nothing at all when it is current.

Paths here are relative to the skill's own directory, the folder holding
SKILL.md — this script ships inside it, so it is installed by every route.

    python tools/check_version.py              # check, honouring the cache
    python tools/check_version.py --offline    # local consistency only
    python tools/check_version.py --force      # ignore the cache
    python tools/check_version.py --json

Three rules this obeys, because it runs during a bug hunt:

1. **It never fails a hunt.** No network, a rate limit, a mangled response,
   an unreadable cache — every one of those exits 0 and says nothing, or at
   most one line. A version check that breaks a run is worse than an old copy.
2. **It sends nothing.** A bare GET to the GitHub releases API for this one
   hard-coded repository. No target name, no commit, no findings, no path, no
   identity — the User-Agent is a fixed generic string, never the user's name
   or email. The request says someone ran Iranti and nothing else.
3. **It checks Iranti, never the target.** The repository is hard-coded. No
   argument points it anywhere else.

The cache (`~/.iranti/version-check.json`, or `$IRANTI_CACHE`) holds a
timestamp and the version string that came back. It never holds anything
about a target, so unlike the ledger it is not sensitive — but it is still
outside every clone, so a hunt cannot commit it by accident.
"""
import argparse
import io
import json
import os
import pathlib
import re
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
else:  # pragma: no cover - Python 2 style streams, older Windows consoles
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

# This lives inside the skill because the skill has to work when it is the only
# thing installed: `npx skills add` copies this directory and nothing above it.
# So VERSION is read from the skill's own copy, which ships with it.
SKILL_ROOT = pathlib.Path(__file__).resolve().parent.parent
VERSION_FILE = SKILL_ROOT / "VERSION"


def _repo_root():
    """The Iranti clone this skill sits in, or None if it is installed alone.

    `.claude/skills/iranti/` has two directories above it as well, and one of
    them could hold an unrelated CHANGELOG.md. So this does not assume: it
    confirms the candidate is a clone of Iranti before reading anything from it.
    """
    candidate = SKILL_ROOT.parent.parent
    looks_right = ((candidate / "VERSION").exists()
                   and (candidate / "skills" / "iranti" / "SKILL.md").exists())
    return candidate if looks_right else None


REPO_ROOT = _repo_root()
# Packaging files, which exist only in a clone. The offline consistency check
# reads them; an installed copy has neither, and says so rather than guessing.
PLUGIN_JSON = (REPO_ROOT / ".claude-plugin" / "plugin.json") if REPO_ROOT else None
CHANGELOG = (REPO_ROOT / "CHANGELOG.md") if REPO_ROOT else None

# Hard-coded on purpose: see rule 3 in the module docstring.
RELEASES_URL = "https://api.github.com/repos/akinsanmi60/iranti/releases/latest"
RELEASES_PAGE = "https://github.com/akinsanmi60/iranti/releases"

# A fixed, generic client name. Never the user's name, handle or email.
USER_AGENT = "iranti-version-check"

CACHE_TTL = 24 * 60 * 60  # seconds
TIMEOUT = 5  # seconds

SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:[-+].*)?$")


# ------------------------------------------------------------------ reading


def read_local():
    """The version this copy believes it is, or None."""
    if not VERSION_FILE.exists():
        return None
    text = VERSION_FILE.read_text(encoding="utf-8").strip()
    return text or None


def parse(version):
    """('1.2.3' | 'v1.2.3') -> (1, 2, 3), or None if it is not semver.

    Anything unparseable is treated as unknown rather than as zero. A copy
    whose VERSION says "dev" should not be reported as behind 1.0.0; it
    should be reported as not comparable.
    """
    if not version:
        return None
    m = SEMVER.match(version.strip().lstrip("vV"))
    if not m:
        return None
    return tuple(int(p) for p in m.groups())


def plugin_version():
    if PLUGIN_JSON is None or not PLUGIN_JSON.exists():
        return None
    try:
        return json.loads(PLUGIN_JSON.read_text(encoding="utf-8")).get("version")
    except ValueError:
        return None


def changelog_version():
    """The newest released heading in CHANGELOG.md, skipping [Unreleased]."""
    if CHANGELOG is None or not CHANGELOG.exists():
        return None
    for line in CHANGELOG.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^## \[([^\]]+)\]", line)
        if m and m.group(1).lower() != "unreleased":
            return m.group(1)
    return None


# ------------------------------------------------------------------- cache


def cache_path():
    override = os.environ.get("IRANTI_CACHE")
    if override:
        return pathlib.Path(override)
    return pathlib.Path.home() / ".iranti" / "version-check.json"


def cache_read():
    path = cache_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    checked = data.get("checked_at")
    if not isinstance(checked, (int, float)):
        return None
    if time.time() - checked > CACHE_TTL:
        return None
    latest = data.get("latest")
    return latest if isinstance(latest, str) else None


def cache_write(latest):
    path = cache_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"checked_at": int(time.time()), "latest": latest}),
            encoding="utf-8",
        )
    except OSError:
        pass  # A cache we cannot write is a slower check, never a failed one.


# ----------------------------------------------------------------- network


def fetch_latest():
    """The latest release tag from GitHub, or None if anything at all goes wrong.

    Every failure path returns None. This runs during a hunt; it is not
    allowed to raise.
    """
    try:
        from urllib.request import Request, urlopen

        req = Request(
            RELEASES_URL,
            headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"},
        )
        with urlopen(req, timeout=TIMEOUT) as resp:  # noqa: S310 - fixed https URL
            if getattr(resp, "status", 200) != 200:
                return None
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception:  # noqa: BLE001 - deliberate: no failure may escape
        return None
    tag = payload.get("tag_name") if isinstance(payload, dict) else None
    return tag if isinstance(tag, str) and tag.strip() else None


# ------------------------------------------------------------------ verdict


def compare(local, latest):
    """-> one of: current, behind, ahead, unknown."""
    lv, rv = parse(local), parse(latest)
    if lv is None or rv is None:
        return "unknown"
    if lv < rv:
        return "behind"
    if lv > rv:
        return "ahead"
    return "current"


def local_consistency(local):
    """Mismatches between VERSION and the other places the version is written.

    This half needs no network and catches the likelier bug: a release tagged
    and published with a manifest nobody bumped.
    """
    problems = []
    pv, cv = plugin_version(), changelog_version()
    if pv and local and pv != local:
        problems.append(".claude-plugin/plugin.json says %s, VERSION says %s" % (pv, local))
    if cv and local and cv != local:
        problems.append("CHANGELOG's newest release is %s, VERSION says %s" % (cv, local))
    return problems


# --------------------------------------------------------------------- main


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check whether this copy of Iranti is current.")
    ap.add_argument("--offline", action="store_true",
                    help="skip the network; report local consistency only")
    ap.add_argument("--force", action="store_true", help="ignore the cache")
    ap.add_argument("--json", action="store_true", dest="as_json",
                    help="machine-readable, for a wrapper that wants the verdict")
    args = ap.parse_args(argv)

    local = read_local()
    problems = local_consistency(local)

    latest, source = None, "skipped"
    if not args.offline:
        if not args.force:
            latest = cache_read()
            source = "cache" if latest else "skipped"
        if latest is None:
            # fetch_latest already swallows everything. Guarded again here so
            # that rule 1 survives a later change to it: a version check may
            # never be the reason a hunt stops.
            try:
                latest = fetch_latest()
            except Exception:  # noqa: BLE001 - deliberate, see above
                latest = None
            source = "network" if latest else "unavailable"
            if latest:
                cache_write(latest)

    state = compare(local, latest) if latest else "unknown"

    if args.as_json:
        print(json.dumps({"local": local, "latest": latest, "state": state,
                          "source": source, "problems": problems}, indent=2))
        return 0

    # Quiet when there is nothing to say. This runs at the start of a hunt and
    # the hunt's own output is what the reader came for.
    if local is None:
        print("note: no VERSION file; cannot tell which copy of Iranti this is")
    for problem in problems:
        print("note: version mismatch — %s" % problem)

    if state == "behind":
        print("Iranti %s is installed; %s is the latest release." % (local, latest))
        print("  The precedent libraries change between releases — a target check")
        print("  written against an older dependency keeps being asked.")
        print("  %s" % RELEASES_PAGE)
    elif state == "ahead":
        print("note: this copy (%s) is ahead of the latest release (%s) — "
              "unreleased work, not a stale install." % (local, latest))

    return 0


if __name__ == "__main__":
    sys.exit(main())
