"""The size every pinyin glyph shares, as the hanzi glyphs are built with it."""

import pytest

from mengshen.generation.pinyin_glyphs import PinyinMetrics


def _generate(generator, pronunciations):
    generator.generate_pronunciation_glyphs(
        hanzi_advance_width=1000,
        hanzi_advance_height=1000,
        pinyin_canvas_width=1000,
        pinyin_canvas_height=200,
        pinyin_canvas_base_line=800,
        all_pronunciations=pronunciations,
    )


def test_metrics_are_those_of_the_generated_glyphs(generator):
    _generate(generator, {"nǐ"})

    (glyph,) = generator.get_pronunciation_glyphs().values()
    assert generator.get_metrics() == PinyinMetrics(
        width=glyph["advanceWidth"],
        height=glyph["advanceHeight"],
        vertical_origin=glyph["verticalOrigin"],
    )
    assert generator.get_metrics().height == 1200


def test_metrics_do_not_need_a_pronunciation(generator):
    """The size comes from the canvases, so a font with no reading has one too."""
    _generate(generator, set())

    assert generator.get_metrics().height == 1200


def test_metrics_before_the_glyphs_are_generated_are_an_error(generator):
    with pytest.raises(RuntimeError, match="generate_pronunciation_glyphs"):
        generator.get_metrics()
