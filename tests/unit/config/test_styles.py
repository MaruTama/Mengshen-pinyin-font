"""The built-in styles: every file and setting a style needs, in one table."""

import pytest

from mengshen.config import FontType, NameID, style_named, style_of
from mengshen.config.styles import STYLE_NAMES, STYLES


def test_the_built_in_styles_in_build_order():
    assert STYLE_NAMES == ("serif", "handwritten", "sans")
    assert [style.font_type for style in STYLES.values()] == [
        FontType.SERIF,
        FontType.HANDWRITTEN,
        FontType.SANS,
    ]


@pytest.mark.parametrize(
    ("name", "base", "letters", "output"),
    [
        (
            "serif",
            "SourceHanSerifCN-Regular.ttf",
            "mplus-1m-medium.ttf",
            "Mengshen-Serif.ttf",
        ),
        (
            "handwritten",
            "XiaolaiMonoSC-without-Hangul-Regular.ttf",
            "latin-alphabet-of-SetoFont-SP.ttf",
            "Mengshen-Handwritten.ttf",
        ),
        (
            "sans",
            "SarasaGothicSC-Regular.ttf",
            "SarasaGothicSC-Regular.ttf",
            "Mengshen-Sans.ttf",
        ),
    ],
)
def test_a_style_names_its_fonts_and_its_output(name, base, letters, output):
    style = style_named(name)

    assert style.name == name
    assert style.base_font.name == base
    assert style.alphabet_font.name == letters
    assert style.output_file == output


@pytest.mark.parametrize("name", STYLE_NAMES)
def test_the_fonts_of_every_style_are_in_the_repository(name):
    style = style_named(name)

    assert style.base_font.is_file()
    assert style.alphabet_font.is_file()


@pytest.mark.parametrize("name", STYLE_NAMES)
def test_the_output_file_is_named_after_the_english_full_name(name):
    style = style_named(name)
    english_full_names = {
        entry["nameString"]
        for entry in style.name_table
        if entry["nameID"] == NameID.FULL_NAME and entry["languageID"] in (0, 1033)
    }

    assert {name.replace(" ", "-") for name in english_full_names} == {
        style.output_file.removesuffix(".ttf")
    }


@pytest.mark.parametrize("name", ["custom", "han_serif", "HanSerif", ""])
def test_a_name_that_is_not_a_built_in_style_is_an_error(name):
    with pytest.raises(ValueError, match="serif, handwritten"):
        style_named(name)


def test_a_custom_font_has_no_built_in_style():
    with pytest.raises(ValueError, match="Unsupported font type"):
        style_of(FontType.CUSTOM)


@pytest.mark.parametrize("name", STYLE_NAMES)
def test_a_style_found_by_type_is_the_one_found_by_name(name):
    style = style_named(name)

    assert style_of(style.font_type) is style
