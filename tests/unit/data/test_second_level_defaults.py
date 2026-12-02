# -*- coding: utf-8 -*-
"""Default readings of 47 二级 characters (29 follow pinyin-data's pinyin.txt).

For these characters of the second level (二级, 序号 3501-6500 of the 通用规范
汉字表) the first reading in overwrite.txt used to differ from pinyin.txt while
the overwrite readings were a proper subset of pinyin.txt's. 30 of them carry no
"->" / "?" doubt note in kMandarin_8105.txt (the source of pinyin.txt's first
reading), so their first reading now follows pinyin.txt. The set of readings and
the relative order of the others are unchanged. 嗑 is the exception: it keeps
its old default kè on purpose. 11 characters keep their default because the
kMandarin_8105 doubt note candidate equals it; 6 characters (町 呷 嚄 槭 湫 焯)
take the doubt note candidate as the default, which differs from pinyin.txt.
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

# follow the kMandarin_8105 doubt note candidate (differs from pinyin.txt's first)
NOTE_CANDIDATE_DEFAULTS = {
    "町": ["tǐng", "dīng", "tīng"],
    "呷": ["xiā", "xiá", "gā"],
    "嚄": ["huò", "ǒ", "huō"],
    "槭": ["qì", "cù", "qī", "sè"],
    "湫": ["qiū", "jiū", "jiǎo"],
    "焯": ["zhuō", "zhuó", "chāo"],
}

# differs from pinyin.txt (kē first) on purpose: the old default kè is kept
INTENTIONAL_DEFAULTS = {
    "嗑": ["kè", "hé", "kē"],
}
# cspell:enable


ALL_PINNED = {
    **SECOND_LEVEL_DEFAULTS,
    **KEPT_DEFAULTS,
    **NOTE_CANDIDATE_DEFAULTS,
    **INTENTIONAL_DEFAULTS,
}
# characters whose default differs from pinyin.txt's first reading
DIFFERS = {**KEPT_DEFAULTS, **NOTE_CANDIDATE_DEFAULTS, **INTENTIONAL_DEFAULTS}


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
    assert len(SECOND_LEVEL_DEFAULTS) == 29
    assert len(KEPT_DEFAULTS) == 11
    assert len(NOTE_CANDIDATE_DEFAULTS) == 6
    assert len(INTENTIONAL_DEFAULTS) == 1
    assert len(ALL_PINNED) == 47


@pytest.mark.parametrize("char", list(ALL_PINNED))
def test_merged_readings(char):
    expected = ALL_PINNED[char]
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
@pytest.mark.parametrize("char", list(DIFFERS))
def test_kept_candidate_and_intentional_differ_from_pinyin_data(char):
    pinyin = _table(PINYIN_TXT)
    expected = DIFFERS[char]
    assert pinyin[char][0] != _nfc(expected)[0]


K8105 = ROOT / "res" / "pinyin-data" / "kMandarin_8105.txt"


@pytest.mark.skipif(not K8105.exists(), reason="pinyin-data submodule is empty")
@pytest.mark.parametrize("char", list(NOTE_CANDIDATE_DEFAULTS))
def test_note_candidate_matches_the_8105_doubt_note(char):
    notes = {}
    for line in K8105.read_text(encoding="utf-8").splitlines():
        if line.startswith("U+") and "->" in line:
            code, rest = line.split(":", 1)
            notes[chr(int(code[2:], 16))] = unicodedata.normalize(
                "NFC", rest.split("->")[1].strip()
            )
    assert notes[char] == unicodedata.normalize("NFC", NOTE_CANDIDATE_DEFAULTS[char][0])
    pinyin = _table(PINYIN_TXT)
    assert set(NOTE_CANDIDATE_DEFAULTS[char]) <= set(_nfc(pinyin[char]))
