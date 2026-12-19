# -*- coding: utf-8 -*-
"""The standing fuzz suite: scaffold it, calibrate it, refuse a decorative one.

The precedent sweep asks which known bug shapes a target has. A fuzzer asks
nothing — it searches — and what it returns is a call sequence nobody thought
to write down. That is the one angle in this method that costs wall-clock
instead of context, so it starts at the end of step 3 and is read in step 5.

Paths here are relative to the skill's own directory, the folder holding
SKILL.md — this script ships inside it, so it is installed by every route.

    python tools/fuzz_suite.py scaffold --clone PATH [--out DIR] [--property F-01 ...]
    python tools/fuzz_suite.py calibrate FUZZ.JSON --property NAME --mutation TEXT --failed
    python tools/fuzz_suite.py check FUZZ.JSON [--json]

**This tool is meant to fail.** `tools/check_version.py` exits 0 whatever
happens, because a version check may never stop a hunt. `check` here is the
opposite: its whole job is to refuse a suite that could not have found
anything. The failure it exists to catch is a campaign that ran for six hours,
reported green, and was never able to report anything else — every handler call
reverting on a missing approval, a property true by construction, a fuzzer
pointed at a mock. Green is then indistinguishable from working, and it reaches
the report as coverage.

Two mechanisms stand against that, and the scaffold builds both in:

1. **An unwritten property fails.** Every emitted property body asserts false
   until a person writes it. There is no state in which an unfinished suite
   reports green.
2. **Calibration.** Each property is proved alive by a mutation to a local copy
   of the target that it is supposed to catch. A property no mutation can break
   is decorative, and `check` refuses a campaign whose properties were never
   put to that test.

Neither this tool nor the suite it writes touches a network, and nothing here
reads or records anything about a programme, a payout or an identity. The
method is in `skills/iranti/references/fuzzing.md`; the catalogue below is the
same eight shapes as the table in that file, and `tests/validate.py` checks the
two cannot drift.
"""
import argparse
import io
import json
import os
import pathlib
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
else:  # pragma: no cover - older Windows consoles
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

# A campaign where over half the handler's calls bounced is a doorbell, not a
# campaign. The same number is asserted inside the emitted suite.
MAX_REVERT_RATE = 0.5

# What a property row may say about itself. `unwritten` is what `scaffold`
# writes and what `check` refuses by name: it is a real state of a real suite,
# and the useful error names it rather than calling it unknown.
STATES = ("held", "broken", "notRun")
UNWRITTEN = "unwritten"

RUNNERS = ("foundry", "echidna", "medusa")


# --------------------------------------------------------------- catalogue

# Eight property shapes, from what the four precedent libraries keep breaking.
# `ghost` is the Solidity declaration the handler maintains; `mutation` is a
# change to the target that the property must notice, which is how it is proved
# alive. Keep this table and the one in references/fuzzing.md identical.
CATALOGUE = [
    {"id": "F-01", "fn": "conservation",
     "title": "accounted balances sum to what is actually held, or less by a "
              "named slack",
     "ghost": "uint256 public ghost_accounted;",
     "mutation": "delete the debit in a transfer-out path",
     "libraries": "P"},
    {"id": "F-02", "fn": "monotonicity",
     "title": "a nonce never decreases, a consumed signature hash never "
              "becomes unconsumed, total minted never falls",
     "ghost": "mapping(bytes32 => uint256) public ghost_lastSeen;",
     "mutation": "remove the nonce bump, or clear the used-hash entry",
     "libraries": "W, P"},
    {"id": "F-03", "fn": "authority",
     "title": "no sequence of non-owner calls changes the owner, the signer "
              "set, the threshold or the module list",
     "ghost": "bytes32 public ghost_authoritySnapshot;",
     "mutation": "make an owner-only setter public",
     "libraries": "W, U"},
    {"id": "F-04", "fn": "limits",
     "title": "spend inside a window never exceeds the cap, however the "
              "attacker splits or times it",
     "ghost": "uint256 public ghost_windowSpend;\n    uint256 public ghost_windowStart;",
     "mutation": "check the cap per call instead of per window",
     "libraries": "D"},
    {"id": "F-05", "fn": "solvency",
     "title": "every accounted creditor can still withdraw what they are "
              "accounted",
     "ghost": "mapping(address => uint256) public ghost_credited;",
     "mutation": "round a share calculation the wrong way",
     "libraries": "P, U"},
    {"id": "F-06", "fn": "upgradeAndInit",
     "title": "the implementation slot and the initialised flag change only "
              "on the documented path",
     "ghost": "bytes32 public ghost_implementation;",
     "mutation": "make `initialize` callable twice",
     "libraries": "U"},
    {"id": "F-07", "fn": "pairAccounting",
     "title": "what one side debits equals what the other credits plus the "
              "fee; no sequence creates value",
     "ghost": "uint256 public ghost_debited;\n    uint256 public ghost_credited_total;\n    uint256 public ghost_fees;",
     "mutation": "drop the fee from one side of the books",
     "libraries": "P, D"},
    {"id": "F-08", "fn": "liveness",
     "title": "no sequence leaves a withdrawal or exit path permanently "
              "reverting",
     "ghost": "mapping(address => bool) public ghost_exitReverted;",
     "mutation": "let a pause set a state nothing can clear",
     "libraries": "W, P"},
]

BY_ID = {s["id"]: s for s in CATALOGUE}


# ---------------------------------------------------------------- scaffold

PROPERTIES_SOL = """// SPDX-License-Identifier: UNLICENSED
pragma solidity >=0.8.0;

import {IrantiHandler} from "./Handler.sol";

// Iranti standing suite — properties.
//
// Assertion dialect on purpose. An asserting function is read by Foundry's
// invariant runner, by Echidna in assertion mode and by Medusa; a
// boolean-returning `echidna_*` property would tie this file to one runner,
// and the method may not install a runner the target does not already pin.
//
// Every body below asserts false until a person writes it. A suite with an
// unwritten property is red, never green, so no campaign can report coverage
// it does not have.

abstract contract IrantiProperties {
    // The handler holds the ghost state and is declared once, here, for the
    // test to assign in setUp. The properties read it through this reference:
    //
    //     assert(token.balanceOf(target) >= handler.ghost_accounted());
    //
    // One copy, maintained in one place. A second copy declared beside the
    // properties is the bug where a property reads a ghost nothing updates
    // and holds for the whole campaign.
    IrantiHandler internal handler;

    // The ghosts this suite's properties expect the handler to maintain:
@@GHOSTS@@
@@PROPERTIES@@}
"""

PROPERTY_FN = """
    /// @@ID@@ @@TITLE@@
    /// Ghost: @@GHOSTNAME@@
    /// Alive when: @@MUTATION@@ -> this fails
    function property_@@FN@@() internal view {
        // TODO(@@ID@@): write the comparison for this target, then prove it
        // alive with the mutation above and record it with:
        //   python tools/fuzz_suite.py calibrate <ws>/fuzz.json \\
        //     --property property_@@FN@@ --mutation "..." --failed
        assert(false); // unwritten
    }
"""

HANDLER_SOL = """// SPDX-License-Identifier: UNLICENSED
pragma solidity >=0.8.0;

import {CommonBase} from "forge-std/Base.sol";
import {StdCheats} from "forge-std/StdCheats.sol";
import {StdUtils} from "forge-std/StdUtils.sol";

// Iranti standing suite — handler.
//
// Nearly every dishonest green campaign is a handler problem, so four rules
// are built into the shape below and should survive editing:
//
//   * a bounded actor set, indexed with bound() — fuzzing msg.sender across
//     the address space makes most sequences strangers doing nothing, and
//     makes the run that "stole the funds" hard to tell from the owner
//     calling their own setter;
//   * bound(), never vm.assume — a rejected assume throws the whole run away;
//   * ghosts maintained here, compared in the properties;
//   * every outcome counted, so the vacuity guard has something to read.

contract IrantiHandler is CommonBase, StdCheats, StdUtils {
    address[4] internal actors = [
        address(0xA11CE), // user
        address(0xB0B), // second user
        address(0xBAD), // attacker
        address(0xCAFE) // keeper
    ];
    address internal currentActor;

    uint256 public callsLanded;
    uint256 public callsReverted;

    // Ghost state the properties read. Keep these in step with Properties.sol.
@@GHOSTS@@
    // TODO: the target, deployed in the test's setUp and handed in here.
    // address internal target;

    modifier useActor(uint256 seed) {
        currentActor = actors[bound(seed, 0, actors.length - 1)];
        vm.startPrank(currentActor);
        _;
        vm.stopPrank();
    }

    // One of these per entry point in the recon pack. Bound every input, call
    // the target, update the ghosts, count the outcome.
    function example(uint256 amountSeed, uint256 actorSeed)
        external
        useActor(actorSeed)
    {
        uint256 amount = bound(amountSeed, 0, 1e24);
        amount;
        // try target.doThing(amount) {
        //     callsLanded++;
        //     ghost_accounted += amount;
        // } catch {
        //     callsReverted++;
        // }
        revert("iranti: handler not written");
    }

    // Time has to move, or no period-cap property (F-04) is reachable: at a
    // depth where the window never passes, the bug where it resets early
    // cannot appear.
    function warpForward(uint256 secondsSeed) external {
        vm.warp(block.timestamp + bound(secondsSeed, 1, 7 days));
        callsLanded++;
    }
}
"""

INVARIANTS_SOL = """// SPDX-License-Identifier: UNLICENSED
pragma solidity >=0.8.0;

import {Test} from "forge-std/Test.sol";

import {IrantiHandler} from "./Handler.sol";
import {IrantiProperties} from "./Properties.sol";

// Iranti standing suite — Foundry entry point.
//
// Run it with the profile printed by `fuzz_suite.py scaffold`. Record the
// seed: a counterexample from an unrecorded seed is not reproducible, and the
// sequence is the first thing anyone will ask for.

contract IrantiInvariants is Test, IrantiProperties {
    // `handler` is declared once, in IrantiProperties, and assigned here. The
    // properties read the ghosts through it.

    function setUp() public {
        // TODO: deploy the target exactly as the project's own tests do, then
        // hand it to the handler. Grant each actor only what a real actor of
        // that kind would hold — a handler that mints the attacker a million
        // tokens has proved a bug reachable by someone holding a million
        // tokens, which may be nobody.
        handler = new IrantiHandler();

        // Target the handler and nothing else. Without this, Foundry fuzzes
        // every contract deployed above, mocks included, and spends the
        // campaign calling them.
        targetContract(address(handler));
    }
@@INVARIANTS@@
    // The vacuity guard, and deliberately not an invariant. Foundry evaluates
    // invariant_* after every call including the first, so an invariant
    // asserting that calls have landed fails on a single reverting first
    // call. afterInvariant() runs once the sequence is complete, which is when
    // this question has an answer.
    function afterInvariant() public view {
        uint256 landed = handler.callsLanded();
        uint256 reverted = handler.callsReverted();
        assertGt(landed, 0, "iranti: no handler call reached the target");
        assertLe(reverted, landed, "iranti: over half of all calls reverted");
    }
}
"""

INVARIANT_FN = """
    /// @@ID@@ @@TITLE@@
    function invariant_@@IDFLAT@@_@@FN@@() public view {
        property_@@FN@@();
    }
"""

FOUNDRY_PROFILE = """[invariant]
runs = 256          # raise for a protocol; 1000+ where the state space is wide
depth = 100         # depth matters more than runs for sequence bugs
fail_on_revert = false
call_override = false
"""

ECHIDNA_YAML = """# Iranti standing suite — Echidna, assertion mode.
# Emitted because this target already pins Echidna; the method never installs
# a runner a target does not already use.
testMode: assertion
testLimit: 100000
seqLen: 100
corpusDir: iranti-corpus
deployer: "0x30000"
sender: ["0xa11ce", "0xb0b", "0xbad", "0xcafe"]
"""

MEDUSA_JSON = {
    "fuzzing": {
        "workers": 8,
        "callSequenceLength": 100,
        "corpusDirectory": "iranti-corpus",
        "senderAddresses": [
            "0x00000000000000000000000000000000000a11ce",
            "0x0000000000000000000000000000000000000b0b",
            "0x0000000000000000000000000000000000000bad",
            "0x000000000000000000000000000000000000cafe",
        ],
        "testing": {
            "assertionTesting": {"enabled": True},
            "propertyTesting": {"enabled": False},
        },
    }
}

SKIP_DIRS = {"node_modules", "lib", "out", "cache", "artifacts", "broadcast",
             ".git", "typechain", "typechain-types", "coverage"}

PROPERTY_PATTERN = re.compile(
    r"function\s+((?:invariant|echidna|property)_[A-Za-z0-9_]*)")


def _fill(template, **kv):
    out = template
    for key, value in kv.items():
        out = out.replace("@@%s@@" % key, value)
    return out


def ghost_block(shapes, indent="    "):
    """The handler's ghost declarations — the one place they are declared."""
    lines = []
    for shape in shapes:
        for part in shape["ghost"].split("\n"):
            lines.append(indent + part.strip() + "  // " + shape["id"])
    return "\n".join(lines)


def ghost_comment_block(shapes, indent="    "):
    """The same names, as a comment, for the properties file.

    A comment and not a declaration: see the note in PROPERTIES_SOL. Declaring
    them in both files is the ghost-nothing-updates bug.
    """
    lines = []
    for shape in shapes:
        for name in re.findall(r"(ghost_[A-Za-z0-9_]+)", shape["ghost"]):
            lines.append("%s//   %s  %s()" % (indent, shape["id"], name))
    return "\n".join(lines)


def ghost_names(shape):
    return ", ".join(
        "%s()" % n for n in re.findall(r"(ghost_[A-Za-z0-9_]+)", shape["ghost"])
    ) or "none"


def render_properties(shapes):
    body = "".join(
        _fill(PROPERTY_FN, ID=s["id"], TITLE=s["title"], FN=s["fn"],
              MUTATION=s["mutation"], GHOSTNAME=ghost_names(s))
        for s in shapes)
    return _fill(PROPERTIES_SOL, GHOSTS=ghost_comment_block(shapes),
                 PROPERTIES=body)


def render_handler(shapes):
    return _fill(HANDLER_SOL, GHOSTS=ghost_block(shapes))


def render_invariants(shapes):
    body = "".join(
        _fill(INVARIANT_FN, ID=s["id"], TITLE=s["title"], FN=s["fn"],
              IDFLAT=s["id"].replace("-", ""))
        for s in shapes)
    return _fill(INVARIANTS_SOL, INVARIANTS=body)


def detect_runners(clone):
    """Which fuzzers does the target already pin?

    The answer decides what may be emitted: Echidna and Medusa are
    third-party installs, which the method's Never list forbids adding. A
    target that already runs one gets its config; a target that does not gets
    Foundry, which is in the toolchain and is enough.
    """
    found = set()
    if not clone.is_dir():
        return found
    for name in ("echidna.yaml", "echidna.yml", "echidna.config.yaml",
                 "crytic-config.yaml"):
        if (clone / name).exists():
            found.add("echidna")
    for name in ("medusa.json", "medusa.yaml"):
        if (clone / name).exists():
            found.add("medusa")
    workflows = clone / ".github" / "workflows"
    if workflows.is_dir():
        for path in sorted(workflows.glob("*.y*ml")):
            try:
                body = path.read_text(encoding="utf-8", errors="replace").lower()
            except OSError:
                continue
            if "echidna" in body:
                found.add("echidna")
            if "medusa" in body:
                found.add("medusa")
    return found


def existing_properties(clone, limit=40, exclude=None):
    """Properties the target already fuzzes.

    A project that already fuzzes has already thought about those invariants,
    so a bug under one of them is unlikely. The interesting object is the gap:
    an asset or a cap nobody wrote a property about is a place the project's
    own team was not looking.

    `exclude` is the suite's own directory. Counting Iranti's scaffold as the
    target's own work would turn this from a lead into a false claim — which
    is exactly what it did before the directory was excluded, on the first run
    of the tool against a real tree.
    """
    hits = []
    if not clone.is_dir():
        return hits
    skip = pathlib.Path(exclude).resolve() if exclude else None
    for dirpath, dirnames, filenames in os.walk(str(clone)):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        if skip is not None:
            here = pathlib.Path(dirpath).resolve()
            if here == skip or skip in here.parents:
                dirnames[:] = []
                continue
        for filename in sorted(filenames):
            if not filename.endswith(".sol"):
                continue
            path = pathlib.Path(dirpath) / filename
            try:
                body = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for name in PROPERTY_PATTERN.findall(body):
                rel = os.path.relpath(str(path), str(clone)).replace("\\", "/")
                hits.append((rel, name))
                if len(hits) >= limit:
                    return hits
    return hits


def skeleton(shapes, clone, runner):
    return {
        "target": "",
        "commit": "",
        "chain": "evm",
        "runner": runner,
        "suite": "",
        "clone": str(clone),
        "campaign": {"seed": "", "runs": 0, "depth": 0, "duration": "",
                     "callsLanded": 0, "callsReverted": 0},
        "properties": [
            {"id": s["id"], "name": "property_" + s["fn"], "state": UNWRITTEN}
            for s in shapes
        ],
    }


def cmd_scaffold(args):
    clone = pathlib.Path(args.clone).resolve()
    if not clone.is_dir():
        print("fuzz_suite: no such clone: %s" % clone)
        return 2

    ids = args.property or [s["id"] for s in CATALOGUE]
    unknown = [i for i in ids if i not in BY_ID]
    if unknown:
        print("fuzz_suite: not in the catalogue: %s" % ", ".join(unknown))
        return 2
    shapes = [s for s in CATALOGUE if s["id"] in set(ids)]

    # Every file this writes goes under `out` and nowhere else. The target's
    # own sources and config are never touched: the profile below is printed
    # for the hunter to paste, not edited into the clone's foundry.toml.
    out = pathlib.Path(args.out).resolve() if args.out else clone / "test" / "iranti" / "fuzz"
    out.mkdir(parents=True, exist_ok=True)

    # Read the target before writing into it. Both of these answers are about
    # the target's own work, and a scaffold already on disk would corrupt them.
    runners = detect_runners(clone)
    hits = existing_properties(clone, exclude=out)

    files = {
        "Properties.sol": render_properties(shapes),
        "Handler.sol": render_handler(shapes),
        "Invariants.t.sol": render_invariants(shapes),
    }

    if "echidna" in runners:
        files["echidna.yaml"] = ECHIDNA_YAML
    if "medusa" in runners:
        files["medusa.json"] = json.dumps(MEDUSA_JSON, indent=2) + "\n"

    existing = [path for path in files if (out / path).exists()]
    if existing and not args.force:
        print("fuzz_suite: would overwrite %s in %s — pass --force to replace"
              % (", ".join(sorted(existing)), out))
        return 2

    for name, body in sorted(files.items()):
        (out / name).write_text(body, encoding="utf-8", newline="\n")

    print("suite written to %s" % out)
    for name in sorted(files):
        print("  %s" % name)
    print("\nproperties scaffolded (%d of %d in the catalogue):" % (len(shapes), len(CATALOGUE)))
    for s in shapes:
        print("  %s  property_%-16s %s" % (s["id"], s["fn"], s["title"].split(",")[0]))
    print("\nEvery property body asserts false until it is written. That is the"
          "\npoint: an unfinished suite is red, so no campaign can report"
          "\ncoverage it does not have.")

    print("\nrunners this target already pins: %s"
          % (", ".join(sorted(runners)) if runners else
             "none — Foundry only, which is in the toolchain"))

    if hits:
        print("\nproperties the target already fuzzes (%d found) — read these"
              "\nfirst; the gap between them and the catalogue is the lead:" % len(hits))
        for rel, name in hits[:15]:
            print("  %s  %s" % (rel, name))
        if len(hits) > 15:
            print("  ... and %d more" % (len(hits) - 15))
    else:
        print("\nthe target fuzzes nothing of its own.")

    print("\nadd to the clone's foundry.toml (never edited for you — it is the"
          "\ntarget's own config):\n")
    print(FOUNDRY_PROFILE)

    if args.workspace:
        ws = pathlib.Path(args.workspace).resolve()
        ws.mkdir(parents=True, exist_ok=True)
        record = ws / "fuzz.json"
        if record.exists() and not args.force:
            print("fuzz.json already in %s — left alone" % ws)
        else:
            runner = "echidna" if "echidna" in runners else "foundry"
            data = skeleton(shapes, clone, runner)
            data["suite"] = str(out)
            record.write_text(json.dumps(data, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
            print("campaign record started at %s" % record)
    return 0


# --------------------------------------------------------------- calibrate


def load(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def cmd_calibrate(args):
    path = pathlib.Path(args.file)
    try:
        data = load(path)
    except Exception as exc:  # noqa: BLE001 - a damaged record is refused, not guessed at
        print("fuzz_suite: cannot read %s: %s" % (path, exc))
        return 2

    rows = [r for r in data.get("properties", [])
            if r.get("name") == args.property or r.get("id") == args.property]
    if not rows:
        print("fuzz_suite: no property named %r in %s" % (args.property, path))
        return 2

    for row in rows:
        row["calibration"] = {"mutation": args.mutation, "failed": args.failed}
    path.write_text(json.dumps(data, indent=2) + "\n",
                    encoding="utf-8", newline="\n")

    if args.failed:
        print("%s is alive: %s broke it" % (args.property, args.mutation))
    else:
        # The bad news is recorded rather than omitted, and `check` will
        # refuse the campaign until the property is rewritten.
        print("%s did NOT break under: %s" % (args.property, args.mutation))
        print("That property is decorative. Rewrite it; a campaign it passes"
              " proves nothing.")
    return 0


# ------------------------------------------------------------------- check


def check_record(data, max_revert_rate=MAX_REVERT_RATE):
    """Return the list of reasons this campaign is not evidence.

    Empty list means the suite could have found something and did not report
    green by accident. It says nothing about whether the properties were the
    right ones to write — that is judgement, and it stays with the hunter.
    """
    problems = []

    if not str(data.get("commit") or "").strip():
        problems.append("no commit: a campaign about an unnamed commit cannot be re-run")
    if not str(data.get("target") or "").strip():
        problems.append("no target")
    runner = data.get("runner")
    if runner not in RUNNERS:
        problems.append("runner %r is not one of %s" % (runner, ", ".join(RUNNERS)))

    campaign = data.get("campaign") or {}
    for field in ("seed", "runs", "depth", "duration", "callsLanded",
                  "callsReverted"):
        if field not in campaign:
            problems.append("campaign has no %s" % field)
    if not str(campaign.get("seed") or "").strip():
        problems.append("no seed: a counterexample from an unrecorded seed is not reproducible")
    for field in ("runs", "depth"):
        value = campaign.get(field)
        if isinstance(value, int) and value <= 0:
            problems.append("campaign %s is %d" % (field, value))

    landed = campaign.get("callsLanded")
    reverted = campaign.get("callsReverted")
    if isinstance(landed, int) and landed <= 0:
        problems.append("no handler call reached the target: nothing was fuzzed")
    if isinstance(landed, int) and isinstance(reverted, int) and landed + reverted > 0:
        rate = float(reverted) / float(landed + reverted)
        if rate > max_revert_rate:
            problems.append(
                "%.0f%% of handler calls reverted: a doorbell, not a campaign"
                % (rate * 100))

    rows = data.get("properties") or []
    if not rows:
        problems.append("no properties: nothing was asked")

    seen = set()
    for row in rows:
        pid = row.get("id")
        name = row.get("name") or pid or "?"
        if pid not in BY_ID:
            problems.append("%s is not in the catalogue" % pid)
            continue
        if pid in seen:
            problems.append("%s appears twice" % pid)
        seen.add(pid)

        state = row.get("state")
        if state == UNWRITTEN:
            problems.append("%s (%s) is still unwritten" % (pid, name))
            continue
        if state not in STATES:
            problems.append("%s has state %r, not one of %s"
                            % (pid, state, ", ".join(STATES)))
            continue

        if state == "notRun":
            if not str(row.get("absent") or "").strip():
                problems.append("%s is notRun without naming what the target lacks" % pid)
            continue

        cal = row.get("calibration") or {}
        if not str(cal.get("mutation") or "").strip():
            problems.append("%s was never calibrated: no mutation recorded" % pid)
        elif cal.get("failed") is not True:
            problems.append(
                "%s did not break under %r: it is decorative"
                % (pid, cal.get("mutation")))

        if state == "broken":
            ce = row.get("counterexample") or {}
            gate = ce.get("gate")
            if gate not in (1, 2, 3, 4):
                problems.append("%s is broken without a gate: a counterexample "
                                "is a lead, and a lead names its gate" % pid)
            if not str(ce.get("lead") or "").strip():
                problems.append("%s is broken without a lead" % pid)

    if rows and all((r.get("state") == "notRun") for r in rows):
        problems.append("every property was skipped: this is not a campaign")

    return problems


def _num(value):
    return "{:,}".format(value) if isinstance(value, int) else str(value)


def report_section(data):
    """The section that goes in REPORT.md, verbatim.

    Written here rather than by hand so the counts in the report are the
    counts in the record, in the same words — the same reason step 7 takes its
    verdicts from `report.json`.
    """
    campaign = data.get("campaign") or {}
    rows = data.get("properties") or []
    held = [r for r in rows if r.get("state") == "held"]
    broken = [r for r in rows if r.get("state") == "broken"]
    skipped = [r for r in rows if r.get("state") == "notRun"]

    out = ["## Standing fuzz suite",
           "",
           "%s, %s runs at depth %s, seed `%s`, %s."
           % (data.get("runner", "?"), _num(campaign.get("runs", "?")),
              _num(campaign.get("depth", "?")), campaign.get("seed", "?"),
              campaign.get("duration", "duration unrecorded")),
           "%s calls landed, %s reverted."
           % (_num(campaign.get("callsLanded", "?")),
              _num(campaign.get("callsReverted", "?"))),
           "",
           "%d held, %d broken, %d not run. A property that held is **not** a"
           % (len(held), len(broken), len(skipped)),
           "ruled-out — it is a campaign that did not break it.",
           ""]
    for row in rows:
        pid = row.get("id", "?")
        state = row.get("state", "?")
        line = "- `%s` %s — %s" % (pid, state, BY_ID.get(pid, {}).get("title", ""))
        if state == "broken":
            ce = row.get("counterexample") or {}
            line += " · gate %s · %s" % (ce.get("gate"), ce.get("lead"))
        if state == "notRun":
            line += " · %s" % row.get("absent", "")
        out.append(line)
    return "\n".join(out) + "\n"


def cmd_check(args):
    path = pathlib.Path(args.file)
    try:
        data = load(path)
    except Exception as exc:  # noqa: BLE001
        print("fuzz_suite: cannot read %s: %s" % (path, exc))
        return 2

    problems = check_record(data, args.max_revert_rate)
    if args.json:
        print(json.dumps({"ok": not problems, "problems": problems}, indent=2))
        return 1 if problems else 0

    if problems:
        print("this campaign is not evidence (%d problem%s):"
              % (len(problems), "" if len(problems) == 1 else "s"))
        for problem in problems:
            print("  - %s" % problem)
        print("\nFix these before the suite goes in the report as coverage.")
        return 1

    print(report_section(data))
    return 0


# -------------------------------------------------------------------- main


def build_parser():
    parser = argparse.ArgumentParser(
        prog="fuzz_suite",
        description="Scaffold, calibrate and check Iranti's standing fuzz suite.")
    sub = parser.add_subparsers(dest="command")

    s = sub.add_parser("scaffold", help="write the suite into a clone's test tree")
    s.add_argument("--clone", required=True)
    s.add_argument("--out", default=None,
                   help="where to write (default <clone>/test/iranti/fuzz)")
    s.add_argument("--workspace", default=None,
                   help="also start fuzz.json in this hunt workspace")
    s.add_argument("--property", action="append", default=None, metavar="F-01",
                   help="catalogue id; repeatable; default all eight")
    s.add_argument("--force", action="store_true", help="overwrite existing files")
    s.set_defaults(func=cmd_scaffold)

    c = sub.add_parser("calibrate", help="record the mutation that proves a property alive")
    c.add_argument("file")
    c.add_argument("--property", required=True, help="property name or catalogue id")
    c.add_argument("--mutation", required=True, help="what was broken in the target")
    group = c.add_mutually_exclusive_group(required=True)
    group.add_argument("--failed", dest="failed", action="store_true",
                       help="the property caught the mutation")
    group.add_argument("--held", dest="failed", action="store_false",
                       help="it did not — the property is decorative")
    c.set_defaults(func=cmd_calibrate)

    k = sub.add_parser("check", help="refuse a campaign that is not evidence")
    k.add_argument("file")
    k.add_argument("--json", action="store_true")
    k.add_argument("--max-revert-rate", type=float, default=MAX_REVERT_RATE)
    k.set_defaults(func=cmd_check)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
