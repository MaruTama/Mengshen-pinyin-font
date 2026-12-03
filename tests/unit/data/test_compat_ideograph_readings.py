# -*- coding: utf-8 -*-
"""CJK compatibility ideographs read like their unified forms.

U+FA0C and U+FA0D are the compatibility forms of U+5140 and U+55C0. pinyin.txt
has no entry for either of them, so overwrite.txt keeps a line per character, and
that line must not list a reading the unified form lacks (huo4 of U+55C0 is
attested by no pinyin-data source).
"""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
MERGED = ROOT / "outputs" / "merged-mapping-table.txt"

PAIRS = [(0xFA0C, 0x5140), (0xFA0D, 0x55C0)]


def _table(path: Path) -> dict[str, list[str]]:
    table = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("U+") or ":" not in line:
            continue
        code, rest = line.split(":", 1)
        table[code.strip().upper()] = [
            unicodedata.normalize("NFC", p.strip())
            for p in rest.split("#")[0].split(",")
            if p.strip()
        ]
    return table


@pytest.mark.parametrize("compat,unified", PAIRS)
def test_compatibility_ideograph_has_the_readings_of_its_unified_form(compat, unified):
    table = _table(MERGED)
    assert table[f"U+{compat:04X}"] == table[f"U+{unified:04X}"], (
        chr(compat),
        chr(unified),
    )


def test_huo_of_the_unified_form_is_kept():
    # en.wiktionary lists hù, huò for 嗀; ref. 教育部異體字字典 B00394
    assert _table(MERGED)["U+55C0"] == ["hù", "huò"]
