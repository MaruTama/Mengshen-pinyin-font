# -*- coding: utf-8 -*-
"""Readings that no pinyin-data source attests are dropped from overwrite.txt.

overwrite.txt carried (character, reading) pairs that none of the files in
res/pinyin-data lists, and some more that only zdic.txt lists for characters
outside the 8105. A pair is removed when all of these hold:

- the reading carries a tone mark (not neutral) and is not the default (first),
- no phrase in phrases.txt uses it,
- no pinyin-data file lists it for the character (or, for characters outside
  the 8105, only zdic.txt does), and
- it is not one of the pairs in unattested_kept_readings.tsv.

The kept pairs are those that have another source of evidence:

- counterpart: the simplified counterpart has the reading
  (test_traditional_keeps_simplified_readings.py),
- traditional-counterpart: the character is the simplified counterpart of a traditional
  character whose counterpart row relies on the reading (e.g. 幂 mù for 冪),
- phrase-data: a word in the phrase-pinyin-data vocabulary uses it,
- zdic-only-counterpart: zdic.txt lists it for a non-8105 character and the
  simplified counterpart has it,
- phrase-index: removing it would renumber the stylistic sets (ss0N) of the
  duoyinzi outputs, because a later reading of the character is used by a phrase,
- test-pinned: a reading that test_traditional_keeps_simplified_readings.py or
  test_restored_readings.py requires (the simplified counterpart of a restored
  traditional reading, 哏 hēn),
- zdic-only-pinned: the same kind of pair, pinned by test_zdic_only_non8105_readings.py
  (e.g. 诶 ēi, Issue #30).

The kept pairs are listed in a data file because the phrase vocabulary lives in
a nested submodule and the simplified counterpart needs ICU, neither of which
is available in CI. Neutral-tone readings and readings that a phrase in
phrases.txt uses (e.g. 门 mēn) are out of scope.

The remaining readings keep their order, so the default (first reading) of every
touched character is unchanged. A line that becomes identical to pinyin.txt is
deleted.

The defaults that test_unattested_defaults.py aligned later are the exception: the
SAMPLE below names the default that holds after that change.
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
KEPT_FILE = Path(__file__).resolve().parent / "unattested_kept_readings.tsv"

# (character, removed reading, default reading); a sample of the removed pairs
# cspell:disable
SAMPLE = [
    ("刺", "là", "cì"),  # 一级
    ("悖", "bó", "bèi"),  # 一级
    ("淆", "yáo", "xiáo"),  # 一级
    ("苹", "pín", "píng"),  # 一级
    ("闯", "chuàng", "chuǎng"),  # 一级
    ("圹", "kuǎng", "kuàng"),  # 二级
    ("疃", "tǔn", "tuǎn"),  # 二级
    ("谟", "mò", "mó"),  # 二级
    ("颏", "hái", "kē"),  # 二级
    ("庼", "qīng", "qǐng"),  # 三级
    ("芈", "miē", "mǐ"),  # 三级
    ("鳒", "qiàn", "jiān"),  # 三级
    ("噆", "zā", "zǎn"),  # 外
    ("柭", "bá", "bā"),  # 外
    ("篰", "pǒu", "bù"),  # 外
    ("謅", "zhǒu", "zhōu"),  # 外
    ("顩", "qǐn", "yǎn"),  # 外
    ("噷", "hěn", "xīn"),  # 外, zdic only
    ("敪", "què", "duō"),  # 外, zdic only
    ("澋", "jǐng", "hòng"),  # 外, zdic only
    ("罧", "shēn", "shèn"),  # 外, zdic only
    ("雃", "jiān", "qiān"),  # 外, zdic only
]
# cspell:enable

# Readings pinned by other tests; they are attested by a pinyin-data file or are
# neutral, so the rules below never select them. Listed to document the intent.
PINNED = {
    ("U+8BF6", "ēi"),  # 诶, Issue #30 (all four tones of the interjection)
}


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
    codes = set()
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


def _kept() -> dict[str, set[tuple[str, str]]]:
    kept: dict[str, set[tuple[str, str]]] = {}
    for line in KEPT_FILE.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        kind, code, reading = line.split("\t")[:3]
        kept.setdefault(kind, set()).add((code, unicodedata.normalize("NFC", reading)))
    return kept


def _all_kept() -> set[tuple[str, str]]:
    return set().union(*_kept().values())


def _source_files() -> dict[str, dict[str, list[str]]]:
    return {p.name: _table(p) for p in sorted(PINYIN_DATA.glob("*.txt"))}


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


def test_no_unattested_toned_reading_remains():
    overwrite = _table(OVERWRITE)
    pinyin = _table(PINYIN_DATA / "pinyin.txt")
    sources = _source_files().values()
    used = _phrase_readings()
    kept = _all_kept()

    offenders = []
    for code, readings in overwrite.items():
        if code not in pinyin:  # characters pinyin.txt lacks are handled elsewhere
            continue
        for reading in readings[1:]:
            if _is_neutral(reading):
                continue
            if any(reading in src.get(code, []) for src in sources):
                continue
            if (code, reading) in used or (code, reading) in kept:
                continue
            offenders.append((code, reading))
    assert offenders == []


def test_no_zdic_only_toned_reading_of_non_8105_character_remains():
    overwrite = _table(OVERWRITE)
    sources = _source_files()
    zdic = sources.pop("zdic.txt")
    in_8105 = _in_8105()
    used = _phrase_readings()
    kept = _all_kept()

    offenders = []
    for code, readings in overwrite.items():
        if code in in_8105:
            continue
        for reading in readings[1:]:
            if _is_neutral(reading) or reading not in zdic.get(code, []):
                continue
            if any(reading in src.get(code, []) for src in sources.values()):
                continue
            if (code, reading) in used or (code, reading) in kept:
                continue
            offenders.append((code, reading))
    assert offenders == []


def test_kept_readings_are_still_in_overwrite():
    overwrite = _table(OVERWRITE)
    missing = [
        (code, reading)
        for code, reading in sorted(_all_kept())
        if reading not in overwrite.get(code, [])
    ]
    assert missing == []


def test_pinned_readings_remain():
    overwrite = _table(OVERWRITE)
    for code, reading in PINNED:
        assert reading in overwrite[code]


def test_counterpart_rows_name_a_simplified_character_that_has_the_reading():
    merged = _table(MERGED)  # the final table: a character it lacks has no readings
    kept = _kept()
    rows = kept["counterpart"] | kept["zdic-only-counterpart"]
    notes = {}
    for line in KEPT_FILE.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        kind, code, reading, _char, note = line.split("\t")[:5]
        if kind in ("counterpart", "zdic-only-counterpart"):
            notes[(code, unicodedata.normalize("NFC", reading))] = note
    assert set(notes) == rows

    def effective(char: str) -> list[str]:
        code = f"U+{ord(char):04X}"
        return merged.get(code, [])

    offenders = [
        (code, reading, notes[(code, reading)])
        for code, reading in sorted(rows)
        if not any(reading in effective(c) for c in notes[(code, reading)])
    ]
    assert offenders == []


def test_traditional_counterpart_rows_name_traditional_characters_that_need_them():
    merged = _table(MERGED)
    kept = _kept()
    rows = {}
    for line in KEPT_FILE.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        kind, code, reading, _char, note = line.split("\t")[:5]
        if kind == "traditional-counterpart":
            rows[(code, unicodedata.normalize("NFC", reading))] = note
    assert set(rows) == kept.get("traditional-counterpart", set())

    counterpart_rows = kept["counterpart"] | kept["zdic-only-counterpart"]
    notes = {}
    for line in KEPT_FILE.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        kind, code, reading, _char, note = line.split("\t")[:5]
        if kind in ("counterpart", "zdic-only-counterpart"):
            notes[(code, unicodedata.normalize("NFC", reading))] = note

    offenders = []
    for (code, reading), traditional in sorted(rows.items()):
        # every named traditional character keeps the reading, and names this
        # character as its counterpart
        for trad in traditional:
            trad_code = f"U+{ord(trad):04X}"
            if reading not in merged.get(trad_code, []):
                offenders.append((code, reading, trad, "traditional lacks it"))
            if chr(int(code[2:], 16)) not in notes.get((trad_code, reading), ""):
                offenders.append((code, reading, trad, "no counterpart row"))
        if reading not in merged.get(code, []):
            offenders.append((code, reading, traditional, "missing"))
    assert offenders == [] and counterpart_rows
