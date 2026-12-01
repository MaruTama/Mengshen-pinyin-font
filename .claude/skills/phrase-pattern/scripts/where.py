#!/usr/bin/env python
"""語句がどのパターンの表に入るか（と、今どの表にあるか）を出す。

標準ライブラリのみ。リポジトリのルートから実行する（--root で変えられる）。
表の振り分け（パターン 1・2・例外）は make_pattern_table.py と同じ
res/phonics/duo_yin_zi/scripts/phrase_source.py で決める。読むもの:

- outputs/merged-mapping-table.txt  各字の読みの並び（先頭が既定の読み）
- res/phonics/duo_yin_zi/phrases.txt  語句表（1 つだけ）
- outputs/duoyinzi_pattern_one.txt  make_pattern_table.py の出力（order つき）

使い方:

    python .claude/skills/phrase-pattern/scripts/where.py 占卜 阿谀
    python .claude/skills/phrase-pattern/scripts/where.py "胶阿谀: jiāo/ē/yú"
    python .claude/skills/phrase-pattern/scripts/where.py --verify

`語句: 読み` の形で渡すと、表にない語句も調べられる。語句だけ渡すと、今の表の
読みを使う。`--verify` は phrases.txt の全語句で、振り分けが置き換わる字の数と
合うことと、1 字だけ置き換わる語句が outputs/duoyinzi_pattern_one.txt に正しい
order で出ていることを確かめる。違いがあれば終了コード 1。
"""

import argparse
import importlib.util
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

PHRASE_DIR = Path("res/phonics/duo_yin_zi")
SOURCE_FILE = PHRASE_DIR / "phrases.txt"
PHRASE_SOURCE_MODULE = PHRASE_DIR / "scripts" / "phrase_source.py"
MAPPING_FILE = Path("outputs/merged-mapping-table.txt")
OUTPUT_ONE_FILE = Path("outputs/duoyinzi_pattern_one.txt")

Mapping = Dict[str, List[str]]
Table = Dict[str, str]


@dataclass
class Result:
    phrase: str
    reading: str
    count: int = 0
    positions: List[int] = field(default_factory=list)
    expected: str = ""
    target_char: Optional[str] = None
    order: Optional[int] = None
    pattern: Optional[str] = None
    details: List[Tuple[int, str, str, str]] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    error: Optional[str] = None


@dataclass
class Data:
    mapping: Mapping
    tables: Dict[str, Table]
    outputs_one: List[Tuple[int, str, str, List[str]]]


def load_mapping(path: Path) -> Mapping:
    """`U+4E0D: bù,bú,fōu  # 不` の行から {字: [読み, ...]} を作る。"""
    mapping: Mapping = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        head, _, rest = line.partition(": ")
        if not head.startswith("U+") or not rest:
            continue
        mapping[chr(int(head[2:], 16))] = rest.split(" ")[0].split(",")
    return mapping


def load_tables(root: Path) -> Dict[str, Table]:
    """phrases.txt を、生成と同じ規則でパターン 1・2・例外の表に分ける。"""
    spec = importlib.util.spec_from_file_location(
        "phrase_source", root / PHRASE_SOURCE_MODULE
    )
    assert spec is not None and spec.loader is not None
    ps = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ps)
    phrases = ps.load_phrases(root / SOURCE_FILE)
    result = ps.classify(phrases, ps.load_reading_table(root / MAPPING_FILE))

    def table(items) -> Table:
        return {p.text: "/".join(p.readings) for p in items}

    return {
        "pattern_one": table(result.pattern_one),
        "pattern_two": table(result.pattern_two),
        "exceptional": table(p for f in result.exceptional for p in f),
    }


def load_outputs_one(path: Path) -> List[Tuple[int, str, str, List[str]]]:
    """`2, 占, zhān, [~卜|~领]` の行を (order, 字, 読み, [パターン]) にする。"""
    rows = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split(", ", 3)
        if len(parts) == 4:
            order, char, reading, patterns = parts
            rows.append((int(order), char, reading, patterns.strip("[]").split("|")))
    return rows


def load_data(root: Path) -> Data:
    mapping = load_mapping(root / MAPPING_FILE)
    return Data(mapping, load_tables(root), load_outputs_one(root / OUTPUT_ONE_FILE))


def classify(phrase: str, reading: str, mapping: Mapping) -> Result:
    """validate_phrase.count_variational_pinyin と同じ数え方で振り分ける。

    字の位置ごとに、既定の読み（mapping の先頭）と語句の読みを比べる。同じ字が
    2 回出れば 2 回数える。軽声（子 の zi など）も、既定と違えば置き換わる字。
    読みの文字列は加工しない（末尾の空白も別の読みとして数える）。
    """
    result = Result(phrase, reading)
    syllables = reading.split("/")
    for char in phrase:
        if char not in mapping:
            result.error = f"{char} が merged-mapping-table.txt に無い"
            return result
    if len(syllables) < len(phrase):
        result.error = (
            f"音節の数（{len(syllables)}）が字数（{len(phrase)}）より少ない"
            "（validate_phrase.py は IndexError で落ちる）"
        )
        return result
    if len(syllables) > len(phrase):
        result.warnings.append(
            "音節の数が字数より多い（validate_phrase.py は余りを無視する）"
        )
    _compare(result, syllables, mapping)
    _decide(result, syllables, mapping)
    return result


def _compare(result: Result, syllables: List[str], mapping: Mapping) -> None:
    """字の位置ごとに既定の読みと比べ、数と警告を result に入れる。"""
    for i, char in enumerate(result.phrase):
        syllable = syllables[i]
        default = mapping[char][0]
        result.details.append((i, char, syllable, default))
        if syllable != syllable.strip():
            result.warnings.append(
                f"{char} の読み {syllable!r} に空白がある"
                "（別の読みとして数えられ、置き換わる字になる）"
            )
        elif syllable not in mapping[char]:
            result.warnings.append(
                f"{char} の読み {syllable} は読みの表 {mapping[char]} に無い"
                "（置き換わる字として数えられ、make_pattern_table.py が落ちる）"
            )
        if syllable != default:
            result.count += 1
            result.positions.append(i)


def _decide(result: Result, syllables: List[str], mapping: Mapping) -> None:
    """数から入るべき表（と 字・order・パターン）を決める。"""
    phrase = result.phrase
    if result.count >= 2:
        result.expected = "pattern_two"
        return
    if result.count == 1:
        pos = result.positions[0]
        if syllables[pos] in mapping[phrase[pos]]:
            result.order = mapping[phrase[pos]].index(syllables[pos]) + 1
    else:
        polyphonic = [i for i, c in enumerate(phrase) if len(mapping[c]) > 1]
        if not polyphonic:
            result.expected = "out_of_table"
            return
        pos = polyphonic[0]
        result.order = 1
    result.expected = "pattern_one"
    result.target_char = phrase[pos]
    result.pattern = phrase[:pos] + "~" + phrase[pos + 1 :]


def related(phrase: str, tables: Dict[str, Table]) -> List[Tuple[str, str, str]]:
    """含み合う語句を (相手, 表, 種類) で返す。同じ語句は含めない。

    種類: "contained" = 相手が phrase の一部、"container" = 相手が phrase を含む。
    """
    found = []
    for name, table in tables.items():
        for other in table:
            if other == phrase:
                continue
            if other in phrase:
                found.append((other, name, "contained"))
            elif phrase in other:
                found.append((other, name, "container"))
    return found


def current_tables(phrase: str, tables: Dict[str, Table]) -> List[str]:
    return [name for name, table in tables.items() if phrase in table]


Row = Tuple[int, str, str, List[str]]


def find_in_outputs(result: Result, data: Data) -> List[Row]:
    """outputs/duoyinzi_pattern_one.txt で、この語句（と読み）になる行を探す。

    パターンの ~ を行の字に置き換えた形が語句と同じで、行の読みが語句のその位置の
    読みと同じ行を返す。
    """
    syllables = result.reading.split("/")
    rows = []
    for row in data.outputs_one:
        _, char, reading, patterns = row
        for pattern in patterns:
            if pattern.count("~") != 1 or pattern.replace("~", char) != result.phrase:
                continue
            if syllables[pattern.index("~")] == reading:
                rows.append(row)
                break
    return rows


def format_row(row: Row) -> str:
    order, char, reading, patterns = row
    return f"{order}, {char}, {reading}, [{'|'.join(patterns)}]"


def check_outputs(
    result: Result, data: Data, problems: List[str], counts: Dict[str, int]
) -> None:
    """pattern_one の語句が outputs に出ているか。1 個の語句は必ず出る。"""
    rows = find_in_outputs(result, data)
    if result.count == 1 and not any(row[0] == result.order for row in rows):
        problems.append(
            f"{result.phrase}: outputs/duoyinzi_pattern_one.txt に "
            f"{result.order}, {result.target_char}, [{result.pattern}] が無い"
            "（make_pattern_table.py の再生成忘れ?）"
        )
    if result.count == 0:
        key = "zero_present" if rows else "zero_absent"
        counts[key] += 1
        if rows and rows[0][1] != result.target_char:
            counts["zero_moved"] += 1


def verify(data: Data) -> Tuple[List[str], Dict[str, int]]:
    """本体の語句表の全語句で、今ある表と入るべき表を比べる。"""
    problems: List[str] = []
    counts = {name: len(table) for name, table in data.tables.items()}
    for key in ("replace0", "replace1", "zero_present", "zero_absent", "zero_moved"):
        counts[key] = 0
    for name in ("pattern_one", "pattern_two"):
        for phrase, reading in data.tables[name].items():
            result = classify(phrase, reading, data.mapping)
            if result.error:
                problems.append(f"{phrase}: {result.error}")
                continue
            ok = result.expected == name or (
                name == "pattern_one" and result.expected == "out_of_table"
            )
            if not ok:
                problems.append(
                    f"{phrase}: {name} にあるが、置き換わる字は {result.count} 個"
                    f"（入るべき表は {result.expected}）"
                )
            if name == "pattern_one":
                key = f"replace{result.count}"
                counts[key] = counts.get(key, 0) + 1
                check_outputs(result, data, problems, counts)
    for phrase, reading in data.tables["exceptional"].items():
        result = classify(phrase, reading, data.mapping)
        if result.error:
            problems.append(f"{phrase}: {result.error}")
    return problems, counts


def parse_spec(spec: str, tables: Dict[str, Table]) -> Tuple[str, Optional[str]]:
    spec = unicodedata.normalize("NFC", spec)
    if ": " in spec:
        phrase, reading = spec.split(": ", 1)
        return phrase, reading
    for table in tables.values():
        if spec in table:
            return spec, table[spec]
    return spec, None


def print_expected(result: Result, now: List[str]) -> None:
    if "exceptional" in now:
        print("  入るべき表: exceptional（ほかの語句と含み合って読みが食い違う）")
    elif result.expected == "pattern_two":
        print("  入るべき表: pattern_two（置き換わる字が 2 個以上）")
    elif result.expected == "out_of_table":
        print("  入るべき表: pattern_one に書いても表から外れる（全字が読み 1 つだけ）")
    elif result.count == 1:
        print(
            f"  入るべき表: pattern_one。{result.target_char} の order {result.order}、"
            f"パターン [{result.pattern}]"
        )
    else:
        print(
            f"  入るべき表: pattern_one。置き換わる字が 0 個なので、最初の多音字 "
            f"{result.target_char} の既定の読み（order 1）に入る。[{result.pattern}]"
        )


def print_related(phrase: str, tables: Dict[str, Table]) -> None:
    others = related(phrase, tables)
    if not others:
        print("  含み合う語句: なし")
        return
    for other, name, kind in others:
        how = "相手が一部" if kind == "contained" else "相手が含む"
        print(f"  含み合う語句: {other}（{name}、{how}）")
    print(
        "  -> 読みが食い違う含み合いは例外パターン、同じ読みの含み合いは"
        "パターン 1 どうしなら make_pattern_table.py が止める（SKILL.md）"
    )


def print_outputs(result: Result, data: Data, now: List[str]) -> None:
    rows = find_in_outputs(result, data)
    for row in rows:
        print(f"  outputs/duoyinzi_pattern_one.txt: {format_row(row)}")
    if rows or result.expected == "pattern_two" or "exceptional" in now:
        return
    if result.count == 0:
        print(
            "  outputs/duoyinzi_pattern_one.txt: この語句の行は無い（置き換わる字 0 個の"
            "語句は、compress で移った先の字の行にも、表から落ちて無いこともある）"
        )
    else:
        print(
            "  outputs/duoyinzi_pattern_one.txt: この語句の行が無い（表にないか再生成前）"
        )


def is_misplaced(result: Result, now: List[str]) -> bool:
    if not now or "exceptional" in now:
        return False
    return not (
        result.expected == now[0]
        or (now[0] == "pattern_one" and result.expected == "out_of_table")
    )


def report(spec: str, data: Data) -> int:
    phrase, reading = parse_spec(spec, data.tables)
    if reading is None:
        print(f"== {phrase}: 今の表に無く、読みが無い。`語句: 読み/読み` の形で渡す")
        return 2
    result = classify(phrase, reading, data.mapping)
    now = current_tables(phrase, data.tables)
    where_now = ", ".join(now) if now else "表にない"
    print(f"== {phrase}: {reading}（今の表: {where_now}）")
    if result.error:
        print(f"  エラー: {result.error}")
        return 2
    for warning in result.warnings:
        print(f"  注意: {warning}")
    print(
        f"  置き換わる字: {result.count}（既定の読みと違う字。同じ字も位置ごとに数える）"
    )
    for i, char, syllable, default in result.details:
        mark = "  <- 置き換わる" if i in result.positions else ""
        n = len(data.mapping[char])
        print(f"    {char} {syllable}（既定 {default}、読み {n} つ）{mark}")
    print_expected(result, now)
    status = 0
    if is_misplaced(result, now):
        print(f"  !! 今は {now[0]} だが、入るべき表は {result.expected}")
        status = 1
    print_outputs(result, data, now)
    print_related(phrase, data.tables)
    return status


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("specs", nargs="*", help="語句、または '語句: 読み/読み'")
    parser.add_argument(
        "--verify", action="store_true", help="本体の語句表の全語句を検査"
    )
    parser.add_argument("--root", default=".", help="リポジトリのルート（既定: .）")
    args = parser.parse_args(argv)
    data = load_data(Path(args.root))
    status = 0
    if args.verify:
        problems, counts = verify(data)
        print(
            f"pattern_one {counts['pattern_one']} 語句"
            f"（置き換わる字 0 個: {counts['replace0']}、"
            f"1 個: {counts['replace1']}）、"
            f"pattern_two {counts['pattern_two']} 語句、"
            f"exceptional {counts['exceptional']} 語句"
        )
        for problem in problems:
            print(f"  NG {problem}")
        print(
            f"置き換わる字 0 個の語句: outputs にある {counts['zero_present']}"
            f"（compress で別の字へ移った {counts['zero_moved']}）、"
            f"outputs にない {counts['zero_absent']}"
        )
        print(
            "OK: 今ある表 == 入るべき表" if not problems else f"NG {len(problems)} 件"
        )
        status = 1 if problems else 0
    for spec in args.specs:
        status = max(status, report(spec, data))
    if not args.verify and not args.specs:
        parser.print_usage()
        return 2
    return status


if __name__ == "__main__":
    sys.exit(main())
