#!/usr/bin/env python
"""docs/DUOYINZI_DICTIONARY.md を語句表 phrases.txt から生成する。

読むもの（標準ライブラリのみ。リポジトリのルートから実行する）:

- outputs/duoyinzi_pattern_one.txt  make_pattern_table.py の出力。1 字置換の表
- outputs/merged-mapping-table.txt  各字の読みの並び（振り分けに使う）
- res/phonics/duo_yin_zi/phrases.txt

先に make_pattern_table.py を実行してから、このスクリプトを実行する。

使い方:

    python tools/make_duoyinzi_dictionary.py           # 文書を書き直す
    python tools/make_duoyinzi_dictionary.py --check   # 古ければ終了コード 1（書かない）

1 字置換は outputs/duoyinzi_pattern_one.txt の行をそのまま並べる（字と読みは
出力の順、語句は ~ を字に戻したもの）。出力に無い語句（compress_pattern_one_table が
外したもの）は、語句表の順に別表で出す。複数字置換・重なり語句への振り分けは
make_pattern_table.py と同じ res/phonics/duo_yin_zi/scripts/phrase_source.py で決める。
"""

import argparse
import importlib.util
import sys
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

DOC_PATH = Path("docs/DUOYINZI_DICTIONARY.md")
OUTPUT_ONE_PATH = Path("outputs/duoyinzi_pattern_one.txt")
MAPPING_PATH = Path("outputs/merged-mapping-table.txt")
PHRASE_DIR = Path("res/phonics/duo_yin_zi")
SOURCE_PATH = PHRASE_DIR / "phrases.txt"
PHRASE_SOURCE_MODULE = (
    Path(__file__).resolve().parent.parent / PHRASE_DIR / "scripts" / "phrase_source.py"
)
COMMAND = "python tools/make_duoyinzi_dictionary.py"

Phrase = Tuple[str, str]  # (語句, 読み)


def load_output_one(path: Path) -> List[Tuple[str, str, List[str]]]:
    """`2, 占, zhān, [~卜|~领]` の行を (字, 読み, [語句]) にする。出力の順のまま。

    読めない行は、その行を入れた ValueError にする。
    """
    rows: List[Tuple[str, str, List[str]]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split(", ", 3)
        if (
            len(parts) != 4
            or not parts[0].isdigit()
            or len(parts[1]) != 1
            or not (parts[3].startswith("[") and parts[3].endswith("]"))
        ):
            raise ValueError(f"cannot parse {path.name} line: {line!r}")
        _, char, reading, patterns = parts
        words = [p.replace("~", char, 1) for p in patterns[1:-1].split("|")]
        rows.append((char, reading, words))
    return rows


def _phrase_source():
    spec = importlib.util.spec_from_file_location("phrase_source", PHRASE_SOURCE_MODULE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_sections(
    root: Path,
) -> Tuple[List[Phrase], List[Phrase], List[List[Phrase]]]:
    """phrases.txt を (1 字置換, 複数字置換, 重なり語句の行) に分ける。

    重なり語句は族ごとに 1 行。先頭に、ほかの語句の一部になっている語句
    （影響を受ける語句）、続けてそれを含む語句を、どちらも語句表の順に並べる。
    """
    ps = _phrase_source()
    phrases = ps.load_phrases(root / SOURCE_PATH)
    result = ps.classify(phrases, ps.load_reading_table(root / MAPPING_PATH))
    _, conflicting = ps.containment_pairs(phrases)
    inner = {a.text for a, _ in conflicting}

    def pair(p) -> Phrase:
        return (p.text, "/".join(p.readings))

    rows = []
    for family in result.exceptional:
        ordered = sorted(family, key=lambda p: p.line)
        affected = [p for p in ordered if p.text in inner]
        affecting = [p for p in ordered if p.text not in inner]
        rows.append([pair(p) for p in affected + affecting])
    return (
        [pair(p) for p in result.pattern_one],
        [pair(p) for p in result.pattern_two],
        rows,
    )


def render_pattern_one(rows: Sequence[Tuple[str, str, List[str]]]) -> List[str]:
    lines = ["|Number|hanzi|pinyin|phrase|", "|---:|:---|:---|:---|"]
    number = 0
    previous = None
    for char, reading, words in rows:
        first = ""
        if char != previous:
            number += 1
            first = str(number)
            previous = char
        lines.append(f"|{first}|{char}|{reading}|{', '.join(words)}|")
    return lines


def render_without_rule(phrases: Sequence[Phrase]) -> List[str]:
    return render_pattern_two(phrases)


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
    rows = load_output_one(root / OUTPUT_ONE_PATH)
    in_font = {word for _, _, words in rows for word in words}
    one, two, exceptional = load_sections(root)

    out: List[str] = [
        "# DUOYINZI_DICTIONARY",
        "",
        f"This file is generated by `{COMMAND}` from "
        "`res/phonics/duo_yin_zi/phrases.txt` and `outputs/duoyinzi_pattern_one.txt`. "
        "Run `make_pattern_table.py` first, then this command. "
        "Do not edit it by hand.",
        "",
        "The three groups were called pattern one, pattern two and exceptional "
        "pattern. The generated files and GSUB lookups still carry the old names: "
        "single substitution is `outputs/duoyinzi_pattern_one.txt` "
        "(`lookup_rclt_0`), multi substitution is "
        "`outputs/duoyinzi_pattern_two.json` (`lookup_rclt_1`), overlapping "
        "phrases is `outputs/duoyinzi_exceptional_pattern.json` "
        "(`lookup_rclt_2`). Renaming them is planned together with the output "
        "format cleanup.",
        "",
        "## Single substitution",
        "",
        "There is one hanzi only that can be replaced by variational "
        "pronunciation in a phrase.",
        "",
        *render_pattern_one(rows),
        "",
        "### Phrases without a rule",
        "",
        "These phrases are kept in the phrase table but need no substitution "
        "rule, so they are not in the single substitution table above.",
        "",
        *render_without_rule([item for item in one if item[0] not in in_font]),
        "",
        "## Multi substitution",
        "",
        "There is more than one hanzi that can be replaced by variational "
        "pronunciation in a phrase.",
        "",
        *render_pattern_two(two),
        "",
        "## Overlapping phrases",
        "",
        "There are phrases that contain one another with conflicting readings.",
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
