"""The generated polyphone tables the GSUB rules are built from."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Self

import orjson

from ..font_types import SingleData
from ..phonics.phrase_source import (
    LookupTable,
    OverlapPattern,
    OverlapRules,
    PatternCell,
    PhraseRules,
)


class PhraseTableError(ValueError):
    """A generated phrase table is not in the shape make_pattern_table.py writes."""


def _require(path: Path) -> None:
    """Fail when a generated polyphone table is missing.

    Skipping a table would ship a font without the contextual readings of
    that group, so a missing file is an error.
    """
    if not path.exists():
        raise FileNotFoundError(
            f"Polyphone table not found: {path}. "
            "Generate it with: "
            "python -m mengshen.phonics.make_pattern_table"
        )


def _read_single(path: Path) -> SingleData:
    """Read duoyinzi_single.txt: `order, hanzi, pinyin, patterns` per line.

    Order 1 is the default reading and needs no rule. Order 2 and later are
    the other readings; `single[order - 2]` holds the hanzi of that order.
    """
    single: SingleData = [{}]
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split(", ")
            if len(parts) < 4:
                continue
            str_order, hanzi, pinyin, patterns = parts
            order = int(str_order)
            if order == 1:
                continue
            index = order - 2
            while len(single) <= index:
                single.append({})
            single[index][hanzi] = {
                "variational_pronunciation": pinyin,
                "patterns": patterns,
            }
    return single


class _Reader:
    """Checks one parsed JSON table and copies it into the typed shape."""

    def __init__(self, path: Path):
        self.path = path

    def fail(self, where: str, expected: str) -> PhraseTableError:
        return PhraseTableError(f"{self.path}: {where} must be {expected}")

    def as_object(self, value: object, where: str) -> dict[str, object]:
        if not isinstance(value, dict):
            raise self.fail(where, "an object")
        items: dict[str, object] = {}
        for key, item in value.items():
            items[str(key)] = item  # the keys of a JSON object are strings
        return items

    def member(self, value: object, key: str, where: str) -> object:
        table = self.as_object(value, where)
        if key not in table:
            raise self.fail(f"{where}[{key!r}]", "present")
        return table[key]

    def lookup_table(self, root: object) -> LookupTable:
        lookups: LookupTable = {}
        where = "lookup_table"
        for name, substitutions in self.as_object(
            self.member(root, "lookup_table", "the table"), where
        ).items():
            by_hanzi: dict[str, str] = {}
            for hanzi, glyph in self.as_object(
                substitutions, f"{where}[{name!r}]"
            ).items():
                if not isinstance(glyph, str):
                    raise self.fail(f"{where}[{name!r}][{hanzi!r}]", "a glyph name")
                by_hanzi[hanzi] = glyph
            lookups[name] = by_hanzi
        return lookups

    def pattern(self, value: object, where: str) -> list[PatternCell]:
        if not isinstance(value, list):
            raise self.fail(where, "a list of characters")
        cells: list[PatternCell] = []
        for at, cell in enumerate(value):
            entries = list(self.as_object(cell, f"{where}[{at}]").items())
            if len(entries) != 1:
                raise self.fail(f"{where}[{at}]", "one character")
            ((char, lookup),) = entries
            if lookup is not None and not isinstance(lookup, str):
                raise self.fail(f"{where}[{at}][{char!r}]", "a lookup name or null")
            cells.append({char: lookup})
        return cells

    def patterns(self, root: object) -> dict[str, object]:
        return self.as_object(self.member(root, "patterns", "the table"), "patterns")


def _parse_multi(path: Path) -> PhraseRules:
    """duoyinzi_multi.json, checked against the shape make_pattern_table.py writes."""
    reader = _Reader(path)
    root = orjson.loads(path.read_bytes())
    return {
        "lookup_table": reader.lookup_table(root),
        "patterns": {
            phrase: reader.pattern(pattern, f"patterns[{phrase!r}]")
            for phrase, pattern in reader.patterns(root).items()
        },
    }


def _parse_overlap(path: Path) -> OverlapRules:
    """duoyinzi_overlap.json, checked against the shape derive_overlap writes."""
    reader = _Reader(path)
    root = orjson.loads(path.read_bytes())
    patterns: dict[str, OverlapPattern] = {}
    for phrase, rule in reader.patterns(root).items():
        where = f"patterns[{phrase!r}]"
        ignore = reader.member(rule, "ignore", where)
        if ignore is not None and not isinstance(ignore, str):
            raise reader.fail(f"{where}['ignore']", "a string or null")
        pattern = reader.member(rule, "pattern", where)
        patterns[phrase] = {
            "ignore": ignore,
            "pattern": reader.pattern(pattern, f"{where}['pattern']"),
        }
    return {"lookup_table": reader.lookup_table(root), "patterns": patterns}


def _no_rules() -> PhraseRules:
    return {"lookup_table": {}, "patterns": {}}


def _no_overlap() -> OverlapRules:
    return {"lookup_table": {}, "patterns": {}}


@dataclass
class PhraseTables:
    """Single-character patterns, multi-character phrases, overlapping phrases."""

    single: SingleData = field(default_factory=lambda: [{}])
    multi: PhraseRules = field(default_factory=_no_rules)
    overlap: OverlapRules = field(default_factory=_no_overlap)

    @classmethod
    def load(cls, single_path: Path, multi_path: Path, overlap_path: Path) -> Self:
        """Read the three files that make_pattern_table.py writes.

        A table in another shape stops the build here, naming the file and
        the place, so the GSUB rules read the tables as typed.
        """
        for path in (single_path, multi_path, overlap_path):
            _require(path)
        return cls(
            single=_read_single(single_path),
            multi=_parse_multi(multi_path),
            overlap=_parse_overlap(overlap_path),
        )
