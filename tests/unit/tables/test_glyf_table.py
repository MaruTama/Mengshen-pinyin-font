"""The generated glyphs as the font stores them, given the template glyphs."""

from typing import Any

import pytest

from mengshen.config import FontConstants
from mengshen.tables.glyf_table import check_glyph_limit, over_template

OUTLINE = [[{"x": 0, "y": 0, "on": True}]]
HANZI: dict[str, Any] = {"advanceWidth": 1000, "contours": OUTLINE}
PINYIN_REFERENCE = {"glyph": "py_alphabet_a", "x": 0, "y": 900}


def build(
    generated: dict[str, Any], template: dict[str, Any] | None = None
) -> dict[str, Any]:
    return over_template(
        template_glyf=template if template is not None else {"uni4E00": HANZI},
        generated=generated,
    )


def test_only_the_generated_glyphs_are_returned():
    template = {"uni4E00": HANZI, "uni3042": {"advanceWidth": 900, "contours": OUTLINE}}

    assert build({}, template=template) == {}
    assert list(build({"uni4E00": {"references": [PINYIN_REFERENCE]}}, template)) == [
        "uni4E00"
    ]


def test_a_hanzi_with_pinyin_is_the_generated_glyph():
    with_pinyin = {"advanceWidth": 1000, "references": [PINYIN_REFERENCE]}

    assert build({"uni4E00": with_pinyin})["uni4E00"] == with_pinyin


def test_the_glyph_without_pinyin_keeps_the_template_outline():
    generated = {
        "advanceWidth": 1000,
        "advanceHeight": 1200,
        "contours": [],
        "references": [{"glyph": "uni4E00"}],
    }

    glyf = build({"uni4E00.ss00": generated})

    assert glyf["uni4E00.ss00"] == {
        "advanceWidth": 1000,
        "advanceHeight": 1200,
        "contours": OUTLINE,
        "references": [{"glyph": "uni4E00"}],
    }


@pytest.mark.parametrize("name", ["uni4E00.ss00", "uni4E00.ss02"])
def test_a_generated_glyph_with_nothing_to_draw_is_the_template_glyph(name):
    glyf = build({name: {"advanceWidth": 1, "contours": []}})

    assert glyf[name] == HANZI
    assert glyf[name] is not HANZI


def test_pinyin_letters_and_glyphs_without_a_template_are_added_as_generated():
    letter = {"advanceWidth": 400, "contours": OUTLINE}
    composite = {"advanceWidth": 1000, "references": [PINYIN_REFERENCE]}

    glyf = build({"py_alphabet_a": letter, "uni9999.ss01": composite})

    assert glyf["py_alphabet_a"] == letter
    assert glyf["uni9999.ss01"] == composite


def test_the_template_is_not_changed():
    template = {"uni4E00": dict(HANZI)}

    build({"uni4E00": {"references": [PINYIN_REFERENCE]}}, template=template)

    assert template == {"uni4E00": HANZI}


def test_a_font_holds_at_most_65535_glyphs():
    # maxp.numGlyphs is a uint16: 65,536 glyphs cannot be counted
    assert FontConstants.MAX_GLYPHS == 65535
    check_glyph_limit(65535)
    with pytest.raises(Exception, match="cannot contain more than"):
        check_glyph_limit(65536)
