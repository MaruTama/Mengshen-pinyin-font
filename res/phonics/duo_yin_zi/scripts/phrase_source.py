# -*- coding: utf-8 -*-
"""多音字の語句表 phrases.txt を読み、1 字置換・複数字置換・重なり語句に振り分ける。

標準ライブラリだけを使う（tools/make_duoyinzi_dictionary.py、webapp、skill の
スクリプトからも読み込む）。パスはこのファイルからの相対で決めるので、どこから
実行してもよい。

phrases.txt の書式: 1 行に 1 語句、`語句: 読み/読み/...`（字ごとに 1 音節）。
空行と `#` で始まる行は読み飛ばす。

振り分け（既定の読み = merged-mapping-table.txt の先頭の読み）:

- 重なり語句: 別の語句の一部になっていて、(a) その位置の読みが食い違う、または
  (b) 読みは同じだが、含む語句にだけ必要な置き換えがある（得起 と 禁得起 の 禁）
  語句と、それを含む語句（含み合いでつながった語句をまとめて 1 つの族にする）
- 複数字置換: 残りのうち、既定でない読みの字が 2 個以上の語句
- 1 字置換: 残りのうち、既定でない読みの字が 0〜1 個の語句

どの組も rule_order（語が長い順、同じ長さなら文字コード順）で並べる。重なり語句の
族どうしは族の最長の語句で並べる。だから phrases.txt の行の順は結果に効かない。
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
OVERLAP_LOOKUP = "lookup_overlap_{}"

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
    single: List[Phrase] = field(default_factory=list)
    multi: List[Phrase] = field(default_factory=list)
    # 族のリスト。族の中は長い語句が先（同じ長さは文字コード順）
    overlap: List[List[Phrase]] = field(default_factory=list)


def rule_order(phrase: Phrase) -> Tuple[int, str]:
    """生成物の並び順の鍵: 語が長い順、同じ長さなら語の文字コード順。

    表の行の順には依らない（phrases.txt をどう並べ替えても生成物は同じ）。
    """
    return (-len(phrase.text), phrase.text)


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


def _containments(phrases: List[Phrase]) -> List[Tuple[Phrase, Phrase, bool]]:
    """(含まれる語句, 含む語句, 読みが一致するか)。

    含む語句の中のどこか 1 か所でも読みが違えば一致しないとする。
    """
    found = []
    for inner in phrases:
        for outer in phrases:
            if inner.text == outer.text or inner.text not in outer.text:
                continue
            size = len(inner.text)
            agrees = all(
                outer.readings[at : at + size] == inner.readings
                for at in _occurrences(inner.text, outer.text)
            )
            found.append((inner, outer, agrees))
    return found


def containment_pairs(
    phrases: List[Phrase],
) -> Tuple[List[Tuple[Phrase, Phrase]], List[Tuple[Phrase, Phrase]]]:
    """(含まれる語句, 含む語句) の組を、読みが一致する組と食い違う組に分ける。"""
    consistent = [(i, o) for i, o, agrees in _containments(phrases) if agrees]
    conflicting = [(i, o) for i, o, agrees in _containments(phrases) if not agrees]
    return consistent, conflicting


def linked_pairs(
    phrases: List[Phrase], table: Table
) -> Tuple[List[Tuple[Phrase, Phrase]], List[Tuple[Phrase, Phrase]]]:
    """(含まれる語句, 含む語句) の組を、同じ族にする組と、書きすぎの組に分ける。

    GSUB の lookup は左から右へ進み、各位置で最初に一致した規則だけを適用して、
    その規則が置き換える範囲（最初の置き換え位置〜最後の置き換え位置）の後ろへ
    進む。だから、含まれる語句 I の規則が先に働くと、含む語句 O に必要な置き換えが
    I の規則に無いとき O の規則は一致しなくなる（I が置き換えた字は元の字と違う）。
    O の規則を I より前に置いて先に適用させれば、O が全部を置き換え、I は O の
    外でだけ働く。この順にするのが同じ族にするということ。

    - 読みが食い違う組: 族にする
    - 読みが一致する組（含む語句の中のすべての出現で一致）:
      - I に既定でない読みの字が無い: I は置き換えをしないので何もしない（除外）
      - O の既定でない読みの字がすべて I の規則の置き換え位置に含まれる
        （I の出現ごとの位置の和集合）: O は I に何も足さない。書きすぎ（redundant）
      - そうでなければ（O にだけ必要な置き換えがある）: 族にする
    """
    linked: List[Tuple[Phrase, Phrase]] = []
    redundant: List[Tuple[Phrase, Phrase]] = []
    for inner, outer, agrees in _containments(phrases):
        if not agrees:
            linked.append((inner, outer))
            continue
        inner_nd = non_default_positions(inner, table)
        if not inner_nd:
            continue
        covered = {
            at + i for at in _occurrences(inner.text, outer.text) for i in inner_nd
        }
        if set(non_default_positions(outer, table)) <= covered:
            redundant.append((inner, outer))
        else:
            linked.append((inner, outer))
    return linked, redundant


def _families(
    phrases: List[Phrase], linked: List[Tuple[Phrase, Phrase]]
) -> List[List[Phrase]]:
    """含み合いでつながった語句をまとめる。

    族の中は rule_order、族どうしは族の最長の語句（= 族の先頭）の rule_order。
    """
    parent = {p.text: p.text for p in phrases}

    def root(text: str) -> str:
        while parent[text] != text:
            text = parent[text]
        return text

    for inner, outer in linked:
        parent[root(inner.text)] = root(outer.text)
    members = {inner.text for inner, _ in linked} | {outer.text for _, outer in linked}
    groups: Dict[str, List[Phrase]] = {}
    for phrase in phrases:
        if phrase.text in members:
            groups.setdefault(root(phrase.text), []).append(phrase)
    families = [sorted(group, key=rule_order) for group in groups.values()]
    return sorted(families, key=lambda family: rule_order(family[0]))


def classify(phrases: List[Phrase], table: Table) -> Classification:
    linked, _ = linked_pairs(phrases, table)
    result = Classification(overlap=_families(phrases, linked))
    overlap = {p.text for family in result.overlap for p in family}
    for phrase in phrases:
        if phrase.text in overlap:
            continue
        if len(non_default_positions(phrase, table)) >= 2:
            result.multi.append(phrase)
        else:
            result.single.append(phrase)
    result.single.sort(key=rule_order)
    result.multi.sort(key=rule_order)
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

    # 同じ読みで含み合うのに含む語句が何も足さないのは書きすぎ。短い方だけ残す。
    # 1 字置換どうしは、含まれる語句が置き換えをしない場合も同じ扱い。
    one = {p.text for p in classify(phrases, table).single}
    consistent, _ = containment_pairs(phrases)
    _, redundant = linked_pairs(phrases, table)
    extra = {(i.text, o.text) for i, o in redundant}
    for inner, outer in consistent:
        if (inner.text in one and outer.text in one) or (
            (inner.text, outer.text) in extra
        ):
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
    """(規則を作るか, ignore の文字列) を返す。

    順序だけで正しくできない形は PhraseSourceError にする（誤った規則は出さない）。

    lookup は左から右へ進み、各位置で最初に一致した規則だけを適用し、その規則の
    入力範囲（最初の置き換え位置〜最後の置き換え位置）の後ろへ進む。長い語句の
    規則を先に並べると、outer の規則は自分の最初の置き換え位置 own[0] で先に
    一致して own[0]..own[-1] を飲み込む。含まれる語句の規則が最初に置き換える位置
    （mark）がこの範囲の中にあれば、その規則は働かない。範囲の前（mark < own[0]）
    ならカーソルがそこへ先に着いて含まれる語句の規則が先に働くので、止められない。

    読みが一致する含み合いでは、mark（含まれる語句の既定でない読みの位置）は
    outer の既定でない読みの位置でもあるので、いつも範囲の中に入る。outer の
    余分な置き換えが含まれる語句の前にあっても後ろにあっても、含まれる語句が
    2 回現れても同じ。範囲外になるのは読みが食い違う組だけ。
    """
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


def derive_overlap(families: List[List[Phrase]], table: Table) -> dict:
    """重なり語句の規則（duoyinzi_overlap.json の中身）を作る。

    - 規則は族の順、族の中は長い語句が先（lookup は最初に一致した規則だけが働く）
    - 既定でない読みの字がある語句: その字を置き換える規則
    - 既定の読みだけの語句: 中の語句の規則を止める ignore の規則。中に規則を
      持つ語句が無ければ規則を作らない（轴子 など）
    - lookup_overlap_K: 字ごとに使う .ssNN を小さい順に並べた K 番目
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
        OVERLAP_LOOKUP.format(k): {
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
                lookup = OVERLAP_LOOKUP.format(ss_by_char[char].index(ss))
            pattern.append({char: lookup})
        patterns[phrase.text] = {"ignore": ignore, "pattern": pattern}
    return {"lookup_table": lookup_table, "patterns": patterns}
