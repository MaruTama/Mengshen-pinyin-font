#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""phrases.txt から多音字の 3 つの表を作る。

    python3 make_pattern_table.py [--source PATH] [--mapping PATH] [--out-dir DIR]

読むもの（既定はこのファイルからの相対パス）:

- res/phonics/duo_yin_zi/phrases.txt        手で書く唯一の語句表
- outputs/merged-mapping-table.txt          各字の読みの並び（先頭が既定の読み）

書くもの（outputs/）:

- duoyinzi_pattern_one.txt          1 字置換（lookup_rclt_0）
- duoyinzi_pattern_two.json         複数字置換（lookup_rclt_1）
- duoyinzi_exceptional_pattern.json 重なり語句（lookup_rclt_2）

振り分けと重なり語句の規則は phrase_source.py が決める。検査で止まったときは
終了コード 1 で、outputs を 1 つも書かない。
"""

import argparse
import copy
import json
import os
import sys
from pathlib import Path
from typing import Dict, Optional, Sequence

import phrase_source

PINYIN_MAPPING_TABLE = phrase_source.load_reading_table()
OUTPUT_DIR = phrase_source.SCRIPTS_DIR.parents[3] / "outputs"
OUTPUT_PATTERN_ONE_TABLE = "duoyinzi_pattern_one.txt"
OUTPUT_PATTERN_TWO_TABLE = "duoyinzi_pattern_two.json"
OUTPUT_EXCEPTION_PATTERN_TABLE = "duoyinzi_exceptional_pattern.json"

NORMAL_PRONUNCIATION = 0

# ss の番号振り
# [Tag: 'ss01' - 'ss20'](https://docs.microsoft.com/en-us/typography/opentype/spec/features_pt#-tag-ss01---ss20)
# uni4E0D　　　　標準の読みの拼音
# uni4E0D.ss00　ピンインの無い漢字グリフ。設定を変更するだけで拼音を変更できる
# uni4E0D.ss01　標準の読みの拼音（uni4E0D と重複しているが GSUB の置換（多音字のパターン）を無効にして強制的に置き換えるため）
# uni4E0D.ss02　以降、異読
SS_WITHOUT_PRONUNCIATION = 0
SS_NORMAL_PRONUNCIATION = 1
SS_VARIATIONAL_PRONUNCIATION = 2


# [階層構造のあるdictをupdateする](https://www.greptips.com/posts/1242/)
def deepupdate(dict_base, other):
    for k, v in other.items():
        if isinstance(v, dict) and k in dict_base:
            deepupdate(dict_base[k], v)
        else:
            dict_base[k] = v


def replace_chr(target_str, index, replace_character):
    tmp = list(target_str)
    tmp[index] = replace_character
    return "".join(tmp)


def expand_pattern_list2str(patterns):
    return "|".join(patterns)


"""
ここから pattern_one のための関数
"""


def add_pattern_one_table(pattern_table, character, pinyin, pattern):
    if not (pinyin in PINYIN_MAPPING_TABLE[character]):
        message = "{} => {} は 正しいピンインではありません".format(character, pinyin)
        raise Exception(message)

    if not (character in pattern_table):
        pattern_table.update(
            {
                character: {
                    "pinyin": PINYIN_MAPPING_TABLE[character],
                    "patterns": {pinyin: [pattern]},
                }
            }
        )
        return

    if not (pinyin in pattern_table[character]["patterns"]):
        new_dict_of_character = pattern_table[character]
        deepupdate(new_dict_of_character, {"patterns": {pinyin: [pattern]}})
        pattern_table.update({character: new_dict_of_character})
    else:
        new_dict_of_character = pattern_table[character]
        new_patterns = new_dict_of_character["patterns"][pinyin]
        new_patterns.append(pattern)
        deepupdate(new_dict_of_character, {"patterns": {pinyin: new_patterns}})
        pattern_table.update({character: new_dict_of_character})


# pattern_table[漢字]["patterns"] が標準の読み一つだけのときは不要なパターンである。
# （標準的なピンインで構成された単語なので消してもいいが、もったいないので他のパターンに入れる. 他のパターンが見つからないなら削除）
# 辨 {'pinyin': ['biàn', 'biǎn', 'bàn', 'piàn'], 'patterns': {'biàn': ['~别']}}
# なら 别 のテーブルに移動する
def compress_pattern_one_table(pattern_table):
    pattern_table_4_work = copy.deepcopy(pattern_table)
    # 標準の読みだけのものに限る。標準でない読み（个 の gè など）だけのパターンは
    # 表から外すと規則そのものが失われるので残す。
    characters_of_having_pattern_length_one_only = [
        c
        for c in pattern_table
        if len(pattern_table[c]["patterns"]) == 1
        and PINYIN_MAPPING_TABLE[c][NORMAL_PRONUNCIATION]
        in pattern_table[c]["patterns"]
    ]

    for character in characters_of_having_pattern_length_one_only:
        normal_pronunciation_patterns = list(
            pattern_table_4_work[character]["patterns"].values()
        )[NORMAL_PRONUNCIATION]
        for normal_pronunciation_pattern in normal_pronunciation_patterns:
            phrase = normal_pronunciation_pattern.replace("~", character)
            # 置き換え先を探す
            index_of_destination_character = search_4_replacement_destination(
                phrase, character, pattern_table_4_work
            )
            if index_of_destination_character is not None:
                destination_character = phrase[index_of_destination_character]
                pinyin = PINYIN_MAPPING_TABLE[destination_character][
                    NORMAL_PRONUNCIATION
                ]
                # replace で置き換えると　累累: lěi/lèi　のpatternが ~~ になるので手動で置換する
                normal_pronunciation_pattern = replace_chr(
                    phrase, index_of_destination_character, "~"
                )
                add_pattern_one_table(
                    pattern_table_4_work,
                    destination_character,
                    pinyin,
                    normal_pronunciation_pattern,
                )
        pattern_table_4_work.pop(character)

    return pattern_table_4_work


def search_4_replacement_destination(phrase, source_character, pattern_table):
    for index in range(len(phrase)):
        destination_character = phrase[index]
        if (
            destination_character != source_character
            and destination_character in pattern_table
        ):
            if len(pattern_table[destination_character]["patterns"]) > 1:
                return index
    return None


# order は merged-mapping-table.txt の読みの添字 + 1（= ss 番号）。
# パターンの無い読みを飛ばしても番号を詰めない（ssNN = readings[NN-1] の規約を守る）
def render_pattern_one_table(pattern_table):
    lines = []
    for character in pattern_table:
        for index, pinyin in enumerate(PINYIN_MAPPING_TABLE[character]):
            if pinyin in list(pattern_table[character]["patterns"].keys()):
                order = SS_NORMAL_PRONUNCIATION + index
                str_patterns = expand_pattern_list2str(
                    pattern_table[character]["patterns"][pinyin]
                )
                lines.append(
                    "{0}, {1}, {2}, [{3}]\n".format(
                        order, character, pinyin, str_patterns
                    )
                )
    return "".join(lines)


def export_pattern_one_table(pattern_table, PATTERN_ONE_TABLE_FILE):
    with open(PATTERN_ONE_TABLE_FILE, mode="w", encoding="utf-8") as write_file:
        write_file.write(render_pattern_one_table(pattern_table))


# 単語中に含まれる標準的でないピンインの数と、その字（位置, 字）を返す
def seek_variational_pronunciation_in_phrase(phrase):
    positions = phrase_source.non_default_positions(phrase, PINYIN_MAPPING_TABLE)
    return len(positions), [(i, phrase.text[i]) for i in positions]


def make_pattern_one(phrases):
    """
    こんな感じの辞書を作り、パターンテーブル（duoyinzi_pattern_one.txt の中身）を返す
    {
        "供": {
            "pinyin": ["gōng","gòng"],
            "pattern": {
                "gōng": ["~给","~应"],
                "gòng": ["~养","自~"]
            }
        }
    }
    """
    pattern_table = {}
    for phrase_instance in phrases:
        count_variational_pronunciation, target_hanzes = (
            seek_variational_pronunciation_in_phrase(phrase_instance)
        )
        phrase = phrase_instance.text
        # 単語はすべて標準的なピンイン
        # ピンインを複数持つ(かつ今回は標準的なピンインで読む）漢字を見つけ次第入れる。先勝ち。
        # 単一の読みしか持たない漢字で構成される単語は除外する
        if 0 == count_variational_pronunciation:
            for i in range(len(phrase)):
                character = phrase[i]
                if 1 < len(PINYIN_MAPPING_TABLE[character]):
                    pinyin = phrase_instance.readings[i]
                    # replace で置き換えると　累累: lěi/lèi　のpatternが ~~ になるので、手動で置換する
                    pattern = replace_chr(phrase, i, "~")
                    add_pattern_one_table(pattern_table, character, pinyin, pattern)
                    break
        # 対象の多音字の漢字のパターンに入れる
        elif 1 == count_variational_pronunciation:
            idx, target_hanzi = target_hanzes[0]
            variational_pronunciation = phrase_instance.readings[idx]
            pattern = replace_chr(phrase, idx, "~")
            add_pattern_one_table(
                pattern_table, target_hanzi, variational_pronunciation, pattern
            )
        else:
            message = "{} は 2文字以上 多音字を含んでいます。".format(phrase)
            raise Exception(message)

    pattern_table = compress_pattern_one_table(pattern_table)
    return render_pattern_one_table(pattern_table)


"""
ここから pattern_two のための関数
"""


# lookup table の番号にする
def get_pinyin_priority(character, pinyin):
    # uni4E0D　　　　標準の読みの拼音
    # uni4E0D.ss00　無印の漢字グリフ。設定を変更するだけで拼音を変更できる
    # uni4E0D.ss01　以降、異読なので、必ず "1" 以上になる. なので、- 1 をして添字を0から開始にする
    return PINYIN_MAPPING_TABLE[character].index(pinyin) - 1


def add_lookup4pattern_two(lookup_table_dict, phrase_instance):
    _, has_variational_pronunciation_hanzes = seek_variational_pronunciation_in_phrase(
        phrase_instance
    )
    for idx, target_character in has_variational_pronunciation_hanzes:
        pinyin = phrase_instance.readings[idx]
        priority = get_pinyin_priority(target_character, pinyin)
        lookup_name = "lookup_pattern_1{}".format(priority)
        if not (lookup_name in lookup_table_dict):
            lookup_table_dict.update({lookup_name: {}})
        if not (target_character in lookup_table_dict[lookup_name]):
            ss = SS_VARIATIONAL_PRONUNCIATION + priority
            lookup_table_dict[lookup_name].update(
                {target_character: f"{target_character}.ss{ss:02d}"}
            )


def get_pattern4pattern_two(phrase_instance):
    phrase_value = [{character: None} for character in phrase_instance.text]
    _, has_variational_pronunciation_hanzes = seek_variational_pronunciation_in_phrase(
        phrase_instance
    )
    for idx, target_character in has_variational_pronunciation_hanzes:
        pinyin = phrase_instance.readings[idx]
        priority = get_pinyin_priority(target_character, pinyin)
        phrase_value[idx] = {target_character: "lookup_pattern_1{}".format(priority)}
    return phrase_value


def make_pattern_two(phrases):
    """
    占卜: zhān/bǔ なら
    {
        "lookup_table": {"lookup_10": {"占": "占.ss02", "卜": "卜.ss02"}},
        "patterns": {"占卜": [{"占": "lookup_10"}, {"卜": "lookup_10"}]}
    }
    lookup の番号は merged-mapping-table.txt の読みの添字 - 1
    """
    dict_base = {"lookup_table": {}, "patterns": {}}
    for phrase_instance in phrases:
        add_lookup4pattern_two(dict_base["lookup_table"], phrase_instance)
        pattern = get_pattern4pattern_two(phrase_instance)
        dict_base["patterns"].update({phrase_instance.text: pattern})
    return json.dumps(dict_base, indent=4, ensure_ascii=False)


"""
ここから重なり語句（出力名は exceptional_pattern）のための関数
"""


# [5.f.ii. Specifying exceptions to the Chain Sub rule](http://adobe-type-tools.github.io/afdko/OpenTypeFeatureFileSpecification.html#5fii-specifying-exceptions-to-the-chain-sub-rule)
# 着手: zhuó/shǒu, 背着手: bèi/zhe/shǒu なら 背着手 の規則を 着手 より前に置く。
# 轴子: zhóu/zǐ は既定の読みだけなので規則を作らない。
def make_exceptional_pattern(families):
    data = phrase_source.derive_exceptional(families, PINYIN_MAPPING_TABLE)
    return json.dumps(data, indent=4, ensure_ascii=False)


def build_outputs(phrases) -> Dict[str, str]:
    """3 つの出力の中身（ファイル名 -> 文字列）。phrases は検査済みであること。"""
    result = phrase_source.classify(phrases, PINYIN_MAPPING_TABLE)
    return {
        OUTPUT_PATTERN_ONE_TABLE: make_pattern_one(result.pattern_one),
        OUTPUT_PATTERN_TWO_TABLE: make_pattern_two(result.pattern_two),
        OUTPUT_EXCEPTION_PATTERN_TABLE: make_exceptional_pattern(result.exceptional),
    }


def _write_all(outputs: Dict[str, str], out_dir: Path) -> None:
    """一時ファイルに全部書いてから置き換える（途中で止まっても混ざらない）。"""
    temporary = {}
    try:
        for name, text in outputs.items():
            path = out_dir / (name + ".tmp")
            with open(path, mode="w", encoding="utf-8") as write_file:
                write_file.write(text)
            temporary[name] = path
        for name, path in temporary.items():
            os.replace(path, out_dir / name)
    finally:
        for path in temporary.values():
            if path.exists():
                path.unlink()


def _print_summary(phrases) -> None:
    result = phrase_source.classify(phrases, PINYIN_MAPPING_TABLE)
    print(
        f"single substitution: {len(result.pattern_one)} phrases, "
        f"multi substitution: {len(result.pattern_two)} phrases"
    )
    for family in result.exceptional:
        print("overlapping phrases: " + ", ".join(p.text for p in family))


def main(argv: Optional[Sequence[str]] = None) -> int:
    global PINYIN_MAPPING_TABLE
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=phrase_source.SOURCE_FILE)
    parser.add_argument(
        "--mapping", type=Path, default=phrase_source.MAPPING_TABLE_FILE
    )
    parser.add_argument("--out-dir", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args(argv)

    PINYIN_MAPPING_TABLE = phrase_source.load_reading_table(args.mapping)
    try:
        phrases = phrase_source.load_phrases(args.source)
        errors = phrase_source.check(phrases, PINYIN_MAPPING_TABLE)
        if not errors:
            outputs = build_outputs(phrases)
    except phrase_source.PhraseSourceError as error:
        errors = [str(error)]
    if errors:
        print("Error: {} (outputs are not written)".format(args.source))
        for error in errors:
            print("  " + error)
        return 1

    _print_summary(phrases)
    _write_all(outputs, args.out_dir)
    print("success!")
    for name in outputs:
        print(f"Output {name}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
