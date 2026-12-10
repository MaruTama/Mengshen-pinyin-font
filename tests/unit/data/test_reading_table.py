"""The reading-table line `U+4E2D: zhōng,zhòng  #中`: one reader and one writer.

pinyin.txt, overwrite.txt, the intermediate tables and
outputs/merged-mapping-table.txt all use this line.
"""

import pytest

from mengshen.phonics.reading_table import (  # ty: ignore[import-not-found]
    iter_reading_lines,
    render_line,
)

ZHONG = ("中", ["zhōng", "zhòng"])


def test_spacing_and_the_comment_do_not_change_the_readings(tmp_path):
    path = tmp_path / "table.txt"
    path.write_text(
        "# version: 0.16.0\n"
        "\n"
        "U+4E2D: zhōng,zhòng  #中\n"
        "U+4E2D:\tzhōng, zhòng\t# 中\n"
        "U+4E2D:   zhōng,zhòng\n",
        encoding="utf-8",
    )

    assert list(iter_reading_lines(path)) == [ZHONG, ZHONG, ZHONG]


@pytest.mark.parametrize("line", ["U+4E2D zhōng  #中", "U+4E2D:  #中", "U+XYZ: a  #?"])
def test_a_broken_line_is_reported_with_its_place(tmp_path, line):
    path = tmp_path / "table.txt"
    path.write_text(f"U+4E00: yī  #一\n{line}\n", encoding="utf-8")

    with pytest.raises(ValueError, match=r"table\.txt:2"):
        list(iter_reading_lines(path))


def test_a_rendered_line_reads_back_the_same(tmp_path):
    line = render_line(0x4E2D, ["zhōng", "zhòng"])
    path = tmp_path / "table.txt"
    path.write_text(line, encoding="utf-8")

    assert line == "U+4E2D: zhōng,zhòng  #中\n"
    assert list(iter_reading_lines(path)) == [ZHONG]
