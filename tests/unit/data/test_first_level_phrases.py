# -*- coding: utf-8 -*-
"""Phrases that keep the old reading after the first-level default changes.

test_first_level_defaults.py pins the new default (first) readings. A word that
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
    # 哄 hǒng default
    "哄抢": "hōng/qiǎng",
    "一哄而上": "yì/hōng/ér/shàng",
    "一哄而起": "yī/hòng/ér/qǐ",
    "乱哄哄": "luàn/hōng/hōng",
    "闹哄哄": "nào/hōng/hōng",
    # 曲 qū default
    "作曲": "zuò/qǔ",
    "协奏曲": "xié/zòu/qǔ",
    "间奏曲": "jiān/zòu/qǔ",
    "旋曲": "xuán/qǔ",
    # 拗 ǎo default
    "执拗": "zhí/niù",
    "强嘴拗舌": "jiàng/zuǐ/niù/shé",
    # 着 zhe default
    "睡着": "shuì/zháo",
    "着火": "zháo/huǒ",
    # 舍 shě default
    "校舍": "xiào/shè",
    "东家西舍": "dōng/jiā/xī/shè",
    "打家截舍": "dǎ/jiā/jié/shè",
    # 薄 báo default
    "刻薄": "kè/bó",
    "单薄": "dān/bó",
    "薄寒中人": "bó/hán/zhòng/rén",
    "厚薄": "hòu/bó",
    "瘠薄": "jí/bó",
    "轻口薄舌": "qīng/kǒu/bó/shé",
    # 伺 cì default
    "窥伺": "kuī/sì",
    # 佣 yōng default
    "佣金": "yòng/jīn",
    # 靡 mí default
    "风靡": "fēng/mǐ",
    # 横 héng default
    "强横": "qiáng/hèng",
    # 撩 liāo default
    "撩拨": "liáo/bō",
    "撩开": "liáo/kāi",
    # 扒 bā default
    "扒手": "pá/shǒu",
    # 豁 huō default
    "显豁": "xiǎn/huò",
    "开豁": "kāi/huò",
    # 叶 yè default
    "叶韵": "xié/yùn",
    # 咋 zǎ default
    "咋舌": "zé/shé",
    # 撒 sā default
    "撒布": "sǎ/bù",
    # 撇 piē default
    "撇嘴": "piě/zuǐ",
    # 么 me default
    "挑么挑六": "tiāo/yāo/tiāo/liù",
    # 晃 huǎng default
    "摇晃": "yáo/huàng",
    # 术 shù default
    "白术": "bái/zhú",
    # 个 gè default, neutral tone ge after 这 那 哪
    "这个": "zhè/ge",
    "那个": "nà/ge",
    "哪个": "nǎ/ge",
    # 刹 shā default
    "古刹": "gǔ/chà",
    "刹那": "chà/nà",
    "梵刹": "fàn/chà",
    "宝刹": "bǎo/chà",
    "罗刹": "luó/chà",
    # 哩 lī default
    "咖哩": "gā/lí",
    "咖喱": "gā/lí",
    "名刹": "míng/chà",
    # 媛 yuàn default (pinyin-data); 婵媛 is chán yuán on 汉典
    "婵媛": "chán/yuán",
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
