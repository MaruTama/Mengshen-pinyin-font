"""通用规范汉字表 と Big5-2003 の字に pinyin-data の読みを付け、overwrite.txt で上書きする。

    python -m mengshen.phonics.make_unicode_pinyin_map_table

outputs/merged-mapping-table.txt と、途中の TGSCC-mapping-table.txt・
BIG5-mapping-table.txt（res/phonics/unicode_mapping_table/）を書く。
"""

import os
from pathlib import Path

from ..config.paths import PROJECT_ROOT

# 通用规范汉字表 (http://hanzidb.org/TGSCC-Unicode.txt) と
# Big5-2003 (https://moztw.org/docs/big5/table/big5_2003-u2b.txt) の写し
SIMPLIFIED_FILE_NAME = "TGSCC-Unicode.txt"
TRADITIONAL_FILE_NAME = "big5_2003-u2b.txt"

# table の名前
TGSCC_MAPPING_TABLE = "TGSCC-mapping-table.txt"
BIG5_MAPPING_TABLE = "BIG5-mapping-table.txt"
OVERWRITE_MAPPING_TABLE = "overwrite.txt"
MERGED_MAPPING_TABLE = "merged-mapping-table.txt"


class TablePaths:
    """The files the generator reads and writes, under one project root."""

    def __init__(self, root: Path = PROJECT_ROOT):
        self.downloads = root / "res" / "download_unicode_tables"
        self.tables = root / "res" / "phonics" / "unicode_mapping_table"
        self.merged = root / "outputs" / MERGED_MAPPING_TABLE
        self.pinyin_txt = root / "res" / "pinyin-data" / "pinyin.txt"


# pinyin.txtからデータを読み込む
def load_pinyin_data(pinyin_txt: Path) -> dict[str, list[str]]:
    """Load pinyin mappings from pinyin.txt file."""
    pinyin_data = {}

    if not os.path.exists(pinyin_txt):
        print(f"Warning: pinyin.txt not found at {pinyin_txt}")
        return pinyin_data

    with open(pinyin_txt, encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            try:
                # Parse format: U+4E2D: zhōng,zhòng  # 中
                parts = line.split(":")
                if len(parts) < 2:
                    continue

                str_unicode = parts[0].strip()
                if not str_unicode.startswith("U+"):
                    continue

                # Convert Unicode string to character
                int_unicode = int(str_unicode[2:], 16)
                hanzi = chr(int_unicode)

                # Parse pronunciations
                pronunciation_part = parts[1].split("#")[0].strip()
                pronunciations = [p.strip() for p in pronunciation_part.split(",")]

                pinyin_data[hanzi] = pronunciations

            except (ValueError, IndexError) as e:
                print(
                    f"Warning: Failed to parse line {line_num} in pinyin.txt: {line} - {e}"
                )
                continue

    print(f"Loaded {len(pinyin_data)} pinyin mappings from pinyin.txt")
    return pinyin_data


# 簡体字の情報取得する
def get_simplified_chinese_mapping_tables(paths: TablePaths, pinyin_data):
    unicode_table = []
    # 中身こんな感じ
    """
    # Table of General Standard Chinese Characters mapped to Unicode
    index number	codepoint
    1	U+4E00
    2	U+4E59
    …
    8105	U+883C
    """
    # 通用规范汉字表　三行目から開始
    with open(paths.downloads / SIMPLIFIED_FILE_NAME, encoding="utf-8") as read_file:
        # 二行分読み飛ばす
        for _i in range(2):
            next(read_file)
        for line in read_file:
            str_unicode = line.rstrip("\n").split("	")[1]
            int_unicode = int(str_unicode[2:], 16)
            unicode_table.append(int_unicode)

    unicode_table.sort()
    with open(
        paths.tables / TGSCC_MAPPING_TABLE, mode="w", encoding="utf-8"
    ) as write_file:
        for _unicode in unicode_table:
            character = chr(_unicode)
            str_pinyins = ""
            pinyin_list = pinyin_data.get(character, [])
            if pinyin_list:
                for p in pinyin_list:
                    str_pinyins += f"{p}," if p != pinyin_list[-1] else p
            else:
                str_pinyins = "unknown"  # Fallback for characters not in pinyin.txt
            write_file.write(f"U+{_unicode:X}: {str_pinyins}  #{character}\n")


# 繁体字の情報取得する
def get_traditional_chinese_mapping_tables(paths: TablePaths, pinyin_data):
    unicode_table = []
    # 中身こんな感じ
    """
    # big5 unicode # 2004/08/12
    0xA1B1 0x00A7
    0xC6D8 0x00A8
    …
    0xA244 0xFFE5
    """
    # Big5-2003 二行目から開始
    with open(paths.downloads / TRADITIONAL_FILE_NAME, encoding="utf-8") as read_file:
        # 一行分読み飛ばす
        next(read_file)
        for line in read_file:
            int_unicode = int(line.rstrip("\n").split(" ")[1], 16)
            unicode_table.append(int_unicode)

    unicode_table.sort()
    unicode_table = deleteWithoutHunzi4big5(unicode_table)

    with open(
        paths.tables / BIG5_MAPPING_TABLE, mode="w", encoding="utf-8"
    ) as write_file:
        for _unicode in unicode_table:
            character = chr(_unicode)
            str_pinyins = ""
            pinyin_list = pinyin_data.get(character, [])
            if pinyin_list:
                for p in pinyin_list:
                    str_pinyins += f"{p}," if p != pinyin_list[-1] else p
            else:
                str_pinyins = "unknown"  # Fallback for characters not in pinyin.txt
            write_file.write(f"U+{_unicode:X}: {str_pinyins}  #{character}\n")


# 繁体字 の漢字以外のコードを消す
def deleteWithoutHunzi4big5(unicode_table):
    _unicode_table = unicode_table.copy()
    # 繁体字 のこの範囲は漢字以外の文字なので削除する
    # U+00A7 - U+33D5 英字、記号、ひらがな等
    # U+E000 - U+F6B0 私用領域
    # U+FE30 - U+FE4F CJK互換形(縦書き用記号グリフ)
    # U+FF00 - U+FFE5 半角・全角形(Halfwidth and Fullwidth Forms)
    for uc in unicode_table:
        if (
            (int("00A7", 16) <= uc and uc <= int("33D5", 16))
            or (int("E000", 16) <= uc and uc <= int("F6B0", 16))
            or (int("FE30", 16) <= uc and uc <= int("FFE5", 16))
        ):
            _unicode_table.remove(uc)

    return _unicode_table


# TGSCC-mapping-table.txt と BIG5-mapping-table.txt を統合する
def marge_mapping_table(paths: TablePaths):
    marged_mapping_table = {}
    unicode_list_for_sort = []

    # 簡体字
    with open(paths.tables / TGSCC_MAPPING_TABLE, encoding="utf-8") as read_file:
        for line in read_file:
            # "U+4ECD" -> "4ECD" -> 20173　ソートのために文字列から数値にする
            str_unicode = line.rstrip("\n").split(":")[0]
            int_unicode = int(str_unicode[2:], 16)
            unicode_list_for_sort.append(int_unicode)
            marged_mapping_table.update({int_unicode: line})
    # 繁体字
    with open(paths.tables / BIG5_MAPPING_TABLE, encoding="utf-8") as read_file:
        for line in read_file:
            str_unicode = line.rstrip("\n").split(":")[0]
            int_unicode = int(str_unicode[2:], 16)
            unicode_list_for_sort.append(int_unicode)
            marged_mapping_table.update({int_unicode: line})

    # 重複を削除
    unicode_list_for_sort = list(set(unicode_list_for_sort))
    unicode_list_for_sort.sort()

    with open(paths.merged, mode="w", encoding="utf-8") as write_file:
        for int_unicode in unicode_list_for_sort:
            write_file.write(marged_mapping_table[int_unicode])


# pinyin を上書きする（pinyin.txt で変換できなかったもの誤っているものの修正）
def overwrite_pinyin(paths: TablePaths):
    marged_mapping_table = {}
    unicode_list_for_sort = []
    header = ""

    with open(paths.merged, encoding="utf-8") as read_file:
        for line in read_file:
            # "U+4ECD" -> "4ECD" -> 20173　ソートのために文字列から数値にする
            str_unicode = line.rstrip("\n").split(":")[0]
            int_unicode = int(str_unicode[2:], 16)
            unicode_list_for_sort.append(int_unicode)
            marged_mapping_table.update({int_unicode: line})

    with open(paths.tables / OVERWRITE_MAPPING_TABLE, encoding="utf-8") as read_file:
        # 3行分読み飛ばす
        for _i in range(3):
            header += read_file.readline()
        for line in read_file:
            str_unicode = line.rstrip("\n").split(":")[0]
            int_unicode = int(str_unicode[2:], 16)
            unicode_list_for_sort.append(int_unicode)
            marged_mapping_table.update({int_unicode: line})

    # 重複を削除
    unicode_list_for_sort = list(set(unicode_list_for_sort))
    unicode_list_for_sort.sort()

    with open(paths.merged, mode="w", encoding="utf-8") as write_file:
        for int_unicode in unicode_list_for_sort:
            write_file.write(marged_mapping_table[int_unicode])


# 漢字以外のコードを消すのと足りないpinyinを追加
def create_unicode_pinyin_table(root: Path = PROJECT_ROOT):
    paths = TablePaths(root)
    pinyin_data = load_pinyin_data(paths.pinyin_txt)
    get_simplified_chinese_mapping_tables(paths, pinyin_data)
    get_traditional_chinese_mapping_tables(paths, pinyin_data)
    marge_mapping_table(paths)
    overwrite_pinyin(paths)


if __name__ == "__main__":
    create_unicode_pinyin_table()
