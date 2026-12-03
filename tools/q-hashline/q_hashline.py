#!/usr/bin/env python3
"""
q_hashline.py - Anchored line-hash reader, drift detector, and atomic patcher.

Zero external dependencies (Python >= 3.10 stdlib only).

Assigns each line of a text file a compact content hash (`LINE#HH`, e.g. `42#ZP`)
using an unambiguous 16-character alphabet. Before applying any edit, every
referenced anchor is verified against the current file on disk: if the file
drifted, the edit is rejected atomically (exit 2) without touching disk.

Exit codes:
  0: success (annotate / all anchors valid / edits applied).
  2: drift detected (stale hash, out-of-range line, or overlapping edits).
  1: usage error (missing file, invalid anchor syntax, bad JSON).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

ALPHABET = "ZPMQVRWSNKTXJBYH"
ANCHOR_RE = re.compile(r"^(\d+)#([A-Z]{2})$")


def line_hash(text: str) -> str:
    """Compute a deterministic 2-character content hash for a single line."""
    normalized = text.rstrip("\r\n")
    digest = hashlib.sha256(normalized.encode("utf-8")).digest()
    return ALPHABET[digest[0] >> 4] + ALPHABET[digest[0] & 0x0F]


def parse_anchor(anchor: str) -> tuple[int, str]:
    """Parse 'LINE#HH' into (1-indexed line number, 2-char hash)."""
    match = ANCHOR_RE.match(anchor.strip())
    if not match:
        raise ValueError(f"invalid anchor format {anchor!r}; expected LINE#HH (e.g. 12#ZP)")
    line_no = int(match.group(1))
    if line_no < 1:
        raise ValueError(f"line number must be >= 1 in anchor {anchor!r}")
    tag = match.group(2)
    if any(ch not in ALPHABET for ch in tag):
        raise ValueError(f"invalid hash characters in anchor {anchor!r}; alphabet is {ALPHABET}")
    return line_no, tag


def read_lines(path: Path) -> tuple[list[str], bool]:
    """Read file into lines without line endings, plus whether it ended with newline."""
    raw = path.read_text(encoding="utf-8")
    if not raw:
        return [], False
    ends_with_newline = raw.endswith("\n")
    return raw.splitlines(), ends_with_newline


def annotate_file(
    path: Path, start: int = 1, end: int | None = None
) -> list[dict[str, Any]]:
    """Return annotated line records for 1-indexed inclusive [start, end]."""
    lines, _ = read_lines(path)
    total = len(lines)
    lo = max(1, start)
    hi = total if end is None else min(total, end)
    records: list[dict[str, Any]] = []
    for idx in range(lo, hi + 1):
        text = lines[idx - 1]
        tag = line_hash(text)
        records.append({
            "line": idx,
            "hash": tag,
            "anchor": f"{idx}#{tag}",
            "text": text,
        })
    return records


def verify_anchors(path: Path, anchors: list[str]) -> dict[str, Any]:
    """Verify every anchor against the current file on disk."""
    lines, _ = read_lines(path)
    total = len(lines)
    mismatches: list[dict[str, Any]] = []
    for raw_anchor in anchors:
        line_no, expected_tag = parse_anchor(raw_anchor)
        if line_no > total:
            mismatches.append({
                "anchor": raw_anchor,
                "reason": "out-of-range",
                "line": line_no,
                "total_lines": total,
            })
            continue
        actual_text = lines[line_no - 1]
        actual_tag = line_hash(actual_text)
        if actual_tag != expected_tag:
            mismatches.append({
                "anchor": raw_anchor,
                "reason": "hash-mismatch",
                "line": line_no,
                "expected_hash": expected_tag,
                "actual_hash": actual_tag,
                "actual_anchor": f"{line_no}#{actual_tag}",
                "actual_text": actual_text,
            })
    return {
        "file": str(path),
        "checked": len(anchors),
        "valid": len(mismatches) == 0,
        "mismatches": mismatches,
    }


def apply_edits(
    path: Path, edits: list[dict[str, Any]], dry_run: bool = False
) -> dict[str, Any]:
    """Verify all anchors and apply anchored edits atomically (bottom-to-top)."""
    if not edits:
        raise ValueError("at least one edit is required")

    lines, ends_with_newline = read_lines(path)
    anchors_to_check: list[str] = []
    parsed_spans: list[tuple[int, int, list[str]]] = []

    for edit in edits:
        start_anchor = edit.get("anchor")
        if not isinstance(start_anchor, str):
            raise ValueError("each edit must contain a string 'anchor'")
        end_anchor = edit.get("end_anchor") or start_anchor
        if not isinstance(end_anchor, str):
            raise ValueError("'end_anchor' must be a string when provided")
        replacement = edit.get("replace")
        if not isinstance(replacement, str):
            raise ValueError("each edit must contain a string 'replace'")

        start_line, _ = parse_anchor(start_anchor)
        end_line, _ = parse_anchor(end_anchor)
        if end_line < start_line:
            raise ValueError(f"end_anchor line {end_line} precedes anchor line {start_line}")

        anchors_to_check.append(start_anchor)
        if end_anchor != start_anchor:
            anchors_to_check.append(end_anchor)
        replacement_lines = [] if replacement == "" else replacement.splitlines()
        parsed_spans.append((start_line, end_line, replacement_lines))

    # Reject overlapping edit ranges before touching anything
    ordered = sorted(parsed_spans, key=lambda item: (item[0], item[1]))
    for idx in range(len(ordered) - 1):
        if ordered[idx][1] >= ordered[idx + 1][0]:
            return {
                "file": str(path),
                "applied": False,
                "dry_run": dry_run,
                "reason": "overlapping-edits",
                "mismatches": [{
                    "reason": "overlapping-edits",
                    "first_range": [ordered[idx][0], ordered[idx][1]],
                    "second_range": [ordered[idx + 1][0], ordered[idx + 1][1]],
                }],
            }

    verification = verify_anchors(path, anchors_to_check)
    if not verification["valid"]:
        return {
            "file": str(path),
            "applied": False,
            "dry_run": dry_run,
            "reason": "drift-detected",
            "mismatches": verification["mismatches"],
        }

    # Apply bottom-to-top so earlier line numbers stay unaffected
    new_lines = list(lines)
    for start_line, end_line, replacement_lines in sorted(
        parsed_spans, key=lambda item: item[0], reverse=True
    ):
        new_lines[start_line - 1 : end_line] = replacement_lines

    rendered = "\n".join(new_lines)
    if new_lines and (ends_with_newline or not lines):
        rendered += "\n"

    if not dry_run:
        fd, tmp_name = tempfile.mkstemp(prefix=".q_hashline_", dir=str(path.parent))
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(rendered)
            os.replace(tmp_path, path)
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink()
            raise

    return {
        "file": str(path),
        "applied": not dry_run,
        "dry_run": dry_run,
        "edits_count": len(edits),
        "lines_before": len(lines),
        "lines_after": len(new_lines),
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Anchored line-hash reader, drift detector, and atomic patcher."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_ann = sub.add_parser("annotate", help="Print file lines with LINE#HH anchors.")
    p_ann.add_argument("file", help="Target file path.")
    p_ann.add_argument("--start", type=int, default=1, help="1-indexed start line.")
    p_ann.add_argument("--end", type=int, default=None, help="1-indexed end line.")
    p_ann.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_ver = sub.add_parser("verify", help="Verify LINE#HH anchors against disk.")
    p_ver.add_argument("file", help="Target file path.")
    p_ver.add_argument("--anchor", action="append", required=True, help="LINE#HH anchor.")
    p_ver.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_app = sub.add_parser("apply", help="Apply anchored edits atomically if no drift.")
    p_app.add_argument("file", help="Target file path.")
    p_app.add_argument("--anchor", default=None, help="Start LINE#HH anchor.")
    p_app.add_argument("--end-anchor", default=None, help="Optional inclusive end LINE#HH.")
    p_app.add_argument("--replace", default=None, help="Replacement text (empty deletes).")
    p_app.add_argument("--edits-json", default=None, help="JSON file with list of edits.")
    p_app.add_argument("--dry-run", action="store_true", help="Validate without writing.")
    p_app.add_argument("--json", action="store_true", help="Emit JSON output.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    target = Path(args.file)
    if not target.is_file():
        print(f"error: file not found: {target}", file=sys.stderr)
        return 1

    try:
        if args.command == "annotate":
            records = annotate_file(target, start=args.start, end=args.end)
            if args.json:
                print(json.dumps(records, indent=2))
            else:
                for rec in records:
                    print(f"{rec['anchor']}: {rec['text']}")
            return 0

        if args.command == "verify":
            report = verify_anchors(target, args.anchor)
            if args.json:
                print(json.dumps(report, indent=2))
            elif report["valid"]:
                print(f"OK: {report['checked']} anchor(s) valid in {target}")
            else:
                print(f"DRIFT: {len(report['mismatches'])} stale anchor(s) in {target}")
                for item in report["mismatches"]:
                    print(f"  - {item['anchor']} ({item['reason']})")
            return 0 if report["valid"] else 2

        if args.command == "apply":
            if args.edits_json:
                edits_data = json.loads(Path(args.edits_json).read_text(encoding="utf-8"))
                if not isinstance(edits_data, list):
                    raise ValueError("--edits-json must contain a JSON array of edits")
            elif args.anchor is not None and args.replace is not None:
                edits_data = [{
                    "anchor": args.anchor,
                    "end_anchor": args.end_anchor,
                    "replace": args.replace,
                }]
            else:
                raise ValueError("provide either --edits-json or both --anchor and --replace")

            result = apply_edits(target, edits_data, dry_run=args.dry_run)
            if args.json:
                print(json.dumps(result, indent=2))
            elif result.get("mismatches"):
                print(f"DRIFT: refused to edit {target} ({result['reason']})")
            else:
                verb = "DRY-RUN OK" if args.dry_run else "APPLIED"
                print(f"{verb}: {result['edits_count']} edit(s) to {target}")
            return 2 if result.get("mismatches") else 0
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
