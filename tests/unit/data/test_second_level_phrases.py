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
    # 偈 jì default (汉典 only)
    "偈偈": "jié/jié",
    # 儋 dān default
    "儋石之储": "dàn/shí/zhī/chǔ",
    "家无儋石": "jiā/wú/dàn/shí",
    # 嗑 kē default (CC-CEDICT only)
    "嗑药": "kè/yào",
    # 潦 lǎo default
    "潦倒": "liáo/dǎo",
    "潦草": "liáo/cǎo",
    # 踉 liáng default
    "踉跄": "liàng/qiàng",
    "跄踉": "qiàng/liàng",
    "踉踉跄跄": "liàng/liàng/qiàng/qiàng",
    "跃踉": "yuè/liàng",  # 汉典 only
    "踉跳": "liàng/tiào",  # 汉典 only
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
