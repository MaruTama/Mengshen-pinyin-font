# -*- coding: utf-8 -*-
"""CJK compatibility ideographs get pinyin glyphs in every style (issue #120).

U+FA0C and U+FA0D have the same readings as U+5140 and U+55C0. HanSerif maps
each pair to one glyph; Handwritten gives each code point its own glyph. Every
glyph a code point maps to must carry its readings, whichever way the template
shares glyphs.
"""

from __future__ import annotations

import pytest

from refactored.config import FontConfig, FontType, ProjectPaths
from refactored.data import CharacterDataManager, MappingDataManager
from refactored.data.mapping_data import JsonCmapDataSource
from refactored.generation.glyph_manager import (
    FontGlyphDict,
    HanziGlyphGenerator,
    PinyinMetrics,
)
from refactored.utils.pinyin_utils import simplification_pronunciation

TEMPLATE_MAIN = {
    FontType.HAN_SERIF: "template_main_han_serif.json",
    FontType.HANDWRITTEN: "template_main_handwritten.json",
}

# Written as chr(): editors and Unicode normalization fold U+FA0C/U+FA0D
# into U+5140/U+55C0.
COMPAT = {chr(0xFA0C): ["wù", "wū"], chr(0xFA0D): ["hù", "huò"]}
UNIFIED = {chr(0x5140): ["wù", "wū"], chr(0x55C0): ["hù", "huò"]}


class _PinyinGlyphs(dict):
    """Every pronunciation has a glyph that names it."""

    def __contains__(self, key: object) -> bool:
        return True

    def __missing__(self, key: str) -> dict:
        return {"references": [{"glyph": f"py:{key}"}]}


def _reading(glyphs: dict, name: str) -> str | None:
    """The pronunciation a glyph shows, following references like a renderer."""
    for ref in glyphs.get(name, {}).get("references", []):
        target = ref["glyph"]
        assert isinstance(target, str)
        if target.startswith("py:"):
            return target[3:]
        if target in glyphs:
            return _reading(glyphs, target)
    return None


@pytest.fixture(params=[FontType.HAN_SERIF, FontType.HANDWRITTEN], ids=lambda t: t.name)
def generated(request):
    font_type = request.param
    template = ProjectPaths().get_temp_json_path(TEMPLATE_MAIN[font_type])
    mapping = MappingDataManager(cmap_source=JsonCmapDataSource(template))
    generator = HanziGlyphGenerator(
        FontConfig.get_config(font_type),
        CharacterDataManager(),
        mapping,
        pinyin_generator=None,  # ty: ignore[invalid-argument-type]
    )
    generator.set_pronunciation_glyphs_for_hanzi(_PinyinGlyphs())

    chars = {**COMPAT, **UNIFIED}
    glyf: FontGlyphDict = {}
    for c in chars:
        cid = mapping.convert_hanzi_to_cid(c)
        assert cid is not None, c
        glyf[cid] = {"advanceWidth": 1000}
    metrics = PinyinMetrics(width=1000, height=1200, vertical_origin=1000)
    glyphs = generator.generate_multiple_pronunciation_glyphs(glyf, metrics)
    return mapping, glyphs


@pytest.mark.parametrize(
    "char", list(COMPAT) + list(UNIFIED), ids=lambda c: f"U+{ord(c):04X}"
)
def test_every_mapped_glyph_shows_its_readings(generated, char):
    mapping, glyphs = generated
    cid = mapping.convert_hanzi_to_cid(char)
    default, variant = {**COMPAT, **UNIFIED}[char]

    assert _reading(glyphs, cid) == simplification_pronunciation(default), (
        f"{cid} for U+{ord(char):04X} shows no {default}"
    )
    assert _reading(glyphs, f"{cid}.ss02") == simplification_pronunciation(variant)
    assert f"{cid}.ss00" in glyphs
