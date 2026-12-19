# -*- coding: utf-8 -*-
"""Render a hunt's report.json into the local report page.

Step 6 describes this as a hand edit: copy report/template.html, replace only
the JSON inside the report-data block, and write every `<` as `&lt;` so code
inside a finding cannot close the script tag. That is three chances to get it
wrong, and it went wrong here — examples/report.html was carrying a payload
several fields behind examples/report.json, which is the opposite of what the
example is for.

So the step is a command instead:

Paths here are relative to the skill's own directory, the folder holding
SKILL.md — this script ships inside it, so it is installed by every route.

    python tools/render_report.py <workspace>/report.json
    python tools/render_report.py examples/report.json -o examples/report.html

With no -o the page is written beside the JSON as report.html.

What it does NOT do is publish anything. The page is opened from disk; see
SKILL.md step 6, and the refusals in SECURITY.md.
"""
import argparse
import io
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# This lives inside the skill so that a copy installed on its own still finds
# its template: `npx skills add` copies this directory and nothing above it.
SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(SKILL_ROOT, "report", "template.html")

BLOCK = re.compile(
    r'(<script type="application/json" id="report-data">)(.*?)(</script>)',
    re.S)


def render(report_text, template_text):
    """Template with only the payload replaced, every `<` escaped.

    The escape is the security-relevant part: a finding that quotes Solidity
    will contain `<`, and an unescaped `</script` inside the payload ends the
    block early and drops the rest of the report into the document as markup.
    """
    if "</script" in report_text.lower():
        # Escaping handles this, but a literal closing tag in the source is
        # worth saying out loud rather than silently neutralising.
        print("note: the report contains a literal </script; it is escaped")
    payload = report_text.replace("<", "&lt;")
    if not BLOCK.search(template_text):
        raise SystemExit("template has no report-data block: %s" % TEMPLATE)
    return BLOCK.sub(lambda m: m.group(1) + "\n" + payload.strip() + "\n"
                     + m.group(3), template_text, count=1)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Render a hunt's report.json into its local report page.")
    parser.add_argument("report", help="path to the run's report.json")
    parser.add_argument("-o", "--out", default=None,
                        help="output path (default: report.html beside it)")
    parser.add_argument("--template", default=TEMPLATE,
                        help="override the template (rarely needed)")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if the output is not already up to date, "
                             "and write nothing")
    args = parser.parse_args(argv)

    report_text = io.open(args.report, encoding="utf-8").read()
    try:
        data = json.loads(report_text)
    except ValueError as exc:
        raise SystemExit("%s is not valid JSON: %s" % (args.report, exc))

    template_text = io.open(args.template, encoding="utf-8").read()
    out_text = render(report_text, template_text)

    out = args.out or os.path.join(os.path.dirname(os.path.abspath(args.report)),
                                   "report.html")

    if args.check:
        current = io.open(out, encoding="utf-8").read() if os.path.exists(out) else ""
        if current == out_text:
            print("up to date: %s" % out)
            return 0
        print("STALE: %s does not match %s rendered through the current "
              "template" % (out, args.report))
        print("  run: python tools/render_report.py %s -o %s"
              % (args.report, out))
        return 1

    with io.open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(out_text)

    counts = " · ".join(
        "%s %d" % (k, len(data.get(k) or []))
        for k in ("findings", "open", "ruledOut", "precedents"))
    print("%s\n  %s%s" % (out, counts,
                          "  (example data)" if data.get("example") else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
