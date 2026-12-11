"""A hanzi glyph with pinyin is its pinyin glyph's references plus the bare hanzi."""

from typing import override

import pytest

from mengshen.config import FontType, ProjectPaths, style_of
from mengshen.data import CharacterDataManager, MappingDataManager, hanzi_in_font
from mengshen.font_types import GlyphData
from mengshen.generation.hanzi_glyphs import HanziGlyphGenerator
from mengshen.generation.pinyin_glyphs import PinyinMetrics

LETTERS = [
    {"glyph": "py_alphabet_h", "x": 100, "y": 900, "a": 1, "b": 0, "c": 0, "d": 1},
    {"glyph": "py_alphabet_a3", "x": 300, "y": 900, "a": 1, "b": 0, "c": 0, "d": 1},
    {"glyph": "py_alphabet_o", "x": 500, "y": 900, "a": 1, "b": 0, "c": 0, "d": 1},
]


class _PinyinGlyphs(dict):
    """Every pronunciation is drawn with the same three letters."""

    def __missing__(self, key: str) -> dict:
        self[key] = {"references": [dict(ref) for ref in LETTERS]}
        return self[key]

    @override
    def __contains__(self, key: object) -> bool:
        return True


@pytest.fixture
def pinyin_glyphs():
    return _PinyinGlyphs()


@pytest.fixture
def generate(pinyin_glyphs):
    template = ProjectPaths().get_temp_json_path("template_main_handwritten.json")
    mapping = MappingDataManager.from_template(template)
    generator = HanziGlyphGenerator(
        style_of(FontType.HANDWRITTEN).metadata,
        mapping,
        pinyin_generator=None,  # ty: ignore[invalid-argument-type]
    )
    generator.set_pronunciation_glyphs_for_hanzi(pinyin_glyphs)
    cid = mapping.convert_hanzi_to_cid("好")
    one = mapping.convert_hanzi_to_cid("一")
    assert cid
    assert one
    glyf: dict[str, GlyphData] = {
        one: {"advanceWidth": 1000},
        cid: {"advanceWidth": 1000, "contours": []},
    }
    metrics = PinyinMetrics(width=1000, height=1200, vertical_origin=1000)
    hanzi = hanzi_in_font(CharacterDataManager().iter_all_characters(), mapping)
    return cid, generator.generate_hanzi_glyphs(hanzi, glyf, metrics)


def test_references_are_the_letters_then_the_bare_hanzi(generate):
    cid, glyphs = generate
    bare = {"glyph": f"{cid}.ss00", "x": 0, "y": 0, "a": 1, "b": 0, "c": 0, "d": 1}

    for name in (f"{cid}.ss01", f"{cid}.ss02"):
        assert glyphs[name]["references"] == [*LETTERS, bare]


def test_the_pinyin_glyphs_are_left_unchanged(generate, pinyin_glyphs):
    _, glyphs = generate

    assert glyphs
    assert pinyin_glyphs
    for glyph in pinyin_glyphs.values():
        assert glyph["references"] == LETTERS
