# -*- coding: utf-8 -*-
"""Default readings of 48 三级 / 8105 外の繁体字 (23 change, 25 are pinned as they are)
plus 51 rare characters (38 change, 13 are pinned as they are).

三级 (序号 6501-8105 of the 通用规范汉字表) and traditional characters outside
the 8105 had an overwrite.txt default that differs from pinyin.txt's first
reading while the overwrite readings are a subset of pinyin.txt's.

- A-1 (10): kMandarin_8105 has no doubt note, so pinyin.txt's first reading
  becomes the default.
- A-2 (2): the doubt note candidate (垺 póu, 漴 chóng) becomes the default.
- A-3 (14): the doubt note candidate equals the current default; unchanged.
- B-4 (11): the default follows the corresponding simplified character, which
  equals pinyin.txt's first reading.
- B-5 (11): the simplified character's default equals the current default;
  unchanged.

- C-1 (38): rare characters outside the 8105 whose simplified form is the same
  character; pinyin.txt's first reading becomes the default.
- C-2 (13): the same kind of characters whose default is kept (variants of
  common characters, or the first reading in 汉典 equals the current default).

The set of readings and the relative order of the others are unchanged.
"""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
MERGED = ROOT / "outputs" / "merged-mapping-table.txt"
OVERWRITE = ROOT / "res" / "phonics" / "unicode_mapping_table" / "overwrite.txt"
PINYIN_TXT = ROOT / "res" / "pinyin-data" / "pinyin.txt"
K8105 = ROOT / "res" / "pinyin-data" / "kMandarin_8105.txt"

# character -> full reading list in merged-mapping-table.txt
# cspell:disable
# A-1: 三级字。pinyin.txt の先頭に揃える（kMandarin_8105 に疑義メモなし）
THIRD_LEVEL_ALIGNED = {
    "嬛": ["huán", "xuān", "qióng"],
    "朓": ["tiǎo", "tiào"],
    "椑": ["bēi", "pí"],
    "泜": ["zhī", "chí"],
    "浛": ["hán", "hàn"],
    "潏": ["yù", "jué"],
    "烠": ["huí", "huǐ"],
    "臑": ["nào", "rú", "ér"],
    "萆": ["bì", "bēi"],
    "骱": ["jiè", "xiè"],
}

# A-2: 三级字。kMandarin_8105 の疑義メモの候補を既定にする（pinyin.txt の先頭とは違う）
THIRD_LEVEL_NOTE_CANDIDATE = {
    "垺": ["póu", "fú", "fū"],
    "漴": ["chóng", "chuáng", "zhuàng"],
}

# A-3: 三级字。疑義メモの候補が overwrite の既定と同じなので変えない
THIRD_LEVEL_KEPT = {
    "㫰": ["lǎng"],
    "㬊": ["huǎn"],
    "䃎": ["zhǎ"],
    "伲": ["nǐ", "nì"],
    "哱": ["pò", "bō", "bā"],
    "媞": ["tí", "shì"],
    "梣": ["chén", "cén"],
    "湑": ["xǔ", "xū"],
    "穜": ["tóng", "zhǒng"],
    "絜": ["xié", "jié"],
    "茈": ["zǐ", "cí", "chái"],
    "霅": ["zhá", "zhà"],
    "靬": ["jiān", "qián"],
    "𬘭": ["chēn"],
}

# B-4: 8105 外の繁体字。対応する簡体字の既定（= pinyin.txt の先頭）に揃える
TRADITIONAL_ALIGNED = {
    "嘽": ["chǎn", "tān", "tuō"],
    "戧": ["qiāng", "qiàng"],
    "枒": ["yā", "yá"],
    "澮": ["huì", "kuài"],
    "癉": ["dān", "dàn"],
    "磑": ["wéi", "wèi", "ái"],
    "繆": ["móu", "miù", "miào", "mù", "liǎo", "liáo"],
    "謚": ["shì", "yì"],
    "躒": ["lì", "luò"],
    "釿": ["jīn", "yín"],
    "頜": ["hé", "gé"],
}

# B-5: 8105 外の繁体字。簡体字の既定が overwrite の既定と同じなので変えない
TRADITIONAL_KEPT = {
    "曏": ["xiàng", "xiǎng"],
    "澫": ["màn", "wàn"],
    "睪": ["gāo", "yì", "zé"],
    "瞶": ["kuì", "guì"],
    "纕": ["xiāng", "rǎng"],
    "賁": ["bēn", "bì", "fén", "fèn"],
    "釤": ["shān", "shàn"],
    "鉈": ["tā", "tuó", "shī", "shé"],
    "鉺": ["ěr", "èr"],
    "錁": ["kè", "guǒ"],
    "黽": ["mǐn", "měng", "miǎn"],
}

# C-1: 8105 外のまれな字。pinyin.txt の先頭に揃える（簡体字変換で字が変わらない字）
RARE_ALIGNED = {
    "偞": ["xiè", "yè"],
    "儃": ["chán", "shàn", "tǎn"],
    "剸": ["tuán", "zhuān"],
    "呾": ["dá", "dàn"],
    "啈": ["hēng", "hèng"],
    "啋": ["cǎi", "xiāo"],
    "噣": ["zhòu", "zhuó"],
    "坢": ["bàn", "pǎn"],
    "坶": ["mǔ", "mù"],
    "娕": ["chuò", "lài"],
    "抪": ["bù", "pū"],
    "挐": ["ná", "rú"],
    "朾": ["chéng", "tīng", "chēng"],
    "沕": ["mì", "wù"],
    "淰": ["niǎn", "shěn"],
    "潒": ["dàng", "xiàng"],
    "潚": ["sù", "xiāo"],
    "燂": ["tán", "qián"],
    "甽": ["zhèn", "quǎn"],
    "痭": ["bēng", "péng"],
    "穈": ["méi", "mén"],
    "笓": ["bì", "pí"],
    "箵": ["xīng", "shěng"],
    "艐": ["kè", "zōng"],
    "茠": ["hāo", "xiū"],
    "藃": ["xiāo", "hào"],
    "蛣": ["qī", "jié"],
    "蟺": ["shàn", "chán"],
    "衹": ["zhǐ", "qí", "zhī"],
    "襢": ["tǎn", "zhàn"],
    "誃": ["yí", "chǐ", "chì"],
    "跕": ["diǎn", "dié", "tiē"],
    "跰": ["pián", "bèng"],
    "踳": ["chuǎn", "chǔn"],
    "蹍": ["niǎn", "zhǎn"],
    "轑": ["lǎo", "láo"],
    "顐": ["wèn", "hún"],
    "鱦": ["yìng", "shéng"],
}

# C-2: 8105 外のまれな字。よく使う字の異体字、または汉典の先頭読みが現在の既定と同じなので変えない
RARE_KEPT = {
    "勦": ["jiǎo", "chāo"],
    "彊": ["qiáng", "qiǎng", "jiàng"],
    "筩": ["tǒng", "tóng", "yǒng"],
    "荅": ["dá", "dā"],
    "婑": ["wǒ", "ruí"],
    "擭": ["huò", "wò"],
    "諕": ["xià", "háo"],
    "豰": ["hù", "bó"],
    "輘": ["líng", "léng"],
    "脀": ["zhēng", "chéng"],
    "掜": ["nǐ", "yì", "niè"],
    "橝": ["tán", "diàn"],
    "欥": ["yù", "yì"],
}

# B-4 の繁体字 -> 対応する簡体字（簡体字側の既定を overwrite.txt / pinyin.txt から引く）
SIMPLIFIED = {
    "嘽": "啴",
    "戧": "戗",
    "枒": "丫",
    "澮": "浍",
    "癉": "瘅",
    "磑": "硙",
    "繆": "缪",
    "謚": "谥",
    "躒": "跞",
    "釿": "𬬱",
    "頜": "颌",
}
# cspell:enable

ALL_PINNED = {
    **THIRD_LEVEL_ALIGNED,
    **THIRD_LEVEL_NOTE_CANDIDATE,
    **THIRD_LEVEL_KEPT,
    **TRADITIONAL_ALIGNED,
    **TRADITIONAL_KEPT,
    **RARE_ALIGNED,
    **RARE_KEPT,
}
# default differs from pinyin.txt's first reading
DIFFERS = {
    **THIRD_LEVEL_NOTE_CANDIDATE,
    **THIRD_LEVEL_KEPT,
    **TRADITIONAL_KEPT,
    **RARE_KEPT,
}
# default equals pinyin.txt's first reading
SAME = {**THIRD_LEVEL_ALIGNED, **TRADITIONAL_ALIGNED, **RARE_ALIGNED}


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


def _notes() -> dict[str, str]:
    """kMandarin_8105 doubt notes: character -> candidate after the last '->'."""
    notes = {}
    for line in K8105.read_text(encoding="utf-8").splitlines():
        if line.startswith("U+") and "->" in line:
            code, rest = line.split(":", 1)
            notes[chr(int(code[2:], 16))] = unicodedata.normalize(
                "NFC", rest.split("->")[-1].strip()
            )
    return notes


def test_counts():
    assert len(THIRD_LEVEL_ALIGNED) == 10
    assert len(THIRD_LEVEL_NOTE_CANDIDATE) == 2
    assert len(THIRD_LEVEL_KEPT) == 14
    assert len(TRADITIONAL_ALIGNED) == 11
    assert len(TRADITIONAL_KEPT) == 11
    assert len(RARE_ALIGNED) == 38
    assert len(RARE_KEPT) == 13
    assert len(ALL_PINNED) == 99


@pytest.mark.parametrize("char", list(ALL_PINNED))
def test_merged_readings(char):
    expected = ALL_PINNED[char]
    merged = _table(MERGED)
    assert merged[char] == _nfc(expected)
    assert len(set(merged[char])) == len(merged[char])


@pytest.mark.skipif(not PINYIN_TXT.exists(), reason="pinyin-data submodule is empty")
@pytest.mark.parametrize("char", list(SAME))
def test_default_matches_pinyin_data(char):
    pinyin = _table(PINYIN_TXT)
    assert pinyin[char][0] == _nfc(SAME[char])[0]
    # overwrite.txt keeps a subset of pinyin-data's readings
    assert set(SAME[char]) <= set(pinyin[char])


@pytest.mark.skipif(not PINYIN_TXT.exists(), reason="pinyin-data submodule is empty")
@pytest.mark.parametrize("char", list(DIFFERS))
def test_other_groups_differ_from_pinyin_data(char):
    pinyin = _table(PINYIN_TXT)
    assert pinyin[char][0] != _nfc(DIFFERS[char])[0]
    assert set(DIFFERS[char]) <= set(pinyin[char])


@pytest.mark.skipif(not K8105.exists(), reason="pinyin-data submodule is empty")
@pytest.mark.parametrize("char", list(THIRD_LEVEL_ALIGNED))
def test_aligned_third_level_has_no_doubt_note(char):
    assert char not in _notes()


@pytest.mark.skipif(not K8105.exists(), reason="pinyin-data submodule is empty")
@pytest.mark.parametrize("char", list(THIRD_LEVEL_NOTE_CANDIDATE))
def test_note_candidate_matches_the_8105_doubt_note(char):
    assert _notes()[char] == _nfc(THIRD_LEVEL_NOTE_CANDIDATE[char])[0]


@pytest.mark.skipif(not K8105.exists(), reason="pinyin-data submodule is empty")
@pytest.mark.parametrize("char", list(THIRD_LEVEL_KEPT))
def test_kept_third_level_default_equals_the_doubt_note(char):
    assert _notes()[char] == _nfc(THIRD_LEVEL_KEPT[char])[0]


@pytest.mark.skipif(not PINYIN_TXT.exists(), reason="pinyin-data submodule is empty")
@pytest.mark.parametrize("char", list(SIMPLIFIED))
def test_traditional_default_follows_the_simplified_character(char):
    overwrite = _table(OVERWRITE)
    pinyin = _table(PINYIN_TXT)
    simp = SIMPLIFIED[char]
    simp_default = (overwrite.get(simp) or pinyin[simp])[0]
    group = {**TRADITIONAL_ALIGNED, **TRADITIONAL_KEPT}
    assert _nfc(group[char])[0] == simp_default
