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

# ------------------------------------------------------------------ chains
section("Chain references")

for chain in CHAINS:
    path = REFS / "chains" / f"{chain}.md"
    check(f"chains/{chain}.md exists", path.exists())
    if path.exists():
        body = path.read_text(encoding="utf-8")
        check(f"chains/{chain}.md is non-trivial", len(body.splitlines()) > 40)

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

lic = (ROOT / "LICENSE")
if lic.exists():
    l = lic.read_text(encoding="utf-8")
    check("LICENSE states it is not open source", "Not open source" in l or "NOT OPEN SOURCE" in l)

# --------------------------------------------------------- internal links
section("Internal links")

docs_md = sorted((ROOT / "docs").glob("*.md")) if (ROOT / "docs").exists() else []
root_md = [ROOT / n for n in
           ("README.md", "INSTALL.md", "USAGE.md", "SECURITY.md", "CHANGELOG.md", "NOTICE.md")]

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


# ---------------------------------------------------------------- docs
section("Docs and catalogue")

for name in ("INSTALL.md", "USAGE.md", "SECURITY.md",
             "docs/architecture.md", "docs/precedents.md", "docs/checks.md",
             "docs/index.html",
             "scripts/install.sh", "scripts/install.ps1",
             "tools/build_catalog.py"):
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

for name in ("web/content/docs/index.mdx", "web/content/docs/install.mdx",
             "web/content/docs/usage.mdx", "web/content/docs/architecture.mdx",
             "web/content/docs/security.mdx", "web/content/docs/meta.json",
             "web/app/global.css", "web/README.md"):
    check(f"{name} exists", (ROOT / name).exists())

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
