"""A pinyin glyph generator with three letters, for the tests of this folder."""

from types import SimpleNamespace
from typing import cast

import orjson
import pytest

from mengshen.config import FontMetadata, FontType
from mengshen.generation.pinyin_glyphs import PinyinGlyphGenerator


def _font_config(avoid_overlapping: bool = False) -> FontMetadata:
    # Duck-typed stand-in: only the fields PinyinGlyphGenerator reads.
    stand_in = SimpleNamespace(
        hanzi_canvas=SimpleNamespace(width=1000, height=1000),
        pinyin_canvas=SimpleNamespace(tracking=0),
        is_avoid_overlapping_mode=avoid_overlapping,
        x_scale_reduction_for_avoid_overlapping=0.1,
    )
    return cast(FontMetadata, stand_in)


@pytest.fixture
def generator(tmp_path):
    alphabet = {
        "n": {"advanceWidth": 500},
        "ǐ": {"advanceWidth": 500},
        "ǚ": {"advanceWidth": 500, "advanceHeight": 700},
    }
    path = tmp_path / "alphabet.json"
    path.write_bytes(orjson.dumps(alphabet))
    gen = PinyinGlyphGenerator(FontType.HAN_SERIF, _font_config())
    gen.load_alphabet_glyphs(path)
    return gen
