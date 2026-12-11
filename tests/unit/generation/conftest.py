"""Pinyin of three letters on a 1000-unit hanzi, for the tests of this folder."""

from collections.abc import Callable, Iterable
from types import SimpleNamespace
from typing import cast

import pytest

from mengshen.config import FontMetadata
from mengshen.font_types import GlyphData
from mengshen.generation.pinyin_glyphs import (
    PinyinLetters,
    PinyinMetrics,
    compose_pinyin,
)

ALPHABET: dict[str, GlyphData] = {
    "py_alphabet_n": {"advanceWidth": 500},
    "py_alphabet_i3": {"advanceWidth": 500},
    "py_alphabet_v3": {"advanceWidth": 500, "advanceHeight": 700},
}


def _font_config(avoid_overlapping: bool = False) -> FontMetadata:
    # Duck-typed stand-in: only the fields compose_pinyin reads.
    stand_in = SimpleNamespace(
        hanzi_canvas=SimpleNamespace(width=1000, height=1000),
        pinyin_canvas=SimpleNamespace(
            width=1000, height=200, base_line=800, tracking=0
        ),
        is_avoid_overlapping_mode=avoid_overlapping,
        x_scale_reduction_for_avoid_overlapping=0.1,
    )
    return cast(FontMetadata, stand_in)


Compose = Callable[[Iterable[str]], tuple[PinyinLetters, PinyinMetrics]]


@pytest.fixture
def compose() -> Compose:
    def run(pronunciations: Iterable[str]) -> tuple[PinyinLetters, PinyinMetrics]:
        return compose_pinyin(ALPHABET, _font_config(), (1000, 1000), pronunciations)

    return run
