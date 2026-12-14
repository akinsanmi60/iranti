# -*- coding: utf-8 -*-
"""Generate docs/precedents.md — the browsable catalogue of all 142 precedents.

The catalogue is derived from the precedent libraries themselves, so it cannot
drift from them: every row is parsed out of
skills/iranti/references/precedents-*.md, and tests/validate.py checks that the
generated file still lists every id.

Run from the repository root:

    python tools/build_catalog.py

Nothing here invents a fact. The "When / loss" column is copied verbatim from
the entry's own source line, and every link is a URL that appears in the entry.
Entries that are cross-references to another library are shown as such rather
than given a fabricated citation.
"""
import io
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
STOP = ("- Root cause", "- **Root cause", "- Attack steps", "- **Attack steps")


def md_escape(s):
    return s.replace("|", "\\|")


def parse(path):
    """Yield (section, id, title, meta, [urls], xref) for every entry."""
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
        yield (section, pid, title) + extract(body)


def clip(s, n=180):
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 1].rstrip(" ,;·") + "…"


def extract(body):
    """Pull the citation region out of an entry body.

    Returns (when_loss, [urls], source_text, xref). An entry whose source is
    not a URL — a DeFiHackLabs PoC path, a PDF, a back-reference to the entry
    above it — returns source_text so the catalogue says what the source is
    rather than showing a blank.
    """
    x = XREF.search("\n".join(body))
    if x:
        return "", [], "", x.group(1)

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

    src_text = ""
    if not urls:
        txt = re.sub(r"^\s*-\s*\*{0,2}Sources?:?\*{0,2}:?", "", head_text.strip())
        txt = txt.split("|")[0]
        src_text = clip(txt.strip(" .*"), 120)

    return clip(meta), urls, src_text, ""


def main():
    out = []
    out.append("# Precedent catalogue")
    out.append("")
    out.append("Every entry in the library, with its own sources, so the citations can be")
    out.append("checked before installing anything. **142 precedents, 142 cited.**")
    out.append("")
    out.append("`tests/verify_citations.py` resolves every link below weekly in CI and")
    out.append("reports genuine rot (404/410, dead host) separately from sites that merely")
    out.append("refuse automated clients. A handful of entries point at a Wayback snapshot")
    out.append("because the original page is gone — those are the archived links.")
    out.append("")
    out.append("Sources are numbered links. Where an entry's source is not a web page —")
    out.append("a DeFiHackLabs PoC file, an audit PDF, or the entry directly above it —")
    out.append("the source is named instead of linked.")
    out.append("")
    out.append("The **When / loss** column is copied from the entry's own source line.")
    out.append("Losses are as reported, and sources often disagree; where a headline figure")
    out.append("is the hole in a protocol rather than the attacker's take, the entry itself")
    out.append("distinguishes the two. A few ids are cross-references kept so older")
    out.append("references still resolve; they are marked as such.")
    out.append("")
    out.append("This page is generated by `tools/build_catalog.py` from the libraries")
    out.append("themselves — do not edit it by hand.")
    out.append("")

    totals = {}
    for fname, prefix, heading, blurb in LIBS:
        entries = list(parse(os.path.join(REFS, fname)))
        totals[prefix] = len(entries)
        out.append("---")
        out.append("")
        out.append("## %s" % heading)
        out.append("")
        out.append("%s" % blurb)
        out.append("")
        out.append("`%s-01` … `%s-%02d` · [`references/%s`](../skills/iranti/references/%s)"
                   % (prefix, prefix, len(entries), fname, fname))
        out.append("")
        out.append("| ID | Incident | When / loss | Sources |")
        out.append("|---|---|---|---|")
        for (_section, pid, title, meta, urls, src_text, xref) in entries:
            if xref:
                cell = "same incident as **%s**" % xref
                links = "full entry under `%s`" % xref
            else:
                cell = md_escape(meta)
                if urls:
                    links = " ".join("[%d](%s)" % (n, u) for n, u in enumerate(urls, 1))
                else:
                    links = md_escape(src_text) or "—"
            out.append("| `%s` | %s | %s | %s |" % (pid, md_escape(title), cell, links))
        out.append("")

    total = sum(totals.values())
    out.append("---")
    out.append("")
    out.append("**%d precedents** — %s."
               % (total, ", ".join("%d %s" % (totals[p], p) for _f, p, _h, _b in LIBS)))
    out.append("")

    dest = os.path.join(ROOT, "docs", "precedents.md")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    io.open(dest, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    print("wrote %s (%d entries)" % (dest, total))
    return 0 if total == 142 else 1


if __name__ == "__main__":
    sys.exit(main())
