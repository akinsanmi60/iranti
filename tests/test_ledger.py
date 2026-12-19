# -*- coding: utf-8 -*-
"""Tests for skills/iranti/tools/ledger.py.

The ledger is the one piece of Iranti that tells a later run it may skip work.
Everything else in the repo is text a person can check by reading it; this
decides, mechanically, which of 142 verdicts a re-hunt does not have to
re-derive. A bug here does not look like a bug — it looks like a clean sweep
that quietly carried a "ruled out" written about code that has since changed.

So the cases below are mostly about what must *not* carry.

    python tests/test_ledger.py
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "iranti", "tools"))

import ledger  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

checks = 0
failures = []


def check(label, ok, detail=""):
    global checks
    checks += 1
    print(("  pass  " if ok else "  FAIL  ") + label
          + (("  — " + detail) if detail and not ok else ""))
    if not ok:
        failures.append(label + ((" — " + detail) if detail else ""))


def section(name):
    print("\n" + name)
    print("-" * len(name))


def git(repo, *args):
    subprocess.check_output(["git", "-C", repo] + list(args),
                            stderr=subprocess.STDOUT)


def make_repo(path):
    """A two-commit repo: Vault.sol untouched, Router.sol changed."""
    os.makedirs(os.path.join(path, "src"))
    git_init = ["git", "init", "-q", path]
    subprocess.check_output(git_init, stderr=subprocess.STDOUT)
    git(path, "config", "user.email", "test@example.invalid")
    git(path, "config", "user.name", "test")
    git(path, "config", "commit.gpgsign", "false")
    write(os.path.join(path, "src", "Vault.sol"), "one\ntwo\n")
    write(os.path.join(path, "src", "Router.sol"), "one\n")
    write(os.path.join(path, "README.md"), "docs\n")
    git(path, "add", "-A")
    git(path, "commit", "-qm", "first")
    old = subprocess.check_output(["git", "-C", path, "rev-parse", "HEAD"]
                                  ).decode().strip()
    write(os.path.join(path, "src", "Router.sol"), "one\ntwo\n")
    git(path, "add", "-A")
    git(path, "commit", "-qm", "second")
    new = subprocess.check_output(["git", "-C", path, "rev-parse", "HEAD"]
                                  ).decode().strip()
    write(os.path.join(path, "README.md"), "docs, revised\n")
    git(path, "add", "-A")
    git(path, "commit", "-qm", "docs only")
    docs_only = subprocess.check_output(["git", "-C", path, "rev-parse", "HEAD"]
                                        ).decode().strip()
    return old, new, docs_only


def write(path, text):
    with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def report(commit, precedents, example=False):
    return {
        "example": example,
        "target": "ExampleVault",
        "repo": "https://github.com/example/example-vault",
        "commit": commit,
        "date": "2026-12-01",
        "chain": "evm",
        "findings": [{"id": "BH-1", "severity": "high",
                      "poc": "test/iranti/test_High_Inflation.t.sol"}],
        "precedents": precedents,
    }


def run(args):
    """Call the tool, capturing stdout."""
    buf = io.StringIO()
    stdout, sys.stdout = sys.stdout, buf
    try:
        ledger.main(args)
    finally:
        sys.stdout = stdout
    return buf.getvalue()


def main():
    tmp = tempfile.mkdtemp(prefix="iranti-ledger-")
    try:
        repo = os.path.join(tmp, "clone")
        old, new, docs_only = make_repo(repo)
        led = os.path.join(tmp, "ledger.tsv")
        rpt = os.path.join(tmp, "report.json")

        rows = [
            {"id": "U-01", "verdict": "ruled out",
             "evidence": "src/Vault.sol:41 disables initialisers"},
            {"id": "U-07", "verdict": "ruled out",
             "evidence": "src/Vault.sol:9 checks the caller"},
            {"id": "P-07", "verdict": "ruled out",
             "note": "src/Router.sol:12 uses safeTransfer"},
            {"id": "W-01", "verdict": "n/a", "note": "No signatures in scope."},
            {"id": "D-12", "verdict": "open", "note": "needs a pinned fork"},
            {"id": "P-09", "verdict": "confirmed", "note": "BH-1."},
            {"id": "U-04", "verdict": "ruled out", "note": "looked fine"},
        ]
        with io.open(rpt, "w", encoding="utf-8") as fh:
            json.dump(report(old, rows), fh)

        # ------------------------------------------------------------ add
        section("add")

        out = run(["--ledger", led, "add", rpt])
        check("appends one row per precedent", "7 rows appended" in out, out)

        body = io.open(led, encoding="utf-8").read().splitlines()
        check("writes the header once", body[0].split("\t") == ledger.COLUMNS)
        check("one line per row plus the header", len(body) == 8,
              "%d lines" % len(body))
        check("every line has the full column count",
              all(len(l.split("\t")) == len(ledger.COLUMNS) for l in body))

        parsed = ledger.read_ledger(led)
        by_id = {r["id"]: r for r in parsed}
        check("reads back what it wrote", len(parsed) == 7, str(len(parsed)))
        check("pulls file and line out of the evidence field",
              by_id["U-01"]["file"] == "src/Vault.sol"
              and by_id["U-01"]["line"] == "41",
              str(by_id["U-01"]))
        check("falls back to the note when there is no evidence field",
              by_id["P-07"]["file"] == "src/Router.sol", str(by_id["P-07"]))
        check("records the proof path against a confirmed precedent",
              by_id["P-09"]["ref"].endswith("test_High_Inflation.t.sol"),
              str(by_id["P-09"]))
        check("leaves file empty when nothing was cited",
              by_id["U-04"]["file"] == "", str(by_id["U-04"]))

        # append again: append-only, newest wins
        rows2 = [{"id": "U-01", "verdict": "open", "note": "re-opened"}]
        rpt2 = os.path.join(tmp, "report2.json")
        with io.open(rpt2, "w", encoding="utf-8") as fh:
            json.dump(report(new, rows2), fh)
        run(["--ledger", led, "add", rpt2])
        parsed = ledger.read_ledger(led)
        check("appending never rewrites an earlier row",
              len(parsed) == 8 and parsed[0]["verdict"] == "ruled out",
              str(len(parsed)))
        latest = ledger.latest_by_id(parsed,
                                     "https://github.com/example/example-vault")
        check("the newest row for an id wins",
              latest["U-01"]["verdict"] == "open",
              latest["U-01"]["verdict"])

        # ------------------------------------------------- refusals on add
        section("add refuses bad input")

        bad = os.path.join(tmp, "example.json")
        with io.open(bad, "w", encoding="utf-8") as fh:
            json.dump(report(old, rows, example=True), fh)
        try:
            run(["--ledger", led, "add", bad])
            check("refuses a report still flagged as the example", False,
                  "it was accepted")
        except SystemExit as exc:
            check("refuses a report still flagged as the example",
                  "example" in str(exc), str(exc))

        unknown = os.path.join(tmp, "unknown.json")
        with io.open(unknown, "w", encoding="utf-8") as fh:
            json.dump(report(old, [
                {"id": "W-02", "verdict": "probably fine"},
                {"id": "W-03", "verdict": "ruled out",
                 "evidence": "src/Vault.sol:9 checks it"},
            ]), fh)
        led2 = os.path.join(tmp, "ledger2.tsv")
        out = run(["--ledger", led2, "add", unknown])
        kept = [r["id"] for r in ledger.read_ledger(led2)]
        check("drops a verdict outside the four and says so",
              kept == ["W-03"] and "skipped 1" in out, out)

        tabbed = os.path.join(tmp, "tabbed.json")
        with io.open(tabbed, "w", encoding="utf-8") as fh:
            json.dump(report(old, [
                {"id": "W-05", "verdict": "ruled out",
                 "evidence": "src/Vault.sol:3 ok",
                 "note": "a note\twith a tab\nand a newline"},
            ]), fh)
        led3 = os.path.join(tmp, "ledger3.tsv")
        run(["--ledger", led3, "add", tabbed])
        check("a tab or newline in a note cannot break the format",
              len(io.open(led3, encoding="utf-8").read().splitlines()) == 2
              and len(ledger.read_ledger(led3)) == 1)

        # ---------------------------------------------------------- prior
        section("prior")

        out = run(["--ledger", led, "prior", "--repo", repo,
                   "--to-commit", new])
        bucket, buckets = None, {}
        for line in out.splitlines():
            if line.startswith("## "):
                bucket = line[3:].split(" (")[0]
                buckets[bucket] = []
            elif bucket and "\t" in line:
                buckets[bucket].append(line.split("\t")[0])

        check("a ruled out on an untouched file carries",
              buckets.get("Carried") == ["U-07"], str(buckets))
        check("a ruled out on a changed file expires",
              "P-07" in buckets.get("Expired", []), str(buckets))
        check("a ruled out with no citation expires",
              "U-04" in buckets.get("Expired", []), str(buckets))
        check("a confirmed finding is never carried, only re-proved",
              "P-09" in buckets.get("Re-ask", []), str(buckets))
        check("an open lead is never carried",
              "U-01" in buckets.get("Re-ask", []), str(buckets))
        check("an n/a is never carried off a diff",
              "W-01" in buckets.get("Re-ask", []), str(buckets))
        check("the proof path is quoted back for a confirmed row",
              "test_High_Inflation.t.sol" in out)
        check("it says how many of 142 have no prior at all",
              "Never recorded" in out and "142" in out)
        listed = [pid for b in ("Carried", "Expired", "Re-ask")
                  for pid in buckets.get(b, [])]
        check("every prior lands in exactly one bucket",
              sorted(listed) == sorted(set(listed))
              and len(listed) == 7, str(buckets))

        # docs-only range: nothing a verdict could be about moved
        out = run(["--ledger", led, "prior", "--repo", repo,
                   "--to-commit", docs_only, "--target",
                   "https://github.com/example/example-vault"])
        check("a range that changed no source still re-proves a confirmed one",
              "P-09" in out.split("## Re-ask")[1], out)

        led4 = os.path.join(tmp, "ledger4.tsv")
        with io.open(rpt, "w", encoding="utf-8") as fh:
            json.dump(report(new, [
                {"id": "U-01", "verdict": "ruled out",
                 "evidence": "src/Vault.sol:41 disables initialisers"},
                {"id": "W-01", "verdict": "n/a", "note": "no signatures"},
            ]), fh)
        run(["--ledger", led4, "add", rpt])
        out = run(["--ledger", led4, "prior", "--repo", repo,
                   "--to-commit", docs_only])
        carried = out.split("## Carried")[1].split("##")[0]
        check("with no source changed, an n/a carries too",
              "W-01" in carried and "U-01" in carried, out)

        # ---------------------------------------------------------- stats
        section("stats")

        out = run(["--ledger", led, "stats"])
        check("counts a confirmed precedent", "P-09\t1\t1" in out, out)
        check("says plainly that it is not a verdict",
              "never closes a precedent" in out, out)
        out_all = run(["--ledger", led, "stats", "--all"])
        check("--all includes precedents that never confirmed",
              "W-01" in out_all and "W-01" not in out, out_all)

        # -------------------------------------------------- bad ledger file
        section("a damaged ledger is refused, not guessed at")

        broken = os.path.join(tmp, "broken.tsv")
        write(broken, "date\ttarget\n2026-12-01\tx\n")
        try:
            ledger.read_ledger(broken)
            check("a wrong header is refused", False, "it was accepted")
        except SystemExit as exc:
            check("a wrong header is refused", "header" in str(exc), str(exc))

        short = os.path.join(tmp, "short.tsv")
        write(short, "\t".join(ledger.COLUMNS) + "\n2026-12-01\tx\n")
        try:
            ledger.read_ledger(short)
            check("a truncated row is refused", False, "it was accepted")
        except SystemExit as exc:
            check("a truncated row is refused", "columns" in str(exc),
                  str(exc))

        check("a missing ledger reads as empty rather than failing",
              ledger.read_ledger(os.path.join(tmp, "nope.tsv")) == [])

    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("\n" + "=" * 60)
    if failures:
        print("FAILED  %d of %d checks" % (len(failures), checks))
        for f in failures:
            print("  - " + f)
        return 1
    print("PASSED  all %d checks" % checks)
    return 0


if __name__ == "__main__":
    sys.exit(main())
