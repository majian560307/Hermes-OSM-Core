#!/usr/bin/env python3
"""Asserted batch replace for script-lock corrections.

Every fix declares the exact number of hits it must find; one mismatch aborts
the whole batch so a typo can never land silently. After writing the output,
the script re-reads both files and prints a diff summary separating
substantive edits from punctuation-only edits.

Usage:
    python asserted_replace.py SRC OUT --fixes fixes.json
    python asserted_replace.py SRC OUT --fixes fixes.json --dry-run

fixes.json is a list of objects: {"old": "...", "new": "...", "count": 3, "why": "..."}
"""
from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from pathlib import Path

PUNCT = set("，。、；：？！“”‘’（）—…《》「」『』,.;:?!\"'()<>-~·")


def _strip_punct(s: str) -> str:
    return "".join(ch for ch in s if not (ch in PUNCT or unicodedata.category(ch).startswith("P")))


def apply_fixes(text: str, fixes: list[dict]) -> tuple[str, list[dict]]:
    """Apply fixes in order; raise ValueError on any count mismatch (no partial write)."""
    report = []
    for i, fx in enumerate(fixes):
        old, new, want = fx["old"], fx["new"], int(fx["count"])
        got = text.count(old)
        if got != want:
            raise ValueError(f"fix #{i}: expected {want} hits, found {got}: {old!r}")
        if old:
            text = text.replace(old, new)
        report.append({"index": i, "old": old, "new": new, "hits": got, "why": fx.get("why", "")})
    return text, report


def diff_summary(old_lines: list[str], new_lines: list[str]) -> dict:
    substantive, punctuation = [], []
    for n, (a, b) in enumerate(zip(old_lines, new_lines), 1):
        if a == b:
            continue
        if _strip_punct(a) == _strip_punct(b):
            punctuation.append(n)
        else:
            substantive.append(n)
    return {
        "lines_total": len(new_lines),
        "line_count_changed": len(old_lines) != len(new_lines),
        "substantive_lines": substantive,
        "punctuation_only_lines": punctuation,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--fixes", required=True, help="JSON list of {old,new,count,why}")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    src, out = Path(args.src), Path(args.out)
    if src.resolve() == out.resolve():
        print("refusing to overwrite the source in place (source is read-only)", file=sys.stderr)
        return 2

    fixes = json.loads(Path(args.fixes).read_text(encoding="utf-8"))
    original = src.read_text(encoding="utf-8")
    try:
        updated, report = apply_fixes(original, fixes)
    except ValueError as exc:
        print(f"ABORT: {exc}", file=sys.stderr)
        return 1

    summary = diff_summary(original.splitlines(), updated.splitlines())
    print(json.dumps({"fixes": report, "diff": summary}, ensure_ascii=False, indent=2))
    if summary["line_count_changed"]:
        print("WARNING: line count changed — replacements spanned newlines", file=sys.stderr)
    if args.dry_run:
        return 0
    out.write_text(updated, encoding="utf-8")
    print(f"wrote {out} ({len(updated)} chars)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
