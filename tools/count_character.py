#!/usr/bin/env python
"""Count how many characters of each character list a font has.

    python tools/count_character.py res/fonts/han-serif/SourceHanSerifCN-Regular.ttf

Use it when choosing a base font: it shows how much of the Simplified
Chinese, Traditional Chinese and Japanese lists the font covers.
"""

import argparse
from pathlib import Path

from fontTools.ttLib import TTFont

TABLE_DIR = Path(__file__).parent.parent / "res/phonics/unicode_mapping_table"
# A line is `U+4E00: yī  #一` in the mapping tables and `04E00: 一` in the
# Jōyō list. The code point is read from the start of the line.
TABLES = {
    "通用规范汉字表": "TGSCC-mapping-table.txt",
    "Big5 (大五碼)-2003": "BIG5-mapping-table.txt",
    "常用漢字表（平成22年内閣告示第2号）": "joyokanjihyo_20101130.txt",
}


def read_code_points(table_path: Path) -> list[int]:
    return [
        int(line.split(":")[0].removeprefix("U+"), 16)
        for line in table_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("font", help="a .ttf or .otf file")
    font = TTFont(parser.parse_args().font, lazy=True)
    cmap = font.getBestCmap() or {}

    for title, file_name in TABLES.items():
        code_points = read_code_points(TABLE_DIR / file_name)
        found = sum(1 for code_point in code_points if code_point in cmap)
        print(title)
        print(f"  {found}/{len(code_points)}")


if __name__ == "__main__":
    main()
