# -*- coding: utf-8 -*-
"""overwrite.txt lines whose reading set equals pinyin.txt but whose order differs.

Issue #63 (rest). 121 lines were left after the first-level defaults were fixed:

- removed (53): the merged order follows pinyin.txt (抹 殷 涴 圩 媛; 為 繻 鈹, whose
  pinyin.txt default equals the simplified form's default; 45 rare characters
  with no simplified form in the mapping table)
- kept (the line is unchanged): 40 characters whose kMandarin_8105 note candidate
  equals the overwrite default, 8 characters whose overwrite default is the one in
  通用规范汉字字典 (candidates to fix upstream), and 19
  traditional characters whose overwrite default equals the simplified form's
- 堨: default becomes è (the other readings keep their order)
"""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
OVERWRITE = ROOT / "res/phonics/unicode_mapping_table/overwrite.txt"
MERGED = ROOT / "outputs/merged-mapping-table.txt"
PINYIN_TXT = ROOT / "res/pinyin-data/pinyin.txt"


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


# cspell:disable
# 抹 殷 涴 (default already equals pinyin.txt), 圩 and 媛 (pinyin.txt default)
REMOVED_BY_RULE = "抹殷涴圩媛"
# 為 繻 鈹: pinyin.txt default equals the simplified form's default
REMOVED_AS_TRADITIONAL = "為繻鈹"
# no simplified form in the mapping table
REMOVED_RARE = "佪傝傰僈儅姩帗掫揲朘朹橔瀎烋獶璾畽疄盳磈窐筊箄箌簂肣腃葥蓫蘉螲詶賹轘鄿釽鐀阣雽颾鬄魽鮨鶌鼆"
REMOVED = REMOVED_BY_RULE + REMOVED_AS_TRADITIONAL + REMOVED_RARE

# lines that stay exactly as they were: (kMandarin_8105 note candidate == default)
KEPT_NOTED = {
    "似": "sì,shì",
    "切": "qiē,qiè,qì",
    "呀": "yā,ya,xiā",
    "嗦": "suō,suo",
    "嘛": "má,ma",
    "嚼": "jiáo,jué,jiào",
    "子": "zǐ,zi",
    "尽": "jìn,jǐn",
    "椎": "zhuī,chuí",
    "泊": "bó,pō,pò",
    "澎": "péng,pēng",
    "琢": "zhuó,zuó",
    "瘩": "dá,da,dā",
    "粘": "nián,zhān",
    "茄": "qié,jiā",
    "茸": "róng,rōng,rǒng",
    "藉": "jiè,jí",
    "俟": "sì,qí",
    "嘬": "zuō,chuài",
    "摒": "bìng,bǐng",
    "擘": "bò,bāi",
    "柞": "zuò,zé,zhà",
    "珩": "héng,háng",
    "菟": "tù,tú",
    "葚": "shèn,rèn",
    "虺": "huǐ,huī",
    "豉": "chǐ,shì",
    "酢": "zuò,cù",
    "堲": "jí,cí",
    "婤": "zhōu,chōu",
    "孅": "xiān,qiān",
    "峿": "wú,yǔ",
    "扞": "hàn,gǎn",
    "暿": "xī,xǐ",
    "柷": "zhù,chù",
    "桲": "bó,po",
    "楪": "dié,yè",
    "浰": "lì,liàn",
    "耏": "ér,nài",
    "葰": "jùn,suī,suǒ",
}

# default only in 通用规范汉字字典 (kTGHZ2013); upstream fix candidates
KEPT_UPSTREAM_CANDIDATES = {
    "訾": "zǐ,zī",
    "妧": "yuán,wàn",
    "嶦": "shàn,zhān",
    "洓": "qì,sè,zì,suǒ",
    "茋": "dǐ,zhǐ",
    "萳": "nán,nǎn",
    "藦": "mó,mò",
    "芘": "bǐ,bì,pí",
}

# traditional characters whose default equals the simplified form's default
KEPT_TRADITIONAL = {
    "匱": "kuì,guì",
    "盡": "jìn,jǐn",
    "篢": "gōng,lǒng,gǎn",
    "縝": "zhěn,chēn",
    "繃": "bēng,bèng,běng",
    "蜆": "xiǎn,xiàn",
    "譙": "qiáo,qiào",
    "釩": "fán,fǎn,fàn",
    "鈮": "ní,nǐ",
    "鈿": "diàn,tián",
    "鍶": "sī,sōng",
    "鎘": "gé,lì",
    "鎬": "gǎo,hào",
    "靦": "miǎn,tiǎn",
    "頡": "jié,xié,jiá",
    "鯖": "qīng,zhēng",
    "鯽": "jì,zéi",
    "鰜": "jiān,qiàn",
    "齜": "zī,chái",
}

# cspell:enable


def test_counts():
    assert len(REMOVED) == len(set(REMOVED)) == 53
    assert len(KEPT_NOTED) == 40
    assert len(KEPT_UPSTREAM_CANDIDATES) == 8
    assert len(KEPT_TRADITIONAL) == 19
    # 53 removed + 40 + 8 + 19 + 堨 = 121
    assert len(REMOVED) + 40 + 8 + 19 + 1 == 121


@pytest.mark.parametrize("char", list(REMOVED))
def test_removed_char_not_in_overwrite(char):
    assert char not in _table(OVERWRITE)


@pytest.mark.skipif(not PINYIN_TXT.exists(), reason="pinyin-data submodule is empty")
@pytest.mark.parametrize("char", list(REMOVED))
def test_removed_char_merged_follows_pinyin_data(char):
    assert _table(MERGED)[char] == _table(PINYIN_TXT)[char]


@pytest.mark.parametrize(
    "char,readings",
    list(
        {
            **KEPT_NOTED,
            **KEPT_UPSTREAM_CANDIDATES,
            **KEPT_TRADITIONAL,
        }.items()
    ),
)
def test_kept_char_unchanged(char, readings):
    expected = [unicodedata.normalize("NFC", r) for r in readings.split(",")]
    assert _table(OVERWRITE)[char] == expected
    assert _table(MERGED)[char] == expected


def test_ai_default_is_e():
    # pinyin.txt: yè,è,ài; overwrite keeps its own order with è first
    expected = [unicodedata.normalize("NFC", r) for r in ("è", "ài", "yè")]
    assert _table(OVERWRITE)["堨"] == expected
    assert _table(MERGED)["堨"] == expected
