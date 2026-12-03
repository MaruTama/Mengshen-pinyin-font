# -*- coding: utf-8 -*-
"""A traditional character offers the readings its simplified counterpart offers.

Commit 1380af9 dropped readings that only zdic.txt attests from characters
outside the 8105. 48 of those (traditional character, reading) pairs belong to
traditional characters whose simplified counterpart still lists the reading, so
they are restored as non-default readings. The default (first reading) of the
traditional character is unchanged.
"""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
OVERWRITE = ROOT / "res" / "phonics" / "unicode_mapping_table" / "overwrite.txt"
MERGED = ROOT / "outputs" / "merged-mapping-table.txt"

# cspell:disable
# (traditional, simplified, reading)
PAIRS = [
    ("剝", "剥", "bāo"),
    ("勣", "𪟝", "jì"),
    ("吶", "呐", "nè"),
    ("喬", "乔", "jiāo"),
    ("噓", "嘘", "shī"),
    ("奧", "奥", "yù"),
    ("姍", "姗", "shàn"),
    ("幀", "帧", "zhēn"),
    ("彿", "佛", "fù"),
    ("摻", "掺", "xiān"),
    ("據", "据", "jū"),
    ("樂", "乐", "lào"),
    ("橫", "横", "hèng"),
    ("檮", "梼", "dǎo"),
    ("渢", "沨", "fēng"),
    ("潰", "溃", "huì"),
    ("熰", "𬉼", "ǒu"),
    ("當", "当", "dǎng"),
    ("瞇", "眯", "mí"),
    ("碩", "硕", "shí"),
    ("縕", "缊", "yūn"),
    ("縕", "缊", "wēn"),
    ("績", "绩", "jì"),
    ("纈", "缬", "xiè"),
    ("莖", "茎", "jìng"),
    ("蓋", "盖", "hé"),
    ("蝦", "虾", "hā"),
    ("覡", "觋", "xī"),
    ("覷", "觑", "qū"),
    ("許", "许", "xū"),
    ("誇", "夸", "kuà"),
    ("賧", "赕", "dǎn"),
    ("跡", "迹", "jì"),
    ("蹟", "迹", "jì"),
    ("軻", "轲", "kě"),
    ("鐐", "镣", "liào"),
    ("閌", "闶", "kāng"),
    ("闆", "板", "pàn"),
    ("靈", "灵", "lìng"),
    ("靚", "靓", "liàng"),
    ("馴", "驯", "xùn"),
    ("鰓", "鳃", "xǐ"),
    ("鰾", "鳔", "piào"),
    ("鵑", "鹃", "jiān"),
    ("鶺", "鹡", "jī"),
    ("麼", "么", "mó"),
    ("齎", "赍", "jí"),
    ("龍", "龙", "lǒng"),
]
# cspell:enable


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


def _code(char: str) -> str:
    return f"U+{ord(char):04X}"


def test_table_has_48_pairs_on_47_characters():
    assert len(PAIRS) == 48
    assert len({trad for trad, _, _ in PAIRS}) == 47


@pytest.mark.parametrize(("trad", "simp", "reading"), PAIRS)
def test_simplified_counterpart_has_the_reading(trad, simp, reading):
    assert reading in _table(MERGED)[_code(simp)]


@pytest.mark.parametrize(("trad", "simp", "reading"), PAIRS)
def test_traditional_character_has_the_reading_as_non_default(trad, simp, reading):
    merged = _table(MERGED)[_code(trad)]
    assert reading in merged
    assert merged[0] != reading


@pytest.mark.parametrize(("trad", "simp", "reading"), PAIRS)
def test_overwrite_lists_the_reading(trad, simp, reading):
    assert reading in _table(OVERWRITE)[_code(trad)]
