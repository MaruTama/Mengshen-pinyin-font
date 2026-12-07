"""The glyf table of the built font: template glyphs plus the generated ones."""

from typing import Any

import pytest

from refactored.config import FontConstants
from refactored.tables.glyf_table import build_glyf_table, check_glyph_limit

OUTLINE = [[{"x": 0, "y": 0, "on": True}]]
HANZI: dict[str, Any] = {"advanceWidth": 1000, "contours": OUTLINE}
PINYIN_REFERENCE = {"glyph": "py_alphabet_a", "x": 0, "y": 900}


def build(
    generated: dict[str, Any],
    template: dict[str, Any] | None = None,
    main: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return build_glyf_table(
        main_glyf=main or {},
        template_glyf=template if template is not None else {"uni4E00": HANZI},
        generated=generated,
    )


def test_template_glyphs_are_kept():
    template = {"uni4E00": HANZI, "uni3042": {"advanceWidth": 900, "contours": OUTLINE}}

    assert build({}, template=template) == template


def test_a_glyph_only_the_main_template_lists_is_added():
    main = {"uni4E00": {"advanceWidth": 1}, ".notdef": {"advanceWidth": 500}}

    glyf = build({}, main=main)

    assert glyf[".notdef"] == {"advanceWidth": 500}
    assert glyf["uni4E00"] == HANZI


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
