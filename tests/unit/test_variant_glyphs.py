"""How the variant glyphs of a hanzi are named.

GSUB (rclt, aalt), cmap_uvs, the phrase tables and Font Studio all refer to a
hanzi's variants by these names, so one module owns the rule.
"""

import pytest

from mengshen.variant_glyphs import (  # ty: ignore[import-not-found]
    DEFAULT_READING,
    no_pinyin_glyph,
    reading_glyph,
    split_variant_glyph,
    variant_glyph_names,
)


def test_the_glyph_without_pinyin_is_ss00():
    assert no_pinyin_glyph("uni884C") == "uni884C.ss00"


def test_the_default_reading_is_the_first_and_ss01():
    assert DEFAULT_READING == 0
    assert reading_glyph("uni884C", DEFAULT_READING) == "uni884C.ss01"


@pytest.mark.parametrize(
    ("reading", "name"),
    [(1, "uni884C.ss02"), (3, "uni884C.ss04"), (98, "uni884C.ss99")],
)
def test_reading_n_is_ss_n_plus_one(reading, name):
    assert reading_glyph("uni884C", reading) == name


def test_the_phrase_tables_name_the_variants_of_the_character_itself():
    assert reading_glyph("着", 2) == "着.ss03"


@pytest.mark.parametrize("reading", [-1, 99])
def test_a_reading_without_a_two_digit_name_is_refused(reading):
    with pytest.raises(ValueError, match="reading"):
        reading_glyph("uni884C", reading)


def test_a_hanzi_with_one_reading_has_only_the_glyph_without_pinyin():
    assert variant_glyph_names("uni4E00", 1) == ["uni4E00.ss00"]


def test_a_hanzi_with_several_readings_has_one_variant_per_reading_after_ss00():
    assert variant_glyph_names("uni884C", 4) == [
        "uni884C.ss00",
        "uni884C.ss01",
        "uni884C.ss02",
        "uni884C.ss03",
        "uni884C.ss04",
    ]


def test_a_hanzi_without_readings_has_no_variants():
    assert variant_glyph_names("uni4E00", 0) == []


@pytest.mark.parametrize(
    ("name", "parts"),
    [
        ("uni884C.ss00", ("uni884C", None)),
        ("uni884C.ss01", ("uni884C", 0)),
        ("cid37503.ss04", ("cid37503", 3)),
        ("着.ss03", ("着", 2)),
    ],
)
def test_a_variant_name_splits_into_its_glyph_and_reading(name, parts):
    assert split_variant_glyph(name) == parts


@pytest.mark.parametrize(
    "name", ["uni884C", "py_alphabet_a1", "uni884C.ss1", "uni884C.ss001", "x.liga"]
)
def test_other_names_are_not_variants(name):
    assert split_variant_glyph(name) is None


def test_every_variant_name_splits_back():
    names = variant_glyph_names("uni884C", 4)

    assert [split_variant_glyph(name) for name in names] == [
        ("uni884C", None),
        *(("uni884C", reading) for reading in range(4)),
    ]
