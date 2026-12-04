# -*- coding: utf-8 -*-
"""Taiwan place names where 崁 reads kǎn and 舺 reads jiǎ (both default elsewhere).

崁 now defaults to kàn and 舺 to xiá (pinyin.txt's first readings), so these
words keep their place-name reading through phrases.txt entries. Both are
attested in pinyin-data (cc_cedict.txt).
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
    "赤崁楼": "chì/kǎn/lóu",
    "赤崁樓": "chì/kǎn/lóu",
    "艋舺": "měng/jiǎ",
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
