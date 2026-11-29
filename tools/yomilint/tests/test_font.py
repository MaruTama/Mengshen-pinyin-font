"""`FontUnderTest`: how the glyphs of a font are read."""

import struct

import pytest
from conftest import Project
from fontmaker import FontPlan
from fontTools.ttLib import TTFont
from yomilint.font import FontUnderTest


def test_reading_a_glyph_does_not_decode_the_outline_of_its_character(tmp_path):
    # Decoding every outline of a big font is most of the running time.
    font = FontUnderTest(Project(tmp_path).font)
    parts = font.parts(font.glyph_for("手"))
    assert parts
    table = font.tt["glyf"]
    assert all(hasattr(table.glyphs[part.glyph], "data") for part in parts)


def test_looking_for_loops_does_not_decode_simple_outlines(tmp_path):
    font = FontUnderTest(Project(tmp_path).font)
    assert font.circular_glyphs() == []
    table = font.tt["glyf"]
    simple = [p.glyph for p in font.parts(font.glyph_for("手"))]
    assert all(hasattr(table.glyphs[name], "data") for name in simple)


def cut_short(path, data: bytes) -> str:
    """Replaces the bytes of the first simple glyph 手 draws; returns it."""
    reader = FontUnderTest(path)
    name = reader.parts(reader.glyph_for("手"))[0].glyph
    font = TTFont(str(path), recalcBBoxes=False)
    font["glyf"].glyphs[name].data = data
    font.save(str(path))
    return name


def test_a_glyph_cut_short_is_not_taken_for_an_empty_one(tmp_path):
    path = Project(tmp_path, plan=FontPlan()).font
    cut_short(path, b"\x00\x02\x00\x00")
    font = FontUnderTest(path)
    with pytest.raises(struct.error):
        font.parts(font.glyph_for("手"))


def test_an_empty_glyph_draws_nothing(tmp_path):
    path = Project(tmp_path, plan=FontPlan()).font
    name = cut_short(path, b"")
    font = FontUnderTest(path)
    assert name not in [p.glyph for p in font.parts(font.glyph_for("手"))]
