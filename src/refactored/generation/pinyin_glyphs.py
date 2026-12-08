"""The glyphs of the pinyin syllables, composed from letter glyphs."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import cast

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


# レガシーコードコメント:
# > advanceHeight に対する advanceHeight の割合 (適当に決めてるから調整)
VERTICAL_ORIGIN_PER_HEIGHT = 0.88
# レガシーコードコメント:
# > ピンインの advanceHeight が無いときは決め打ちで advanceWidth の 1.4 倍にする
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
        """Generate pronunciation glyphs from alphabet glyphs."""
        # Font scaling calculations (using config values for compatibility)
        expected_hanzi_canvas_width = float(self.font_config.hanzi_canvas.width)
        expected_hanzi_canvas_height = float(self.font_config.hanzi_canvas.height)

        hanzi_canvas_width_scale = hanzi_advance_width / expected_hanzi_canvas_width
        hanzi_canvas_height_scale = hanzi_advance_height / expected_hanzi_canvas_height

        # Calculate target pinyin canvas dimensions
        target_pinyin_canvas_width = pinyin_canvas_width * hanzi_canvas_width_scale
        target_pinyin_canvas_height = pinyin_canvas_height * hanzi_canvas_height_scale
        target_pinyin_canvas_base_line = (
            pinyin_canvas_base_line * hanzi_canvas_height_scale
        )

        # Constants
        target_advance_height = hanzi_advance_height + target_pinyin_canvas_height
        target_vertical_origin = target_advance_height * VERTICAL_ORIGIN_PER_HEIGHT

        # Get alphabet glyph height for scaling
        if self._pinyin_alphabets is None:
            raise ValueError("Alphabet glyphs not loaded")

        # レガシーコードコメント:
        # > ピンインがキャンバスに収まる scale を求める.
        # > 等幅フォントであれば大きさは同じなのでどんな文字でも同じだと思うが、一応最も背の高い文字を指定する (多分 ǘ ǚ ǜ)
        # Add the special v3 glyph used for height calculations (using highest character)
        py_alphabet_v3_glyf = self._pinyin_alphabets["py_alphabet_v3"]
        advance_width_raw = py_alphabet_v3_glyf.get("advanceWidth", 1000.0)
        advance_width = (
            float(advance_width_raw)
            if isinstance(advance_width_raw, (int, float))
            else 1000.0
        )
        advance_height_raw = py_alphabet_v3_glyf.get(
            "advanceHeight", advance_width * HEIGHT_RATE_OF_MONOSPACE
        )
        advance_height = (
            float(advance_height_raw)
            if isinstance(advance_height_raw, (int, float))
            else 1000.0
        )

        # pinyin scale calculation
        pinyin_scale = target_pinyin_canvas_height / advance_height

        # Generate pronunciation glyphs
        for pronunciation in all_pronunciations:
            simplified_pronunciation = simplification_pronunciation(pronunciation)

            # Calculate character positions and references
            references = []

            # Character spacing calculation (per letter, not per code point)
            letters = split_pinyin_letters(pronunciation)
            char_count = len(letters)
            if char_count > 0:
                # Get pinyin character width
                if self._pinyin_alphabets is None:
                    raise ValueError("Alphabet glyphs not loaded")
                width_raw = self._pinyin_alphabets["py_alphabet_v3"]["advanceWidth"]
                width_value = (
                    float(width_raw) if isinstance(width_raw, (int, float)) else 1000.0
                )
                pinyin_width = width_value * pinyin_scale

                # レガシーコードコメント:
                # > ピンイン表示部(target_pinyin_canvas_width)に収まるように等間隔に配置する
                width_positions = self._get_pinyin_position_on_canvas(
                    letters,
                    pinyin_width,
                    target_pinyin_canvas_width,
                    self.font_config.pinyin_canvas.tracking * hanzi_canvas_width_scale,
                    hanzi_advance_width,
                )

                for i, char in enumerate(letters):
                    # Map each character individually
                    simplified_char = simplification_pronunciation(char)
                    alphabet_glyph_name = f"py_alphabet_{simplified_char}"

                    if alphabet_glyph_name in self._pinyin_alphabets:
                        # Calculate scaling
                        x_scale = round(pinyin_scale, 3)

                        # Apply overlapping avoidance if needed
                        if (
                            hasattr(self.font_config, "is_avoid_overlapping_mode")
                            and self.font_config.is_avoid_overlapping_mode
                            and len(simplified_pronunciation) >= 5
                        ):
                            x_scale -= getattr(
                                self.font_config,
                                "x_scale_reduction_for_avoid_overlapping",
                                0.1,
                            )

                        y_scale = round(pinyin_scale, 3)

                        # レガシーコードコメント:
                        # > a-d ってなんだ？
                        # > > The transformation entries determine the values of an affine transformation applied to
                        # > the component prior to its being incorporated into the parent glyph.
                        # >
                        # > Given the component matrix [a b c d e f], the transformation applied to the component is:
                        # > [The 'glyf' table](https://developer.apple.com/fonts/TrueType-Reference-Manual/RM06/Chap6glyf.html)
                        # > [FontConfigの​matrix​フォント​プロパティを​利用して​字体を​変化させる​方法](http://ie.pcgw.pgw.jp/2015/10/17/fontconfig-matrix.html)

                        # Create reference
                        reference = {
                            "glyph": alphabet_glyph_name,
                            "x": width_positions[i],
                            "y": target_pinyin_canvas_base_line,
                            "a": x_scale,
                            "b": 0,
                            "c": 0,
                            "d": y_scale,
                        }
                        references.append(reference)
                    elif alphabet_glyph_name not in self._warned_missing_letters:
                        # The letter would silently vanish from the pinyin
                        self._warned_missing_letters.add(alphabet_glyph_name)
                        self.logger.warning(
                            "No glyph %s for pinyin letter '%s' (e.g. in '%s'); "
                            "the letter is left out of the pinyin",
                            alphabet_glyph_name,
                            char,
                            pronunciation,
                        )

            # Create pronunciation glyph
            pronunciation_glyph: GlyphData = {
                "advanceWidth": hanzi_advance_width,
                "advanceHeight": target_advance_height,
                "verticalOrigin": target_vertical_origin,
                "references": cast(list[dict[str, str | int | float]], references),
            }

            if self._pronunciation_glyphs is not None:
                self._pronunciation_glyphs[simplified_pronunciation] = (
                    pronunciation_glyph
                )

    def _get_pinyin_position_on_canvas(
        self,
        pronunciation: Sequence[str],
        pinyin_width: float,
        canvas_width: float,
        canvas_tracking: float,
        target_advance_width_of_hanzi: float,
    ) -> list[float]:
        """Calculate pinyin character positions on canvas"""
        is_avoid_overlapping_mode = getattr(
            self.font_config, "is_avoid_overlapping_mode", False
        )

        # If 6+ characters, use full hanzi width to avoid overlapping
        if is_avoid_overlapping_mode and len(pronunciation) >= 6:
            canvas_width = target_advance_width_of_hanzi

        # Calculate blank spaces: 1 for single char, len(pronunciation)-1 for multiple
        blank_num = 1 if len(pronunciation) == 1 else len(pronunciation) - 1

        # Calculate blank width with tracking limit
        tmp = (canvas_width - pinyin_width * len(pronunciation)) / blank_num
        blank_width = tmp if tmp < canvas_tracking else canvas_tracking

        # Calculate total arranged pinyin width
        arranged_pinyin_width = (len(pronunciation) * pinyin_width) + (
            blank_num * blank_width
        )

        # Center alignment - calculate start position
        start_x = (target_advance_width_of_hanzi - arranged_pinyin_width) / 2

        # Calculate each character position
        positions = []
        for idx in range(len(pronunciation)):
            position = round(((start_x + pinyin_width * idx) + idx * blank_width), 2)
            positions.append(position)

        return positions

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
