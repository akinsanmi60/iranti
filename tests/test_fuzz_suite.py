# -*- coding: utf-8 -*-
"""Checks for skills/iranti/tools/fuzz_suite.py.

Never touches the network, and never runs a fuzzer: everything here works on
a temporary directory and a JSON file.

What is worth protecting is the inverse of what `test_version.py` protects.
The version check may never fail a hunt, so those tests assert exit 0 through
every injected failure. This tool exists to **refuse** a suite that could not
have found anything, so most of what follows hands `check` a campaign that is
decorative in one specific way and asserts it says so and exits non-zero. A
`check` that passes everything is the same bug as a fuzz suite that passes
everything.

The scaffold's own emitted Solidity is asserted on too — not compiled, which
would need a toolchain in CI, but read for the four properties that make the
difference between a suite and a decoration: unwritten bodies assert false,
the ghosts are declared in exactly one file, the vacuity guard is not an
invariant, and the handler bounds rather than assumes.

Run from the repo root:  python tests/test_fuzz_suite.py
"""
import copy
import io
import json
import os
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "iranti" / "tools"))

import fuzz_suite as fs  # noqa: E402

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


def run(argv):
    """Run main() with stdout captured."""
    buf = io.StringIO()
    original = sys.stdout
    sys.stdout = buf
    try:
        code = fs.main(argv)
    finally:
        sys.stdout = original
    return code, buf.getvalue()


GOOD = {
    "target": "https://github.com/example/vault",
    "commit": "a1b2c3d4e5f6",
    "chain": "evm",
    "runner": "foundry",
    "suite": "test/iranti/fuzz",
    "campaign": {"seed": "0x5eed", "runs": 1000, "depth": 200,
                 "duration": "4h12m", "callsLanded": 1000, "callsReverted": 200},
    "properties": [
        {"id": "F-01", "name": "property_conservation", "state": "held",
         "calibration": {"mutation": "deleted the debit", "failed": True}},
        {"id": "F-04", "name": "property_limits", "state": "broken",
         "calibration": {"mutation": "capped per call", "failed": True},
         "counterexample": {"calls": 7, "gate": 3,
                            "lead": "two spends either side of the reset"}},
        {"id": "F-06", "name": "property_upgradeAndInit", "state": "notRun",
         "absent": "not upgradeable; no proxy in scope"},
    ],
}


def record(**overrides):
    data = copy.deepcopy(GOOD)
    data.update(overrides)
    return data


def problems(data, **kw):
    return fs.check_record(data, **kw)


def refuses(data, fragment):
    """Does check_record object, and name the thing that is wrong?"""
    found = problems(data)
    return bool(found) and any(fragment in p for p in found), found


tmp = pathlib.Path(tempfile.mkdtemp(prefix="iranti-fuzz-"))

# ------------------------------------------------------------- the catalogue
section("The catalogue")

ids = [s["id"] for s in fs.CATALOGUE]
check("catalogue ids are F-01 upward with no gaps",
      ids == ["F-%02d" % n for n in range(1, len(ids) + 1)], "got %r" % ids)
check("catalogue has no duplicate ids", len(set(ids)) == len(ids))
check("every shape has a property function name",
      all(s.get("fn") for s in fs.CATALOGUE))
check("every function name is a valid Solidity identifier",
      all(s["fn"].replace("_", "a").isalnum() for s in fs.CATALOGUE))
check("function names are unique",
      len({s["fn"] for s in fs.CATALOGUE}) == len(fs.CATALOGUE))
check("every shape names the ghost state it needs",
      all("ghost_" in s.get("ghost", "") for s in fs.CATALOGUE))
check("every shape names a mutation that must break it",
      all(len(s.get("mutation", "")) > 10 for s in fs.CATALOGUE),
      "a shape with no mutation cannot be calibrated, so it cannot be trusted")
check("every shape cites the libraries it came from",
      all(s.get("libraries") for s in fs.CATALOGUE))

# The doc and the generator must not drift: fuzzing.md carries the same table
# for a person to read, and this is the only thing keeping them in step.
fuzzing_md = (ROOT / "skills" / "iranti" / "references" / "fuzzing.md")
check("references/fuzzing.md exists", fuzzing_md.exists())
if fuzzing_md.exists():
    doc = fuzzing_md.read_text(encoding="utf-8")
    missing = [s["id"] for s in fs.CATALOGUE if "`%s`" % s["id"] not in doc]
    check("every catalogue id appears in fuzzing.md", not missing,
          "missing %r" % missing)
    stray = []
    for line in doc.splitlines():
        if line.startswith("| `F-"):
            stray_id = line.split("`")[1]
            if stray_id not in fs.BY_ID:
                stray.append(stray_id)
    check("fuzzing.md documents no shape the tool cannot emit", not stray,
          "stray %r" % stray)
    for word in ("counterexample is a lead", "is not a `ruled out`",
                 "cannot fail proves nothing"):
        check("fuzzing.md states the rule: %s" % word, word in doc)

# ---------------------------------------------------------------- scaffolding
section("What the scaffold writes")

clone = tmp / "clone"
(clone / "src").mkdir(parents=True)
(clone / "test").mkdir(parents=True)
(clone / "test" / "Existing.t.sol").write_text(
    "contract V { function invariant_theirs() public {} }\n", encoding="utf-8")

out = tmp / "suite"
code, log = run(["scaffold", "--clone", str(clone), "--out", str(out)])
check("scaffold exits 0 on a readable clone", code == 0, "exit %r" % code)
emitted = sorted(p.name for p in out.iterdir()) if out.is_dir() else []
check("scaffold writes the three suite files",
      emitted == ["Handler.sol", "Invariants.t.sol", "Properties.sol"],
      "got %r" % emitted)
check("scaffold writes nothing into the clone's own tree",
      sorted(p.name for p in (clone / "test").iterdir()) == ["Existing.t.sol"],
      "the target's source and tests are never touched")

props = (out / "Properties.sol").read_text(encoding="utf-8")
handler = (out / "Handler.sol").read_text(encoding="utf-8")
invariants = (out / "Invariants.t.sol").read_text(encoding="utf-8")

check("every property body asserts false until written",
      props.count("assert(false); // unwritten") == len(fs.CATALOGUE),
      "an unfinished suite must be red, never green")
check("every catalogue shape got a property function",
      all("function property_%s()" % s["fn"] in props for s in fs.CATALOGUE))
check("every property carries the mutation that proves it alive",
      all(s["mutation"] in props for s in fs.CATALOGUE))
check("properties are the assertion dialect, not boolean echidna_*",
      "echidna_" not in props.replace("`echidna_*`", ""),
      "a boolean property ties the file to one runner")

check("the ghosts are declared in the handler and not in the properties",
      "ghost_accounted;" in handler and "ghost_accounted;" not in props,
      "two copies is the bug where a property reads a ghost nothing updates")
check("the properties reach the ghosts through the handler",
      "IrantiHandler internal handler;" in props)
check("the test does not redeclare the handler",
      "IrantiHandler internal handler;" not in invariants,
      "it is inherited from IrantiProperties")

check("the vacuity guard is afterInvariant, not an invariant",
      "function afterInvariant()" in invariants
      and "invariant_callsLanded" not in invariants,
      "an invariant asserting calls landed fails on a reverting first call")
check("the guard asserts that calls landed",
      "no handler call reached the target" in invariants)
check("the guard asserts the revert rate",
      "over half of all calls reverted" in invariants)
check("the suite targets the handler and nothing else",
      "targetContract(address(handler))" in invariants)

check("the handler bounds its inputs", "bound(" in handler)
check("the handler never calls vm.assume", "vm.assume(" not in handler,
      "a rejected assume throws the whole run away")
check("the handler says why it bounds instead of assuming",
      "never vm.assume" in handler,
      "the next person to edit it needs the reason, not just the shape")
check("the handler counts what landed and what reverted",
      "callsLanded" in handler and "callsReverted" in handler)
check("the handler uses a bounded actor set", "address[4] internal actors" in handler)
check("the handler can move the clock", "vm.warp" in handler,
      "a period cap is a function of time; without warp F-04 is unreachable")
check("the unwritten handler reverts", "iranti: handler not written" in handler)

# Selecting a subset emits that subset and nothing else.
subset = tmp / "subset"
code, _ = run(["scaffold", "--clone", str(clone), "--out", str(subset),
               "--property", "F-01", "--property", "F-04"])
sub_props = (subset / "Properties.sol").read_text(encoding="utf-8")
check("--property emits only the shapes asked for",
      code == 0 and "property_conservation" in sub_props
      and "property_solvency" not in sub_props)
check("a subset's invariant entries match its properties",
      (subset / "Invariants.t.sol").read_text(encoding="utf-8").count(
          "function invariant_") == 2)

code, log = run(["scaffold", "--clone", str(clone), "--out", str(subset),
                 "--property", "F-99"])
check("an id outside the catalogue is refused", code == 2 and "F-99" in log)

code, log = run(["scaffold", "--clone", str(clone), "--out", str(subset)])
check("scaffold refuses to overwrite without --force",
      code == 2 and "--force" in log,
      "a written suite holds a hunter's work")
code, _ = run(["scaffold", "--clone", str(clone), "--out", str(subset), "--force"])
check("--force overwrites", code == 0)

code, log = run(["scaffold", "--clone", str(tmp / "nope")])
check("a missing clone is refused", code == 2 and "no such clone" in log)

# ------------------------------------------------------- reading the target
section("What it reads about the target")

check("a target that pins nothing gets Foundry only",
      fs.detect_runners(clone) == set())
(clone / "echidna.yaml").write_text("testMode: assertion\n", encoding="utf-8")
check("an echidna.yaml in the target is detected",
      fs.detect_runners(clone) == {"echidna"})
wf = clone / ".github" / "workflows"
wf.mkdir(parents=True)
(wf / "ci.yml").write_text("jobs:\n  fuzz:\n    run: medusa fuzz\n", encoding="utf-8")
check("a CI job that runs medusa is detected",
      fs.detect_runners(clone) == {"echidna", "medusa"},
      "a runner the target already pins may be configured; one it does not, never")

code, _ = run(["scaffold", "--clone", str(clone), "--out", str(out), "--force"])
check("a pinned runner gets its config emitted",
      (out / "echidna.yaml").exists() and (out / "medusa.json").exists())
check("the emitted echidna config is assertion mode",
      "testMode: assertion" in (out / "echidna.yaml").read_text(encoding="utf-8"))
check("the emitted medusa config parses as JSON",
      isinstance(json.loads((out / "medusa.json").read_text(encoding="utf-8")), dict))

found = fs.existing_properties(clone, exclude=out)
names = [n for _rel, n in found]
check("the target's own properties are found", "invariant_theirs" in names)
check("the suite's own properties are not counted as the target's",
      not any(n.startswith("invariant_F0") for n in names),
      "counting Iranti's scaffold as the project's work is a false claim")

# A suite written inside the clone must still be excluded from that count.
inside = clone / "test" / "iranti" / "fuzz"
run(["scaffold", "--clone", str(clone), "--out", str(inside)])
found_inside = [n for _rel, n in fs.existing_properties(clone, exclude=inside)]
check("a suite inside the clone is excluded too",
      found_inside == ["invariant_theirs"], "got %r" % found_inside)
shutil.rmtree(str(clone / "test" / "iranti"))

# ----------------------------------------------------------------- calibrate
section("Calibration")

ws = tmp / "ws"
ws.mkdir()
path = ws / "fuzz.json"
path.write_text(json.dumps(record()), encoding="utf-8")

code, log = run(["calibrate", str(path), "--property", "property_conservation",
                 "--mutation", "deleted the debit in _withdraw()", "--failed"])
saved = json.loads(path.read_text(encoding="utf-8"))
row = [r for r in saved["properties"] if r["id"] == "F-01"][0]
check("calibrate records the mutation",
      code == 0 and row["calibration"]["mutation"] == "deleted the debit in _withdraw()")
check("calibrate records that it broke the property",
      row["calibration"]["failed"] is True)

code, log = run(["calibrate", str(path), "--property", "F-04",
                 "--mutation", "capped per call", "--held"])
saved = json.loads(path.read_text(encoding="utf-8"))
row = [r for r in saved["properties"] if r["id"] == "F-04"][0]
check("--held records the bad news rather than dropping it",
      row["calibration"]["failed"] is False)
check("--held says the property is decorative", "decorative" in log)
check("a property that survived its mutation is then refused",
      any("decorative" in p for p in problems(saved)),
      "recording it and then accepting it would be worse than not recording it")

code, log = run(["calibrate", str(path), "--property", "property_nothing",
                 "--mutation", "x", "--failed"])
check("calibrating an unknown property is refused", code == 2)

broken_json = ws / "broken.json"
broken_json.write_text("{ not json", encoding="utf-8")
code, log = run(["calibrate", str(broken_json), "--property", "F-01",
                 "--mutation", "x", "--failed"])
check("a damaged record is refused, not guessed at",
      code == 2 and "cannot read" in log)

# --------------------------------------------------------------------- check
section("What check refuses")

check("a complete, calibrated campaign passes", problems(record()) == [],
      "got %r" % problems(record()))

cases = [
    ("no commit", dict(commit=""), "no commit"),
    ("no target", dict(target=""), "no target"),
    ("an unknown runner", dict(runner="afl"), "is not one of"),
    ("no properties at all", dict(properties=[]), "nothing was asked"),
]
for label, override, fragment in cases:
    ok, found = refuses(record(**override), fragment)
    check("refused: %s" % label, ok, "got %r" % found)

# Campaign fields, one at a time.
for field in ("seed", "runs", "depth", "duration", "callsLanded", "callsReverted"):
    data = record()
    del data["campaign"][field]
    ok, found = refuses(data, field)
    check("refused: a campaign with no %s" % field, ok, "got %r" % found)

data = record()
data["campaign"]["seed"] = ""
ok, found = refuses(data, "not reproducible")
check("refused: an unrecorded seed", ok, "got %r" % found)

data = record()
data["campaign"]["callsLanded"] = 0
ok, found = refuses(data, "nothing was fuzzed")
check("refused: a campaign where no call landed", ok, "got %r" % found)

data = record()
data["campaign"]["callsLanded"] = 100
data["campaign"]["callsReverted"] = 900
ok, found = refuses(data, "doorbell")
check("refused: a handler whose calls mostly reverted", ok, "got %r" % found)
check("the revert threshold is adjustable",
      problems(data, max_revert_rate=0.95) == [],
      "a hunter who can justify a high revert rate can say so")

data = record()
data["campaign"]["runs"] = 0
ok, found = refuses(data, "runs is 0")
check("refused: zero runs", ok, "got %r" % found)

# Property rows.
data = record()
data["properties"][0]["state"] = fs.UNWRITTEN
ok, found = refuses(data, "still unwritten")
check("refused: a property still unwritten", ok, "got %r" % found)

data = record()
del data["properties"][0]["calibration"]
ok, found = refuses(data, "never calibrated")
check("refused: a property never calibrated", ok, "got %r" % found)

data = record()
data["properties"][0]["calibration"]["failed"] = False
ok, found = refuses(data, "decorative")
check("refused: a property its mutation did not break", ok, "got %r" % found)

data = record()
del data["properties"][1]["counterexample"]["gate"]
ok, found = refuses(data, "without a gate")
check("refused: a broken property with no gate", ok, "got %r" % found)

data = record()
data["properties"][1]["counterexample"]["gate"] = 7
ok, found = refuses(data, "without a gate")
check("refused: a gate outside 1..4", ok, "got %r" % found)

data = record()
data["properties"][1]["counterexample"]["lead"] = ""
ok, found = refuses(data, "without a lead")
check("refused: a broken property with no lead", ok, "got %r" % found)

data = record()
del data["properties"][2]["absent"]
ok, found = refuses(data, "without naming what the target lacks")
check("refused: a notRun property that names no absent feature", ok, "got %r" % found)

data = record()
data["properties"][0]["id"] = "F-99"
ok, found = refuses(data, "not in the catalogue")
check("refused: a shape id the catalogue does not have", ok, "got %r" % found)

data = record()
data["properties"][1]["id"] = "F-01"
ok, found = refuses(data, "appears twice")
check("refused: the same shape twice", ok, "got %r" % found)

data = record()
data["properties"][0]["state"] = "probably fine"
ok, found = refuses(data, "not one of")
check("refused: a state outside the three", ok, "got %r" % found)

data = record()
data["properties"] = [{"id": "F-06", "name": "p", "state": "notRun",
                       "absent": "no proxy"}]
ok, found = refuses(data, "not a campaign")
check("refused: every property skipped", ok, "got %r" % found)

# --------------------------------------------------------- exit codes and IO
section("Exit codes")

good_path = ws / "good.json"
good_path.write_text(json.dumps(record()), encoding="utf-8")
code, log = run(["check", str(good_path)])
check("check exits 0 on a campaign that is evidence", code == 0, "exit %r" % code)
check("it prints the REPORT.md section", "## Standing fuzz suite" in log)
check("the section says a held property is not a ruled-out",
      "not** a" in log and "ruled-out" in log,
      "the one sentence a reader of the report most needs")
check("the section states the seed", "0x5eed" in log)

bad_path = ws / "bad.json"
bad = record()
bad["campaign"]["callsLanded"] = 0
bad_path.write_text(json.dumps(bad), encoding="utf-8")
code, log = run(["check", str(bad_path)])
check("check exits non-zero on a campaign that is not evidence", code == 1,
      "this tool is meant to fail; exit %r" % code)
check("it says what to fix", "nothing was fuzzed" in log)
check("it does not print a report section for a refused campaign",
      "## Standing fuzz suite" not in log)

code, log = run(["check", str(good_path), "--json"])
check("--json reports ok", code == 0 and json.loads(log)["ok"] is True)
code, log = run(["check", str(bad_path), "--json"])
check("--json lists the problems",
      code == 1 and json.loads(log)["problems"], "got %r" % log)

code, log = run(["check", str(ws / "absent.json")])
check("a missing record is refused", code == 2 and "cannot read" in log)

code, log = run([])
check("no subcommand prints help rather than doing something", code == 2)

check("no argument points the tool at a network",
      "http" not in fs.__doc__.lower().replace("https://github.com/example", ""),
      "nothing here fetches anything")

shutil.rmtree(str(tmp), ignore_errors=True)

# ---------------------------------------------------------------------- done
print("\n" + "=" * 60)
if failures:
    print("FAILED  %d of %d checks" % (len(failures), checks))
    for f in failures:
        print("  - %s" % f)
    sys.exit(1)
print("PASSED  all %d checks" % checks)
