"""多音字の語句表 phrases.txt を読み、1 字置換・複数字置換・重なり語句に振り分ける。

tools/make_duoyinzi_dictionary.py、webapp、skill のスクリプトからも読み込む。

phrases.txt の書式: 1 行に 1 語句、`語句: 読み/読み/...`（字ごとに 1 音節）。
空行と `#` で始まる行は読み飛ばす。

振り分け（既定の読み = merged-mapping-table.txt の先頭の読み）:

- 重なり語句: 別の語句の一部になっていて、その位置の読みが食い違う語句と、
  それを含む語句（含み合いでつながった語句をまとめて 1 つの族にする）
- 複数字置換: 残りのうち、既定でない読みの字が 2 個以上の語句
- 1 字置換: 残りのうち、既定でない読みの字が 0〜1 個の語句

どの組も rule_order（語が長い順、同じ長さなら文字コード順）で並べる。重なり語句の
族どうしは族の最長の語句で並べる。だから phrases.txt の行の順は結果に効かない。
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple, TypedDict, Union

from ..config.paths import OUTPUTS_DIR, RES_DIR

SOURCE_FILE = RES_DIR / "phonics" / "duo_yin_zi" / "phrases.txt"
MAPPING_TABLE_FILE = OUTPUTS_DIR / "merged-mapping-table.txt"

DEFAULT_READING = 0
# グリフの名前: 字.ssNN は readings[NN-1] の読み（ss01 = 既定の読み）
SS_OFFSET = 1
OVERLAP_LOOKUP = "lookup_overlap_{}"

Table = dict[str, list[str]]
PathLike = Union[str, "os.PathLike[str]"]


class PhraseSourceError(ValueError):
    """語句表が読めない、または規則を作れない。"""


# 語句の 1 字: {字: その字を置き換える lookup の名前}。置き換えない字は None
PatternCell = dict[str, str | None]
# lookup の名前 -> {字: 置き換え先のグリフ名（字.ssNN）}
LookupTable = dict[str, dict[str, str]]


class PhraseRules(TypedDict):
    """duoyinzi_multi.json の中身（複数字置換）。"""

    lookup_table: LookupTable
    patterns: dict[str, list[PatternCell]]


class OverlapPattern(TypedDict):
    """重なり語句の 1 語句の規則。ignore は中の語句の規則を止める `背 着' 手`。"""

    ignore: str | None
    pattern: list[PatternCell]


class OverlapRules(TypedDict):
    """duoyinzi_overlap.json の中身（重なり語句）。"""

    lookup_table: LookupTable
    patterns: dict[str, OverlapPattern]


class Phrase(NamedTuple):
    text: str
    readings: tuple[str, ...]
    line: int


@dataclass
class Classification:
    single: list[Phrase] = field(default_factory=list)
    multi: list[Phrase] = field(default_factory=list)
    # 族のリスト。族の中は長い語句が先（同じ長さは文字コード順）
    overlap: list[list[Phrase]] = field(default_factory=list)


# (含まれる語句, 含む語句)
Pair = tuple[Phrase, Phrase]


@dataclass(frozen=True)
class PhraseAnalysis:
    """含み合いの組と振り分け。含み合いの走査（語句の数の 2 乗）は重いので 1 回だけ。"""

    consistent: list[Pair]
    conflicting: list[Pair]
    classification: Classification


def rule_order(phrase: Phrase) -> tuple[int, str]:
    """生成物の並び順の鍵: 語が長い順、同じ長さなら語の文字コード順。

    表の行の順には依らない（phrases.txt をどう並べ替えても生成物は同じ）。
    """
    return (-len(phrase.text), phrase.text)


def parse_phrases(text: str, name: str = "phrases.txt") -> list[Phrase]:
    phrases: list[Phrase] = []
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


def load_phrases(path: PathLike = SOURCE_FILE) -> list[Phrase]:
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


def non_default_positions(phrase: Phrase, table: Table) -> list[int]:
    """既定でない読みの字の位置（同じ字も位置ごとに数える）。"""
    return [
        i
        for i, (char, reading) in enumerate(zip(phrase.text, phrase.readings))
        if reading != table[char][DEFAULT_READING]
    ]


def _occurrences(inner: str, outer: str) -> list[int]:
    found = []
    start = outer.find(inner)
    while start >= 0:
        found.append(start)
        start = outer.find(inner, start + 1)
    return found


def _containments(phrases: list[Phrase]) -> list[tuple[Phrase, Phrase, bool]]:
    """(含まれる語句, 含む語句, 読みが一致するか)。

    含む語句の中のどこか 1 か所でも読みが違えば一致しないとする。
    含む語句の候補は、含まれる語句の最初の字を含む語句だけ（行の順のまま）。
    """
    by_char: dict[str, list[Phrase]] = {}
    for outer in phrases:
        for char in dict.fromkeys(outer.text):
            by_char.setdefault(char, []).append(outer)
    found = []
    for inner in phrases:
        for outer in by_char[inner.text[0]]:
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
    phrases: list[Phrase],
) -> tuple[list[Pair], list[Pair]]:
    """(含まれる語句, 含む語句) の組を、読みが一致する組と食い違う組に分ける。"""
    consistent: list[Pair] = []
    conflicting: list[Pair] = []
    for inner, outer, agrees in _containments(phrases):
        (consistent if agrees else conflicting).append((inner, outer))
    return consistent, conflicting


def _adds_nothing(inner: Phrase, outer: Phrase, table: Table) -> bool:
    """読みが一致する含み合いで、含む語句が含まれる語句に置き換えを何も足さないか。

    含まれる語句に既定でない読みの字があり、含む語句の既定でない読みの字が
    すべて含まれる語句の規則の置き換え位置（出現ごとの位置の和集合）にある。
    """
    inner_nd = non_default_positions(inner, table)
    covered = {at + i for at in _occurrences(inner.text, outer.text) for i in inner_nd}
    return bool(inner_nd) and set(non_default_positions(outer, table)) <= covered


def _families(phrases: list[Phrase], conflicting: list[Pair]) -> list[list[Phrase]]:
    """読みが食い違う含み合いでつながった語句をまとめる。

    GSUB の lookup は左から右へ 1 字ずつ進み、各位置で最初に一致した規則だけを
    適用する。規則は置き換える 1 字だけを入力にする。含まれる語句 I と含む語句 O の
    読みが食い違うとき、O の規則を I より前に置けば、O が置き換える位置では O が
    先に働き、I は O の外でだけ働く。この順にするのが同じ族にするということ。

    読みが一致する組は族にしない。規則は文脈の字に、その語句の読みのグリフも
    認めるので、I が先に置き換えても O の規則は働く。

    族の中は rule_order、族どうしは族の最長の語句（= 族の先頭）の rule_order。
    """
    parent = {p.text: p.text for p in phrases}

    def root(text: str) -> str:
        while parent[text] != text:
            text = parent[text]
        return text

    for inner, outer in conflicting:
        parent[root(inner.text)] = root(outer.text)
    members = {i.text for i, _ in conflicting} | {o.text for _, o in conflicting}
    groups: dict[str, list[Phrase]] = {}
    for phrase in phrases:
        if phrase.text in members:
            groups.setdefault(root(phrase.text), []).append(phrase)
    families = [sorted(group, key=rule_order) for group in groups.values()]
    return sorted(families, key=lambda family: rule_order(family[0]))


def analyze(phrases: list[Phrase], table: Table) -> PhraseAnalysis:
    """含み合いを 1 回だけ調べ、組と振り分けをまとめて返す。

    phrases の字はすべて table にあること（check_entries が空）。
    """
    consistent, conflicting = containment_pairs(phrases)
    return PhraseAnalysis(
        consistent, conflicting, _classify(phrases, table, conflicting)
    )


def classify(phrases: list[Phrase], table: Table) -> Classification:
    return analyze(phrases, table).classification


def _classify(
    phrases: list[Phrase], table: Table, conflicting: list[Pair]
) -> Classification:
    result = Classification(overlap=_families(phrases, conflicting))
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


def check(phrases: list[Phrase], table: Table) -> list[str]:
    """生成の前に止める誤りを返す（空なら問題なし）。"""
    return check_entries(phrases, table) or check_containments(
        analyze(phrases, table), table
    )


def check_entries(phrases: list[Phrase], table: Table) -> list[str]:
    """重複した語句と、table に無い字や読み。空なら analyze できる。"""
    errors: list[str] = []
    seen: dict[str, Phrase] = {}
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
    return errors


def check_containments(analysis: PhraseAnalysis, table: Table) -> list[str]:
    """同じ読みで含み合うのに含む語句が何も足さないのは書きすぎ。短い方だけ残す。

    1 字置換どうしは、含まれる語句が置き換えをしない場合も同じ扱い。
    """
    one = {p.text for p in analysis.classification.single}
    return [
        f"line {outer.line}: {outer.text} contains {inner.text} "
        f"(line {inner.line}) with the same readings; remove one of them"
        for inner, outer in analysis.consistent
        if (inner.text in one and outer.text in one)
        or _adds_nothing(inner, outer, table)
    ]


def _ss_number(char: str, reading: str, table: Table) -> int:
    return table[char].index(reading) + SS_OFFSET


def _ignore_string(outer: Phrase, mark: int) -> str:
    return " ".join(c + ("'" if i == mark else "") for i, c in enumerate(outer.text))


Targets = dict[str, list[int]]


def _inner_marks(outer: Phrase, family: list[Phrase], targets: Targets) -> list[int]:
    """outer の中の、ほかの語句の規則が置き換える位置。"""
    return sorted(
        {
            at + i
            for inner in family
            if inner.text != outer.text and inner.text in outer.text
            for at in _occurrences(inner.text, outer.text)
            for i in targets[inner.text]
        }
    )


def _rule_for(
    outer: Phrase, family: list[Phrase], targets: Targets
) -> tuple[bool, str | None]:
    """(規則を作るか, ignore の文字列) を返す。

    順序だけで正しくできない形は PhraseSourceError にする（誤った規則は出さない）。

    GSUB の生成（gsub_table_generator.py）は、語句が置き換える字ごとに 1 つの
    規則を作り、その 1 字だけを入力にする（ほかの字は前後の文脈）。lookup は
    左から右へ 1 字ずつ進み、各位置で最初に一致した規則だけを適用する。長い語句の
    規則を先に並べると、含まれる語句が置き換える位置（mark）で outer も置き換えるなら
    outer の規則が先に働き、含まれる語句の規則は働かない。outer がその位置を
    置き換えない（既定の読みのまま残す）なら、outer の規則はそこに無いので
    止められない。

    読みが一致する含み合いでは、mark（含まれる語句の既定でない読みの位置）は
    outer の既定でない読みの位置でもあるので、いつも outer が置き換える。
    止められないのは読みが食い違う組だけ。
    """
    marks = _inner_marks(outer, family, targets)
    own = targets[outer.text]
    if own:
        if any(mark not in own for mark in marks):
            raise PhraseSourceError(
                f"{outer.text}: a phrase it contains changes a character "
                "it keeps at the default reading, so it cannot block that rule"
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
    rules: list[tuple[Phrase, str | None]], targets: Targets, table: Table
) -> dict[str, list[int]]:
    """字ごとに規則で使う ss 番号（小さい順）。字は規則に最初に出る順。"""
    ss_by_char: dict[str, list[int]] = {}
    for phrase, _ in rules:
        for i in targets[phrase.text]:
            char = phrase.text[i]
            numbers = ss_by_char.setdefault(char, [])
            ss = _ss_number(char, phrase.readings[i], table)
            if ss not in numbers:
                numbers.append(ss)
    return {char: sorted(numbers) for char, numbers in ss_by_char.items()}


def derive_overlap(families: list[list[Phrase]], table: Table) -> OverlapRules:
    """重なり語句の規則（duoyinzi_overlap.json の中身）を作る。

    - 規則は族の順、族の中は長い語句が先（lookup は最初に一致した規則だけが働く）
    - 既定でない読みの字がある語句: その字を置き換える規則
    - 既定の読みだけの語句: 中の語句の規則を止める ignore の規則。中に規則を
      持つ語句が無ければ規則を作らない（轴子 など）
    - lookup_overlap_K: 字ごとに使う .ssNN を小さい順に並べた K 番目
    """
    targets = {p.text: non_default_positions(p, table) for f in families for p in f}
    rules: list[tuple[Phrase, str | None]] = []
    for family in families:
        for outer in family:
            needed, ignore = _rule_for(outer, family, targets)
            if needed:
                rules.append((outer, ignore))

    ss_by_char = _ss_numbers_by_char(rules, targets, table)
    depth = max((len(n) for n in ss_by_char.values()), default=0)
    lookup_table: LookupTable = {
        OVERLAP_LOOKUP.format(k): {
            char: f"{char}.ss{numbers[k]:02d}"
            for char, numbers in ss_by_char.items()
            if k < len(numbers)
        }
        for k in range(depth)
    }

    patterns: dict[str, OverlapPattern] = {}
    for phrase, ignore in rules:
        pattern: list[PatternCell] = []
        for i, char in enumerate(phrase.text):
            lookup = None
            if i in targets[phrase.text]:
                ss = _ss_number(char, phrase.readings[i], table)
                lookup = OVERLAP_LOOKUP.format(ss_by_char[char].index(ss))
            pattern.append({char: lookup})
        patterns[phrase.text] = {"ignore": ignore, "pattern": pattern}
    return {"lookup_table": lookup_table, "patterns": patterns}
