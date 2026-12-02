# -*- coding: utf-8 -*-
"""Default readings of 47 二级 characters (30 follow pinyin-data's pinyin.txt).

For these characters of the second level (二级, 序号 3501-6500 of the 通用规范
汉字表) the first reading in overwrite.txt used to differ from pinyin.txt while
the overwrite readings were a proper subset of pinyin.txt's. 30 of them carry no
"->" / "?" doubt note in kMandarin_8105.txt (the source of pinyin.txt's first
reading), so their first reading now follows pinyin.txt. The set of readings and
the relative order of the others are unchanged. The other 17 are pinned as they
are (11 kept, 6 undecided).
"""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
MERGED = ROOT / "outputs" / "merged-mapping-table.txt"
PINYIN_TXT = ROOT / "res" / "pinyin-data" / "pinyin.txt"

# character -> full reading list in merged-mapping-table.txt
# cspell:disable
# characters aligned with pinyin.txt (new reading order)
SECOND_LEVEL_DEFAULTS = {
    "佝": ["gōu", "kòu"],
    "侗": ["dòng", "tóng", "tǒng"],
    "俾": ["bǐ", "bì", "bēi"],
    "偈": ["jì", "jié"],
    "儋": ["dān", "dàn"],
    "剽": ["piāo", "piào"],
    "嗑": ["kē", "kè", "hé"],
    "噢": ["ō", "yǔ"],
    "噫": ["yī", "yì"],
    "坳": ["ào", "āo"],
    "垌": ["dòng", "tóng"],
    "崴": ["wǎi", "wēi"],
    "攉": ["huō", "huò"],
    "渫": ["xiè", "dié"],
    "漯": ["luò", "tà"],
    "潦": ["lǎo", "liáo", "lào"],
    "疴": ["kē", "ē"],
    "睃": ["suō", "jùn"],
    "硐": ["dòng", "tóng"],
    "穹": ["qióng", "qiōng"],
    "胂": ["shèn", "shēn"],
    "艟": ["chōng", "tóng"],
    "莜": ["yóu", "diào"],
    "蔫": ["niān", "yān"],
    "蚴": ["yòu", "yǒu"],
    "趿": ["tā", "sà"],
    "踉": ["liáng", "liàng"],
    "陂": ["bēi", "pí", "pō"],
    "雱": ["pāng", "páng"],
    "鬲": ["gé", "lì"],
}

# kept: kMandarin_8105 doubt note "-> X" where X is the current overwrite default
KEPT_DEFAULTS = {
    "啜": ["chuò", "chuài"],
    "嫚": ["màn", "mān"],
    "孱": ["chán", "càn"],
    "杓": ["sháo", "biāo"],
    "楯": ["shǔn", "dùn"],
    "砝": ["fǎ", "fá", "jié"],
    "硌": ["luò", "gè"],
    "窨": ["yìn", "xūn"],
    "艮": ["gèn", "gěn"],
    "貉": ["hé", "mò", "háo"],
    "隗": ["wěi", "kuí"],
}

# pending: doubt note candidate differs from both defaults; unchanged until decided
PENDING_DEFAULTS = {
    "呷": ["xiá", "gā", "xiā"],
    "嚄": ["ǒ", "huò", "huō"],
    "槭": ["cù", "qī", "qì", "sè"],
    "湫": ["jiū", "jiǎo", "qiū"],
    "焯": ["zhuó", "chāo", "zhuō"],
    "町": ["dīng", "tǐng", "tīng"],
}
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


def _nfc(readings: list[str]) -> list[str]:
    return [unicodedata.normalize("NFC", r) for r in readings]


def test_counts():
    assert len(SECOND_LEVEL_DEFAULTS) == 30
    assert len(KEPT_DEFAULTS) == 11
    assert len(PENDING_DEFAULTS) == 6


@pytest.mark.parametrize(
    "char", list({**SECOND_LEVEL_DEFAULTS, **KEPT_DEFAULTS, **PENDING_DEFAULTS})
)
def test_merged_readings(char):
    expected = {**SECOND_LEVEL_DEFAULTS, **KEPT_DEFAULTS, **PENDING_DEFAULTS}[char]
    merged = _table(MERGED)
    assert merged[char] == _nfc(expected)
    assert len(set(merged[char])) == len(merged[char])


@pytest.mark.skipif(not PINYIN_TXT.exists(), reason="pinyin-data submodule is empty")
@pytest.mark.parametrize("char", list(SECOND_LEVEL_DEFAULTS))
def test_default_matches_pinyin_data(char):
    pinyin = _table(PINYIN_TXT)
    assert pinyin[char][0] == _nfc(SECOND_LEVEL_DEFAULTS[char])[0]
    # overwrite.txt keeps a subset of pinyin-data's readings
    assert set(SECOND_LEVEL_DEFAULTS[char]) <= set(pinyin[char])


@pytest.mark.skipif(not PINYIN_TXT.exists(), reason="pinyin-data submodule is empty")
@pytest.mark.parametrize("char", list({**KEPT_DEFAULTS, **PENDING_DEFAULTS}))
def test_kept_and_pending_differ_from_pinyin_data(char):
    pinyin = _table(PINYIN_TXT)
    expected = {**KEPT_DEFAULTS, **PENDING_DEFAULTS}[char]
    assert pinyin[char][0] != _nfc(expected)[0]
