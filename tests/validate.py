#!/usr/bin/env python3
"""Structural checks for the Iranti skill.

Run from the repo root:  python tests/validate.py
Exits non-zero on the first failing category, so CI can gate a release.
"""

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "iranti"
REFS = SKILL / "references"

EXPECTED = {"W": 35, "U": 32, "P": 40, "D": 35}
TOTAL = sum(EXPECTED.values())  # 142

LIBRARIES = {
    "W": REFS / "precedents-wallets.md",
    "U": REFS / "precedents-upgrades.md",
    "P": REFS / "precedents-payments.md",
    "D": REFS / "precedents-agents.md",
}

CHAINS = ["evm", "tron", "solana", "ton"]

failures = []
checks = 0


def check(label, ok, detail=""):
    global checks
    checks += 1
    if ok:
        print(f"  pass  {label}")
    else:
        print(f"  FAIL  {label}" + (f" — {detail}" if detail else ""))
        failures.append(label)


def section(name):
    print(f"\n{name}")


# ---------------------------------------------------------------- manifests
section("Manifests")

plugin_path = ROOT / ".claude-plugin" / "plugin.json"
market_path = ROOT / ".claude-plugin" / "marketplace.json"

plugin = market = None
try:
    plugin = json.loads(plugin_path.read_text(encoding="utf-8"))
    check("plugin.json parses", True)
except Exception as e:  # noqa: BLE001
    check("plugin.json parses", False, str(e))

try:
    market = json.loads(market_path.read_text(encoding="utf-8"))
    check("marketplace.json parses", True)
except Exception as e:  # noqa: BLE001
    check("marketplace.json parses", False, str(e))

if plugin and market:
    check("plugin.json has name", "name" in plugin)
    check("marketplace.json has name", "name" in market)
    check("marketplace.json has owner.name", "name" in market.get("owner", {}))
    entries = market.get("plugins", [])
    check("marketplace lists exactly one plugin", len(entries) == 1, f"found {len(entries)}")
    if entries:
        entry = entries[0]
        check(
            "plugin.name matches marketplace entry name",
            plugin.get("name") == entry.get("name"),
            f"{plugin.get('name')!r} vs {entry.get('name')!r}",
        )
        check("marketplace entry has source", "source" in entry)
    for bad in ("claude-", "anthropic-", "anthropics-", "cc-plugin-"):
        check(
            f"plugin name does not use reserved prefix {bad!r}",
            not str(plugin.get("name", "")).startswith(bad),
        )

# --------------------------------------------------------------------- version
section("Version")

# The version is written in three places and a release bumps all three. The
# likelier bug is not an old install but a new release tagged with a manifest
# nobody updated, which makes every copy report the wrong version forever.
version_path = ROOT / "VERSION"
check("VERSION exists", version_path.exists(),
      "tools/check_version.py reads it to say which copy this is")

if version_path.exists():
    version = version_path.read_text(encoding="utf-8").strip()
    check("VERSION is a single non-empty line",
          bool(version) and "\n" not in version, f"got {version!r}")
    check("VERSION is semver", bool(re.match(r"^\d+\.\d+\.\d+([-+].*)?$", version)),
          f"got {version!r}")
    if plugin:
        check("VERSION matches plugin.json",
              plugin.get("version") == version,
              f"plugin.json={plugin.get('version')!r} VERSION={version!r}")

    released = None
    for line in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^## \[([^\]]+)\]", line)
        if m and m.group(1).lower() != "unreleased":
            released = m.group(1)
            break
    check("CHANGELOG has a released section", released is not None)
    check("VERSION matches the newest CHANGELOG release", released == version,
          f"CHANGELOG={released!r} VERSION={version!r}")

# It runs during a hunt, so it may never phone anywhere but Iranti's own repo
# and may never carry who is running it.
checker = ROOT / "tools" / "check_version.py"
check("tools/check_version.py exists", checker.exists())
if checker.exists():
    checker_src = checker.read_text(encoding="utf-8")
    urls = set(re.findall(r"https?://[^\s\"')]+", checker_src))
    foreign = sorted(u for u in urls
                     if "akinsanmi60/iranti" not in u and ".invalid" not in u)
    check("check_version.py reaches no host but this repo", not foreign,
          f"found {foreign}")
    check("check_version.py sends a fixed generic User-Agent",
          'USER_AGENT = "iranti-version-check"' in checker_src)

# ------------------------------------------------------------------- skill
section("SKILL.md")

skill_md = SKILL / "SKILL.md"
check("SKILL.md exists", skill_md.exists())

if skill_md.exists():
    text = skill_md.read_text(encoding="utf-8")
    check("frontmatter opens on line 1", text.startswith("---"))
    parts = text.split("---", 2)
    fm = parts[1] if len(parts) > 2 else ""
    name_lines = [l for l in fm.splitlines() if l.startswith("name:")]
    desc_lines = [l for l in fm.splitlines() if l.startswith("description:")]
    check("frontmatter has name", len(name_lines) == 1)
    check("frontmatter has description", len(desc_lines) == 1)
    if name_lines and plugin:
        fm_name = name_lines[0].split(":", 1)[1].strip()
        check(
            "frontmatter name matches plugin name",
            fm_name == plugin.get("name"),
            f"{fm_name!r} vs {plugin.get('name')!r}",
        )
    if desc_lines:
        check(
            "description within 1536 chars",
            len(desc_lines[0]) <= 1536,
            f"{len(desc_lines[0])} chars",
        )
    check(
        "SKILL.md under 500 lines",
        len(text.splitlines()) < 500,
        f"{len(text.splitlines())} lines",
    )

# -------------------------------------------------------------- precedents
section(f"Precedent libraries ({TOTAL} expected)")

found_ids = {}
all_stubs = []
stub_ids = set()
for prefix, path in LIBRARIES.items():
    if not path.exists():
        check(f"{path.name} exists", False)
        continue
    body = path.read_text(encoding="utf-8")
    ids = sorted(set(re.findall(rf"^### ({prefix}-\d+)", body, re.M)))
    found_ids[prefix] = ids
    check(
        f"{path.name} has {EXPECTED[prefix]} {prefix} entries",
        len(ids) == EXPECTED[prefix],
        f"found {len(ids)}",
    )
    # contiguous numbering, no gaps or duplicates
    nums = sorted(int(i.split("-")[1]) for i in ids)
    check(
        f"{prefix} ids run 1..{EXPECTED[prefix]} with no gaps",
        nums == list(range(1, EXPECTED[prefix] + 1)),
    )
    # every entry either carries a target check, or is a cross-reference stub
    entries = body.split("\n### ")[1:]
    missing, stubs = [], []
    for e in entries:
        head = e.split("\n")[0]
        if "Target check" in e:
            continue
        if "Same incident as" in e:
            stubs.append((head, e))
            stub_ids.add(head.split(" ")[0])
        else:
            missing.append(head)
    check(
        f"every {prefix} entry has a Target check or is a cross-reference",
        not missing,
        f"missing in {missing[:4]}",
    )
    all_stubs.extend(stubs)

# cross-reference stubs must point at an id that exists
every_id = {i for ids in found_ids.values() for i in ids}
bad_refs = []
for head, body_ in all_stubs:
    m = re.search(r"Same incident as \*\*([WUPD]-\d+)", body_)
    if not m or m.group(1) not in every_id:
        bad_refs.append(head.split(" ")[0])
check(
    f"all {len(all_stubs)} cross-reference stubs resolve to a real id",
    not bad_refs,
    f"unresolved: {bad_refs[:5]}",
)

total_found = sum(len(v) for v in found_ids.values())
check(f"total precedents == {TOTAL}", total_found == TOTAL, f"found {total_found}")

# ------------------------------------------------------ method references
section("Method references")

# The step files SKILL.md delegates to. A missing one turns a step into a
# dangling pointer, which reads as an instruction the agent cannot follow.
for ref, step in (("rules-of-engagement.md", "step 0"),
                  ("attack-classes.md", "step 3"),
                  ("sweep.md", "step 3"),
                  ("ledger.md", "steps 1 and 6"),
                  ("not-a-finding.md", "step 5"),
                  ("proof-gates.md", "steps 3 and 4"),
                  ("multi-pass.md", "step 3"),
                  ("fuzzing.md", "steps 3 to 6"),
                  ("output-discipline.md", "step 7")):
    path = REFS / ref
    check(f"references/{ref} exists ({step})", path.exists())
    if path.exists():
        check(
            f"references/{ref} is non-trivial",
            len(path.read_text(encoding="utf-8").splitlines()) > 30,
        )

if skill_md.exists():
    skill_text = skill_md.read_text(encoding="utf-8")
    for ref in ("sweep.md", "ledger.md", "not-a-finding.md", "proof-gates.md",
                "multi-pass.md", "fuzzing.md", "output-discipline.md"):
        check(
            f"SKILL.md points at references/{ref}",
            ref in skill_text,
            "the file exists but no step sends the agent to it",
        )

# ------------------------------------------------------------------ chains
section("Chain references")

for chain in CHAINS:
    path = REFS / "chains" / f"{chain}.md"
    check(f"chains/{chain}.md exists", path.exists())
    if path.exists():
        body = path.read_text(encoding="utf-8")
        check(f"chains/{chain}.md is non-trivial", len(body.splitlines()) > 40)

# -------------------------------------------------------------- fuzz suite
section("Standing fuzz suite")

# The catalogue exists twice on purpose: as a table in fuzzing.md for a person
# to read, and as data in fuzz_suite.py for the scaffold to emit. Nothing but
# this keeps them in step, and a shape documented but not emitted — or emitted
# but not explained — is the kind of drift that reads as coverage.
fuzz_tool = ROOT / "tools" / "fuzz_suite.py"
fuzz_ref = REFS / "fuzzing.md"
check("tools/fuzz_suite.py exists", fuzz_tool.exists())

if fuzz_tool.exists() and fuzz_ref.exists():
    tool_src = fuzz_tool.read_text(encoding="utf-8")
    fuzz_doc = fuzz_ref.read_text(encoding="utf-8")

    tool_ids = re.findall(r'"id": "(F-\d+)"', tool_src)
    check("the catalogue has shapes", bool(tool_ids))
    check(
        "catalogue ids run F-01 upward with no gaps",
        tool_ids == ["F-%02d" % n for n in range(1, len(tool_ids) + 1)],
        f"got {tool_ids}",
    )
    missing_in_doc = [i for i in tool_ids if f"`{i}`" not in fuzz_doc]
    check("every emitted shape is documented in fuzzing.md", not missing_in_doc,
          f"undocumented: {missing_in_doc}")
    doc_ids = re.findall(r"^\| `(F-\d+)`", fuzz_doc, re.M)
    check("fuzzing.md documents no shape the tool cannot emit",
          not [i for i in doc_ids if i not in tool_ids],
          f"in the doc only: {[i for i in doc_ids if i not in tool_ids]}")
    check("the doc's table and the tool's catalogue are the same length",
          len(doc_ids) == len(tool_ids), f"{len(doc_ids)} vs {len(tool_ids)}")

    # The three rules are the reason the tool exists. A rule dropped from the
    # reference is a rule nobody reads before running a campaign.
    for rule in ("counterexample is a lead, not a finding",
                 "is not a `ruled out`",
                 "cannot fail proves nothing"):
        check(f"fuzzing.md states: {rule}", rule in fuzz_doc)

    # An unwritten property must fail. This is what makes a decorative suite
    # impossible rather than merely discouraged.
    check("the scaffold's property bodies assert false until written",
          "assert(false); // unwritten" in tool_src)
    check("the vacuity guard is afterInvariant, not an invariant",
          "function afterInvariant()" in tool_src
          and "invariant_callsLanded" not in tool_src)
    check("the emitted handler bounds inputs rather than assuming them",
          "vm.assume(" not in tool_src)

    # It reads a clone and writes a scaffold. It has no business on a network.
    urls = [u for u in re.findall(r"https?://[^\s\"')]+", tool_src)]
    check("fuzz_suite.py reaches no network at all", not urls, f"found {urls}")

    if skill_md.exists():
        skill_body = skill_md.read_text(encoding="utf-8")
        check("SKILL.md starts the suite in step 3",
              "fuzz_suite.py scaffold" in skill_body)
        check("SKILL.md gates the campaign in step 5",
              "fuzz_suite.py check" in skill_body)
        check("SKILL.md says a counterexample is a lead, not a finding",
              "lead, not a finding" in skill_body)

    fuzz_tests = ROOT / "tests" / "test_fuzz_suite.py"
    check("tests/test_fuzz_suite.py exists", fuzz_tests.exists())
    if fuzz_tests.exists():
        check("the fuzz tests are non-trivial",
              len(fuzz_tests.read_text(encoding="utf-8").splitlines()) > 100)

# ------------------------------------------------------------- report page
section("Report template")

tpl = SKILL / "report" / "template.html"
check("report/template.html exists", tpl.exists())
if tpl.exists():
    body = tpl.read_text(encoding="utf-8")
    check("has the report-data script block", 'id="report-data"' in body)
    m = re.search(r'<script type="application/json" id="report-data">(.*?)</script>', body, re.S)
    check("report-data block found", bool(m))
    if m:
        try:
            payload = json.loads(m.group(1))
            check("embedded example payload is valid JSON", True)
            check("example payload is flagged as example", payload.get("example") is True)
        except Exception as e:  # noqa: BLE001
            check("embedded example payload is valid JSON", False, str(e))
    check(f"template states the {TOTAL} total", f"TOTAL = {TOTAL}" in body)

# ----------------------------------------------------------------- licence
section("Licence and attribution")

for path in (ROOT / "LICENSE", ROOT / "NOTICE.md", SKILL / "LICENSE", SKILL / "NOTICE.md"):
    check(f"{path.relative_to(ROOT)} exists", path.exists())

notice = (ROOT / "NOTICE.md")
if notice.exists():
    n = notice.read_text(encoding="utf-8")
    check("NOTICE.md keeps the Strix Apache-2.0 attribution", "Apache" in n and "Strix" in n)
    # Apache-2.0 section 4 requires redistributors to carry NOTICE, which only
    # works if NOTICE itself names the work and its copyright holder.
    check("NOTICE.md carries Iranti's own copyright line", "Copyright 2026 @AkinAkinsanmi" in n)

lic = (ROOT / "LICENSE")
if lic.exists():
    l = lic.read_text(encoding="utf-8")
    check("LICENSE is the Apache License 2.0", "Apache License" in l and "Version 2.0, January 2004" in l)
    check("LICENSE carries the copyright line", "Copyright 2026 @AkinAkinsanmi" in l)

# --------------------------------------------------------- internal links
section("Internal links")

docs_md = sorted((ROOT / "docs").glob("*.md")) if (ROOT / "docs").exists() else []
root_md = [ROOT / n for n in
           ("README.md", "INSTALL.md", "USAGE.md", "SECURITY.md", "CHANGELOG.md",
            "NOTICE.md", "CONTRIBUTING.md")]

broken = []
for md in list(SKILL.rglob("*.md")) + [p for p in root_md if p.exists()] + docs_md:
    body = md.read_text(encoding="utf-8")
    for target in re.findall(r"\[[^\]]+\]\((?!https?://|#|mailto:)([^)]+)\)", body):
        target = target.split("#")[0]
        if not target:
            continue
        if not (md.parent / target).exists():
            broken.append(f"{md.relative_to(ROOT)} -> {target}")
check("no broken relative links", not broken, "; ".join(broken[:5]))

# A precedent id cited in the method's own prose is a link too, and a wrong one
# sends the reader to an unrelated incident while reading as a citation. Caught
# by hand once — `P-33` written for the force-feed case, which is `P-37` — so
# it is checked here instead.
cited = {}
prose = [REFS / f for f in
         ("fuzzing.md", "sweep.md", "multi-pass.md", "proof-gates.md",
          "not-a-finding.md", "ledger.md", "output-discipline.md",
          "attack-classes.md", "rules-of-engagement.md")]
prose += [SKILL / "SKILL.md", ROOT / "docs" / "architecture.md"]
for md in [p for p in prose if p.exists()]:
    for pid in re.findall(r"\b([WUPD]-\d{2})\b", md.read_text(encoding="utf-8")):
        cited.setdefault(pid, []).append(md.name)
unresolved = sorted(p for p in cited if p not in every_id)
check(
    f"every precedent id cited in the method's prose exists ({len(cited)} cited)",
    not unresolved,
    f"no such id: {[(p, cited[p]) for p in unresolved]}",
)


# ---------------------------------------------------------------- docs
section("Docs and catalogue")

for name in ("INSTALL.md", "USAGE.md", "SECURITY.md",
             "docs/architecture.md", "docs/precedents.md", "docs/checks.md",
             "docs/index.html",
             "scripts/install.sh", "scripts/install.ps1",
             "tools/build_catalog.py", "tools/ledger.py",
             "tools/render_report.py", "tests/test_ledger.py"):
    check(f"{name} exists", (ROOT / name).exists())


def read(rel):
    p = ROOT / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


all_ids = [f"{p}-{n:02d}" for p, c in EXPECTED.items() for n in range(1, c + 1)]
check_ids = [i for i in all_ids if i not in stub_ids]

cat = read("docs/precedents.md")
missing_ids = [i for i in all_ids if f"`{i}`" not in cat]
check(
    f"precedent catalogue lists all {TOTAL} ids",
    not missing_ids,
    f"missing {len(missing_ids)}: {', '.join(missing_ids[:5])}",
)
check(
    "every precedent row names a source",
    bool(cat) and "| — |" not in cat,
    "a row has an empty Sources cell — rerun tools/build_catalog.py",
)

chk = read("docs/checks.md")
missing_checks = [i for i in check_ids if f"`{i}`" not in chk]
check(
    f"check catalogue lists all {len(check_ids)} checks",
    not missing_checks,
    f"missing {len(missing_checks)}: {', '.join(missing_checks[:5])}",
)
check(
    "check catalogue carries the attack classes",
    "## The attack classes" in chk and "Signatures and replay" in chk,
    "the taxonomy section is missing",
)

page = read("docs/index.html")
check(
    "search page has no unfilled placeholders",
    bool(page) and "__DATA__" not in page and "__TOTAL__" not in page,
)
m = re.search(r'<script id="data" type="application/json">(.*?)</script>', page, re.S)
check("search page has its data block", bool(m))
payload = []
if m:
    check(
        "search page data cannot close the script tag",
        "</script" not in m.group(1),
        "an unescaped closing tag is embedded",
    )
    try:
        payload = json.loads(m.group(1).replace("<\\/", "</"))
        check("search page data is valid JSON", True)
    except Exception as e:  # noqa: BLE001
        check("search page data is valid JSON", False, str(e))
check(
    f"search page embeds all {TOTAL} entries",
    len(payload) == TOTAL,
    f"found {len(payload)}",
)

check(
    "catalogues are marked as generated",
    all("tools/build_catalog.py" in t for t in (cat, chk, page)),
    "a generated-by note is missing",
)


# ---------------------------------------------------------------- website
section("Website data")

site_path = ROOT / "web" / "data" / "library.json"
site = {}
if not site_path.exists():
    check("web/data/library.json exists", False)
else:
    check("web/data/library.json exists", True)
    try:
        site = json.loads(site_path.read_text(encoding="utf-8"))
        check("site data is valid JSON", True)
    except Exception as e:  # noqa: BLE001
        check("site data is valid JSON", False, str(e))

check(
    f"site data carries all {TOTAL} entries",
    len(site.get("entries", [])) == TOTAL,
    f"found {len(site.get('entries', []))}",
)
check(
    "site totals agree with the libraries",
    site.get("totals", {}).get("precedents") == TOTAL
    and site.get("totals", {}).get("checks") == len(check_ids),
    f"got {site.get('totals')}",
)
check(
    "site data carries the timeline",
    len(site.get("timeline", {}).get("events", [])) > 0
    and len(site.get("timeline", {}).get("arcs", [])) == 3,
    "the hero chart would have nothing to draw",
)

# The landing page shows a hunt rather than describing one, and the hunt it
# shows is the repo's own worked example. If these drift, the site is claiming
# a result the repo cannot back.
ex = site.get("example", {})
report_path = ROOT / "examples" / "report.json"
report = {}
if report_path.exists():
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        report = {}

check(
    "the hunt the site shows is marked as an example",
    report.get("example") is True,
    "examples/report.json must carry example: true, or the site would present "
    "a worked example as a real result",
)

# examples/report.html is examples/report.json rendered through the current
# template. It silently drifted several fields behind once already, which makes
# the one artefact people judge the output by the one least like real output.
example_html = ROOT / "examples" / "report.html"
check(f"examples/report.html exists", example_html.exists())
if example_html.exists() and report_path.exists():
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import render_report  # noqa: E402

        expected = render_report.render(
            report_path.read_text(encoding="utf-8"),
            (SKILL / "report" / "template.html").read_text(encoding="utf-8"),
        )
        check(
            "examples/report.html is report.json rendered through the template",
            example_html.read_text(encoding="utf-8") == expected,
            "run: python tools/render_report.py examples/report.json "
            "-o examples/report.html",
        )
    except Exception as e:  # noqa: BLE001
        check("examples/report.html can be re-rendered", False, str(e))
check(
    "site example matches examples/report.json",
    bool(ex)
    and ex.get("target") == report.get("target")
    and ex.get("finding", {}).get("poc")
    == (report.get("findings") or [{}])[0].get("poc"),
    f"site shows {ex.get('finding', {}).get('poc')!r}",
)
check(
    "site example carries both a proved and an unproved precedent",
    bool(ex.get("finding", {}).get("poc"))
    and bool(ex.get("open", {}).get("missing")),
    "the proof panel needs a confirmed finding and an open one to contrast",
)
check(
    "every example precedent carries one of the four verdicts",
    bool(ex.get("precedents"))
    and all(
        p.get("verdict") in {"confirmed", "ruled out", "open", "n/a"}
        for p in ex.get("precedents", [])
    ),
    "the sweep panels colour rows by verdict and would drop an unknown one",
)
check(
    "site example counts are computed, not typed",
    ex.get("findingCount") == len(report.get("findings") or [])
    and ex.get("openCount") == len(report.get("open") or [])
    and ex.get("ruledOutCount") == len(report.get("ruledOut") or []),
    f"site shows {ex.get('findingCount')}/{ex.get('openCount')}/"
    f"{ex.get('ruledOutCount')}",
)

# Every place the worked hunt appears on the site has to say so. These are the
# components that render it; each must carry the word "example" where a reader
# sees it, so a sample hunt is never read as a finding against live code.
EXAMPLE_SURFACES = [
    ("web/components/gallery.tsx", "the hero's Hunt and Report tabs"),
    ("web/components/feature-cards.tsx", "the verdict and proved cards"),
    ("web/components/example-section.tsx", "the Example section"),
]
for name, what in EXAMPLE_SURFACES:
    path = ROOT / name
    body = path.read_text(encoding="utf-8") if path.exists() else ""
    check(
        f"{what} label the hunt as an example",
        "example" in body.lower(),
        f"{name} renders examples/report.json and must show an example label",
    )

check(
    "the landing page reads the example from the data, not from prose",
    "from '@/lib/library'"
    in (ROOT / "web/app/(home)/page.tsx").read_text(encoding="utf-8"),
    "the hunt on the page has to come from the generated library.json",
)

# The citation row and the changelog page are generated too, so the same rule
# holds for them: the site cannot show a count the repo does not produce.
cited = site.get("citedFrom", {})
check(
    "site data carries the cited-from counts",
    cited.get("uniqueSources", 0) > 0
    and bool(cited.get("featured", {}).get("domain"))
    and len(cited.get("rest", [])) == 5,
    f"got {cited.get('uniqueSources')} sources, "
    f"{len(cited.get('rest', []))} runners-up",
)
check(
    "the most-cited domain really is the most cited",
    bool(cited)
    and all(
        cited["featured"]["count"] >= d["count"] for d in cited.get("rest", [])
    ),
    "the featured row claims a lead the counts do not support",
)

changelog = site.get("changelog", [])
check(
    "site data carries the changelog",
    len(changelog) > 0 and all(r.get("summary") for r in changelog),
    "every release needs a summary paragraph for the release card",
)
check(
    "every changelog release matches a heading in CHANGELOG.md",
    all(
        f"[{r['version']}]"
        in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        for r in changelog
    ),
    "the page would show a release the file does not have",
)
check(
    "/checks is gone and redirects to /precedents",
    not (ROOT / "web/app/(home)/checks").exists()
    and "'/checks'"
    in (ROOT / "web/next.config.mjs").read_text(encoding="utf-8"),
    "each precedent carries its own check now, so the old route must redirect",
)

for name in ("web/content/docs/index.mdx", "web/content/docs/install.mdx",
             "web/content/docs/usage.mdx", "web/content/docs/architecture.mdx",
             "web/content/docs/security.mdx", "web/content/docs/meta.json",
             "web/app/global.css", "web/README.md"):
    check(f"{name} exists", (ROOT / name).exists())

# The palette lives in web/app/global.css, which is the stylesheet the site
# compiles — design-handoff/tokens.css is the handoff's copy of it, merged in
# rather than imported, so a token added only there is defined nowhere the
# build can see. A colour written into a component is right in one theme and
# wrong in the other, and a token name with no definition compiles to nothing
# at all — Tailwind drops an unknown utility silently, so neither failure
# shows up in a build.
CSS = (ROOT / "web/app/global.css").read_text(encoding="utf-8")
components = sorted(
    p for p in (ROOT / "web").rglob("*.tsx")
    if "node_modules" not in p.parts and ".next" not in p.parts
)

# No \b before rgb: a Tailwind arbitrary value writes its spaces as
# underscores, so the literal arrives as "..._rgb(80_45_5_/_0.6)" and a word
# boundary never matches between "_" and "r".
LITERAL = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgb\(\s*\d")
offenders = []
for path in components:
    body = path.read_text(encoding="utf-8")
    # <path d="M8 0C3.58…"> is geometry, not colour, and can hold anything.
    body = re.sub(r'\sd="[^"]*"', " ", body)
    # A numeric character entity is text: &#10003; is a tick, not #10003.
    body = re.sub(r"&#\d+;", " ", body)
    if LITERAL.search(body):
        offenders.append(path.relative_to(ROOT).as_posix())
check(
    "no colour literals in components",
    not offenders,
    "these write a colour instead of naming a token: " + ", ".join(offenders),
)

declared = set(re.findall(r"--color-(ir-[a-z0-9-]+):", CSS))
used = set(
    re.findall(
        r"\b(?:bg|text|border|divide|ring|decoration|fill|stroke|from|via|to|"
        r"placeholder|outline|accent|caret)-(ir-[a-z0-9-]+?)(?:/[0-9.]+)?"
        r"(?![\w-])",
        "\n".join(p.read_text(encoding="utf-8") for p in components),
    )
)
undefined = sorted(used - declared)
check(
    "every ir-* colour a component uses is defined in the theme",
    not undefined,
    "no --color-* for: " + ", ".join(undefined),
)

# The guard above only sees Tailwind utilities. An SVG attribute writes the
# variable itself (fill="var(--color-amber)"), and when that name no longer
# exists the attribute resolves to nothing: the shape paints black and neither
# the build nor the browser says a word. That is exactly how the timeline's
# dots went invisible on the dark panel after the tokens were renamed, so every
# var(--…) a component names must be defined somewhere in the stylesheet.
defined_vars = set(re.findall(r"(--[a-z0-9-]+)\s*:", CSS))
named_vars = set()
for path in components:
    named_vars |= set(re.findall(r"var\(\s*(--[a-z0-9-]+)", path.read_text(encoding="utf-8")))
# Tailwind defines --color-* and --radius-* from the @theme keys; the rest must
# appear literally. --ir-font-next-* come from next/font at runtime.
missing_vars = sorted(
    v for v in named_vars - defined_vars if not v.startswith("--ir-font-next-")
)
check(
    "every CSS variable a component names is defined",
    not missing_vars,
    "these resolve to nothing: " + ", ".join(missing_vars),
)

# A generated docs page that still points at a .md file would 404 on the site.
stale_links = []
for mdx in sorted((ROOT / "web" / "content" / "docs").glob("*.mdx")):
    body = mdx.read_text(encoding="utf-8")
    for target in re.findall(r"\]\((?!https?://|#)([^)]+)\)", body):
        if target.endswith(".md") or target.endswith(".html"):
            stale_links.append(f"{mdx.name} -> {target}")
check(
    "site docs link to routes, not repo files",
    not stale_links,
    "; ".join(stale_links[:4]),
)


# ---------------------------------------------------------------- commands
section("Slash commands")

cmd_dir = ROOT / "commands"
check("commands/ exists", cmd_dir.exists())
cmds = sorted(cmd_dir.glob("*.md")) if cmd_dir.exists() else []
check("at least one command", len(cmds) > 0, f"found {len(cmds)}")

bad_paths = []
for c in cmds:
    body = c.read_text(encoding="utf-8")
    check(f"commands/{c.name} has frontmatter", body.startswith("---"))
    fmc = body.split("---", 2)[1] if body.count("---") >= 2 else ""
    check(
        f"commands/{c.name} has a description",
        any(l.startswith("description:") for l in fmc.splitlines()),
    )
    # every ${CLAUDE_PLUGIN_ROOT}/... path a command names must exist
    for ref in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\s`)]+)", body):
        ref = ref.rstrip(".,")
        if "<" in ref or "*" in ref:
            continue  # placeholder like chains/<chain>.md
        if not (ROOT / ref).exists():
            bad_paths.append(f"{c.name} -> {ref}")
check("every CLAUDE_PLUGIN_ROOT path in a command resolves", not bad_paths, "; ".join(bad_paths[:5]))

# ----------------------------------------------------------------- summary
print("\n" + "=" * 60)
if failures:
    print(f"FAILED  {len(failures)} of {checks} checks")
    for f in failures:
        print(f"  - {f}")
    sys.exit(1)
print(f"PASSED  all {checks} checks")
