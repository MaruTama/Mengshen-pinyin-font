#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""phrases.txt を「字ごと」に並べ直す。

    python format_phrases.py [--check] [--source PATH] [--mapping PATH]

語は phrases.txt のどこに足してもよい。足したらこのスクリプトを実行する。
`--check` はファイルを書かず、整形済みでなければ終了コード 1 にする。

並べ方（phrases.txt は毎回このスクリプトが作り直す。見出しは手で書かない）:

- 各語は 1 つの節に入る。節の字（軸の字）は、語の中で既定でない読みの字のうち
  最も左のもの。全部の字が既定の読みの語は、読みを 2 つ以上持つ字のうち最も左の
  もの。それも無ければ先頭の字
- 節の順: 軸の字の既定の読みの拼音順（声調なしの綴り、声調、字の文字コード）
- 節の中: 軸の字の読みごとの小見出し。既定の読みが先、あとは
  merged-mapping-table.txt の読みの順
- 小見出しの中: 語が短い順、同じ長さなら語の文字コード順

語と読みは変えない。生成物の順はこの並びに依らない（make_pattern_table.py が
語の長さと文字コードで並べ直す）ので、並べ替えてもフォントは変わらない。
"""

import argparse
import sys
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import phrase_source
from phrase_source import Phrase, Table

HEADER = """\
# 多音字の語句表。1 行に 1 語句、`語句: 読み/読み/...`（字ごとに 1 音節）。
# 空行と `#` で始まる行は読み飛ばす。
#
# 語はどこに足してもよい。足したら format_phrases.py を実行する
# （python res/phonics/duo_yin_zi/scripts/format_phrases.py）。見出しと並びは
# このスクリプトが作り直すので、手で整えなくてよい。`--check` で整形済みかを調べる。
#
# 並べ方（語と読みは変えない）:
# - 各語は 1 つの節（`# ==== 字（既定 読み）`）に入る。節の字は、語の中で既定でない
#   読みの字のうち最も左のもの。全部の字が既定の読みの語は、読みを 2 つ以上持つ字の
#   うち最も左のもの。それも無ければ先頭の字
# - 節の順は、節の字の既定の読みの拼音順（声調なしの綴り、声調、字の文字コード）
# - 節の中は、節の字の読みごとの小見出し（`# 字 読み`）。既定の読みが先、
#   あとは outputs/merged-mapping-table.txt の読みの順
# - 小見出しの中は、語が短い順、同じ長さなら語の文字コード順
#
# 1 字置換・複数字置換・重なり語句の振り分けと生成物の順は make_pattern_table.py が
# outputs/merged-mapping-table.txt の既定の読みから決める（README_JP.md）。この並びは
# 生成物に影響しない。
"""

SECTION = "# ==== {char}（既定 {reading}）"
SUB_HEADING = "# {char} {reading}"

_TONES = {"̄": 1, "́": 2, "̌": 3, "̀": 4}
_NEUTRAL = 5


def pinyin_key(reading: str) -> Tuple[str, int]:
    """拼音順の鍵: (声調なしの綴り, 声調)。軽声は最後。

    ü と ê の記号は綴りの一部として残す（lǜ ≠ lù）。
    """
    spelling = []
    tone = _NEUTRAL
    for mark in unicodedata.normalize("NFD", reading):
        if mark in _TONES:
            tone = _TONES[mark]
        else:
            spelling.append(mark)
    return "".join(spelling), tone


def pivot_index(phrase: Phrase, table: Table) -> int:
    """語の節の字（軸の字）の位置。"""
    non_default = phrase_source.non_default_positions(phrase, table)
    if non_default:
        return non_default[0]
    for i, char in enumerate(phrase.text):
        if len(table[char]) >= 2:
            return i
    return 0


def _section_key(char: str, table: Table) -> Tuple[str, int, int]:
    spelling, tone = pinyin_key(table[char][phrase_source.DEFAULT_READING])
    return spelling, tone, ord(char)


def _phrase_key(phrase: Phrase) -> Tuple[int, str]:
    """小見出しの中の順: 語が短い順、同じ長さなら語の文字コード順。"""
    return len(phrase.text), phrase.text


def format_phrases(phrases: Sequence[Phrase], table: Table) -> str:
    """phrases.txt の中身（末尾は改行 1 つ）。入力の順には依らない。"""
    sections: Dict[str, Dict[str, List[Phrase]]] = {}
    for phrase in phrases:
        i = pivot_index(phrase, table)
        char = phrase.text[i]
        sections.setdefault(char, {}).setdefault(phrase.readings[i], []).append(phrase)

    blocks = [HEADER.rstrip("\n")]
    for char in sorted(sections, key=lambda c: _section_key(c, table)):
        readings = table[char]
        lines = [SECTION.format(char=char, reading=readings[0])]
        by_reading = sections[char]
        for reading in sorted(by_reading, key=readings.index):
            lines.append(SUB_HEADING.format(char=char, reading=reading))
            for phrase in sorted(by_reading[reading], key=_phrase_key):
                lines.append(f"{phrase.text}: {'/'.join(phrase.readings)}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="整形済みでなければ 1")
    parser.add_argument("--source", type=Path, default=phrase_source.SOURCE_FILE)
    parser.add_argument(
        "--mapping", type=Path, default=phrase_source.MAPPING_TABLE_FILE
    )
    args = parser.parse_args(argv)

    table = phrase_source.load_reading_table(args.mapping)
    try:
        phrases = phrase_source.load_phrases(args.source)
        errors = phrase_source.check(phrases, table)
    except phrase_source.PhraseSourceError as error:
        errors = [str(error)]
    if errors:
        print("Error: {} (not formatted)".format(args.source))
        for error in errors:
            print("  " + error)
        return 1

    text = format_phrases(phrases, table)
    current = args.source.read_text(encoding="utf-8")
    if args.check:
        if current != text:
            print(
                f"{args.source} is not formatted: "
                "run `python res/phonics/duo_yin_zi/scripts/format_phrases.py`"
            )
            return 1
        print(f"{args.source} is formatted.")
        return 0
    if current == text:
        print(f"{args.source} is already formatted.")
    else:
        args.source.write_text(text, encoding="utf-8")
        print(f"Wrote {args.source} ({len(phrases)} phrases).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
