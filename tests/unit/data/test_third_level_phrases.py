# -*- coding: utf-8 -*-
"""Phrases that keep the old reading after the third-level default changes.

test_third_level_defaults.py pins the new default (first) readings. A word that
needs the previous default regresses unless phrases.txt lists it, so the words
confirmed in 汉典 are pinned here with their readings.
"""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
PHRASES = ROOT / "res" / "phonics" / "duo_yin_zi" / "phrases.txt"

# word -> reading
# cspell:disable
EXPECTED_PHRASES = {
    # 嬛 huán default (CC-CEDICT pián xuān; 汉典 lists biàn xuān and pián xuān)
    "便嬛": "pián/xuān",
    # 繆 móu / 缪 móu default (汉典 and several sources)
    "纰缪": "pī/miù",
    # 汉典 has the traditional headword
    "紕繆": "pī/miù",
    # 坶 mǔ default (汉典)
    "坶野": "mù/yě",
}
# cspell:enable


def _phrases() -> dict[str, str]:
    table = {}
    for line in PHRASES.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#") or ":" not in line:
            continue
        text, reading = line.split(":", 1)
        table[text.strip()] = unicodedata.normalize("NFC", reading.strip())
    return table


@pytest.mark.parametrize("word", list(EXPECTED_PHRASES))
def test_phrase_present_with_reading(word):
    assert _phrases().get(word) == unicodedata.normalize("NFC", EXPECTED_PHRASES[word])
