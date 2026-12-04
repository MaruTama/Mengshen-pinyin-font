# -*- coding: utf-8 -*-
"""Defaults that no pinyin-data source attests are aligned to pinyin-data.

overwrite.txt gave 1,095 characters a default (first reading) that pinyin.txt
does not list. For 1,034 of them the default is replaced by the first reading
of pinyin.txt (or, for 歛 紮 銻, by the reading the simplified character has as
default; for 鸀 𬭸 𬳶 𬸣 𬜯, which pinyin.txt lacks, by the reading the 汉典 lists
first). The old default is dropped from the list when nothing else attests it,
and kept right after the new default otherwise (see test_unattested_readings.py
and unattested_kept_readings.tsv). The other 61 defaults are listed in
kept_added_defaults.tsv with the reason they stay.

aligned_defaults.tsv lists the 1,034 characters with their old and new default.
"""

from __future__ import annotations

import unicodedata
from functools import lru_cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
OVERWRITE = ROOT / "res" / "phonics" / "unicode_mapping_table" / "overwrite.txt"
MERGED = ROOT / "outputs" / "merged-mapping-table.txt"
PINYIN = ROOT / "res" / "pinyin-data" / "pinyin.txt"
DATA = Path(__file__).resolve().parent
ALIGNED = DATA / "aligned_defaults.tsv"
KEPT_ADDED = DATA / "kept_added_defaults.tsv"


@lru_cache(maxsize=None)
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


def _rows(path: Path) -> list[list[str]]:
    return [
        [unicodedata.normalize("NFC", f) for f in line.split("\t")]
        for line in path.read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#")
    ]


ALIGNED_ROWS = _rows(ALIGNED)
KEPT_ROWS = _rows(KEPT_ADDED)


def test_aligned_table_has_1034_characters():
    assert len(ALIGNED_ROWS) == 1034
    assert len({code for code, *_ in ALIGNED_ROWS}) == 1034


@pytest.mark.parametrize(
    ("code", "char", "old", "new"), ALIGNED_ROWS, ids=[r[1] for r in ALIGNED_ROWS]
)
def test_default_is_aligned(code, char, old, new):
    assert f"U+{ord(char):04X}" == code
    assert old != new
    overwrite = _table(OVERWRITE)
    pinyin = _table(PINYIN)
    effective = overwrite.get(code, pinyin.get(code, []))
    assert effective[0] == new
    assert _table(MERGED)[code][0] == new


def test_every_default_that_pinyin_txt_does_not_list_is_allowed():
    overwrite = _table(OVERWRITE)
    pinyin = _table(PINYIN)
    allowed = {(code, default) for code, _char, default, _why in KEPT_ROWS}
    offenders = [
        (code, readings[0])
        for code, readings in overwrite.items()
        if code in pinyin  # characters pinyin.txt lacks have no reference
        and readings[0] not in pinyin[code]
        and (code, readings[0]) not in allowed
    ]
    assert offenders == []


def test_allowed_defaults_are_still_defaults():
    overwrite = _table(OVERWRITE)
    stale = [
        (code, default)
        for code, _char, default, _why in KEPT_ROWS
        if overwrite.get(code, [""])[0] != default
    ]
    assert stale == []


def test_allowed_defaults_have_a_reason():
    assert [r for r in KEPT_ROWS if not r[3].strip()] == []
