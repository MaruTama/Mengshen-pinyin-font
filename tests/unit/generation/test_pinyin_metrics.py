"""The size every hanzi glyph with pinyin shares."""

import pytest


def test_the_pinyin_canvas_sits_on_top_of_the_hanzi(compose):
    _, metrics = compose({"nǐ"})

    assert metrics.width == 1000
    assert metrics.height == 1200
    assert metrics.vertical_origin == pytest.approx(1200 * 0.88)


def test_metrics_do_not_need_a_pronunciation(compose):
    """The size comes from the canvases, so a font with no reading has one too."""
    _, metrics = compose(set())

    assert metrics.height == 1200
