"""`FontUnderTest`: how the glyphs of a font are read."""

import struct

import pytest
from conftest import Project
from fontmaker import FontPlan
from fontTools.ttLib import TTFont
from yomilint.font import FontUnderTest


def glyph_of(font: FontUnderTest, char: str) -> str:
    """The glyph the font maps `char` to; the test fonts all have one."""
    name = font.glyph_for(char)
    assert name is not None
    return name


def test_reading_a_glyph_does_not_decode_the_outline_of_its_character(tmp_path):
    # Decoding every outline of a big font is most of the running time.
    font = FontUnderTest(Project(tmp_path).font)
    parts = font.parts(glyph_of(font, "手"))
    assert parts
    table = font.tt["glyf"]
    assert all(hasattr(table.glyphs[part.glyph], "data") for part in parts)


def test_looking_for_loops_does_not_decode_simple_outlines(tmp_path):
    font = FontUnderTest(Project(tmp_path).font)
    assert font.circular_glyphs() == []
    table = font.tt["glyf"]
    simple = [p.glyph for p in font.parts(glyph_of(font, "手"))]
    assert all(hasattr(table.glyphs[name], "data") for name in simple)


def cut_short(path, data: bytes) -> str:
    """Replaces the bytes of the first simple glyph 手 draws; returns it."""
    reader = FontUnderTest(path)
    name = reader.parts(glyph_of(reader, "手"))[0].glyph
    font = TTFont(str(path), recalcBBoxes=False)
    font["glyf"].glyphs[name].data = data
    font.save(str(path))
    return name


def test_a_glyph_cut_short_is_not_taken_for_an_empty_one(tmp_path):
    path = Project(tmp_path, plan=FontPlan()).font
    cut_short(path, b"\x00\x02\x00\x00")
    font = FontUnderTest(path)
    with pytest.raises(struct.error):
        font.parts(glyph_of(font, "手"))


def test_an_empty_glyph_draws_nothing(tmp_path):
    path = Project(tmp_path, plan=FontPlan()).font
    name = cut_short(path, b"")
    font = FontUnderTest(path)
    assert name not in [p.glyph for p in font.parts(glyph_of(font, "手"))]


def test_shaping_gives_each_glyph_its_advance_and_offsets(tmp_path):
    font = FontUnderTest(Project(tmp_path).font)
    placed = font.shape_placed("着手")
    assert [p.glyph for p in placed] == font.shape("着手")
    assert [p.x_advance for p in placed] == [1000, 1000]
    assert all(p.x_offset == 0 and p.y_offset == 0 for p in placed)


def test_a_glyph_outline_is_an_svg_path(tmp_path):
    font = FontUnderTest(Project(tmp_path).font)
    path = font.glyph_path(glyph_of(font, "手"))
    assert path
    assert path.startswith("M")
    assert path.endswith("Z")


def test_a_glyph_that_is_not_there_has_no_path(tmp_path):
    font = FontUnderTest(Project(tmp_path).font)
    assert font.glyph_path("nothing-like-this") is None


def test_drawing_one_glyph_does_not_decode_the_others(tmp_path):
    font = FontUnderTest(Project(tmp_path).font)
    font.glyph_path(glyph_of(font, "手"))
    table = font.tt["glyf"]
    other = font.glyph_for("一")
    assert hasattr(table.glyphs[other], "data")


def test_the_vertical_extent_is_the_font_bounding_box(tmp_path):
    font = FontUnderTest(Project(tmp_path).font)
    low, high = font.vertical_extent()
    assert low <= 0 < high


# ---- a shaper that cannot be trusted ----------------------------------------
# HarfBuzz 12.3.0 to 14.5.0 mix up glyph n and glyph n + 32768 in a cache, so
# a font with more glyphs than that shapes differently by what was shaped
# before. 12.2.0 and 14.6.0 do not.


@pytest.mark.parametrize(
    ("version", "glyphs", "reliable"),
    [
        ("12.1.0", 65000, True),
        ("12.2.0", 65000, True),
        ("12.3.0", 65000, False),
        ("14.2.1", 65000, False),
        ("14.5.0", 65000, False),
        ("14.6.0", 65000, True),
        ("15.0.0", 65000, True),
        ("14.2.1", 32768, True),
        ("14.2.1", 32769, False),
        ("not a version", 65000, True),
    ],
)
def test_which_shapers_are_reliable(version, glyphs, reliable):
    from yomilint.font import shaper_is_reliable

    assert shaper_is_reliable(version, glyphs) is reliable


def test_a_big_font_is_refused_with_an_unreliable_shaper(tmp_path, monkeypatch):
    from yomilint import font as module

    path = Project(tmp_path).font
    monkeypatch.setattr(module.hb, "version_string", lambda: "14.2.1")
    monkeypatch.setattr(module, "SHAPER_CACHE_GLYPHS", 1)
    with pytest.raises(module.UnreliableShaper, match=r"14\.2\.1"):
        FontUnderTest(path)


def test_an_unreliable_shaper_exits_two(tmp_path, monkeypatch, capsys):
    from yomilint import font as module
    from yomilint.cli import main

    built = Project(tmp_path)
    monkeypatch.setattr(module.hb, "version_string", lambda: "14.2.1")
    monkeypatch.setattr(module, "SHAPER_CACHE_GLYPHS", 1)
    assert main(["check", str(built.font), "--spec", str(built.spec)]) == 2
    assert "HarfBuzz 14.2.1" in capsys.readouterr().err
