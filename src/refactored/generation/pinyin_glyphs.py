"""The glyphs of the pinyin syllables, composed from letter glyphs."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import orjson

from ..config import FontMetadata, FontType
from ..font_types import (
    GlyphData,
)
from ..utils.logging_config import get_logger
from ..utils.pinyin_utils import simplification_pronunciation, split_pinyin_letters

# Font data types using font_types.py definitions
FontGlyphDict = dict[str, GlyphData]
PinyinGlyphDict = dict[str, GlyphData]


# verticalOrigin as a share of advanceHeight. Chosen by eye.
VERTICAL_ORIGIN_PER_HEIGHT = 0.88
# A pinyin letter glyph without advanceHeight is taken to be this many times
# as tall as it is wide.
HEIGHT_RATE_OF_MONOSPACE = 1.4


@dataclass(frozen=True)
class PinyinMetrics:
    """Metrics for pinyin glyphs."""

    width: float
    height: float
    vertical_origin: float


class PinyinGlyphGenerator:
    """Generates pinyin-related glyphs."""

    def __init__(self, font_type: FontType, font_config: FontMetadata):
        """Initialize with font configuration."""
        self.font_type = font_type
        self.font_config = font_config
        self._pinyin_alphabets: FontGlyphDict | None = None
        self.logger = get_logger("mengshen.glyph_manager")
        self._pronunciation_glyphs: PinyinGlyphDict | None = None
        self._warned_missing_letters: set[str] = set()

    def set_alphabet_glyphs(self, alphabet_glyphs: FontGlyphDict) -> None:
        """Inject alphabet glyphs directly (keys are py_alphabet_* names).

        Alternative to load_alphabet_glyphs() for in-memory callers such as
        the webapp preview, which only needs the placement math.
        """
        self._pinyin_alphabets = dict(alphabet_glyphs)
        self._pronunciation_glyphs = {}

    def load_alphabet_glyphs(self, alphabet_path: Path) -> None:
        """Load pinyin alphabet glyphs from template."""
        with open(alphabet_path, "rb") as f:
            alphabet_data = orjson.loads(f.read())

        # Convert alphabet glyphs to py_alphabet_{} naming convention
        self._pinyin_alphabets = {}

        # Keys are pinyin letters (one grapheme, possibly multi-code-point
        # like m̄); the letter table gives their ASCII glyph-name part
        for char, glyph_data in alphabet_data.items():
            alphabet_glyph_name = f"py_alphabet_{simplification_pronunciation(char)}"
            self._pinyin_alphabets[alphabet_glyph_name] = glyph_data

        # Initialize empty pronunciation glyphs dictionary
        # These will be generated on-demand
        self._pronunciation_glyphs = {}

    def generate_pronunciation_glyphs(
        self,
        hanzi_advance_width: float,
        hanzi_advance_height: float,
        pinyin_canvas_width: float,
        pinyin_canvas_height: float,
        pinyin_canvas_base_line: float,
        all_pronunciations: set[str],
    ) -> None:
        """Compose one glyph per pronunciation from the letter glyphs.

        The canvas sizes are given for the hanzi canvas of the font config;
        they are scaled to the advance of the hanzi glyphs of this font.
        """
        if self._pinyin_alphabets is None:
            raise ValueError("Alphabet glyphs not loaded")

        width_scale = hanzi_advance_width / float(self.font_config.hanzi_canvas.width)
        height_scale = hanzi_advance_height / float(
            self.font_config.hanzi_canvas.height
        )
        canvas_width = pinyin_canvas_width * width_scale
        canvas_height = pinyin_canvas_height * height_scale
        base_line = pinyin_canvas_base_line * height_scale
        tracking = self.font_config.pinyin_canvas.tracking * width_scale
        advance_height = hanzi_advance_height + canvas_height

        letter_width, letter_height = self._letter_size()
        scale = canvas_height / letter_height

        glyphs = self.get_pronunciation_glyphs()
        for pronunciation in all_pronunciations:
            name = simplification_pronunciation(pronunciation)
            letters = split_pinyin_letters(pronunciation)
            positions = self._get_pinyin_position_on_canvas(
                letters,
                letter_width * scale,
                canvas_width,
                tracking,
                hanzi_advance_width,
            )
            references = [
                # a and d scale the letter, x and y move it
                # (docs/spec/FONT_SPEC.md, Componentization of the glyfs)
                {
                    "glyph": letter_glyph,
                    "x": x,
                    "y": base_line,
                    "a": self._x_scale(scale, name),
                    "b": 0,
                    "c": 0,
                    "d": round(scale, 3),
                }
                for letter_glyph, x in zip(
                    self._letter_glyphs(letters, pronunciation), positions, strict=True
                )
                if letter_glyph
            ]
            glyphs[name] = {
                "advanceWidth": hanzi_advance_width,
                "advanceHeight": advance_height,
                "verticalOrigin": advance_height * VERTICAL_ORIGIN_PER_HEIGHT,
                "references": references,
            }

    def _letter_size(self) -> tuple[float, float]:
        """The advance width and height of a letter glyph, measured on ǚ.

        ǚ is one of the tallest letters, and the scale that fits the pinyin on
        its canvas comes from its height. The letters are fixed-width, so any
        would do for the width.
        """
        glyph = self.get_pinyin_alphabets()["py_alphabet_v3"]
        width_raw = glyph.get("advanceWidth", 1000.0)
        width = float(width_raw) if isinstance(width_raw, (int, float)) else 1000.0
        height_raw = glyph.get("advanceHeight", width * HEIGHT_RATE_OF_MONOSPACE)
        height = float(height_raw) if isinstance(height_raw, (int, float)) else 1000.0
        return width, height

    def _x_scale(self, scale: float, glyph_name: str) -> float:
        """Narrow the letters of a long pronunciation in avoid-overlapping mode."""
        x_scale = round(scale, 3)
        if self.font_config.is_avoid_overlapping_mode and len(glyph_name) >= 5:
            x_scale -= self.font_config.x_scale_reduction_for_avoid_overlapping
        return x_scale

    def _letter_glyphs(
        self, letters: Sequence[str], pronunciation: str
    ) -> list[str | None]:
        """The glyph name of each letter, None for a letter the font lacks.

        Such a letter is left out of the pinyin, with one warning per letter.
        """
        alphabets = self.get_pinyin_alphabets()
        names: list[str | None] = []
        for letter in letters:
            name = f"py_alphabet_{simplification_pronunciation(letter)}"
            if name in alphabets:
                names.append(name)
                continue
            names.append(None)
            if name not in self._warned_missing_letters:
                self._warned_missing_letters.add(name)
                self.logger.warning(
                    "No glyph %s for pinyin letter '%s' (e.g. in '%s'); "
                    "the letter is left out of the pinyin",
                    name,
                    letter,
                    pronunciation,
                )
        return names

    def _get_pinyin_position_on_canvas(
        self,
        pronunciation: Sequence[str],
        pinyin_width: float,
        canvas_width: float,
        canvas_tracking: float,
        target_advance_width_of_hanzi: float,
    ) -> list[float]:
        """Spread the letters evenly over the canvas, centred on the hanzi.

        The gap between two letters is at most the tracking.
        """
        count = len(pronunciation)
        if count == 0:
            return []

        # A long pronunciation may use the whole width of the hanzi
        if self.font_config.is_avoid_overlapping_mode and count >= 6:
            canvas_width = target_advance_width_of_hanzi

        gaps = max(count - 1, 1)
        gap = min((canvas_width - pinyin_width * count) / gaps, canvas_tracking)
        arranged_width = count * pinyin_width + gaps * gap
        start_x = (target_advance_width_of_hanzi - arranged_width) / 2
        return [
            round((start_x + pinyin_width * idx) + idx * gap, 2) for idx in range(count)
        ]

    def get_pinyin_alphabets(self) -> FontGlyphDict:
        """Get pinyin alphabet glyphs."""
        if self._pinyin_alphabets is None:
            raise RuntimeError(
                "Pinyin alphabets not loaded. Call load_alphabet_glyphs first."
            )
        return self._pinyin_alphabets

    def get_pronunciation_glyphs(self) -> PinyinGlyphDict:
        """Get pronunciation glyphs."""
        if self._pronunciation_glyphs is None:
            return {}
        return self._pronunciation_glyphs

    def get_glyph_names(self) -> set[str]:
        """Get all pinyin glyph names."""
        names: set[str] = set()
        if self._pinyin_alphabets:
            names.update(self._pinyin_alphabets.keys())
        if self._pronunciation_glyphs:
            names.update(self._pronunciation_glyphs.keys())
        return names

    def get_metrics(self) -> PinyinMetrics:
        """Get pinyin glyph metrics."""
        if self._pronunciation_glyphs is None:
            # Return default metrics if not loaded
            return PinyinMetrics(width=1000.0, height=1000.0, vertical_origin=880.0)

        # Use a sample pronunciation to get metrics
        sample_glyph = next(iter(self._pronunciation_glyphs.values()))

        width_raw = sample_glyph.get("advanceWidth", 0)
        height_raw = sample_glyph.get("advanceHeight", 0)
        origin_raw = sample_glyph.get("verticalOrigin", 0)

        return PinyinMetrics(
            width=float(width_raw) if isinstance(width_raw, (int, float)) else 0.0,
            height=float(height_raw) if isinstance(height_raw, (int, float)) else 0.0,
            vertical_origin=(
                float(origin_raw) if isinstance(origin_raw, (int, float)) else 0.0
            ),
        )
