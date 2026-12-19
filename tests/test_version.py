# -*- coding: utf-8 -*-
"""Checks for skills/iranti/tools/check_version.py.

Never touches the network. `fetch_latest` is replaced in every case that
needs a remote answer, because a test that depends on GitHub's API being up
fails for reasons that have nothing to do with the code.

The property worth protecting here is that this tool cannot break a hunt.
Most of what follows is a failure injected on purpose — no network, a 500, a
mangled payload, an unwritable cache, a VERSION nobody can parse — asserting
that the exit code is still 0.

Run from the repo root:  python tests/test_version.py
"""
import io
import json
import os
import pathlib
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "iranti" / "tools"))

import check_version as cv  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

failures = []
checks = 0


def check(label, ok, detail=""):
    global checks
    checks += 1
    if ok:
        print("  pass  %s" % label)
    else:
        print("  FAIL  %s%s" % (label, " — %s" % detail if detail else ""))
        failures.append(label)


def section(title):
    print("\n%s" % title)
    print("-" * 60)


def run(argv, latest="__keep__", cache=None):
    """Run main() with stdout captured and fetch_latest stubbed."""
    original_fetch = cv.fetch_latest
    original_cache = os.environ.get("IRANTI_CACHE")
    if latest != "__keep__":
        cv.fetch_latest = lambda: latest
    if cache is not None:
        os.environ["IRANTI_CACHE"] = str(cache)
    buf = io.StringIO()
    original_stdout = sys.stdout
    sys.stdout = buf
    try:
        code = cv.main(argv)
    finally:
        sys.stdout = original_stdout
        cv.fetch_latest = original_fetch
        if original_cache is None:
            os.environ.pop("IRANTI_CACHE", None)
        else:
            os.environ["IRANTI_CACHE"] = original_cache
    return code, buf.getvalue()


# ------------------------------------------------------------- version parsing
section("Parsing a version")

check("plain semver parses", cv.parse("1.2.3") == (1, 2, 3))
check("a v prefix is accepted", cv.parse("v1.2.3") == (1, 2, 3))
check("a pre-release suffix parses", cv.parse("1.2.3-rc1") == (1, 2, 3))
check("surrounding space is ignored", cv.parse("  1.2.3  ") == (1, 2, 3))
check("a two-part version is not semver", cv.parse("1.2") is None)
check("a word is not a version", cv.parse("dev") is None)
check("empty is not a version", cv.parse("") is None)
check("None is not a version", cv.parse(None) is None)

# An unparseable local version must not read as 0.0.0, which would report a
# development copy as catastrophically behind.
check("unparseable local is unknown, not behind",
      cv.compare("dev", "v1.0.0") == "unknown")

# ------------------------------------------------------------------ comparison
section("Comparing")

check("older local is behind", cv.compare("1.0.0", "v1.1.0") == "behind")
check("same is current", cv.compare("1.0.0", "v1.0.0") == "current")
check("newer local is ahead", cv.compare("1.1.0", "v1.0.0") == "ahead")
check("minor beats patch", cv.compare("1.0.9", "v1.1.0") == "behind")
check("major beats minor", cv.compare("1.9.9", "v2.0.0") == "behind")
check("no latest is unknown", cv.compare("1.0.0", None) == "unknown")

# ------------------------------------------------------------------- the repo
section("The repository it asks about")

check("the releases URL is hard-coded to this repo",
      cv.RELEASES_URL == "https://api.github.com/repos/akinsanmi60/iranti/releases/latest")
redirected = None
try:
    run(["--repo", "https://example.invalid/x"], latest="v1.0.0")
except SystemExit as exc:
    redirected = exc.code
check("no argument can redirect it", redirected == 2,
      "argparse should refuse an unknown option; got %r" % (redirected,))
check("the User-Agent is a fixed generic string",
      cv.USER_AGENT == "iranti-version-check")
check("the User-Agent carries no address or handle",
      "@" not in cv.USER_AGENT and "." not in cv.USER_AGENT)

# --------------------------------------------------------------- this repo now
section("This checkout")

local = cv.read_local()
check("VERSION exists and is non-empty", bool(local), "tools expect a VERSION file")
check("VERSION is semver", cv.parse(local) is not None, "got %r" % local)
check("VERSION matches plugin.json", cv.plugin_version() == local,
      "plugin.json=%r VERSION=%r" % (cv.plugin_version(), local))
check("VERSION matches the newest CHANGELOG release", cv.changelog_version() == local,
      "CHANGELOG=%r VERSION=%r" % (cv.changelog_version(), local))
check("local consistency reports no problem", cv.local_consistency(local) == [])
check("[Unreleased] is not read as the current release",
      (cv.changelog_version() or "").lower() != "unreleased")

# ------------------------------------------------------------------- behaviour
section("What it prints")

tmp = pathlib.Path(tempfile.mkdtemp(prefix="iranti-vc-"))

code, out = run(["--force"], latest="v1.0.0", cache=tmp / "a.json")
check("current says nothing", out.strip() == "", "printed %r" % out)
check("current exits 0", code == 0)

code, out = run(["--force"], latest="v9.9.9", cache=tmp / "b.json")
check("behind names both versions", "1.0.0" in out and "9.9.9" in out)
check("behind points at the releases page", cv.RELEASES_PAGE in out)
check("behind still exits 0", code == 0, "a version check may never fail a hunt")

code, out = run(["--force"], latest="v0.0.1", cache=tmp / "c.json")
check("ahead is reported as unreleased work, not a stale install",
      "ahead" in out and "unreleased" in out)
check("ahead exits 0", code == 0)

# ------------------------------------------------------- failure never escapes
section("Failure never escapes")

code, out = run(["--force"], latest=None, cache=tmp / "d.json")
check("no network says nothing", out.strip() == "", "printed %r" % out)
check("no network exits 0", code == 0)


def boom():
    raise RuntimeError("the network is on fire")


original = cv.fetch_latest
cv.fetch_latest = boom
try:
    code, out = run(["--force"], cache=tmp / "e.json")
    exploded = False
except Exception:
    code, out, exploded = None, "", True
finally:
    cv.fetch_latest = original
check("a raising fetch is swallowed by main", not exploded,
      "rule 1: a version check may never be the reason a hunt stops")
check("a raising fetch still exits 0", code == 0)
check("a raising fetch prints nothing", out.strip() == "", "printed %r" % out)

# The real fetch_latest is the one that must never raise. Point it at a URL
# that cannot resolve and confirm it returns None rather than exploding.
original_url = cv.RELEASES_URL
cv.RELEASES_URL = "https://this-host-does-not-exist.invalid/releases/latest"
try:
    result = "raised"
    try:
        result = cv.fetch_latest()
    except Exception:
        pass
finally:
    cv.RELEASES_URL = original_url
check("fetch_latest returns None on a dead host", result is None,
      "got %r" % (result,))

code, out = run(["--offline"], cache=tmp / "f.json")
check("--offline exits 0", code == 0)
check("--offline says nothing when consistent", out.strip() == "")

code, out = run(["--offline", "--json"], cache=tmp / "g.json")
payload = json.loads(out)
check("--json reports the skipped source", payload["source"] == "skipped")
check("--json reports state unknown with no latest", payload["state"] == "unknown")
check("--json carries the local version", payload["local"] == local)

# An unwritable cache path must not stop the check.
code, out = run(["--force"], latest="v9.9.9", cache=tmp / "no" / "such" / "dir" / "x.json")
check("a cache in a missing directory is created, not fatal", code == 0)

bad = tmp / "corrupt.json"
bad.write_text("{not json", encoding="utf-8")
code, out = run(["--force"], latest="v1.0.0", cache=bad)
check("a corrupt cache is ignored, not fatal", code == 0)

# ----------------------------------------------------------------- the cache
section("The cache")

fresh = tmp / "fresh.json"
fresh.write_text(json.dumps({"checked_at": int(time.time()), "latest": "v5.0.0"}),
                 encoding="utf-8")
os.environ["IRANTI_CACHE"] = str(fresh)
try:
    check("a fresh cache is used", cv.cache_read() == "v5.0.0")

    stale = tmp / "stale.json"
    stale.write_text(json.dumps({"checked_at": int(time.time()) - cv.CACHE_TTL - 60,
                                 "latest": "v5.0.0"}), encoding="utf-8")
    os.environ["IRANTI_CACHE"] = str(stale)
    check("a stale cache is ignored", cv.cache_read() is None)

    shaped = tmp / "shaped.json"
    shaped.write_text(json.dumps({"latest": "v5.0.0"}), encoding="utf-8")
    os.environ["IRANTI_CACHE"] = str(shaped)
    check("a cache with no timestamp is ignored", cv.cache_read() is None)

    listy = tmp / "listy.json"
    listy.write_text(json.dumps(["v5.0.0"]), encoding="utf-8")
    os.environ["IRANTI_CACHE"] = str(listy)
    check("a cache that is not an object is ignored", cv.cache_read() is None)
finally:
    os.environ.pop("IRANTI_CACHE", None)

# The cache must carry nothing about a target: two keys, both harmless.
written = tmp / "written.json"
os.environ["IRANTI_CACHE"] = str(written)
try:
    cv.cache_write("v1.2.3")
    body = json.loads(written.read_text(encoding="utf-8"))
finally:
    os.environ.pop("IRANTI_CACHE", None)
check("the cache holds exactly a timestamp and a version",
      sorted(body) == ["checked_at", "latest"], "got %r" % sorted(body))

# ---------------------------------------------------------------------- done
print("\n" + "=" * 60)
if failures:
    print("FAILED  %d of %d checks" % (len(failures), checks))
    for f in failures:
        print("  - %s" % f)
    sys.exit(1)
print("PASSED  all %d checks" % checks)
