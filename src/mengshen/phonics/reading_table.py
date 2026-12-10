"""読みの表の 1 行 `U+4E2D: zhōng,zhòng  #中` を読み書きする。

pinyin.txt、overwrite.txt、TGSCC-mapping-table.txt・BIG5-mapping-table.txt と
outputs/merged-mapping-table.txt はどれもこの行でできている。`U+` で始まらない行
（空行と `#` の注釈）は読み飛ばす。
"""

from collections.abc import Iterator, Sequence
from pathlib import Path


def iter_reading_lines(path: Path) -> Iterator[tuple[str, list[str]]]:
    """表の行を (字, [読み, ...]) にして順に返す。壊れた行はファイルと行番号を付けて止める。"""
    with path.open(encoding="utf-8") as lines:
        for number, line in enumerate(lines, 1):
            if not line.startswith("U+"):
                continue
            code, separator, rest = line.partition(":")
            readings = [r.strip() for r in rest.partition("#")[0].split(",")]
            try:
                code_point = int(code.removeprefix("U+"), 16)
            except ValueError:
                code_point = None
            if code_point is None or not separator or not all(readings):
                raise ValueError(
                    f"{path}:{number}: expected 'U+XXXX: 読み,読み  #字', got {line!r}"
                )
            yield chr(code_point), readings


def render_line(code_point: int, readings: Sequence[str]) -> str:
    return f"U+{code_point:X}: {','.join(readings)}  #{chr(code_point)}\n"
