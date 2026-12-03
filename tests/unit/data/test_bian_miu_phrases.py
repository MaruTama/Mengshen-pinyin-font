# -*- coding: utf-8 -*-
"""Words where 便 reads pián and 缪 / 繆 reads miù (both default elsewhere).

便 defaults to biàn and 缪 / 繆 default to móu, so these words need phrases.txt
entries. Each word is attested in pinyin-data (pinyin.txt or cc_cedict.txt);
the traditional spellings are the same words in traditional characters.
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
    "大腹便便": "dà/fù/pián/pián",
    "空腹便便": "kōng/fù/pián/pián",
    "腹笥便便": "fù/sì/pián/pián",
    "便佞": "pián/nìng",
    "便嬖": "pián/bì",
    "大缪不然": "dà/miù/bù/rán",
    "大繆不然": "dà/miù/bù/rán",
    "绳愆纠缪": "shéng/qiān/jiū/miù",
    "繩愆糾繆": "shéng/qiān/jiū/miù",
    "悖缪": "bèi/miù",
    "悖繆": "bèi/miù",
    "缪种流传": "miù/zhǒng/liú/chuán",
    "繆種流傳": "miù/zhǒng/liú/chuán",
    "重纰貤缪": "chóng/pī/yí/miù",
    "重紕貤繆": "chóng/pī/yí/miù",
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
