"""Glyph count limit of FontBuilder."""

import pytest

from refactored.config import FontConstants
from refactored.generation.font_builder import FontBuilder
from refactored.generation.glyph_manager import GlyphManager


def test_glyph_count_at_the_limit_is_accepted():
    FontBuilder._check_glyph_limit(FontConstants.MAX_GLYPHS)


def test_glyph_count_over_the_limit_is_rejected():
    with pytest.raises(Exception, match="cannot contain more than"):
        FontBuilder._check_glyph_limit(FontConstants.MAX_GLYPHS + 1)


def test_glyph_manager_does_not_validate_the_count():
    assert not hasattr(GlyphManager, "validate_glyph_count")


def test_a_font_holds_at_most_65535_glyphs():
    # maxp.numGlyphs is a uint16: 65,536 glyphs cannot be counted
    FontBuilder._check_glyph_limit(65535)
    with pytest.raises(Exception, match="cannot contain more than"):
        FontBuilder._check_glyph_limit(65536)
