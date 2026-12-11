"""The glyphs of a hanzi: without pinyin, and with each of its readings."""

from collections.abc import Iterable, Mapping

from ..data import HanziGlyph
from ..font_types import GlyphData, GlyphInstruction
from ..utils.pinyin_utils import simplification_pronunciation
from ..variant_glyphs import DEFAULT_READING, no_pinyin_glyph, reading_glyph
from .pinyin_glyphs import PinyinLetters, PinyinMetrics

# The size of a hanzi when the base font has no glyph to measure
DEFAULT_HANZI_SIZE = 1000.0


def hanzi_metrics(glyph: GlyphData | None) -> tuple[float, float]:
    """The advance width and height of a hanzi glyph of the base font.

    A glyph without advanceHeight (a font with no vertical metrics) is as
    tall as it is wide.
    """
    if glyph is None:
        return DEFAULT_HANZI_SIZE, DEFAULT_HANZI_SIZE
    width_raw = glyph.get("advanceWidth", DEFAULT_HANZI_SIZE)
    width = (
        float(width_raw) if isinstance(width_raw, (int, float)) else DEFAULT_HANZI_SIZE
    )
    height_raw = glyph.get("advanceHeight", width)
    height = float(height_raw) if isinstance(height_raw, (int, float)) else width
    return width, height


def hanzi_glyphs(
    hanzi: Iterable[HanziGlyph],
    template: Mapping[str, GlyphData],
    pinyin: PinyinLetters,
    metrics: PinyinMetrics,
) -> dict[str, GlyphData]:
    """The glyph of each hanzi and its variants (mengshen.variant_glyphs).

    A hanzi with one reading: its glyph shows the reading. A hanzi with
    several: each reading has a variant, and its glyph refers to the
    variant of the default reading. A hanzi the template has no glyph for
    gets none.
    """
    glyphs: dict[str, GlyphData] = {}
    for glyph in hanzi:
        cid = glyph.cid
        if cid not in template:
            continue
        glyphs[no_pinyin_glyph(cid)] = _without_pinyin(template[cid], metrics.width)
        with_pinyin = [
            _with_pinyin(cid, pinyin, pronunciation, metrics)
            for pronunciation in glyph.pronunciations
        ]
        if len(with_pinyin) == 1:
            glyphs[cid] = with_pinyin[DEFAULT_READING]
            continue
        for reading, variant in enumerate(with_pinyin):
            glyphs[reading_glyph(cid, reading)] = variant
        glyphs[cid] = _composite(
            [_in_place(reading_glyph(cid, DEFAULT_READING))], metrics
        )
    return glyphs


def _without_pinyin(source: GlyphData, advance_width: float) -> GlyphData:
    """The source hanzi glyph (ss00) at the width of its pinyin glyphs.

    Only the width differs, so the contours are shared with the source
    glyph, not copied: nothing writes to them before the font is saved.
    """
    return {**source, "advanceWidth": advance_width}


def _with_pinyin(
    cid: str, pinyin: PinyinLetters, pronunciation: str, metrics: PinyinMetrics
) -> GlyphData:
    """The letters of a pronunciation over the hanzi without pinyin."""
    name = simplification_pronunciation(pronunciation)
    if name not in pinyin:
        raise ValueError(f"Pronunciation glyph not found: {name}")
    # The letters are shared with `pinyin`; no build step changes them.
    return _composite([*pinyin[name], _in_place(no_pinyin_glyph(cid))], metrics)


def _in_place(glyph: str) -> GlyphInstruction:
    """A reference to `glyph`, neither moved nor scaled."""
    return {"glyph": glyph, "x": 0, "y": 0, "a": 1, "b": 0, "c": 0, "d": 1}


def _composite(references: list[GlyphInstruction], metrics: PinyinMetrics) -> GlyphData:
    return {
        "advanceWidth": metrics.width,
        "advanceHeight": metrics.height,
        "verticalOrigin": metrics.vertical_origin,
        "references": references,
    }
