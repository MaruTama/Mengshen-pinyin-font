# -*- coding: utf-8 -*-
"""Defaults aligned to pinyin.txt (16 characters) and single-word readings dropped (17).

A: the default (first reading) of 16 characters is pinyin.txt's first reading.
   Only the order changes; the old default stays in the list. 咁 gàn is the one
   reading that was not in overwrite.txt and is added at the front.
B: 17 readings that only one CC-CEDICT word attests are removed (哩 lí stays:
   咖哩 uses it).
"""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
OVERWRITE = ROOT / "res" / "phonics" / "unicode_mapping_table" / "overwrite.txt"
MERGED = ROOT / "outputs" / "merged-mapping-table.txt"
PINYIN_TXT = ROOT / "res" / "pinyin-data" / "pinyin.txt"

# cspell:disable
# character -> (new default, old default)
ALIGNED = {
    "吽": ("hōng", "óu"),
    "咁": ("gàn", "gān"),
    "唅": ("hán", "hān"),
    "崁": ("kàn", "kǎn"),
    "扢": ("gǔ", "xì"),
    "揘": ("yóng", "héng"),
    "敧": ("jī", "qī"),
    "柍": ("yǎng", "yāng"),
    "痁": ("shān", "diàn"),
    "稙": ("zhī", "zhí"),
    "胐": ("fěi", "kū"),
    "舺": ("xiá", "jiǎ"),
    "蘵": ("zhī", "zhí"),
    "閜": ("xiǎ", "kě"),
    "頵": ("yūn", "jūn"),
    "鳽": ("jiān", "yán"),
}

# (character, removed reading, default that must stay)
REMOVED = [
    ("么", "má", "me"),
    ("击", "jí", "jī"),
    ("匹", "pī", "pǐ"),
    ("口", "luó", "kǒu"),
    ("哔", "bī", "bì"),
    ("培", "bèi", "péi"),
    ("塌", "tà", "tā"),
    ("工", "ēi", "gōng"),
    ("庑", "wú", "wǔ"),
    ("拙", "zhuó", "zhuō"),
    ("比", "bī", "bǐ"),
    ("比", "bí", "bǐ"),
    ("焢", "kòng", "hōng"),
    ("爸", "bǎ", "bà"),
    ("碁", "jī", "qí"),
    ("虎", "hū", "hǔ"),
    ("蚵", "é", "kē"),
]
# cspell:enable


def _table(path: Path) -> dict[str, list[str]]:
    table = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("U+") or ":" not in line:
            continue
        code, rest = line.split(":", 1)
        readings = [
            unicodedata.normalize("NFC", p.strip())
            for p in rest.split("#")[0].split(",")
            if p.strip()
        ]
        table[chr(int(code[2:], 16))] = readings
    return table


def _effective(char: str) -> list[str]:
    overwrite = _table(OVERWRITE)
    return overwrite.get(char) or _table(PINYIN_TXT)[char]


def test_counts():
    assert len(ALIGNED) == 16
    assert len(REMOVED) == 17


@pytest.mark.parametrize("char", ALIGNED)
def test_default_is_pinyin_txt_first_reading(char):
    new, old = ALIGNED[char]
    assert _table(PINYIN_TXT)[char][0] == new
    readings = _effective(char)
    assert readings[0] == new
    assert old in readings
    assert len(set(readings)) == len(readings)
    merged = _table(MERGED)[char]
    assert merged[0] == new
    assert old in merged


@pytest.mark.parametrize(("char", "removed", "default"), REMOVED)
def test_single_word_reading_is_removed(char, removed, default):
    readings = _effective(char)
    assert removed not in readings
    assert readings[0] == default
    assert removed not in _table(MERGED)[char]
