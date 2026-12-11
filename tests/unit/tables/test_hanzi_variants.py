"""The selectors that pick the variant glyphs of a hanzi, and the glyph order."""

from mengshen.data import HanziGlyph
from mengshen.tables.hanzi_variants import build_cmap_uvs, build_glyph_order

YI = HanziGlyph("uni4E00", "一", ("yī",))
XING = HanziGlyph("uni884C", "行", ("xíng", "háng", "hàng"))
IVS_BASE = 0xE01E0


def test_each_variant_gets_the_next_variation_selector():
    assert build_cmap_uvs([YI, XING]) == {
        f"{ord('一')} {IVS_BASE}": "uni4E00.ss00",
        f"{ord('行')} {IVS_BASE}": "uni884C.ss00",
        f"{ord('行')} {IVS_BASE + 1}": "uni884C.ss01",
        f"{ord('行')} {IVS_BASE + 2}": "uni884C.ss02",
        f"{ord('行')} {IVS_BASE + 3}": "uni884C.ss03",
    }


def test_glyph_order_is_template_variants_and_pinyin_letters_sorted():
    order = build_glyph_order(
        template_order=["uni884C", ".notdef", "uni4E00"],
        hanzi=[YI, XING],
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
        hanzi=[YI],
        pinyin_glyph_names=set(),
    )

    assert order == ["uni4E00", "uni4E00.ss00"]
