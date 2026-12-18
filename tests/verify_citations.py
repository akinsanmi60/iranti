#!/usr/bin/env python3
"""Check that every cited source in the precedent libraries still resolves.

A precedent library is only as good as its citations. Link rot is silent: an
entry keeps looking authoritative long after its source has gone.

Usage:
    python tests/verify_citations.py              # check everything
    python tests/verify_citations.py --library W  # one library
    python tests/verify_citations.py --json out.json

Exit codes:
    0  no dead links
    1  at least one link returned 404 or 410, or its host no longer resolves

Blocked responses (401/403/429) are reported but do not fail the run: plenty of
sites refuse automated clients while remaining perfectly alive. Verify those by
hand before trusting them.

Network only. Nothing here reads or sends anything about the user; the
User-Agent is generic on purpose.
"""

from __future__ import annotations

import argparse
import collections
import concurrent.futures
import json
import pathlib
import re
import socket
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
REFS = ROOT / "skills" / "iranti" / "references"

LIBRARIES = {
    "W": REFS / "precedents-wallets.md",
    "U": REFS / "precedents-upgrades.md",
    "P": REFS / "precedents-payments.md",
    "D": REFS / "precedents-agents.md",
}
EXTRA = sorted(REFS.glob("chains/*.md")) + [REFS / "attack-classes.md", REFS / "rules-of-engagement.md",
                                            # The platform judging rules this
                                            # file quotes move and get renamed;
                                            # Sherlock's human-readable page is
                                            # already a stub. Worth the weekly
                                            # check.
                                            REFS / "not-a-finding.md"]

USER_AGENT = "iranti-citation-check/1.0 (+link checker; no data collected)"
URL_RE = re.compile(r"https?://[^\s<>()\[\]`'\"]+")
TRAILING = ".,;:!?'\"`)*_"

DEAD = {404, 410}
BLOCKED = {401, 403, 429}


def extract(path: pathlib.Path) -> dict[str, list[str]]:
    """Map url -> list of entry ids that cite it."""
    out: dict[str, list[str]] = collections.defaultdict(list)
    current = path.name
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^### ([WUPD]-\d+)", line)
        if m:
            current = m.group(1)
        for url in URL_RE.findall(line):
            out[url.rstrip(TRAILING)].append(current)
    return out


def probe(url: str, timeout: float) -> tuple[str, int | None, str]:
    """Return (status_word, http_code, detail)."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return ("ok", r.status, "")
    except urllib.error.HTTPError as e:
        if e.code in (405, 501):  # HEAD unsupported, retry as GET
            try:
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    return ("ok", r.status, "")
            except urllib.error.HTTPError as e2:
                code = e2.code
            except Exception as e2:  # noqa: BLE001
                return ("error", None, type(e2).__name__)
        else:
            code = e.code
        if code in DEAD:
            return ("dead", code, "")
        if code in BLOCKED:
            return ("blocked", code, "")
        return ("other", code, "")
    except urllib.error.URLError as e:
        reason = getattr(e, "reason", e)
        if isinstance(reason, socket.gaierror):
            return ("dead", None, "host does not resolve")
        return ("error", None, str(reason)[:60])
    except Exception as e:  # noqa: BLE001
        return ("error", None, type(e).__name__)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--library", choices=sorted(LIBRARIES), help="check one library only")
    ap.add_argument("--timeout", type=float, default=15.0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--json", type=pathlib.Path, help="write a machine-readable summary here")
    args = ap.parse_args()

    paths = [LIBRARIES[args.library]] if args.library else list(LIBRARIES.values()) + EXTRA

    cites: dict[str, list[str]] = collections.defaultdict(list)
    for p in paths:
        if not p.exists():
            print(f"missing: {p}")
            continue
        for url, ids in extract(p).items():
            cites[url].extend(f"{p.stem}:{i}" for i in ids)

    urls = sorted(cites)
    print(f"Checking {len(urls)} unique citations from {len(paths)} files\n")

    results: dict[str, dict] = {}
    buckets: dict[str, list[str]] = collections.defaultdict(list)

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(probe, u, args.timeout): u for u in urls}
        done = 0
        for fut in concurrent.futures.as_completed(futures):
            url = futures[fut]
            status, code, detail = fut.result()
            results[url] = {"status": status, "code": code, "detail": detail, "cited_by": cites[url]}
            buckets[status].append(url)
            done += 1
            if done % 25 == 0:
                print(f"  ...{done}/{len(urls)}")

    print()
    for status, label in (
        ("dead", "DEAD — fix or mark the entry"),
        ("blocked", "BLOCKED — site refuses automated clients, verify by hand"),
        ("error", "UNREACHABLE — network error or timeout"),
        ("other", "UNEXPECTED STATUS"),
    ):
        group = buckets.get(status, [])
        if not group:
            continue
        print(f"{label}  ({len(group)})")
        for url in sorted(group):
            r = results[url]
            who = ", ".join(sorted(set(r["cited_by"]))[:4])
            extra = f" [{r['code']}]" if r["code"] else (f" ({r['detail']})" if r["detail"] else "")
            print(f"  {url}{extra}")
            print(f"      cited by: {who}")
        print()

    ok = len(buckets.get("ok", []))
    dead = len(buckets.get("dead", []))
    print("=" * 60)
    print(
        f"ok {ok}  ·  dead {dead}  ·  blocked {len(buckets.get('blocked', []))}"
        f"  ·  unreachable {len(buckets.get('error', []))}  ·  other {len(buckets.get('other', []))}"
    )

    if args.json:
        args.json.write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(f"wrote {args.json}")

    return 1 if dead else 0


if __name__ == "__main__":
    sys.exit(main())
