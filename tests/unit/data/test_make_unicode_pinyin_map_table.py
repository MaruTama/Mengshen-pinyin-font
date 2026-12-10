"""What the mapping-table generator writes, on a small made-up project tree.

The generator reads the two download tables, pinyin.txt and overwrite.txt and
writes TGSCC-mapping-table.txt, BIG5-mapping-table.txt and
outputs/merged-mapping-table.txt. test_merged_mapping_table_fresh.py checks the
real data; this file pins the rules on a tree small enough to read.
"""

from pathlib import Path

import pytest

from mengshen.phonics.make_unicode_pinyin_map_table import create_unicode_pinyin_table

TGSCC_UNICODE = """\
# Table of General Standard Chinese Characters mapped to Unicode
index number\tcodepoint
1\tU+4E00
2\tU+7740
3\tU+4E2D
"""

# The first and last code point of each non-hanzi range, and the code points
# next to them.
BIG5_2003 = """\
# big5 unicode # 2004/08/12
0xA1B1 0x00A6
0xA1B2 0x00A7
0xA1B3 0x33D5
0xA1B4 0x33D6
0xA440 0x4E2D
0xB16A 0x5F37
0xF9FE 0xE000
0xF9FF 0xF6B0
0xFA40 0xF6B1
0xFA41 0xFE2F
0xFA42 0xFE30
0xFA43 0xFFE5
0xFA44 0xFFE6
"""

PINYIN_TXT = """\
# version: 0.16.0
# source: https://github.com/mozillazg/pinyin-data
U+4E00: yī  # 一
U+4E2D: zhōng,zhòng  # 中
U+5F37: qiáng,qiǎng,jiàng  # 強
U+7740: zhe,zhuó,zháo  # 着
"""

OVERWRITE = """\
# format: {code point}: {pinyins}  # {hanzi}
# e.g.:
# U+4E2D: zhōng,zhòng  #中
U+7740: zháo,zhe,zhuó  #着
U+3447: zhòu  #㑇
"""

TGSCC_TABLE = """\
U+4E00: yī  #一
U+4E2D: zhōng,zhòng  #中
U+7740: zhe,zhuó,zháo  #着
"""

BIG5_TABLE = """\
U+A6: unknown  #¦
U+33D6: unknown  #㏖
U+4E2D: zhōng,zhòng  #中
U+5F37: qiáng,qiǎng,jiàng  #強
U+F6B1: unknown  #
U+FE2F: unknown  #︯
U+FFE6: unknown  #￦
"""

MERGED_TABLE = """\
U+A6: unknown  #¦
U+33D6: unknown  #㏖
U+3447: zhòu  #㑇
U+4E00: yī  #一
U+4E2D: zhōng,zhòng  #中
U+5F37: qiáng,qiǎng,jiàng  #強
U+7740: zháo,zhe,zhuó  #着
U+F6B1: unknown  #
U+FE2F: unknown  #︯
U+FFE6: unknown  #￦
"""


def _project(root: Path, *, pinyin_txt: bool = True) -> Path:
    downloads = root / "res" / "download_unicode_tables"
    downloads.mkdir(parents=True)
    (downloads / "TGSCC-Unicode.txt").write_text(TGSCC_UNICODE, encoding="utf-8")
    (downloads / "big5_2003-u2b.txt").write_text(BIG5_2003, encoding="utf-8")
    tables = root / "res" / "phonics" / "unicode_mapping_table"
    tables.mkdir(parents=True)
    (tables / "overwrite.txt").write_text(OVERWRITE, encoding="utf-8")
    (root / "res" / "pinyin-data").mkdir()
    if pinyin_txt:
        (root / "res" / "pinyin-data" / "pinyin.txt").write_text(
            PINYIN_TXT, encoding="utf-8"
        )
    (root / "outputs").mkdir()
    return tables


def test_writes_the_two_source_tables_and_the_merged_table(tmp_path):
    tables = _project(tmp_path)

    create_unicode_pinyin_table(tmp_path)

    assert (tables / "TGSCC-mapping-table.txt").read_text(
        encoding="utf-8"
    ) == TGSCC_TABLE
    assert (tables / "BIG5-mapping-table.txt").read_text(encoding="utf-8") == BIG5_TABLE
    assert (tmp_path / "outputs" / "merged-mapping-table.txt").read_text(
        encoding="utf-8"
    ) == MERGED_TABLE


def test_a_missing_pinyin_txt_stops_the_generator(tmp_path):
    _project(tmp_path, pinyin_txt=False)

    with pytest.raises(FileNotFoundError, match=r"pinyin-data/pinyin\.txt"):
        create_unicode_pinyin_table(tmp_path)
