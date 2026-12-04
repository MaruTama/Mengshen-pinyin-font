#!/usr/bin/env python3
"""Check that a pull request title is a commit subject release-please can file.

    scripts/check_pr_title.py "fix(version): give every version its own font version"

Pull requests are squash-merged, so the title becomes the commit on master.
release-please reads its type to pick the changelog section and the next
version; a title with no type, or a type it does not know, is left out of the
changelog without any error. The types are read from
release-please-config.json, so the two cannot drift apart.
"""

import json
import re
import sys
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / "release-please-config.json"


def known_types() -> list[str]:
    sections = json.loads(CONFIG.read_text(encoding="utf-8"))["changelog-sections"]
    return [section["type"] for section in sections]


def problem(title: str) -> str | None:
    types = known_types()
    match = re.fullmatch(r"([^(:!\s]+)(\([^()\s]+\))?(!)?: (\S.*)", title)
    if match and match.group(1) in types:
        return None
    return (
        f"pull request title is not `type(scope): subject`: {title!r}\n"
        f"  type must be one of: {', '.join(types)} "
        "(from release-please-config.json; lower case)\n"
        "  the scope is optional; a colon and one space come before the subject\n"
        "  e.g. `fix(handwritten): raise the pinyin clear of tall characters`\n"
        "  feat -> minor version, data/fix -> patch, the hidden types -> no release"
    )


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"usage: {argv[0]} TITLE", file=sys.stderr)
        return 2
    message = problem(argv[1])
    if message:
        print(message, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
