# -*- coding: utf-8 -*-
"""Phrases that keep the old reading after the second-level default changes.

test_second_level_defaults.py pins the new default (first) readings. A word that
needs the previous default regresses unless phrases.txt lists it, so a
representative word per affected character is pinned here with its reading.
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
    # 侗 dòng default
    "倥侗": "kōng/tóng",
    # 儋 dān default
    "儋石之储": "dàn/shí/zhī/chǔ",
    "家无儋石": "jiā/wú/dàn/shí",
    # 嗑 kè default (kē words: pinyin, CC-CEDICT, pypinyin / 汉典成语)
    "唠嗑": "lào/kē",
    "讪牙闲嗑": "shàn/yá/xián/kē",
    "嗑牙料嘴": "kē/yá/liào/zuǐ",
    # 町 tǐng default (畹町: large_pinyin only; 西门町: CC-CEDICT)
    "畹町": "wǎn/dīng",
    "西门町": "xī/mén/dīng",
    # 潦 lǎo default
    "潦倒": "liáo/dǎo",
    "潦草": "liáo/cǎo",
    # 踉 liáng default
    "踉跄": "liàng/qiàng",
    "跄踉": "qiàng/liàng",
    "踉踉跄跄": "liàng/liàng/qiàng/qiàng",
    # 陂 bēi default
    "黄陂": "huáng/pí",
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


# Words with no source beyond 汉典 (or equal to the default reading) are not listed.
@pytest.mark.parametrize("word", ["偈偈", "跃踉", "踉跳", "嗑药"])
def test_unsupported_phrase_absent(word):
    assert word not in _phrases()
