# -*- coding: utf-8 -*-
"""Readings that only zdic.txt attests are dropped for characters outside the 8105.

overwrite.txt had 246 (character, reading) pairs where all of these hold:

- the character is not in the 8105 list (通用规范汉字表),
- the reading is not in pinyin.txt and no pinyin-data file but zdic.txt lists it,
- the reading carries a tone mark (not neutral) and is not the default (first),
- no phrase in phrases.txt uses it.

197 of the pairs stay removed. 诶 ēi is kept because Issue #30 requires all four
tones of the interjection (test_mapping_overwrite.py, test_restored_readings.py).
48 pairs of traditional characters were restored because the simplified
counterpart has the reading (test_traditional_keeps_simplified_readings.py).
Characters that also have a reading no pinyin-data file attests are out of scope.

The pairs are removed. The remaining readings keep their order, so the default
(first reading) of every touched character is unchanged. A line that becomes
identical to pinyin.txt is deleted.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
OVERWRITE = ROOT / "res" / "phonics" / "unicode_mapping_table" / "overwrite.txt"
MERGED = ROOT / "outputs" / "merged-mapping-table.txt"
PINYIN_DATA = ROOT / "res" / "pinyin-data"
LEVEL_FILE = PINYIN_DATA / "tools" / "china-8105-06062014.txt"
PHRASES = ROOT / "res" / "phonics" / "duo_yin_zi" / "phrases.txt"
# cspell:disable
OTHER_SOURCES = [
    "kMandarin.txt",
    "kMandarin_8105.txt",
    "kTGHZ2013.txt",
    "kXHC1983.txt",
    "kHanyuPinyin.txt",
    "kHanyuPinlu.txt",
    "cc_cedict.txt",
    "kMandarin_overwrite.txt",
    "overwrite.txt",
    "nonCJKUI.txt",
    "GBK_PUA.txt",
]

# (character, removed reading, default reading); a sample of the 246 pairs
# 诶: Issue #30 requires ēi/éi/ěi/èi; the rest are old defaults that stay in the
# list after test_category4_defaults.py aligned the default to pinyin.txt
KEPT = {
    ("U+8BF6", "ēi"),
    ("U+5481", "gān"),
    ("U+6262", "xì"),
    ("U+6567", "qī"),
    ("U+67CD", "yāng"),
    ("U+75C1", "diàn"),
    ("U+80D0", "kū"),
    ("U+959C", "kě"),
    ("U+9835", "jūn"),
    # simplified counterpart has the reading
    ("U+525D", "bāo"),  # 剝
    ("U+52E3", "jì"),  # 勣
    ("U+5436", "nè"),  # 吶
    ("U+55AC", "jiāo"),  # 喬
    ("U+5653", "shī"),  # 噓
    ("U+5967", "yù"),  # 奧
    ("U+59CD", "shàn"),  # 姍
    ("U+5E40", "zhēn"),  # 幀
    ("U+5F7F", "fù"),  # 彿
    ("U+647B", "xiān"),  # 摻
    ("U+64DA", "jū"),  # 據
    ("U+6A02", "lào"),  # 樂
    ("U+6A6B", "hèng"),  # 橫
    ("U+6AAE", "dǎo"),  # 檮
    ("U+6E22", "fēng"),  # 渢
    ("U+6F70", "huì"),  # 潰
    ("U+71B0", "ǒu"),  # 熰
    ("U+7576", "dǎng"),  # 當
    ("U+7787", "mí"),  # 瞇
    ("U+78A9", "shí"),  # 碩
    ("U+7E15", "yūn"),  # 縕
    ("U+7E15", "wēn"),  # 縕
    ("U+7E3E", "jì"),  # 績
    ("U+7E88", "xiè"),  # 纈
    ("U+8396", "jìng"),  # 莖
    ("U+84CB", "hé"),  # 蓋
    ("U+8766", "hā"),  # 蝦
    ("U+89A1", "xī"),  # 覡
    ("U+89B7", "qū"),  # 覷
    ("U+8A31", "xū"),  # 許
    ("U+8A87", "kuà"),  # 誇
    ("U+8CE7", "dǎn"),  # 賧
    ("U+8DE1", "jì"),  # 跡
    ("U+8E5F", "jì"),  # 蹟
    ("U+8EFB", "kě"),  # 軻
    ("U+9410", "liào"),  # 鐐
    ("U+958C", "kāng"),  # 閌
    ("U+95C6", "pàn"),  # 闆
    ("U+9748", "lìng"),  # 靈
    ("U+975A", "liàng"),  # 靚
    ("U+99B4", "xùn"),  # 馴
    ("U+9C13", "xǐ"),  # 鰓
    ("U+9C3E", "piào"),  # 鰾
    ("U+9D51", "jiān"),  # 鵑
    ("U+9DBA", "jī"),  # 鶺
    ("U+9EBC", "mó"),  # 麼
    ("U+9F4E", "jí"),  # 齎
    ("U+9F8D", "lǒng"),  # 龍
    # characters whose other readings were dropped later; the counterpart has it
    ("U+514C", "yuè"),  # 兌, 兑
    ("U+514C", "ruì"),  # 兌, 兑
    ("U+51C8", "chēng"),  # 凈, 净
    # characters whose unattested default was dropped by test_unattested_defaults.py
    ("U+54BC", "wā"),  # 咼, 呙
    ("U+7185", "yūn"),  # 熅, 煴
    ("U+7185", "yǔn"),  # 熅, 煴
}

SAMPLE = [
    ("俉", "wù", "wú"),
    ("夆", "fēng", "féng"),
    ("愬", "shuò", "sù"),
    ("斖", "mén", "wěi"),
    ("槙", "zhēn", "diān"),
    ("渨", "wěi", "wēi"),
    ("猏", "yàn", "jiān"),
    ("砨", "ě", "è"),
    ("絫", "lèi", "lěi"),
    ("脺", "cuī", "cuì"),
    ("袶", "péng", "jiàng"),
    ("跁", "páo", "pá"),
    ("鐊", "xī", "yáng"),
    ("韘", "xiè", "shè"),
    ("鶙", "chí", "tí"),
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
        table[code.strip().upper()] = readings
    return table


def _is_neutral(reading: str) -> bool:
    return not any(c in unicodedata.normalize("NFD", reading) for c in "̄́̌̀")


def _in_8105() -> set[str]:
    codes: set[str] = set()
    for line in LEVEL_FILE.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(U\+[0-9A-F]+)\t\d+", line)
        if m:
            codes.add(m.group(1))
    return codes


def _phrase_readings() -> set[tuple[str, str]]:
    used = set()
    for line in PHRASES.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or ":" not in line:
            continue
        word, rest = line.split(":", 1)
        word = word.strip()
        readings = [unicodedata.normalize("NFC", r) for r in rest.strip().split("/")]
        if len(word) != len(readings):
            continue
        used.update((f"U+{ord(c):04X}", r) for c, r in zip(word, readings))
    return used


@pytest.mark.parametrize(("char", "removed", "default"), SAMPLE)
def test_removed_reading_is_gone_and_default_is_kept(char, removed, default):
    code = f"U+{ord(char):04X}"
    overwrite = _table(OVERWRITE)
    pinyin = _table(PINYIN_DATA / "pinyin.txt")
    effective = overwrite.get(code, pinyin[code])
    assert removed not in effective
    assert effective[0] == default
    merged = _table(MERGED)[code]
    assert removed not in merged
    assert merged[0] == default


def test_no_zdic_only_reading_of_non_8105_character_remains():
    overwrite = _table(OVERWRITE)
    pinyin = _table(PINYIN_DATA / "pinyin.txt")
    zdic = _table(PINYIN_DATA / "zdic.txt")
    others = [_table(PINYIN_DATA / name) for name in OTHER_SOURCES]
    in_8105 = _in_8105()
    used = _phrase_readings()

    def attested(code, reading):
        return reading in zdic.get(code, []) or any(
            reading in src.get(code, []) for src in others
        )

    offenders = []
    for code, readings in overwrite.items():
        if code in in_8105:
            continue
        added = [r for r in readings if r not in pinyin.get(code, [])]
        if not all(attested(code, r) for r in added):
            continue
        for reading in readings[1:]:
            if reading in pinyin.get(code, []) or _is_neutral(reading):
                continue
            if reading not in zdic.get(code, []):
                continue
            if any(reading in src.get(code, []) for src in others):
                continue
            if (code, reading) in used or (code, reading) in KEPT:
                continue
            offenders.append((code, reading))
    assert offenders == []
