"""The variant glyphs of a hanzi, the selectors that pick them, and the glyph order."""

from refactored.data import MappingDataManager
from refactored.data.character_data import CharacterInfo
from refactored.tables.hanzi_variants import (
    build_cmap_uvs,
    build_glyph_order,
    variant_glyph_names,
)

MAPPING = MappingDataManager({str(ord("一")): "uni4E00", str(ord("行")): "uni884C"})
YI = CharacterInfo("一", ["yī"])
XING = CharacterInfo("行", ["xíng", "háng", "hàng"])
MISSING = CharacterInfo("中", ["zhōng", "zhòng"])
IVS_BASE = 0xE01E0


def test_a_hanzi_with_one_reading_has_only_the_glyph_without_pinyin():
    assert variant_glyph_names("uni4E00", YI.pronunciations) == ["uni4E00.ss00"]


def test_a_hanzi_with_several_readings_has_one_more_variant_than_readings():
    assert variant_glyph_names("uni884C", XING.pronunciations) == [
        "uni884C.ss00",
        "uni884C.ss01",
        "uni884C.ss02",
        "uni884C.ss03",
    ]


def test_each_variant_gets_the_next_variation_selector():
    assert build_cmap_uvs([YI, XING], MAPPING) == {
        f"{ord('一')} {IVS_BASE}": "uni4E00.ss00",
        f"{ord('行')} {IVS_BASE}": "uni884C.ss00",
        f"{ord('行')} {IVS_BASE + 1}": "uni884C.ss01",
        f"{ord('行')} {IVS_BASE + 2}": "uni884C.ss02",
        f"{ord('行')} {IVS_BASE + 3}": "uni884C.ss03",
    }


def test_a_hanzi_the_font_lacks_gets_no_selector():
    assert build_cmap_uvs([MISSING], MAPPING) == {}


def test_glyph_order_is_template_variants_and_pinyin_letters_sorted():
    order = build_glyph_order(
        template_order=["uni884C", ".notdef", "uni4E00"],
        characters=[YI, XING, MISSING],
        mapping=MAPPING,
        pinyin_glyph_names={"py_alphabet_a", "py_alphabet_a1"},
    )

    assert order == [
        ".notdef",
        "py_alphabet_a",
        "py_alphabet_a1",
        "uni4E00",
        "uni4E00.ss00",
        "uni884C",
        "uni884C.ss00",
        "uni884C.ss01",
        "uni884C.ss02",
        "uni884C.ss03",
    ]


def test_glyph_order_lists_a_name_once():
    order = build_glyph_order(
        template_order=["uni4E00", "uni4E00.ss00"],
        characters=[YI],
        mapping=MAPPING,
        pinyin_glyph_names=set(),
    )

    assert order == ["uni4E00", "uni4E00.ss00"]
