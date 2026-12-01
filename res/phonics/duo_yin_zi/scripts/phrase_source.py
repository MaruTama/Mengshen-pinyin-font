# -*- coding: utf-8 -*-
"""多音字の語句表 phrases.txt を読み、パターン 1・2・例外パターンに振り分ける。

標準ライブラリだけを使う（tools/make_duoyinzi_dictionary.py、webapp、skill の
スクリプトからも読み込む）。パスはこのファイルからの相対で決めるので、どこから
実行してもよい。

phrases.txt の書式: 1 行に 1 語句、`語句: 読み/読み/...`（字ごとに 1 音節）。
空行と `#` で始まる行は読み飛ばす。

振り分け（既定の読み = merged-mapping-table.txt の先頭の読み）:

- 例外パターン: 別の語句の一部になっていて、その位置の読みが食い違う語句と、
  それを含む語句（含み合いでつながった語句をまとめて 1 つの族にする）
- パターン 2: 残りのうち、既定でない読みの字が 2 個以上の語句
- パターン 1: 残りのうち、既定でない読みの字が 0〜1 個の語句
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Tuple, Union

SCRIPTS_DIR = Path(__file__).resolve().parent
SOURCE_FILE = SCRIPTS_DIR.parent / "phrases.txt"
MAPPING_TABLE_FILE = SCRIPTS_DIR.parents[3] / "outputs" / "merged-mapping-table.txt"

DEFAULT_READING = 0
# グリフの名前: 字.ssNN は readings[NN-1] の読み（ss01 = 既定の読み）
SS_OFFSET = 1
EXCEPTIONAL_LOOKUP = "lookup_pattern_2{}"

Table = Dict[str, List[str]]
PathLike = Union[str, "os.PathLike[str]"]


class PhraseSourceError(ValueError):
    """語句表が読めない、または規則を作れない。"""


class Phrase(NamedTuple):
    text: str
    readings: Tuple[str, ...]
    line: int


@dataclass
class Classification:
    pattern_one: List[Phrase] = field(default_factory=list)
    pattern_two: List[Phrase] = field(default_factory=list)
    # 族のリスト。族の中は長い語句が先（同じ長さは表の順）
    exceptional: List[List[Phrase]] = field(default_factory=list)


def parse_phrases(text: str, name: str = "phrases.txt") -> List[Phrase]:
    phrases: List[Phrase] = []
    for number, line in enumerate(text.split("\n"), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        phrase, separator, reading = line.partition(": ")
        if not separator or not phrase:
            raise PhraseSourceError(
                f"{name} line {number}: expected '語句: 読み/読み', got {line!r}"
            )
        readings = tuple(reading.split("/"))
        if len(readings) != len(phrase):
            raise PhraseSourceError(
                f"{name} line {number}: {phrase} has {len(phrase)} characters "
                f"but {len(readings)} syllables ({reading!r})"
            )
        phrases.append(Phrase(phrase, readings, number))
    return phrases


def load_phrases(path: PathLike = SOURCE_FILE) -> List[Phrase]:
    path = Path(path)
    return parse_phrases(path.read_text(encoding="utf-8"), path.name)


def load_reading_table(path: PathLike = MAPPING_TABLE_FILE) -> Table:
    """`U+7740: zháo,zhù,...  #着` の行を {字: [読み, ...]} にする。"""
    table: Table = {}
    with open(path, encoding="utf-8") as read_file:
        for line in read_file:
            if not line.startswith("U+"):
                continue
            table[chr(int(line.split(":")[0][2:], 16))] = line.split(" ")[1].split(",")
    return table


def non_default_positions(phrase: Phrase, table: Table) -> List[int]:
    """既定でない読みの字の位置（同じ字も位置ごとに数える）。"""
    return [
        i
        for i, (char, reading) in enumerate(zip(phrase.text, phrase.readings))
        if reading != table[char][DEFAULT_READING]
    ]


def _occurrences(inner: str, outer: str) -> List[int]:
    found = []
    start = outer.find(inner)
    while start >= 0:
        found.append(start)
        start = outer.find(inner, start + 1)
    return found


def containment_pairs(
    phrases: List[Phrase],
) -> Tuple[List[Tuple[Phrase, Phrase]], List[Tuple[Phrase, Phrase]]]:
    """(含まれる語句, 含む語句) の組を、読みが一致する組と食い違う組に分ける。

    含む語句の中のどこか 1 か所でも読みが違えば食い違う組とする。
    """
    consistent: List[Tuple[Phrase, Phrase]] = []
    conflicting: List[Tuple[Phrase, Phrase]] = []
    for inner in phrases:
        for outer in phrases:
            if inner.text == outer.text or inner.text not in outer.text:
                continue
            size = len(inner.text)
            agrees = all(
                outer.readings[at : at + size] == inner.readings
                for at in _occurrences(inner.text, outer.text)
            )
            (consistent if agrees else conflicting).append((inner, outer))
    return consistent, conflicting


def _families(
    phrases: List[Phrase], conflicting: List[Tuple[Phrase, Phrase]]
) -> List[List[Phrase]]:
    """食い違う組でつながった語句をまとめる。族は最初の語句の表の順に並べる。"""
    parent = {p.text: p.text for p in phrases}

    def root(text: str) -> str:
        while parent[text] != text:
            text = parent[text]
        return text

    for inner, outer in conflicting:
        parent[root(inner.text)] = root(outer.text)
    members = {inner.text for inner, _ in conflicting} | {
        outer.text for _, outer in conflicting
    }
    groups: Dict[str, List[Phrase]] = {}
    for phrase in phrases:
        if phrase.text in members:
            groups.setdefault(root(phrase.text), []).append(phrase)
    return [
        sorted(group, key=lambda p: (-len(p.text), p.line)) for group in groups.values()
    ]


def classify(phrases: List[Phrase], table: Table) -> Classification:
    _, conflicting = containment_pairs(phrases)
    result = Classification(exceptional=_families(phrases, conflicting))
    exceptional = {p.text for family in result.exceptional for p in family}
    for phrase in phrases:
        if phrase.text in exceptional:
            continue
        if len(non_default_positions(phrase, table)) >= 2:
            result.pattern_two.append(phrase)
        else:
            result.pattern_one.append(phrase)
    return result


def check(phrases: List[Phrase], table: Table) -> List[str]:
    """生成の前に止める誤りを返す（空なら問題なし）。"""
    errors: List[str] = []
    seen: Dict[str, Phrase] = {}
    for phrase in phrases:
        if phrase.text in seen:
            errors.append(
                f"line {phrase.line}: duplicate phrase {phrase.text} "
                f"(also line {seen[phrase.text].line})"
            )
        seen.setdefault(phrase.text, phrase)
        for char, reading in zip(phrase.text, phrase.readings):
            if char not in table:
                errors.append(
                    f"line {phrase.line}: {phrase.text}: {char} is not in "
                    "merged-mapping-table.txt"
                )
            elif reading not in table[char]:
                errors.append(
                    f"line {phrase.line}: {phrase.text}: {char} {reading!r} is not "
                    f"one of the readings {table[char]}"
                )
    if errors:
        return errors

    # パターン 1 の語句どうしが同じ読みで含み合うのは書きすぎ。短い方だけ残す。
    one = {p.text for p in classify(phrases, table).pattern_one}
    consistent, _ = containment_pairs(phrases)
    for inner, outer in consistent:
        if inner.text in one and outer.text in one:
            errors.append(
                f"line {outer.line}: {outer.text} contains {inner.text} "
                f"(line {inner.line}) with the same readings; remove one of them"
            )
    return errors


def _ss_number(char: str, reading: str, table: Table) -> int:
    return table[char].index(reading) + SS_OFFSET


def _ignore_string(outer: Phrase, mark: int) -> str:
    return " ".join(c + ("'" if i == mark else "") for i, c in enumerate(outer.text))


Targets = Dict[str, List[int]]


def _inner_marks(outer: Phrase, family: List[Phrase], targets: Targets) -> List[int]:
    """outer の中の、ほかの語句の規則が最初に置き換える位置。"""
    return sorted(
        {
            at + targets[inner.text][0]
            for inner in family
            if inner.text != outer.text
            and inner.text in outer.text
            and targets[inner.text]
            for at in _occurrences(inner.text, outer.text)
        }
    )


def _rule_for(
    outer: Phrase, family: List[Phrase], targets: Targets
) -> Tuple[bool, Optional[str]]:
    """(規則を作るか, ignore の文字列) を返す。"""
    marks = _inner_marks(outer, family, targets)
    own = targets[outer.text]
    if own:
        if any(not own[0] <= mark <= own[-1] for mark in marks):
            raise PhraseSourceError(
                f"{outer.text}: its rule starts after the substitution "
                "of a phrase it contains, so it cannot block that rule"
            )
        return True, None
    if not marks:
        return False, None
    if len(marks) > 1:
        raise PhraseSourceError(
            f"{outer.text}: needs to block rules at several positions "
            f"{marks}; one ignore rule per phrase is supported"
        )
    return True, _ignore_string(outer, marks[0])


def _ss_numbers_by_char(
    rules: List[Tuple[Phrase, Optional[str]]], targets: Targets, table: Table
) -> Dict[str, List[int]]:
    """字ごとに規則で使う ss 番号（小さい順）。字は規則に最初に出る順。"""
    ss_by_char: Dict[str, List[int]] = {}
    for phrase, _ in rules:
        for i in targets[phrase.text]:
            char = phrase.text[i]
            numbers = ss_by_char.setdefault(char, [])
            ss = _ss_number(char, phrase.readings[i], table)
            if ss not in numbers:
                numbers.append(ss)
    return {char: sorted(numbers) for char, numbers in ss_by_char.items()}


def derive_exceptional(families: List[List[Phrase]], table: Table) -> dict:
    """例外パターンの規則（duoyinzi_exceptional_pattern.json の中身）を作る。

    - 規則は族の順、族の中は長い語句が先（lookup は最初に一致した規則だけが働く）
    - 既定でない読みの字がある語句: その字を置き換える規則
    - 既定の読みだけの語句: 中の語句の規則を止める ignore の規則。中に規則を
      持つ語句が無ければ規則を作らない（轴子 など）
    - lookup_pattern_2K: 字ごとに使う .ssNN を小さい順に並べた K 番目
    """
    targets = {p.text: non_default_positions(p, table) for f in families for p in f}
    rules: List[Tuple[Phrase, Optional[str]]] = []
    for family in families:
        for outer in family:
            needed, ignore = _rule_for(outer, family, targets)
            if needed:
                rules.append((outer, ignore))

    ss_by_char = _ss_numbers_by_char(rules, targets, table)
    depth = max((len(n) for n in ss_by_char.values()), default=0)
    lookup_table = {
        EXCEPTIONAL_LOOKUP.format(k): {
            char: f"{char}.ss{numbers[k]:02d}"
            for char, numbers in ss_by_char.items()
            if k < len(numbers)
        }
        for k in range(depth)
    }

    patterns: Dict[str, dict] = {}
    for phrase, ignore in rules:
        pattern = []
        for i, char in enumerate(phrase.text):
            lookup = None
            if i in targets[phrase.text]:
                ss = _ss_number(char, phrase.readings[i], table)
                lookup = EXCEPTIONAL_LOOKUP.format(ss_by_char[char].index(ss))
            pattern.append({char: lookup})
        patterns[phrase.text] = {"ignore": ignore, "pattern": pattern}
    return {"lookup_table": lookup_table, "patterns": patterns}
