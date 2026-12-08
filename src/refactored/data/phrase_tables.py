"""The generated polyphone tables the GSUB rules are built from."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Self

import orjson

from ..font_types import MultiData, OverlapData, SingleData


def _require(path: Path) -> None:
    """Fail when a generated polyphone table is missing.

    Skipping a table would ship a font without the contextual readings of
    that group, so a missing file is an error.
    """
    if not path.exists():
        raise FileNotFoundError(
            f"Polyphone table not found: {path}. "
            "Generate it with: "
            "python res/phonics/duo_yin_zi/scripts/make_pattern_table.py"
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


@dataclass
class PhraseTables:
    """Single-character patterns, multi-character phrases, overlapping phrases."""

    single: SingleData = field(default_factory=lambda: [{}])
    multi: MultiData = field(default_factory=dict)
    overlap: OverlapData = field(default_factory=dict)

    @classmethod
    def load(cls, single_path: Path, multi_path: Path, overlap_path: Path) -> Self:
        """Read the three files that make_pattern_table.py writes."""
        for path in (single_path, multi_path, overlap_path):
            _require(path)
        return cls(
            single=_read_single(single_path),
            multi=orjson.loads(multi_path.read_bytes()),
            overlap=orjson.loads(overlap_path.read_bytes()),
        )
