"""Findings as text for a person, or as JSON for a tool."""

from __future__ import annotations

import json
from collections import Counter
from typing import Dict, List, Optional, Sequence, Tuple

from .checks import CHECKS, ERROR, WARN, Finding, shown
from .diff import FontDiff, Readings

# A check that fails for every character would bury the rest.
SHOWN_PER_CHECK = 10


def summary(findings: List[Finding]) -> Dict[str, int]:
    counts = Counter(finding.severity for finding in findings)
    return {"errors": counts[ERROR], "warnings": counts[WARN]}


def as_text(
    font: str,
    findings: List[Finding],
    known: int = 0,
    gone: Sequence[Tuple[str, str]] = (),
    limit: Optional[int] = None,
) -> str:
    limit = SHOWN_PER_CHECK if limit is None else limit
    lines = [font]
    by_check: Dict[str, List[Finding]] = {}
    for finding in findings:
        by_check.setdefault(finding.check, []).append(finding)
    rationale = {check.id: check.rationale for check in CHECKS}
    for check_id, found in by_check.items():
        lines.append(f"  {found[0].severity} {check_id} ({len(found)})")
        lines.append(f"    {rationale.get(check_id, '')}")
        for finding in found[:limit]:
            lines.append(f"    - {finding.subject}: {finding.message}")
        if len(found) > limit:
            lines.append(f"    ... and {len(found) - limit} more")
    for check_id, subject in gone:
        lines.append(f"  known but no longer found: {check_id} {subject}")
    counts = summary(findings)
    total = f"  {counts['errors']} errors, {counts['warnings']} warnings"
    if known or gone:
        total += f", {known} known"
    lines.append(total)
    return "\n".join(lines)


def as_json(
    font: str,
    findings: List[Finding],
    known: int = 0,
    gone: Sequence[Tuple[str, str]] = (),
) -> str:
    return json.dumps(
        {
            "font": font,
            "summary": {**summary(findings), "known": known},
            "no_longer_found": [
                {"check": check_id, "subject": subject} for check_id, subject in gone
            ],
            "findings": [
                {
                    "check": finding.check,
                    "severity": finding.severity,
                    "subject": finding.subject,
                    "message": finding.message,
                }
                for finding in findings
            ],
        },
        ensure_ascii=False,
        indent=2,
    )


# ---- the difference of two fonts ---------------------------------------------


def _shown_readings(readings: Optional[Readings]) -> str:
    if readings is None:
        return "(not in the font)"
    return "/".join(shown(r) for r in readings) or "(nothing)"


def _head(items: Sequence[str], limit: int, indent: str) -> List[str]:
    lines = [f"{indent}{item}" for item in items[:limit]]
    if len(items) > limit:
        lines.append(f"{indent}... and {len(items) - limit} more")
    return lines


def _code(char: str) -> str:
    return f"U+{ord(char):04X} {char}"


def _count(count: Optional[int]) -> str:
    return "-" if count is None else str(count)


def diff_as_text(old: str, new: str, result: FontDiff, limit: int) -> str:
    """The difference as text; each list shows its first `limit` items."""
    lines = [f"{old} -> {new}"]
    lines.append(
        f"  default readings: {len(result.changed_readings)} changed, "
        f"{len(result.added_chars)} added, {len(result.removed_chars)} removed"
    )
    lines += _head(
        [
            f"{c.char}: {_shown_readings(c.old)} -> {_shown_readings(c.new)}"
            for c in result.changed_readings
        ],
        limit,
        "    - ",
    )
    for label, chars in (
        ("added", result.added_chars),
        ("removed", result.removed_chars),
    ):
        if chars:
            lines.append(f"    {label}:")
            lines += _head([_code(c) for c in chars], limit, "      - ")
    kinds = Counter(p.kind for p in result.phrases)
    lines.append(
        f"  phrases: {len(result.phrases)} changed"
        + (
            f" ({', '.join(f'{n} {k}' for k, n in sorted(kinds.items()))})"
            if kinds
            else ""
        )
    )
    lines += _head(
        [
            f"{p.kind} {p.text}: {_shown_readings(p.old)} -> "
            f"{_shown_readings(p.new)} (expected {'/'.join(p.expected)})"
            for p in result.phrases
        ],
        limit,
        "    - ",
    )
    glyphs = result.glyphs
    lines.append(
        f"  glyphs: {glyphs.old_count} -> {glyphs.new_count} "
        f"(+{len(glyphs.added)}, -{len(glyphs.removed)}); "
        f"GSUB lookups {_count(glyphs.old_lookups)} -> {_count(glyphs.new_lookups)}"
    )
    for label, names in (("added", glyphs.added), ("removed", glyphs.removed)):
        if names:
            lines.append(f"    {label}:")
            lines += _head(names, limit, "      - ")
    if not result.has_changes():
        lines.append("  no difference")
    return "\n".join(lines)


def diff_as_json(old: str, new: str, result: FontDiff) -> str:
    """The whole difference as JSON: nothing is cut short."""
    glyphs = result.glyphs
    return json.dumps(
        {
            "old": old,
            "new": new,
            "summary": {
                "changed_readings": len(result.changed_readings),
                "added_chars": len(result.added_chars),
                "removed_chars": len(result.removed_chars),
                "phrases": len(result.phrases),
                "added_glyphs": len(glyphs.added),
                "removed_glyphs": len(glyphs.removed),
                "lookups_changed": glyphs.lookups_changed(),
                "changed": result.has_changes(),
            },
            "default_readings": {
                "changed": [
                    {"char": c.char, "old": list(c.old), "new": list(c.new)}
                    for c in result.changed_readings
                ],
                "added": result.added_chars,
                "removed": result.removed_chars,
            },
            "phrases": [
                {
                    "text": p.text,
                    "kind": p.kind,
                    "expected": p.expected,
                    "old": None if p.old is None else list(p.old),
                    "new": None if p.new is None else list(p.new),
                }
                for p in result.phrases
            ],
            "glyphs": {
                "old_count": glyphs.old_count,
                "new_count": glyphs.new_count,
                "added": glyphs.added,
                "removed": glyphs.removed,
                "old_lookups": glyphs.old_lookups,
                "new_lookups": glyphs.new_lookups,
            },
        },
        ensure_ascii=False,
        indent=2,
    )
