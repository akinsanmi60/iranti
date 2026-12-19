# -*- coding: utf-8 -*-
"""The hunt ledger: what earlier runs decided, and which of it still holds.

A second hunt on the same target re-derives 142 verdicts that a first hunt
already settled, and most of them have not changed. The ledger is the record
that makes the second run cheaper without making it dishonest.

Dishonest is the easy failure here. A verdict carried forward from an older
commit is a "ruled out" written about code that may no longer exist, and it
reads exactly like one that was checked today. So carry-forward is gated on
git rather than on judgement: a prior verdict survives only if the file it
cited was not touched between the two commits. Any change to that file, or a
file that is gone, expires the row and sends the precedent back into the sweep.
A verdict that cited no file never carries at all.

Three subcommands:

Paths here are relative to the skill's own directory, the folder holding
SKILL.md — this script ships inside it, so it is installed by every route.

    python tools/ledger.py add <report.json> [--ledger PATH]
        Append one run's precedent verdicts. Append-only: a changed verdict is
        a new row with a later date, and the newest row for a target+id wins.

    python tools/ledger.py prior --repo <clone> --to-commit <sha> \
                                 [--target URL] [--ledger PATH]
        Print the priors for a re-hunt: which rows survive the diff from the
        commit each was written about, which expired and why. This is what
        goes into the lane briefs in step 3.

    python tools/ledger.py stats [--ledger PATH]
        Across every target in the ledger: how often each precedent became a
        confirmed finding. Ranking input for the attack queue, never a verdict.

The ledger holds undisclosed findings by location, so it lives at the hunts
root, outside every clone, and is never committed or published. It carries no
PoC code, no credentials and no personal details — see references/ledger.md.
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys
from collections import OrderedDict, defaultdict

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

COLUMNS = ["date", "target", "commit", "chain", "id", "verdict", "file", "line",
           "ref", "note"]

# The four report verdicts. The ledger stores no others: a precedent that a
# later run finds patched is recorded as "ruled out" with the reason, which is
# what it now is, rather than inventing a fifth word for it.
VERDICTS = ("confirmed", "ruled out", "open", "n/a")

# Extensions a finding can live in, across the four supported chain families
# plus the config that decides how they build.
SOURCE_EXT = ("sol", "vy", "rs", "fc", "tact", "func", "ts", "js", "json",
              "toml")

# "src/Vault.sol:88-104" or "src/Vault.sol:88" -> ("src/Vault.sol", "88")
LOCATION = re.compile(r"([\w./\\-]+\.(?:%s))(?::(\d+))?" % "|".join(SOURCE_EXT))


def clean(value):
    """One TSV cell: no tabs, no newlines, no leading or trailing space."""
    return re.sub(r"\s+", " ", str(value or "")).strip()


def parse_location(text):
    """Pull a file and line out of free text, or return ('', '').

    The sweep's own schema carries `evidence` as `file:line`, but a report
    written by hand puts the same thing in `note`. Reading both means the
    ledger works on reports that predate the field.
    """
    m = LOCATION.search(text or "")
    if not m:
        return "", ""
    return m.group(1).replace("\\", "/"), m.group(2) or ""


def read_ledger(path):
    """Every row, oldest first. A missing ledger is an empty one, not an error."""
    if not os.path.exists(path):
        return []
    rows = []
    with io.open(path, encoding="utf-8") as fh:
        header = fh.readline().rstrip("\n").split("\t")
        if header != COLUMNS:
            raise SystemExit(
                "ledger header does not match this version of ledger.py\n"
                "  expected: %s\n  found:    %s" % (COLUMNS, header))
        for n, line in enumerate(fh, start=2):
            line = line.rstrip("\n")
            if not line.strip():
                continue
            cells = line.split("\t")
            if len(cells) != len(COLUMNS):
                raise SystemExit("ledger line %d has %d columns, expected %d"
                                 % (n, len(cells), len(COLUMNS)))
            rows.append(dict(zip(COLUMNS, cells)))
    return rows


def append_rows(path, rows):
    """Append, writing the header first if the file is new. Never rewrites."""
    new = not os.path.exists(path)
    parent = os.path.dirname(os.path.abspath(path))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent)
    with io.open(path, "a", encoding="utf-8", newline="\n") as fh:
        if new:
            fh.write("\t".join(COLUMNS) + "\n")
        for row in rows:
            fh.write("\t".join(clean(row.get(c, "")) for c in COLUMNS) + "\n")


def latest_by_id(rows, target):
    """The newest row per precedent id for one target, in ledger order.

    Append-only means a target+id can appear many times. Later rows win, which
    is just "the last run's answer", and the ordering is the file's own: rows
    are appended in run order, so the last occurrence is the newest.
    """
    out = OrderedDict()
    for row in rows:
        if row["target"] == target:
            out[row["id"]] = row
    return out


# ------------------------------------------------------------------- add

def cmd_add(args):
    with io.open(args.report, encoding="utf-8") as fh:
        report = json.load(fh)

    if report.get("example") is True:
        raise SystemExit("refusing to record the example report: "
                         'report.json still has "example": true')

    target = clean(report.get("repo") or report.get("target"))
    if not target:
        raise SystemExit("report has neither repo nor target; nothing to key on")

    date = clean(report.get("date"))
    commit = clean(report.get("commit"))
    chain = clean(report.get("chain"))

    # Where each confirmed precedent's proof lives, so a re-hunt can re-run it
    # rather than take the old verdict on trust.
    poc_by_finding = {}
    for finding in report.get("findings") or []:
        fid = clean(finding.get("id"))
        if fid:
            poc_by_finding[fid] = clean(finding.get("poc")) or clean(
                finding.get("location"))

    rows, skipped = [], []
    for entry in report.get("precedents") or []:
        pid = clean(entry.get("id"))
        verdict = clean(entry.get("verdict"))
        if not pid:
            continue
        if verdict not in VERDICTS:
            skipped.append("%s (verdict %r)" % (pid, verdict))
            continue
        note = clean(entry.get("note"))
        evidence = clean(entry.get("evidence"))
        path, line = parse_location(evidence or note)
        ref = ""
        for fid, poc in poc_by_finding.items():
            if fid and re.search(r"\b%s\b" % re.escape(fid), note):
                ref = poc
                break
        rows.append({"date": date, "target": target, "commit": commit,
                     "chain": chain, "id": pid, "verdict": verdict,
                     "file": path, "line": line, "ref": ref, "note": note})

    if not rows:
        raise SystemExit("no usable precedent rows in %s" % args.report)

    append_rows(args.ledger, rows)
    print("%d rows appended to %s" % (len(rows), args.ledger))
    print("  target %s at %s" % (target, commit or "(no commit recorded)"))
    counts = defaultdict(int)
    for row in rows:
        counts[row["verdict"]] += 1
    print("  " + " · ".join("%s %d" % (v, counts[v]) for v in VERDICTS
                            if counts[v]))
    if skipped:
        print("  skipped %d row(s) with an unknown verdict: %s"
              % (len(skipped), ", ".join(skipped[:5])))
    cited = sum(1 for r in rows if r["file"])
    print("  %d of %d rows cite a file, so %d can ever carry forward"
          % (cited, len(rows), cited))


# ----------------------------------------------------------------- prior

def changed_files(repo, old, new):
    """Files git says differ between two commits, as forward-slash paths.

    --no-ext-diff and an empty pager keep an external differ or pager out of
    this, since the working directory is a clone of someone else's repository.
    """
    cmd = ["git", "-C", repo, "--no-pager", "diff", "--no-ext-diff",
           "--name-only", "%s..%s" % (old, new)]
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT)
    except (subprocess.CalledProcessError, OSError) as exc:
        detail = getattr(exc, "output", b"")
        if isinstance(detail, bytes):
            detail = detail.decode("utf-8", "replace")
        raise SystemExit("git diff %s..%s failed in %s\n%s"
                         % (old, new, repo, detail.strip()))
    return {p.strip().replace("\\", "/")
            for p in out.decode("utf-8", "replace").splitlines() if p.strip()}


def cmd_prior(args):
    rows = read_ledger(args.ledger)
    if not rows:
        print("no ledger at %s — nothing to carry forward" % args.ledger)
        return

    target = clean(args.target)
    if not target:
        targets = [r["target"] for r in rows]
        target = targets[-1]
        print("# no --target given; using the most recent one in the ledger")
    previous = latest_by_id(rows, target)
    if not previous:
        print("no earlier run recorded for %s" % target)
        return

    # Each row is diffed from the commit it was written about, not from one
    # baseline for the whole target. A target hunted at A and again at B has
    # rows of both ages, and judging a row written at A against B..C would
    # carry it over every change A..B made.
    source_changed = {}

    def changed_since(base):
        if base not in source_changed:
            touched = changed_files(args.repo, base, args.to_commit)
            source_changed[base] = {
                p for p in touched
                if p.rsplit(".", 1)[-1].lower() in SOURCE_EXT}
        return source_changed[base]

    carried, expired, reask = [], [], []
    for pid, row in previous.items():
        verdict = row["verdict"]
        base = row["commit"]
        touched_source = changed_since(base) if base else None
        if verdict == "confirmed":
            # Never a shortcut. The test exists; running it is cheap, and if it
            # now fails that is the useful news, not a saved step.
            reask.append((pid, row, "re-run the proof at %s"
                          % (row["ref"] or "the recorded test")))
        elif verdict == "open":
            # Unfinished work does not become a standing state. It goes back in
            # with last time's note attached, as context rather than a verdict.
            reask.append((pid, row, "still open last run: %s"
                          % (row["note"] or "no note recorded")))
        elif touched_source is None:
            expired.append((pid, row, "recorded against no commit, so no diff "
                                      "can be taken"))
        elif not touched_source:
            # A range that changed no source at all — the same commit, or a
            # docs-only bump. Nothing a verdict could have been about moved.
            carried.append((pid, row, "no source changed since %s"
                            % base[:12]))
        elif verdict == "n/a":
            # An n/a is a claim about the whole target ("there is no signature
            # verification here"), not about a line, so a diff cannot confirm
            # it still holds. Re-asking one is cheap: it is a presence check.
            reask.append((pid, row, "n/a is a claim about the whole target: %s"
                          % (row["note"] or "re-check the feature is absent")))
        elif not row["file"]:
            expired.append((pid, row, "ruled out with no citation, which the "
                                      "sweep schema does not allow"))
        elif row["file"] in touched_source:
            expired.append((pid, row, "%s changed since %s"
                            % (row["file"], base[:12])))
        else:
            carried.append((pid, row, "%s unchanged since %s"
                            % (row["file"], base[:12])))

    print("# priors for %s" % target)
    print("# to %s · baselines: %s" % (
        args.to_commit[:12],
        ", ".join("%s (%d source file(s) changed)" % (b[:12], len(v))
                  for b, v in source_changed.items()) or "none"))
    print("#")
    print("# carried %d · expired %d · re-ask %d · total %d"
          % (len(carried), len(expired), len(reask), len(previous)))
    print("")

    def dump(title, items, explain):
        print("## %s (%d)" % (title, len(items)))
        print(explain)
        print("")
        for pid, row, why in items:
            print("%s\t%s\t%s" % (pid, row["verdict"], why))
        print("")

    dump("Carried", carried,
         "Decided by an earlier run, on a file this commit did not touch. "
         "State them in the lane brief as priors. A lane that disagrees says "
         "so and re-derives; it does not silently keep them.")
    dump("Expired", expired,
         "Back into the sweep. These are not 'probably still fine'.")
    dump("Re-ask", reask,
         "Never carried on a diff: a confirmed finding is re-proved by running "
         "its test, an open lead is asked again, and an n/a is a claim about "
         "the whole target rather than about a line.")

    missing = 142 - len(previous)
    if missing > 0:
        print("## Never recorded (%d)" % missing)
        print("The earlier run logged %d of 142 ids. The rest have no prior "
              "and are swept normally." % len(previous))


# ----------------------------------------------------------------- stats

def cmd_stats(args):
    rows = read_ledger(args.ledger)
    if not rows:
        print("no ledger at %s" % args.ledger)
        return

    targets = []
    for row in rows:
        if row["target"] not in targets:
            targets.append(row["target"])

    asked, hit = defaultdict(set), defaultdict(set)
    for row in rows:
        asked[row["id"]].add(row["target"])
        if row["verdict"] == "confirmed":
            hit[row["id"]].add(row["target"])

    print("# across %d target(s), %d row(s)" % (len(targets), len(rows)))
    print("#")
    print("# This orders the attack queue. It is not a verdict and it never "
          "closes a precedent:")
    print("# a precedent that has never paid on another codebase says nothing "
          "about this one.")
    print("")
    print("id\tconfirmed_on\tasked_on\trate")
    scored = sorted(asked, key=lambda i: (-len(hit[i]), -len(asked[i]), i))
    for pid in scored:
        if not hit[pid] and not args.all:
            continue
        print("%s\t%d\t%d\t%.2f"
              % (pid, len(hit[pid]), len(asked[pid]),
                 len(hit[pid]) / float(len(asked[pid]))))
    if not any(hit.values()):
        print("(nothing confirmed yet — the ledger has no ranking signal)")


# ------------------------------------------------------------------ main

def default_ledger():
    """Beside the hunts, not inside a clone.

    IRANTI_LEDGER wins if it is set. Otherwise the ledger sits one directory
    above the working directory's hunt folder, which is where <hunts-root>
    lives when step 1's layout was followed.
    """
    env = os.environ.get("IRANTI_LEDGER")
    if env:
        return env
    return os.path.join(os.path.dirname(os.path.abspath(os.getcwd())),
                        "ledger.tsv")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="The Iranti hunt ledger: what earlier runs decided, and "
                    "which of it still holds.")
    parser.add_argument("--ledger", default=None,
                        help="path to ledger.tsv (default: $IRANTI_LEDGER, "
                             "else ../ledger.tsv)")
    sub = parser.add_subparsers(dest="command")

    p_add = sub.add_parser("add", help="append one run's verdicts")
    p_add.add_argument("report", help="path to the run's report.json")
    p_add.set_defaults(func=cmd_add)

    p_prior = sub.add_parser("prior", help="what an earlier run still settles")
    p_prior.add_argument("--repo", required=True, help="path to the clone")
    p_prior.add_argument("--to-commit", required=True,
                         help="the commit being hunted now")
    p_prior.add_argument("--target", default="",
                         help="repo URL as recorded (default: the most recent)")
    p_prior.set_defaults(func=cmd_prior)

    p_stats = sub.add_parser("stats", help="which precedents have ever paid")
    p_stats.add_argument("--all", action="store_true",
                         help="include precedents that have never confirmed")
    p_stats.set_defaults(func=cmd_stats)

    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 1
    if args.ledger is None:
        args.ledger = default_ledger()
    args.func(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
