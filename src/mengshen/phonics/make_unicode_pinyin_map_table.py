"""通用规范汉字表 と Big5-2003 の字に pinyin-data の読みを付け、overwrite.txt で上書きする。

    python -m mengshen.phonics.make_unicode_pinyin_map_table

outputs/merged-mapping-table.txt と、途中の TGSCC-mapping-table.txt・
BIG5-mapping-table.txt（res/phonics/unicode_mapping_table/。tools/count_character.py が読む）を書く。
"""

from collections.abc import Iterable, Iterator, Mapping, Sequence
from itertools import islice
from pathlib import Path

from ..config.paths import PROJECT_ROOT
from .reading_table import iter_reading_lines, render_line

# 通用规范汉字表 (http://hanzidb.org/TGSCC-Unicode.txt) と
# Big5-2003 (https://moztw.org/docs/big5/table/big5_2003-u2b.txt) の写し
SIMPLIFIED_FILE_NAME = "TGSCC-Unicode.txt"
TRADITIONAL_FILE_NAME = "big5_2003-u2b.txt"

# table の名前
TGSCC_MAPPING_TABLE = "TGSCC-mapping-table.txt"
BIG5_MAPPING_TABLE = "BIG5-mapping-table.txt"
OVERWRITE_MAPPING_TABLE = "overwrite.txt"
MERGED_MAPPING_TABLE = "merged-mapping-table.txt"

# pinyin.txt に無い字の読み
UNKNOWN = "unknown"

# 繁体字 のこの範囲は漢字以外の文字なので削除する
# U+00A7 - U+33D5 英字、記号、ひらがな等
# U+E000 - U+F6B0 私用領域
# U+FE30 - U+FE4F CJK互換形(縦書き用記号グリフ)
# U+FF00 - U+FFE5 半角・全角形(Halfwidth and Fullwidth Forms)
BIG5_NON_HANZI = (range(0x00A7, 0x33D6), range(0xE000, 0xF6B1), range(0xFE30, 0xFFE6))


class TablePaths:
    """The files the generator reads and writes, under one project root."""

    def __init__(self, root: Path = PROJECT_ROOT) -> None:
        self.downloads = root / "res" / "download_unicode_tables"
        self.tables = root / "res" / "phonics" / "unicode_mapping_table"
        self.merged = root / "outputs" / MERGED_MAPPING_TABLE
        self.pinyin_txt = root / "res" / "pinyin-data" / "pinyin.txt"


def iter_tgscc_code_points(path: Path) -> Iterator[int]:
    """通用规范汉字表 の字。三行目から `番号<TAB>U+XXXX` の行が続く。

    # Table of General Standard Chinese Characters mapped to Unicode
    index number	codepoint
    1	U+4E00
    …
    """
    with path.open(encoding="utf-8") as lines:
        for line in islice(lines, 2, None):
            yield int(line.rstrip("\n").split("\t")[1].removeprefix("U+"), 16)


def iter_big5_code_points(path: Path) -> Iterator[int]:
    """Big5-2003 の漢字。二行目から `Big5 の番号 Unicode` の行が続く。

    # big5 unicode # 2004/08/12
    0xA1B1 0x00A7
    …
    """
    with path.open(encoding="utf-8") as lines:
        for line in islice(lines, 1, None):
            code_point = int(line.rstrip("\n").split(" ")[1], 16)
            if not any(code_point in r for r in BIG5_NON_HANZI):
                yield code_point


def with_readings(
    code_points: Iterable[int], pinyin: Mapping[str, Sequence[str]]
) -> dict[int, Sequence[str]]:
    return {cp: pinyin.get(chr(cp), [UNKNOWN]) for cp in code_points}


def write_table(path: Path, table: Mapping[int, Sequence[str]]) -> None:
    with path.open(mode="w", encoding="utf-8") as out:
        out.writelines(render_line(cp, table[cp]) for cp in sorted(table))


def create_unicode_pinyin_table(root: Path = PROJECT_ROOT) -> None:
    paths = TablePaths(root)
    pinyin = dict(iter_reading_lines(paths.pinyin_txt))
    tgscc = with_readings(
        iter_tgscc_code_points(paths.downloads / SIMPLIFIED_FILE_NAME), pinyin
    )
    big5 = with_readings(
        iter_big5_code_points(paths.downloads / TRADITIONAL_FILE_NAME), pinyin
    )
    # pinyin.txt で変換できなかったもの・誤っているものを overwrite.txt で上書きする
    overwrite: dict[int, Sequence[str]] = {
        ord(hanzi): readings
        for hanzi, readings in iter_reading_lines(
            paths.tables / OVERWRITE_MAPPING_TABLE
        )
    }
    write_table(paths.tables / TGSCC_MAPPING_TABLE, tgscc)
    write_table(paths.tables / BIG5_MAPPING_TABLE, big5)
    write_table(paths.merged, tgscc | big5 | overwrite)


if __name__ == "__main__":
    create_unicode_pinyin_table()
