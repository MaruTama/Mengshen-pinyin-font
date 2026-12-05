#!/usr/bin/env python
"""Check that listed phrases keep their readings when they meet in a text.

    python .claude/skills/phrase-interference/scripts/check.py --fonts DIR

DIR holds han_serif.ttf and handwritten.ttf built from this checkout
(`scripts/run.sh` builds them and calls this).

Property: when every listed phrase that occurs in a text agrees on the reading
of each character, the font shows those readings, and the default reading for
every character no phrase covers.

Scope (every text in it is shaped with HarfBuzz on each font):

- each phrase of res/phonics/duo_yin_zi/phrases.txt alone
- each text made of two phrases where the end of one is the start of the other
  (处分 + 分外 -> 处分外), a phrase overlapped with itself included

A phrase inside a longer phrase of the same text is overruled by the longer
one (着手 inside 背着手). A text where two phrases that are not nested disagree
on a character has no agreed reading; it is counted as `ambiguous` and not
checked.

The violations the fonts have today are in known-findings.tsv next to the
skill. Exit 0 when the violations found are exactly those, 1 when a text is
newly violated or a known one now reads right, 2 on bad input.
"""

# cspell:words uharfbuzz

from __future__ import annotations

import argparse
import collections
import sys
from pathlib import Path
from typing import NamedTuple

SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL.parents[2]
sys.path.insert(0, str(ROOT / "res" / "phonics" / "duo_yin_zi" / "scripts"))
sys.path.insert(0, str(SKILL.parent / "reading-triage" / "scripts"))

import phrase_source  # noqa: E402
from phrase_check import Shaper  # noqa: E402

STYLES = ("han_serif", "handwritten")
KNOWN = SKILL / "known-findings.tsv"
KNOWN_HEADER = "# text\texpected\tshown\tphrases (regenerate with --write-known)\n"


class Occurrence(NamedTuple):
    at: int
    phrase: phrase_source.Phrase

    @property
    def end(self) -> int:
        return self.at + len(self.phrase.text)


class Violation(NamedTuple):
    text: str
    expected: tuple[str, ...]
    shown: tuple[str | None, ...]
    occurrences: tuple[Occurrence, ...]


def texts_in_scope(phrases: list[phrase_source.Phrase]) -> list[str]:
    """Each phrase, then each union of two phrases that overlap end to start."""
    texts = dict.fromkeys(p.text for p in phrases)
    by_prefix: dict[str, list[str]] = collections.defaultdict(list)
    for p in phrases:
        for size in range(1, len(p.text)):
            by_prefix[p.text[:size]].append(p.text)
    for p in phrases:
        for size in range(1, len(p.text)):
            for other in by_prefix.get(p.text[-size:], ()):
                texts.setdefault(p.text + other[size:])
    return list(texts)


def maximal_occurrences(
    text: str, by_text: dict[str, phrase_source.Phrase], longest: int
) -> list[Occurrence]:
    """Listed phrases in `text`, without those inside a longer one."""
    found = [
        Occurrence(at, by_text[text[at : at + size]])
        for at in range(len(text))
        for size in range(1, min(longest, len(text) - at) + 1)
        if text[at : at + size] in by_text
    ]
    return [
        o
        for o in found
        if not any(n != o and n.at <= o.at and o.end <= n.end for n in found)
    ]


def agreed_readings(
    text: str, occurrences: list[Occurrence], table: phrase_source.Table
) -> tuple[str, ...] | None:
    """The reading every phrase agrees on per character; None if they disagree."""
    claims: list[set[str]] = [set() for _ in text]
    for occurrence in occurrences:
        for offset, reading in enumerate(occurrence.phrase.readings):
            claims[occurrence.at + offset].add(reading)
    if any(len(claim) > 1 for claim in claims):
        return None
    return tuple(
        next(iter(claim)) if claim else table[char][phrase_source.DEFAULT_READING]
        for claim, char in zip(claims, text)
    )


def check_font(font: Path, phrases, table) -> tuple[list[Violation], dict[str, int]]:
    shaper = Shaper(font, table)
    in_font = {chr(code) for code in shaper.tt.getBestCmap()}
    by_text = {p.text: p for p in phrases}
    longest = max(len(text) for text in by_text)
    counts: collections.Counter[str] = collections.Counter()
    violations = []
    for text in texts_in_scope(phrases):
        if not set(text) <= in_font:
            counts["not in the font"] += 1
            continue
        occurrences = maximal_occurrences(text, by_text, longest)
        expected = agreed_readings(text, occurrences, table)
        if expected is None:
            counts["ambiguous"] += 1
            continue
        counts["checked"] += 1
        shown = tuple(shaper.shape(text))
        wrong = len(shown) != len(text) or any(
            len(table[char]) > 1 and got != want
            for char, want, got in zip(text, expected, shown)
        )
        if wrong:
            violations.append(Violation(text, expected, shown, tuple(occurrences)))
    return violations, dict(counts)


def kinds(phrases, table) -> dict[str, str]:
    result = phrase_source.classify(phrases, table)
    kind = {p.text: "single, lookup_rclt_0" for p in result.single}
    kind.update({p.text: "multi, lookup_rclt_1" for p in result.multi})
    kind.update(
        {p.text: "overlap, lookup_rclt_2" for family in result.overlap for p in family}
    )
    return kind


def describe(violation: Violation, kind: dict[str, str]) -> str:
    parts = " and ".join(
        f"{o.phrase.text} {'/'.join(o.phrase.readings)} ({kind[o.phrase.text]})"
        for o in violation.occurrences
    )
    agree = "They agree, so it" if len(violation.occurrences) > 1 else "It"
    return (
        f"{violation.text}: holds {parts}. {agree} should read "
        f"{'/'.join(violation.expected)}, but the font shows "
        f"{'/'.join(r or '-' for r in violation.shown)}."
    )


def known_line(violation: Violation) -> str:
    return "\t".join(
        (
            violation.text,
            "/".join(violation.expected),
            "/".join(r or "-" for r in violation.shown),
            "+".join(o.phrase.text for o in violation.occurrences),
        )
    )


def load_known(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    lines = path.read_text(encoding="utf-8").splitlines()
    return {line.split("\t")[0]: line for line in lines if line[:1] not in ("", "#")}


def report(title: str, lines: list[str], limit: int) -> None:
    print(f"{title}: {len(lines)}")
    for line in lines[:limit]:
        print("  " + line)
    if len(lines) > limit:
        print(f"  ... {len(lines) - limit} more (--limit)")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fonts", type=Path, required=True, help="build dir")
    parser.add_argument("--styles", default=",".join(STYLES))
    parser.add_argument("--known", type=Path, default=KNOWN)
    parser.add_argument(
        "--write-known",
        action="store_true",
        help="rewrite the known findings from this run (after the user decided)",
    )
    parser.add_argument("--limit", type=int, default=40, help="lines per list")
    args = parser.parse_args(argv)

    table = phrase_source.load_reading_table()
    phrases = phrase_source.load_phrases()
    errors = phrase_source.check(phrases, table)
    if errors:
        print("phrases.txt does not pass phrase_source.check:", *errors, sep="\n  ")
        return 2
    kind = kinds(phrases, table)

    found: dict[str, Violation] = {}
    for style in args.styles.split(","):
        font = args.fonts / f"{style}.ttf"
        if not font.exists():
            print(f"no font at {font}")
            return 2
        violations, counts = check_font(font, phrases, table)
        print(
            f"{style}: {len(phrases)} phrases, "
            + ", ".join(f"{n} {name}" for name, n in sorted(counts.items()))
            + f", {len(violations)} violations"
        )
        for violation in violations:
            found.setdefault(violation.text, violation)

    if args.write_known:
        lines = sorted(known_line(v) for v in found.values())
        args.known.write_text(KNOWN_HEADER + "\n".join(lines) + "\n", encoding="utf-8")
        print(f"wrote {len(lines)} known findings to {args.known}")
        return 0

    known = load_known(args.known)
    new = sorted(set(found) - set(known))
    gone = sorted(set(known) - set(found))
    print(f"known findings still violated: {len(set(found) & set(known))}")
    if new:
        report("NEW violations", [describe(found[t], kind) for t in new], args.limit)
    if gone:
        report(
            "known findings that now read right or left the scope",
            [known[t] for t in gone],
            args.limit,
        )
    if new or gone:
        print("RESULT: CHANGED")
        return 1
    print("RESULT: OK (no violation beyond the known findings)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
