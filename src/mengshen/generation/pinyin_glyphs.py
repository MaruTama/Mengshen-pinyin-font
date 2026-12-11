"""The pinyin of each pronunciation, placed from letter glyphs."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import orjson

from ..config import FontMetadata
from ..font_types import GlyphData, GlyphInstruction
from ..utils.logging_config import get_logger
from ..utils.pinyin_utils import simplification_pronunciation, split_pinyin_letters

# verticalOrigin as a share of advanceHeight. Chosen by eye.
VERTICAL_ORIGIN_PER_HEIGHT = 0.88
# A pinyin letter glyph without advanceHeight is taken to be this many times
# as tall as it is wide.
HEIGHT_RATE_OF_MONOSPACE = 1.4

# The letter references of each pronunciation, by its simplified name (zho1ng)
PinyinLetters = dict[str, list[GlyphInstruction]]

logger = get_logger("mengshen.pinyin_glyphs")


@dataclass(frozen=True)
class PinyinMetrics:
    """The advance and vertical origin every hanzi glyph with pinyin has."""

    width: float
    height: float
    vertical_origin: float


def load_alphabet(path: Path) -> dict[str, GlyphData]:
    """The pinyin letter glyphs of an alphabet file, by glyph name.

    Keys of the file are pinyin letters (one grapheme, possibly several code
    points like m̄); the letter table gives their ASCII glyph-name part.
    """
    alphabet_data: dict[str, GlyphData] = orjson.loads(path.read_bytes())
    return {
        _letter_glyph_name(letter): glyph for letter, glyph in alphabet_data.items()
    }


def _letter_glyph_name(letter: str) -> str:
    """The glyph of a pinyin letter: py_alphabet_v3 for ǚ."""
    return f"py_alphabet_{simplification_pronunciation(letter)}"


def compose_pinyin(
    alphabet: Mapping[str, GlyphData],
    config: FontMetadata,
    hanzi_size: tuple[float, float],
    pronunciations: Iterable[str],
) -> tuple[PinyinLetters, PinyinMetrics]:
    """Place the letters of each pronunciation above a hanzi of `hanzi_size`.

    The canvases of `config` are given for its hanzi canvas; they are scaled
    to the advance of the hanzi glyphs of this font. A letter the alphabet
    lacks is left out of the pinyin, with one warning per letter.
    """
    hanzi_width, hanzi_height = hanzi_size
    width_scale = hanzi_width / float(config.hanzi_canvas.width)
    height_scale = hanzi_height / float(config.hanzi_canvas.height)
    canvas_width = config.pinyin_canvas.width * width_scale
    canvas_height = config.pinyin_canvas.height * height_scale
    base_line = config.pinyin_canvas.base_line * height_scale
    tracking = config.pinyin_canvas.tracking * width_scale
    advance_height = hanzi_height + canvas_height
    metrics = PinyinMetrics(
        width=hanzi_width,
        height=advance_height,
        vertical_origin=advance_height * VERTICAL_ORIGIN_PER_HEIGHT,
    )

    letter_width, letter_height = _letter_size(alphabet)
    scale = canvas_height / letter_height
    warned: set[str] = set()
    letters_of: PinyinLetters = {}
    for pronunciation in pronunciations:
        name = simplification_pronunciation(pronunciation)
        letters = split_pinyin_letters(pronunciation)
        positions = _positions_on_canvas(
            config,
            len(letters),
            letter_width * scale,
            canvas_width,
            tracking,
            hanzi_width,
        )
        letters_of[name] = [
            # a and d scale the letter, x and y move it
            # (docs/spec/FONT_SPEC.md, Componentization of the glyfs)
            {
                "glyph": letter_glyph,
                "x": x,
                "y": base_line,
                "a": _x_scale(config, scale, name),
                "b": 0,
                "c": 0,
                "d": round(scale, 3),
            }
            for letter_glyph, x in zip(
                _letter_glyphs(alphabet, letters, pronunciation, warned),
                positions,
                strict=True,
            )
            if letter_glyph
        ]
    return letters_of, metrics


def _letter_size(alphabet: Mapping[str, GlyphData]) -> tuple[float, float]:
    """The advance width and height of a letter glyph, measured on ǚ.

    ǚ is one of the tallest letters, and the scale that fits the pinyin on
    its canvas comes from its height. The letters are fixed-width, so any
    would do for the width.
    """
    glyph = alphabet["py_alphabet_v3"]
    width_raw = glyph.get("advanceWidth", 1000.0)
    width = float(width_raw) if isinstance(width_raw, (int, float)) else 1000.0
    height_raw = glyph.get("advanceHeight", width * HEIGHT_RATE_OF_MONOSPACE)
    height = float(height_raw) if isinstance(height_raw, (int, float)) else 1000.0
    return width, height


def _x_scale(config: FontMetadata, scale: float, glyph_name: str) -> float:
    """Narrow the letters of a long pronunciation in avoid-overlapping mode."""
    x_scale = round(scale, 3)
    if config.is_avoid_overlapping_mode and len(glyph_name) >= 5:
        x_scale -= config.x_scale_reduction_for_avoid_overlapping
    return x_scale


def _letter_glyphs(
    alphabet: Mapping[str, GlyphData],
    letters: Sequence[str],
    pronunciation: str,
    warned: set[str],
) -> list[str | None]:
    """The glyph name of each letter, None for a letter the alphabet lacks."""
    names: list[str | None] = []
    for letter in letters:
        name = _letter_glyph_name(letter)
        if name in alphabet:
            names.append(name)
            continue
        names.append(None)
        if name not in warned:
            warned.add(name)
            logger.warning(
                "No glyph %s for pinyin letter '%s' (e.g. in '%s'); "
                "the letter is left out of the pinyin",
                name,
                letter,
                pronunciation,
            )
    return names


def _positions_on_canvas(
    config: FontMetadata,
    count: int,
    letter_width: float,
    canvas_width: float,
    tracking: float,
    hanzi_width: float,
) -> list[float]:
    """Spread `count` letters evenly over the canvas, centred on the hanzi.

    The gap between two letters is at most the tracking.
    """
    if count == 0:
        return []

    # A long pronunciation may use the whole width of the hanzi
    if config.is_avoid_overlapping_mode and count >= 6:
        canvas_width = hanzi_width

    gaps = max(count - 1, 1)
    gap = min((canvas_width - letter_width * count) / gaps, tracking)
    arranged_width = count * letter_width + gaps * gap
    start_x = (hanzi_width - arranged_width) / 2
    return [
        round((start_x + letter_width * idx) + idx * gap, 2) for idx in range(count)
    ]
