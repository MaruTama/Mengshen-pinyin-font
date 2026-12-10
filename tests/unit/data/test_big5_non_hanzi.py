"""The BIG5 table keeps only hanzi: code points in the non-hanzi ranges are dropped."""

from mengshen.phonics.make_unicode_pinyin_map_table import deleteWithoutHunzi4big5


def test_non_hanzi_ranges_are_dropped_with_their_bounds():
    table = [
        0x00A6,
        0x00A7,
        0x33D5,
        0x33D6,
        0x4E00,
        0xDFFF,
        0xE000,
        0xF6B0,
        0xF6B1,
        0xFE2F,
        0xFE30,
        0xFFE5,
        0xFFE6,
    ]
    assert deleteWithoutHunzi4big5(table) == [
        0x00A6,
        0x33D6,
        0x4E00,
        0xDFFF,
        0xF6B1,
        0xFE2F,
        0xFFE6,
    ]


def test_order_and_duplicates_are_kept_and_the_input_is_not_changed():
    table = [0x5F37, 0x3000, 0x4E00, 0x5F37, 0x3000]
    assert deleteWithoutHunzi4big5(table) == [0x5F37, 0x4E00, 0x5F37]
    assert table == [0x5F37, 0x3000, 0x4E00, 0x5F37, 0x3000]
