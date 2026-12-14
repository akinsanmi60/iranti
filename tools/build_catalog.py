# -*- coding: utf-8 -*-
"""Generate the public catalogue pages from the precedent libraries.

Three artefacts, one source of truth:

    docs/precedents.md     every entry with its own citations
    docs/checks.md         every Target check — the questions Iranti puts to code
    docs/index.html        the same data with a search box, no server needed
    web/data/library.json  the same data again, for the website to build from

All three are derived from skills/iranti/references/precedents-*.md, so none of
them can drift from the libraries. tests/validate.py checks that every id still
appears in each, and CI regenerates them and fails on a diff.

Run from the repository root:

    python tools/build_catalog.py

Nothing here invents a fact. The "When / loss" column is copied verbatim from
the entry's own source line, every link is a URL that appears in the entry, and
every check is the entry's own Target check. Entries that are cross-references
to another library are shown as such rather than given a fabricated citation.
"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REFS = os.path.join(ROOT, "skills", "iranti", "references")

LIBS = [
    ("precedents-wallets.md", "W", "Wallets, passkeys and signatures",
     "Passkey and WebAuthn verifiers, P-256 and RSA, signature malleability, "
     "smart-account validation."),
    ("precedents-upgrades.md", "U", "Upgrades, initialisation and access control",
     "Proxies and implementations, initialisers, factories, role grants, admin keys."),
    ("precedents-payments.md", "P", "Payments, tokens and accounting",
     "Token semantics, fee maths, accounting drift, name registries and resolution."),
    ("precedents-agents.md", "D", "Delegation, limits and agents",
     "Session keys, spending limits, allowances, routers and approvals, "
     "AI-agent incidents."),
]

HEAD = re.compile(r"^### ([WUPD]-\d{2}) (.+)$")
SECTION = re.compile(r"^## (.+)$")
URL = re.compile(r"https?://[^\s;,)\]]+")
XREF = re.compile(r"Same incident as \*\*([WUPD]-\d{2})")
CHECK = re.compile(r"^-\s*\*{0,2}Target check:?\*{0,2}:?\s*(.*)$")
STOP = ("- Root cause", "- **Root cause", "- Attack steps", "- **Attack steps")


def md_escape(s):
    return s.replace("|", "\\|")


def clip(s, n=180):
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 1].rstrip(" ,;·") + "…"


def parse(path):
    """Yield one dict per entry in a precedent library."""
    lines = io.open(path, encoding="utf-8").read().splitlines()
    section = ""
    i = 0
    while i < len(lines):
        m = SECTION.match(lines[i])
        if m:
            section = m.group(1).strip()
        h = HEAD.match(lines[i])
        if not h:
            i += 1
            continue
        pid, title = h.group(1), h.group(2).strip()
        body = []
        i += 1
        while i < len(lines) and not HEAD.match(lines[i]) and not SECTION.match(lines[i]):
            body.append(lines[i])
            i += 1
        entry = extract(body)
        entry.update(id=pid, title=title, section=re.sub(r"^[A-Z]\.\s*", "", section))
        yield entry


def extract(body):
    """Pull the citation region, the Target check and any cross-reference out.

    An entry whose source is not a URL — a DeFiHackLabs PoC path, an audit PDF,
    a back-reference to the entry above it — carries source_text, so the
    catalogue says what the source is rather than showing a blank.
    """
    x = XREF.search("\n".join(body))
    if x:
        return {"meta": "", "urls": [], "source_text": "", "xref": x.group(1), "check": ""}

    head = []
    for ln in body:
        if any(ln.startswith(s) for s in STOP):
            break
        head.append(ln)
    head_text = "\n".join(head)

    urls = []
    for u in URL.findall(head_text):
        u = u.rstrip(".")
        if u not in urls:
            urls.append(u)

    # "When / loss" — from the single-line "- Source: <urls> | <date> | <loss>"
    # form. Severity fields are deliberately dropped: several carry a paragraph
    # of reasoning about what a report did and did not rate, and clipping that
    # in an index would misrepresent it. It stays in the entry.
    meta = ""
    for ln in head:
        if ln.startswith("- Source") and "|" in ln:
            fields = [f.strip() for f in ln.split("|")[1:] if f.strip()]
            meta = " · ".join(f for f in fields if not f.lower().startswith("severity"))
            break
    if not meta:
        # the multi-line "- **Dates and losses:**" form
        grab = False
        picked = []
        for ln in head:
            if ln.strip().startswith("- **Dates and losses"):
                grab = True
                continue
            if grab:
                if ln.strip().startswith("- **"):
                    break
                if ln.strip().startswith("-"):
                    picked.append(ln.strip().lstrip("- ").rstrip("."))
        meta = " · ".join(picked)

    source_text = ""
    if not urls:
        txt = re.sub(r"^\s*-\s*\*{0,2}Sources?:?\*{0,2}:?", "", head_text.strip())
        txt = txt.split("|")[0]
        source_text = clip(txt.strip(" .*"), 120)

    # The Target check. Three shapes appear in the libraries: the text on the
    # same line, a wrapped paragraph under it, or a nested list of questions
    # (common in precedents-agents.md). Continuation is anything indented;
    # the next unindented "- " bullet ends it. Nested questions are joined
    # with a separator so they stay readable as separate questions.
    check = ""
    for n, ln in enumerate(body):
        m = CHECK.match(ln)
        if not m:
            continue
        parts = [p for p in [m.group(1).strip()] if p]
        for cont in body[n + 1:]:
            if not cont.strip():
                break
            if not cont.startswith((" ", "\t")):
                break
            piece = cont.strip()
            if piece.startswith("- "):
                parts.append(piece[2:].strip())
            elif parts:
                parts[-1] = (parts[-1] + " " + piece).strip()
            else:
                parts.append(piece)
        check = " · ".join(" ".join(p.split()) for p in parts if p)
        break

    return {"meta": clip(meta), "urls": urls, "source_text": source_text,
            "xref": "", "check": " ".join(check.split())}


def load_all():
    data = []
    for fname, prefix, heading, blurb in LIBS:
        entries = list(parse(os.path.join(REFS, fname)))
        data.append({"file": fname, "prefix": prefix, "heading": heading,
                     "blurb": blurb, "entries": entries})
    return data


# ------------------------------------------------------------------ classes

CLASSES_PATH = os.path.join(REFS, "attack-classes.md")


def load_classes():
    """The attack-class taxonomy, as (heading, [bullets])."""
    out = []
    cur = None
    for ln in io.open(CLASSES_PATH, encoding="utf-8").read().splitlines():
        if ln.startswith("## "):
            cur = (ln[3:].strip(), [])
            out.append(cur)
        elif ln.startswith("- ") and cur is not None:
            cur[1].append(ln[2:].strip())
    return out


# ------------------------------------------------------------------ writers

def write(path, text):
    dest = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    io.open(dest, "w", encoding="utf-8", newline="\n").write(text)
    return dest


def build_precedents(data):
    o = []
    o.append("# Precedent catalogue")
    o.append("")
    o.append("Every entry in the library, with its own sources, so the citations can be")
    o.append("checked before installing anything. **142 precedents, 142 cited.**")
    o.append("")
    o.append("Looking for what Iranti actually *asks* about a codebase? That is the")
    o.append("[check catalogue](checks.md). Prefer a search box? [index.html](index.html)")
    o.append("holds both and runs from disk.")
    o.append("")
    o.append("`tests/verify_citations.py` resolves every link below weekly in CI and")
    o.append("reports genuine rot (404/410, dead host) separately from sites that merely")
    o.append("refuse automated clients. A handful of entries point at a Wayback snapshot")
    o.append("because the original page is gone — those are the archived links.")
    o.append("")
    o.append("Sources are numbered links. Where an entry's source is not a web page —")
    o.append("a DeFiHackLabs PoC file, an audit PDF, or the entry directly above it —")
    o.append("the source is named instead of linked.")
    o.append("")
    o.append("The **When / loss** column is copied from the entry's own source line.")
    o.append("Losses are as reported, and sources often disagree; where a headline figure")
    o.append("is the hole in a protocol rather than the attacker's take, the entry itself")
    o.append("distinguishes the two. A few ids are cross-references kept so older")
    o.append("references still resolve; they are marked as such.")
    o.append("")
    o.append("This page is generated by `tools/build_catalog.py` from the libraries")
    o.append("themselves — do not edit it by hand.")
    o.append("")

    for lib in data:
        o.append("---")
        o.append("")
        o.append("## %s" % lib["heading"])
        o.append("")
        o.append(lib["blurb"])
        o.append("")
        o.append("`%s-01` … `%s-%02d` · [`references/%s`](../skills/iranti/references/%s)"
                 % (lib["prefix"], lib["prefix"], len(lib["entries"]), lib["file"], lib["file"]))
        o.append("")
        o.append("| ID | Incident | When / loss | Sources |")
        o.append("|---|---|---|---|")
        for e in lib["entries"]:
            if e["xref"]:
                cell = "same incident as **%s**" % e["xref"]
                links = "full entry under `%s`" % e["xref"]
            else:
                cell = md_escape(e["meta"])
                if e["urls"]:
                    links = " ".join("[%d](%s)" % (n, u) for n, u in enumerate(e["urls"], 1))
                else:
                    links = md_escape(e["source_text"]) or "—"
            o.append("| `%s` | %s | %s | %s |" % (e["id"], md_escape(e["title"]), cell, links))
        o.append("")

    total = sum(len(l["entries"]) for l in data)
    o.append("---")
    o.append("")
    o.append("**%d precedents** — %s."
             % (total, ", ".join("%d %s" % (len(l["entries"]), l["prefix"]) for l in data)))
    o.append("")
    return "\n".join(o)


def build_checks(data, classes):
    o = []
    o.append("# Check catalogue")
    o.append("")
    o.append("Every question Iranti puts to a target's code.")
    o.append("")
    o.append("Each precedent ends with a **Target check** — a question, not a pattern.")
    o.append("That is the field the sweep consumes: the question is asked of the target,")
    o.append("and the answer becomes one of four verdicts (**confirmed** with a passing")
    o.append("exploit test, **ruled out** with the line that stops it, **open** with what")
    o.append("proof is missing, or **n/a** with the named feature the target lacks).")
    o.append("No row is ever left blank.")
    o.append("")
    o.append("Search this page for what your target does — `session key`, `CREATE2`,")
    o.append("`permit`, `guardian`, `paymaster`, `blacklist` — and you have the questions")
    o.append("to put to it. For the incidents and their sources, see the")
    o.append("[precedent catalogue](precedents.md); for a search box,")
    o.append("[index.html](index.html).")
    o.append("")
    o.append("This page is generated by `tools/build_catalog.py` from the libraries")
    o.append("themselves — do not edit it by hand.")
    o.append("")
    o.append("---")
    o.append("")
    o.append("## The attack classes")
    o.append("")
    o.append("Before the precedents, one hypothesis per entry point for each class the")
    o.append("target touches. From")
    o.append("[`references/attack-classes.md`](../skills/iranti/references/attack-classes.md).")
    o.append("")
    for heading, bullets in classes:
        o.append("**%s**" % heading)
        o.append("")
        for b in bullets:
            o.append("- %s" % b)
        o.append("")

    for lib in data:
        real = [e for e in lib["entries"] if not e["xref"]]
        o.append("---")
        o.append("")
        o.append("## %s" % lib["heading"])
        o.append("")
        o.append("%d checks · [`references/%s`](../skills/iranti/references/%s)"
                 % (len(real), lib["file"], lib["file"]))
        o.append("")
        current = None
        for e in real:
            if e["section"] and e["section"] != current:
                current = e["section"]
                o.append("### %s" % current)
                o.append("")
                o.append("| ID | Looks for | The question asked |")
                o.append("|---|---|---|")
            elif current is None:
                current = ""
                o.append("| ID | Looks for | The question asked |")
                o.append("|---|---|---|")
            o.append("| `%s` | %s | %s |"
                     % (e["id"], md_escape(e["title"]), md_escape(e["check"]) or "—"))
        o.append("")

    total = sum(len([e for e in l["entries"] if not e["xref"]]) for l in data)
    o.append("---")
    o.append("")
    o.append("**%d checks** across 142 precedents — the other %d ids are")
    o.append("cross-references to the full entry in another library.")
    o[-2] = o[-2] % (total, 142 - total)
    o.append("")
    return "\n".join(o)


PAGE = """<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Iranti — search the library</title>
<style>
  :root {
    color-scheme: light dark;
    --bg: #ffffff; --fg: #1b1a24; --dim: #5d5870; --line: #e3e1ea;
    --chip: #f4f3f7; --amber: #9a6b14; --mono: ui-monospace, SFMono-Regular, Consolas, monospace;
  }
  @media (prefers-color-scheme: dark) {
    :root { --bg: #0e0d13; --fg: #ececf2; --dim: #9a94a8; --line: #26242f;
            --chip: #1a1822; --amber: #e0a33e; }
  }
  * { box-sizing: border-box }
  body { margin: 0; background: var(--bg); color: var(--fg);
         font: 15px/1.55 ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; }
  .wrap { max-width: 1040px; margin: 0 auto; padding: 32px max(16px, 4vw) 72px }
  h1 { font-size: 28px; letter-spacing: -.6px; margin: 0 0 6px }
  .sub { color: var(--dim); margin: 0 0 22px }
  .sub a { color: inherit }
  .bar { position: sticky; top: 0; background: var(--bg); padding: 12px 0 10px;
         border-bottom: 1px solid var(--line); z-index: 2 }
  input[type=search] { width: 100%; padding: 11px 13px; font: inherit; color: inherit;
         background: var(--chip); border: 1px solid var(--line); border-radius: 9px }
  input[type=search]:focus { outline: 2px solid var(--amber); outline-offset: 1px }
  .filters { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 10px; align-items: center }
  button { font: inherit; color: inherit; background: var(--chip); cursor: pointer;
           border: 1px solid var(--line); border-radius: 999px; padding: 4px 12px }
  button[aria-pressed=true] { border-color: var(--amber); color: var(--amber); font-weight: 600 }
  .count { color: var(--dim); font-size: 13px; margin-left: auto }
  .hit { padding: 16px 0; border-bottom: 1px solid var(--line) }
  .hid { display: none }
  .id { font-family: var(--mono); font-size: 12.5px; color: var(--amber); font-weight: 700 }
  .ttl { font-weight: 600; margin: 3px 0 7px }
  .q { margin: 0 0 8px }
  .q b { color: var(--dim); font-weight: 600; font-size: 12px; letter-spacing: .06em;
         text-transform: uppercase; display: block; margin-bottom: 2px }
  .meta { color: var(--dim); font-size: 13px }
  .meta a { color: var(--amber) }
  mark { background: color-mix(in srgb, var(--amber) 30%, transparent); color: inherit;
         border-radius: 2px; padding: 0 1px }
  code { font-family: var(--mono); font-size: .9em; background: var(--chip);
         border: 1px solid var(--line); border-radius: 4px; padding: 0 4px }
  .none { padding: 40px 0; color: var(--dim) }
  footer { margin-top: 28px; color: var(--dim); font-size: 13px }
  footer a { color: var(--amber) }
</style>
<div class="wrap">
  <h1>Iranti — search the library</h1>
  <p class="sub">__TOTAL__ precedents, every one cited. Search the incidents, the questions
     Iranti asks, or an id. Runs entirely in this file — no server, no network.
     Plain-markdown versions: <a href="precedents.md">precedents</a> ·
     <a href="checks.md">checks</a>.</p>

  <div class="bar">
    <input type="search" id="q" placeholder="session key, CREATE2, permit, guardian, paymaster, W-04…"
           autocomplete="off" autofocus>
    <div class="filters" id="f">
      <button data-p="" aria-pressed="true">All</button>
      <button data-p="W" aria-pressed="false">Wallets</button>
      <button data-p="U" aria-pressed="false">Upgrades</button>
      <button data-p="P" aria-pressed="false">Payments</button>
      <button data-p="D" aria-pressed="false">Delegation</button>
      <span class="count" id="n"></span>
    </div>
  </div>

  <div id="list"></div>
  <div class="none hid" id="none">Nothing matches. Try a weaker word — the checks are
    written in the target's language, not the attack's.</div>

  <footer>Generated by <code>tools/build_catalog.py</code> from the precedent libraries.
    <a href="https://github.com/akinsanmi60/iranti">github.com/akinsanmi60/iranti</a></footer>
</div>
<script id="data" type="application/json">__DATA__</script>
<script>
(function () {
  var DATA = JSON.parse(document.getElementById('data').textContent);
  var list = document.getElementById('list');
  var q = document.getElementById('q'), n = document.getElementById('n');
  var none = document.getElementById('none'), prefix = '';

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }
  // the libraries are markdown, so `code spans` survive into the text
  function code(s) { return s.replace(/`([^`]+)`/g, '<code>$1</code>'); }

  function mark(s, t) {
    if (!t) return code(esc(s));
    var re = new RegExp('(' + t.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&') + ')', 'ig');
    return code(esc(s).replace(re, '<mark>$1</mark>'));
  }

  var nodes = DATA.map(function (e) {
    var d = document.createElement('div');
    d.className = 'hit';
    d.dataset.p = e.id[0];
    d.dataset.hay = (e.id + ' ' + e.title + ' ' + e.check + ' ' + e.section + ' ' +
                     e.meta + ' ' + e.urls.join(' ')).toLowerCase();
    d._e = e;
    list.appendChild(d);
    return d;
  });

  function render(d, t) {
    var e = d._e, h = '<div class="id">' + mark(e.id, t) + '</div>' +
            '<div class="ttl">' + mark(e.title, t) + '</div>';
    if (e.xref) {
      h += '<p class="q">Same incident as <b style="display:inline">' + e.xref +
           '</b> — the full entry is there.</p>';
    } else {
      if (e.check) h += '<p class="q"><b>The question asked</b>' + mark(e.check, t) + '</p>';
      var src = e.urls.length
        ? e.urls.map(function (u, i) {
            return '<a href="' + esc(u) + '" rel="noreferrer">' + (i + 1) + '</a>';
          }).join(' ')
        : esc(e.source_text || '—');
      h += '<div class="meta">' + (e.meta ? mark(e.meta, t) + ' · ' : '') +
           'sources: ' + src + '</div>';
    }
    d.innerHTML = h;
  }

  function run() {
    var t = q.value.trim().toLowerCase(), shown = 0;
    nodes.forEach(function (d) {
      var ok = (!prefix || d.dataset.p === prefix) && (!t || d.dataset.hay.indexOf(t) > -1);
      d.classList.toggle('hid', !ok);
      if (ok) { render(d, t); shown++; }
    });
    n.textContent = shown + ' of ' + DATA.length;
    none.classList.toggle('hid', shown > 0);
  }

  q.addEventListener('input', run);
  document.getElementById('f').addEventListener('click', function (ev) {
    var b = ev.target.closest('button[data-p]');
    if (!b) return;
    prefix = b.dataset.p;
    [].forEach.call(this.querySelectorAll('button'), function (x) {
      x.setAttribute('aria-pressed', x === b ? 'true' : 'false');
    });
    run();
  });
  run();
})();
</script>
"""


def build_page(data):
    flat = []
    for lib in data:
        for e in lib["entries"]:
            flat.append({
                "id": e["id"], "title": e["title"], "section": e["section"],
                "check": e["check"], "meta": e["meta"], "urls": e["urls"],
                "source_text": e["source_text"], "xref": e["xref"],
            })
    blob = json.dumps(flat, ensure_ascii=False, separators=(",", ":"))
    blob = blob.replace("</", "<\\/")  # never let a source close the script tag
    return PAGE.replace("__DATA__", blob).replace("__TOTAL__", str(len(flat)))


def build_site_data(data, classes):
    """Everything the website renders, from the same parse as the doc pages."""
    # python -I drops the script's own directory from sys.path, and the test
    # suite runs this file in isolated mode, so put it back explicitly.
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import incidents

    return {
        "note": "Generated by tools/build_catalog.py from skills/iranti/references/. "
                "Do not edit by hand.",
        "totals": {
            "precedents": sum(len(l["entries"]) for l in data),
            "checks": sum(1 for l in data for e in l["entries"] if e["check"]),
            "crossRefs": sum(1 for l in data for e in l["entries"] if e["xref"]),
            "libraries": len(data),
            "classes": len(classes),
        },
        "libraries": [
            {"prefix": l["prefix"], "heading": l["heading"], "blurb": l["blurb"],
             "file": l["file"], "count": len(l["entries"])}
            for l in data
        ],
        "entries": [
            {"id": e["id"], "title": e["title"], "section": e["section"],
             "check": e["check"], "meta": e["meta"], "urls": e["urls"],
             "sourceText": e["source_text"], "xref": e["xref"],
             "library": l["prefix"]}
            for l in data for e in l["entries"]
        ],
        "classes": [{"heading": h, "bullets": b} for h, b in classes],
        "timeline": {
            "caughtFirst": incidents.CAUGHT_FIRST,
            "events": [
                {"year": y, "month": m, "label": lab, "lossM": loss, "major": bool(show)}
                for (y, m, lab, loss, show) in incidents.EVENTS
            ],
            "arcs": [
                {"from": {"year": ya, "month": ma}, "to": {"year": yb, "month": mb},
                 "height": h, "label": lab}
                for (ya, ma, yb, mb, h, lab) in incidents.ARCS
            ],
        },
    }


# --------------------------------------------------------------- site docs

# Repo markdown -> site pages. The repo files stay the source; this rewrites
# their relative links to site routes and escapes what MDX would otherwise try
# to parse as JSX.
DOC_PAGES = [
    ("INSTALL.md", "install", "Install",
     "The plugin install, the copy install for other agents, what each one gives "
     "you, and how to verify the clone.", 1),
    ("USAGE.md", "usage", "Usage",
     "A worked hunt from scope through submission, which command does what, and "
     "how to pick a target.", 2),
    ("docs/architecture.md", "architecture", "Architecture",
     "The step-to-file map, the precedent entry format, the four-verdict model, "
     "the report pipeline, and the decisions behind them.", 3),
    ("SECURITY.md", "security", "Security posture",
     "Authorised use, every refusal the method enforces, what is out of scope by "
     "design, and how to report a problem.", 4),
]

LINK_MAP = {
    "INSTALL.md": "/docs/install",
    "USAGE.md": "/docs/usage",
    "SECURITY.md": "/docs/security",
    "README.md": "/",
    "architecture.md": "/docs/architecture",
    "docs/architecture.md": "/docs/architecture",
    "precedents.md": "/precedents",
    "docs/precedents.md": "/precedents",
    "checks.md": "/checks",
    "docs/checks.md": "/checks",
    "index.html": "/checks",
    "docs/index.html": "/checks",
}

BLOB = "https://github.com/akinsanmi60/iranti/blob/main/"
CODE_SPLIT = re.compile(r"(```.*?```|`[^`\n]*`)", re.S)


def mdx_safe(text):
    """Escape < and { outside code, which MDX would read as JSX."""
    out = []
    for i, part in enumerate(CODE_SPLIT.split(text)):
        if i % 2 == 1:
            out.append(part)
            continue
        out.append(part.replace("{", "&#123;").replace("<", "&lt;"))
    return "".join(out)


def rewrite_links(text, from_dir):
    def repl(m):
        label, target = m.group(1), m.group(2)
        if target.startswith(("http://", "https://", "#", "mailto:", "/")):
            return m.group(0)
        path, _, anchor = target.partition("#")
        key = path.lstrip("./")
        if from_dir == "docs" and "/" not in key:
            key = "docs/" + key
        dest = LINK_MAP.get(key) or LINK_MAP.get(path.lstrip("./"))
        if dest is None:
            dest = BLOB + key
        return "[%s](%s%s)" % (label, dest, ("#" + anchor) if anchor and dest.startswith("/") else "")

    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl, text)


def build_docs():
    written = []
    for src, slug, title, desc, order in DOC_PAGES:
        path = os.path.join(ROOT, src)
        body = io.open(path, encoding="utf-8").read()
        # the repo file opens with its own H1; the site layout supplies one
        body = re.sub(r"\A#\s+.*?\n", "", body, count=1).lstrip("\n")
        body = rewrite_links(body, os.path.dirname(src))
        body = mdx_safe(body)
        page = "---\ntitle: %s\ndescription: %s\n---\n\n%s" % (
            title, desc.replace(":", " -"), body)
        write("web/content/docs/%s.mdx" % slug, page)
        written.append((order, slug, title))
    return written


def build_docs_index(totals):
    return """---
title: Iranti
description: A security skill for AI coding agents - what it is, and what it refuses to do.
---

**ìrántí** — Yoruba: *memory*.

Iranti is a bug-hunting method for smart contracts, packaged as a skill an AI
coding agent loads. It works on any repo, on any supported chain.

Most agents hunt by pattern-matching against a vague memory of "common
vulnerabilities" and then reporting whatever looks suspicious. That produces
noise, and noise gets accounts banned from bounty platforms.

Iranti does three things differently.

**It remembers %d specific real incidents.** Each one carries a cited source, a
reconstructed attack, and a generalised vulnerable pattern. Every precedent gets
an explicit verdict — confirmed, ruled out, open, or n/a. Nothing is skipped
silently. You can read all of them, with their sources, at
[/precedents](/precedents) without installing anything.

**It refuses to call anything a finding without a passing exploit test.** "This
looks odd" is not a finding. The test must show the attack succeeding on the
current code and assert the damage.

**It reads the rules before it reads the code.** Scope, payout table, known
issues and disclosure terms are filled in first — because an out-of-scope
finding pays nothing, and a live test voids the bounty entirely.

## Start here

- [Install](/docs/install) — the plugin, or a copy install for another agent
- [Usage](/docs/usage) — a worked hunt from scope through submission
- [Architecture](/docs/architecture) — how the pieces fit, and why
- [Security posture](/docs/security) — authorised use, and what it will not do

## The catalogues

- [All %d precedents](/precedents) with their sources
- [All %d checks](/checks) — the questions it puts to a codebase

## Honest scope

Iranti is a **method and a reference library**, not a scanner. It does not run
itself, it does not find bugs for you, and it performs no automated analysis.
What it does is make an agent hunt systematically instead of impressionistically,
and refuse to let unproven findings through. The judgement is still yours.
""" % (totals["precedents"], totals["precedents"], totals["checks"])


def main():
    data = load_all()
    total = sum(len(l["entries"]) for l in data)
    classes = load_classes()

    write("docs/precedents.md", build_precedents(data))
    write("docs/checks.md", build_checks(data, classes))
    write("docs/index.html", build_page(data))

    site = build_site_data(data, classes)
    write("web/data/library.json", json.dumps(site, ensure_ascii=False, indent=1) + "\n")

    pages = build_docs()
    write("web/content/docs/index.mdx", build_docs_index(site["totals"]))
    write("web/content/docs/meta.json", json.dumps(
        {"title": "Documentation",
         "pages": ["index"] + [slug for _o, slug, _t in sorted(pages)]},
        indent=2) + "\n")

    checks = site["totals"]["checks"]
    print("docs/precedents.md     %d entries" % total)
    print("docs/checks.md         %d checks, %d classes" % (checks, len(classes)))
    print("docs/index.html        searchable, %d entries embedded" % total)
    print("web/data/library.json  %d entries, %d timeline events"
          % (total, len(site["timeline"]["events"])))
    print("web/content/docs/      %d pages + index" % len(pages))
    return 0 if total == 142 else 1


if __name__ == "__main__":
    sys.exit(main())
