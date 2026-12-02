# -*- coding: utf-8 -*-
"""Default readings of 123 一级 characters (119 follow pinyin-data's pinyin.txt).

For these characters the first reading in overwrite.txt used to differ from
pinyin.txt while kMandarin_8105.txt (the source of pinyin.txt's first reading)
carries no "->" / "?" doubt note. The readings other than the first, and their
relative order, are unchanged.
"""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
MERGED = ROOT / "outputs" / "merged-mapping-table.txt"
PINYIN_TXT = ROOT / "res" / "pinyin-data" / "pinyin.txt"

# character -> default (first) reading
# cspell:disable
FIRST_LEVEL_DEFAULTS = {
    "两": "liǎng",
    "个": "gè",
    "么": "me",
    "亏": "kuī",
    "从": "cóng",
    "伐": "fá",
    "伺": "cì",
    "佣": "yōng",
    "傍": "bàng",
    "兑": "duì",
    "剖": "pōu",
    "劳": "láo",
    "匹": "pǐ",
    "危": "wēi",
    "厂": "chǎng",
    "叔": "shū",
    "叶": "yè",
    "叹": "tàn",
    "叽": "jī",
    "吨": "dūn",
    "听": "tīng",
    "呐": "nà",
    "咄": "duō",
    "咋": "zǎ",
    "哄": "hǒng",
    "唧": "jī",
    "圾": "jī",
    "坏": "huài",
    "坟": "fén",
    "垃": "lā",
    "堤": "dī",
    "奋": "fèn",
    "奥": "ào",
    "娱": "yú",
    "寂": "jì",
    "届": "jiè",
    "崖": "yá",
    "嵌": "qiàn",
    "巍": "wēi",
    "帆": "fān",
    "微": "wēi",
    "怜": "lián",
    "怯": "qiè",
    "息": "xī",
    "惋": "wǎn",
    "惜": "xī",
    "扒": "bā",
    "抚": "fǔ",
    "拗": "ǎo",
    "拙": "zhuō",
    "拟": "nǐ",
    "挟": "xié",
    "撇": "piē",
    "撒": "sā",
    "撩": "liāo",
    "播": "bō",
    "撮": "cuō",
    "敌": "dí",
    "昔": "xī",
    "晃": "huǎng",
    "曙": "shǔ",
    "曲": "qū",
    "术": "shù",
    "朴": "pǔ",
    "来": "lái",
    "构": "gòu",
    "柜": "guì",
    "柠": "níng",
    "栅": "zhà",
    "椰": "yē",
    "横": "héng",
    "殴": "ōu",
    "淆": "xiáo",
    "淑": "shū",
    "滨": "bīn",
    "漂": "piāo",
    "烛": "zhú",
    "熄": "xī",
    "痒": "yǎng",
    "眯": "mī",
    "眶": "kuàng",
    "着": "zhe",
    "穴": "xué",
    "究": "jiū",
    "突": "tū",
    "罢": "bà",
    "羡": "xiàn",
    "肤": "fū",
    "肮": "āng",
    "舍": "shě",
    "艘": "sōu",
    "茎": "jīng",
    "茬": "chá",
    "获": "huò",
    "著": "zhù",
    "薄": "báo",
    "薇": "wēi",
    "虫": "chóng",
    "虽": "suī",
    "蜕": "tuì",
    "蜡": "là",
    "蝎": "xiē",
    "褐": "hè",
    "触": "chù",
    "豁": "huō",
    "趋": "qū",
    "跌": "diē",
    "踱": "duó",
    "蹈": "dǎo",
    "辱": "rǔ",
    "达": "dá",
    "适": "shì",
    "酪": "lào",
    "酵": "jiào",
    "陕": "shǎn",
    "隶": "lì",
    "雌": "cí",
    "靡": "mí",
    "鞠": "jū",
    # 一级 characters whose pinyin.txt first reading is wrong or differs (noted)
    "掺": "chān",
    "肋": "lèi",
    "刹": "shā",
    "哩": "lī",
}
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
        table[chr(int(code[2:], 16))] = readings
    return table


def test_first_level_defaults_has_123_characters():
    assert len(FIRST_LEVEL_DEFAULTS) == 123


@pytest.mark.parametrize("char", list(FIRST_LEVEL_DEFAULTS))
def test_merged_default_reading(char):
    merged = _table(MERGED)
    expected = unicodedata.normalize("NFC", FIRST_LEVEL_DEFAULTS[char])
    assert merged[char][0] == expected
    assert len(set(merged[char])) == len(merged[char])


# pinyin-data's first reading is judged wrong for these two (càn for 掺, lē for
# 肋 in pinyin.txt), so overwrite.txt keeps its own line until upstream is fixed.
DIVERGES_FROM_PINYIN_DATA = {"掺", "肋"}


@pytest.mark.skipif(not PINYIN_TXT.exists(), reason="pinyin-data submodule is empty")
@pytest.mark.parametrize(
    "char", [c for c in FIRST_LEVEL_DEFAULTS if c not in DIVERGES_FROM_PINYIN_DATA]
)
def test_default_matches_pinyin_data(char):
    pinyin = _table(PINYIN_TXT)
    assert pinyin[char][0] == unicodedata.normalize("NFC", FIRST_LEVEL_DEFAULTS[char])


# cspell:disable
def test_shei_default_stays_shei():
    # pinyin-data の kMandarin_8105 は shuí を先頭にするが、辞書の見出しと
    # 《普通话异读词审音表》(1985) は「谁 shéi，又音 shuí」。本家が直るまで
    # overwrite.txt に shéi を残す。
    merged = _table(MERGED)
    assert merged["谁"][0] == unicodedata.normalize("NFC", "shéi")


# cspell:enable
