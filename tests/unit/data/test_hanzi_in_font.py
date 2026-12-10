"""Which hanzi the font has, with their glyph and readings, worked out once."""

from mengshen.data import CharacterInfo, MappingDataManager
from mengshen.data.hanzi_in_font import (  # ty: ignore[import-not-found]
    HanziGlyph,
    hanzi_in_font,
)

XING = ("xíng", "háng", "hàng", "héng")

MAPPING = MappingDataManager(
    {
        str(ord("一")): "uni4E00",
        str(ord("行")): "uni884C",
        str(ord("着")): "uni7740",
        str(ord("兀")): "cid10849",
        str(0xFA0C): "cid10849",
    }
)

CHARACTERS = [
    CharacterInfo("行", list(XING)),
    CharacterInfo("中", ["zhōng", "zhòng"]),  # not in the font
    CharacterInfo("一", ["yī"]),
    CharacterInfo("着", ["zhe", "zháo", "zhuó"]),
    CharacterInfo("兀", ["wù"]),
    CharacterInfo(chr(0xFA0C), ["wù", "wū"]),
]


def test_each_hanzi_of_the_font_comes_once_with_its_glyph_and_readings():
    assert hanzi_in_font(CHARACTERS, MAPPING) == (
        HanziGlyph("uni4E00", "一", ("yī",)),
        HanziGlyph("cid10849", "兀", ("wù",)),
        HanziGlyph("uni884C", "行", XING),
        HanziGlyph("uni7740", "着", ("zhe", "zháo", "zhuó")),
        HanziGlyph("cid10849", chr(0xFA0C), ("wù", "wū")),
    )


def test_a_hanzi_the_font_lacks_is_left_out():
    assert "中" not in {hanzi.character for hanzi in hanzi_in_font(CHARACTERS, MAPPING)}


def test_hanzi_with_one_reading_come_first_then_the_others_in_data_order():
    order = [hanzi.character for hanzi in hanzi_in_font(CHARACTERS, MAPPING)]

    assert order == ["一", "兀", "行", "着", chr(0xFA0C)]


def test_the_variants_of_a_hanzi_follow_its_readings():
    xing, yi = HanziGlyph("uni884C", "行", XING), HanziGlyph("uni4E00", "一", ("yī",))

    assert xing.variant_names() == [f"uni884C.ss0{n}" for n in range(5)]
    assert yi.variant_names() == ["uni4E00.ss00"]
