#!/usr/bin/env python
"""docs/DUOYINZI_DICTIONARY.md を 3 つの語句表から生成する。

読むもの（標準ライブラリのみ。リポジトリのルートから実行する）:

- outputs/merged-mapping-table.txt  各字の読みの並び（先頭が既定の読み）
- res/phonics/duo_yin_zi/phrase_of_pattern_one.txt
- res/phonics/duo_yin_zi/phrase_of_pattern_two.txt
- res/phonics/duo_yin_zi/phrase_of_exceptional_pattern.txt

使い方:

    python tools/make_duoyinzi_dictionary.py           # 文書を書き直す
    python tools/make_duoyinzi_dictionary.py --check   # 古ければ終了コード 1（書かない）

パターン 1 は字ごとにまとめる。字は、置き換わる字（既定の読みと違う字）、
置き換わる字が 0 個なら、ほかの語句で置き換わっている字（classify を見る）。
字・読みは語句表に最初に出た順に並べる。
"""

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

DOC_PATH = Path("docs/DUOYINZI_DICTIONARY.md")
MAPPING_PATH = Path("outputs/merged-mapping-table.txt")
PHRASE_DIR = Path("res/phonics/duo_yin_zi")
COMMAND = "python tools/make_duoyinzi_dictionary.py"

Mapping = Dict[str, List[str]]
Phrase = Tuple[str, str]  # (語句, 読み)


def load_mapping(path: Path) -> Mapping:
    """`U+4E0D: bù,bú,fōu  # 不` の行から {字: [読み, ...]} を作る。"""
    mapping: Mapping = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        head, _, rest = line.partition(": ")
        if head.startswith("U+") and rest:
            mapping[chr(int(head[2:], 16))] = rest.split(" ")[0].split(",")
    return mapping


def load_phrases(path: Path) -> List[Phrase]:
    """`語句: 読み/読み` の行を、表に書かれた順に返す。"""
    phrases: List[Phrase] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line:
            phrase, _, reading = line.partition(": ")
            phrases.append((phrase, reading))
    return phrases


def load_exceptional(path: Path) -> List[List[Phrase]]:
    """1 行に `, ` 区切りで複数の `語句: 読み` がある。行ごとのリストを返す。"""
    rows: List[List[Phrase]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        items = [
            (phrase, reading)
            for phrase, reading in (
                item.split(": ", 1) for item in line.split(", ") if ": " in item
            )
        ]
        if items:
            rows.append(items)
    return rows


def replaced_position(phrase: str, reading: str, mapping: Mapping) -> Optional[int]:
    """既定の読みと違う最初の字の位置。無ければ None。"""
    for i, syllable in enumerate(reading.split("/")):
        if syllable != mapping[phrase[i]][0]:
            return i
    return None


def classify_all(phrases: Sequence[Phrase], mapping: Mapping) -> List[Tuple[str, str]]:
    """パターン 1 の各語句が入る (字, 読み) を、語句表と同じ順で返す。

    置き換わる字（既定の読みと違う字）がある語句は、その字とその読み。
    既定の読みだけの語句は、語句表で同じ字の塊の中に並ぶので、前の語句の字が語句に
    含まれればその字、無ければ後ろへ見て最初の置き換わる語句の字が含まれればその字
    （私奔 は前の 奔 の塊の 奔 の bēn）。どちらも無ければ最初の多音字、多音字も
    無ければ先頭の字。入り先の読みは、その字の既定の読み。
    """
    positions = [replaced_position(p, r, mapping) for p, r in phrases]
    result: List[Optional[Tuple[str, str]]] = [
        None if pos is None else (p[pos], r.split("/")[pos])
        for (p, r), pos in zip(phrases, positions)
    ]
    for i, (phrase, _) in enumerate(phrases):
        if result[i] is not None:
            continue
        candidates: List[str] = []
        if i > 0 and result[i - 1] is not None:
            candidates.append(result[i - 1][0])  # type: ignore[index]
        for j in range(i + 1, len(phrases)):
            if positions[j] is not None:
                candidates.append(phrases[j][0][positions[j]])  # type: ignore[index]
                break
        candidates += [c for c in phrase if len(mapping[c]) > 1] + [phrase[0]]
        char = next(c for c in candidates if c in phrase)
        result[i] = (char, mapping[char][0])
    return [item for item in result if item is not None]


def render_pattern_one(phrases: Sequence[Phrase], mapping: Mapping) -> List[str]:
    groups: Dict[str, Dict[str, List[str]]] = {}
    for (phrase, _), (char, syllable) in zip(phrases, classify_all(phrases, mapping)):
        groups.setdefault(char, {}).setdefault(syllable, []).append(phrase)
    lines = ["|Number|hanzi|pinyin|phrase|", "|---:|:---|:---|:---|"]
    for number, (char, readings) in enumerate(groups.items(), start=1):
        for i, (syllable, words) in enumerate(readings.items()):
            first = str(number) if i == 0 else ""
            lines.append(f"|{first}|{char}|{syllable}|{', '.join(words)}|")
    return lines


def render_pattern_two(phrases: Sequence[Phrase]) -> List[str]:
    lines = ["|Number|phrase|pinyin|", "|---:|:---|:---|"]
    for number, (phrase, reading) in enumerate(phrases, start=1):
        lines.append(f"|{number}|{phrase}|{reading}|")
    return lines


def render_exceptional(rows: Sequence[Sequence[Phrase]]) -> List[str]:
    lines = ["|Number|be affected phrase|affect phrase|", "|---:|:---|:---|"]
    for number, row in enumerate(rows, start=1):
        affected = f"{row[0][0]}: {row[0][1]}"
        affecting = ", ".join(f"{p}: {r}" for p, r in row[1:])
        lines.append(f"|{number}|{affected}|{affecting}|")
    return lines


REFERENCES = [
    "- [中国語の多音字辞典（Chinese Duoyinzi Dictionary）]"
    "(https://dokochina.com/duoyinzi.htm)",
    "- [ユーウェン中国語講座 - 多音字](https://yuwen.zaich.com/intermediate/duoyinzi)",
]


def generate(root: Path) -> str:
    mapping = load_mapping(root / MAPPING_PATH)
    one = load_phrases(root / PHRASE_DIR / "phrase_of_pattern_one.txt")
    two = load_phrases(root / PHRASE_DIR / "phrase_of_pattern_two.txt")
    exceptional = load_exceptional(
        root / PHRASE_DIR / "phrase_of_exceptional_pattern.txt"
    )

    out: List[str] = [
        "# DUOYINZI_DICTIONARY",
        "",
        f"This file is generated by `{COMMAND}` from "
        "`res/phonics/duo_yin_zi/phrase_of_*.txt`. Do not edit it by hand.",
        "",
        "## pattern 1",
        "",
        "There is one hanzi only that can be replaced by variational "
        "pronunciation in a phrase.",
        "",
        *render_pattern_one(one, mapping),
        "",
        "## pattern 2",
        "",
        "There is more than one hanzi that can be replaced by variational "
        "pronunciation in a phrase.",
        "",
        *render_pattern_two(two),
        "",
        "## Exceptional pattern",
        "",
        "There are duplicates that affect phrases of pattern 1 or 2.",
        "",
        *render_exceptional(exceptional),
        "",
        "## References",
        "",
        *REFERENCES,
    ]
    return "\n".join(out) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="古ければ終了コード 1")
    parser.add_argument("--root", type=Path, default=Path("."), help="リポジトリの根")
    args = parser.parse_args(argv)

    doc = args.root / DOC_PATH
    text = generate(args.root)
    if args.check:
        current = doc.read_text(encoding="utf-8") if doc.exists() else None
        if current != text:
            print(f"{DOC_PATH} is stale. Run: {COMMAND}")
            return 1
        print(f"{DOC_PATH} is up to date.")
        return 0
    doc.write_text(text, encoding="utf-8")
    print(f"Wrote {DOC_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
