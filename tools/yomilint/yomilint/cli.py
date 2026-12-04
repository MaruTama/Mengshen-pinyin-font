"""The command line: `yomilint check FONT... --spec yomilint.toml`, and
`baseline` and `diff`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional, Set

from fontTools.ttLib import TTLibError

from . import __version__
from .baseline import Key, read_baseline, split, write_baseline
from .diff import compare_fonts
from .font import UnreliableShaper
from .html_report import as_html
from .readers import DataError
from .report import as_json, as_text, diff_as_json, diff_as_text, summary
from .runner import build_context, run, run_checks, selected
from .spec import SpecError, load_spec


def _count(text: str) -> int:
    number = int(text)
    if number < 0:
        raise argparse.ArgumentTypeError(f"{text} is negative")
    return number


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yomilint",
        description="Check a font that annotates characters with their readings.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check", help="run the checks on fonts")
    check.add_argument("fonts", nargs="+", metavar="FONT")
    check.add_argument("--spec", required=True, help="the spec file (yomilint.toml)")
    check.add_argument("--format", choices=["text", "json", "html"], default="text")
    check.add_argument(
        "--limit",
        type=_count,
        default=None,
        help="how many findings of each check the text or the HTML shows "
        "(default: 10 for text, 100 for HTML, which draws the phrases among "
        "them; the JSON is never cut short)",
    )
    check.add_argument("--select", help="run only the checks whose id starts with this")
    check.add_argument(
        "--baseline",
        help="a file of known findings, which do not fail the run "
        "(default: [ignore] path of the spec)",
    )
    check.add_argument(
        "--fail-on",
        choices=["error", "warn"],
        default="error",
        help="the least severity that makes the exit code 1 (default: error)",
    )

    baseline = commands.add_parser(
        "baseline", help="save today's findings of a font as known"
    )
    baseline.add_argument("font", metavar="FONT")
    baseline.add_argument("--spec", required=True, help="the spec file (yomilint.toml)")
    baseline.add_argument("-o", "--output", required=True, help="the file to write")
    baseline.add_argument(
        "--select",
        action="append",
        help="save only the findings of the checks whose id starts with this "
        "(may be given more than once)",
    )

    diff = commands.add_parser(
        "diff", help="report what changed between two builds of a font"
    )
    diff.add_argument("old", metavar="OLD")
    diff.add_argument("new", metavar="NEW")
    diff.add_argument("--spec", required=True, help="the spec file (yomilint.toml)")
    diff.add_argument("--format", choices=["text", "json"], default="text")
    diff.add_argument(
        "--limit",
        type=_count,
        default=20,
        help="how many items of each list the text shows (default: 20; "
        "the JSON is never cut short)",
    )
    diff.add_argument(
        "--exit-code",
        action="store_true",
        help="exit 1 when the fonts differ, as git diff does",
    )
    return parser


def _check(args: argparse.Namespace) -> int:
    known: Set[Key] = set()
    path = args.baseline or load_spec(Path(args.spec)).baseline
    if path:
        known = read_baseline(Path(path))
    failed = False
    if args.format == "html" and len(args.fonts) > 1:
        print("yomilint: --format html takes one font", file=sys.stderr)
        return 2
    for font in args.fonts:
        context = None
        if args.format == "html":
            # The page draws glyphs, so it needs the font the checks read.
            context = build_context(Path(font), load_spec(Path(args.spec)))
            findings = run_checks(context, args.select)
        else:
            findings = run(Path(font), Path(args.spec), args.select)
        new, old, gone = split(findings, known, selected(args.select))
        if args.format == "html":
            print(as_html(font, new, len(old), gone, context, args.limit))
        elif args.format == "json":
            print(as_json(font, new, len(old), gone))
        else:
            print(as_text(font, new, len(old), gone, args.limit))
        counts = summary(new)
        failed = failed or counts["errors"] > 0
        if args.fail_on == "warn":
            failed = failed or counts["warnings"] > 0
    return 1 if failed else 0


def _baseline(args: argparse.Namespace) -> int:
    findings = [
        finding
        for select in args.select or [None]
        for finding in run(args.font, args.spec, select)
    ]
    write_baseline(Path(args.output), findings)
    print(f"{len({(f.check, f.subject) for f in findings})} findings saved as known")
    return 0


def _diff(args: argparse.Namespace) -> int:
    result = compare_fonts(Path(args.old), Path(args.new), Path(args.spec))
    if args.format == "json":
        print(diff_as_json(args.old, args.new, result))
    else:
        print(diff_as_text(args.old, args.new, result, args.limit))
    return 1 if args.exit_code and result.has_changes() else 0


def main(argv: Optional[List[str]] = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "diff":
            return _diff(args)
        return _check(args) if args.command == "check" else _baseline(args)
    except (SpecError, DataError, OSError, TTLibError, UnreliableShaper) as error:
        print(f"yomilint: {error}", file=sys.stderr)
        return 2
