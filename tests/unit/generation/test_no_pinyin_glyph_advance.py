"""The glyph without pinyin is as wide as the glyph with pinyin (issue #127).

Selecting "no pinyin" with U+E01E0 swaps a character's glyph for its `.ss00`
glyph. The text after it must not move, so both glyphs need the same advance
width even when the source font drew the character 999 units wide.
"""

from typing import override

import pytest

from refactored.config import FontConfig, FontType, ProjectPaths
from refactored.data import CharacterDataManager, MappingDataManager
from refactored.data.mapping_data import JsonCmapDataSource
from refactored.generation.glyph_manager import HanziGlyphGenerator, PinyinMetrics

SOURCE_WIDTH = 999
FONT_WIDTH = 1000


class _PinyinGlyphs(dict):
    """Every pronunciation has a glyph."""

    @override
    def __contains__(self, key: object) -> bool:
        return True

    def __missing__(self, key: str) -> dict:
        return {"references": []}


@pytest.fixture(scope="module")
def generator_and_mapping():
    template = ProjectPaths().get_temp_json_path("template_main_handwritten.json")
    mapping = MappingDataManager(cmap_source=JsonCmapDataSource(template))
    generator = HanziGlyphGenerator(
        FontConfig.get_config(FontType.HANDWRITTEN),
        CharacterDataManager(),
        mapping,
        pinyin_generator=None,  # ty: ignore[invalid-argument-type]
    )
    generator.set_pronunciation_glyphs_for_hanzi(_PinyinGlyphs())
    return generator, mapping


def _generate(generator, mapping, char: str, method: str) -> tuple[str, dict]:
    cid = mapping.convert_hanzi_to_cid(char)
    glyf = {
        mapping.convert_hanzi_to_cid("一"): {"advanceWidth": FONT_WIDTH},
        cid: {"advanceWidth": SOURCE_WIDTH, "contours": []},
    }
    metrics = PinyinMetrics(width=1000, height=1200, vertical_origin=1000)
    return cid, getattr(generator, method)(glyf, metrics)


@pytest.mark.parametrize(
    ("char", "method"),
    [
        ("佧", "generate_single_pronunciation_glyphs"),
        ("好", "generate_multiple_pronunciation_glyphs"),
    ],
    ids=["one-reading", "several-readings"],
)
def test_no_pinyin_glyph_is_as_wide_as_the_default(generator_and_mapping, char, method):
    generator, mapping = generator_and_mapping
    cid, glyphs = _generate(generator, mapping, char, method)

    assert glyphs[cid]["advanceWidth"] == FONT_WIDTH
    assert glyphs[f"{cid}.ss00"]["advanceWidth"] == glyphs[cid]["advanceWidth"]


def test_source_glyph_is_left_unchanged(generator_and_mapping):
    generator, mapping = generator_and_mapping
    cid = mapping.convert_hanzi_to_cid("佧")
    source = {"advanceWidth": SOURCE_WIDTH, "contours": []}
    glyf = {
        mapping.convert_hanzi_to_cid("一"): {"advanceWidth": FONT_WIDTH},
        cid: source,
    }
    metrics = PinyinMetrics(width=1000, height=1200, vertical_origin=1000)

    generator.generate_single_pronunciation_glyphs(glyf, metrics)

    assert source["advanceWidth"] == SOURCE_WIDTH


def test_no_pinyin_glyph_keeps_everything_but_the_width(generator_and_mapping):
    generator, mapping = generator_and_mapping
    cid = mapping.convert_hanzi_to_cid("佧")
    contours = [[{"x": 10, "y": 20, "on": True}, {"x": 30, "y": 40, "on": False}]]
    source = {
        "advanceWidth": SOURCE_WIDTH,
        "advanceHeight": 1000,
        "verticalOrigin": 880,
        "contours": contours,
    }
    glyf = {
        mapping.convert_hanzi_to_cid("一"): {"advanceWidth": FONT_WIDTH},
        cid: source,
    }
    metrics = PinyinMetrics(width=1000, height=1200, vertical_origin=1000)

    glyphs = generator.generate_single_pronunciation_glyphs(glyf, metrics)

    assert glyphs[f"{cid}.ss00"] == {**source, "advanceWidth": FONT_WIDTH}
    assert source["advanceWidth"] == SOURCE_WIDTH
