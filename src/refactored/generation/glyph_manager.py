"""Runs the glyph generators and collects what they make."""

from pathlib import Path

from ..config import FontConstants, FontMetadata, FontType
from ..data import CharacterDataManager, MappingDataManager
from ..utils.logging_config import get_logger
from .hanzi_glyphs import HanziGlyphGenerator
from .pinyin_glyphs import (
    FontGlyphDict,
    PinyinGlyphDict,
    PinyinGlyphGenerator,
    PinyinMetrics,
)


class GlyphManager:
    """Manages glyph generation and integration."""

    def __init__(
        self,
        font_type: FontType,
        font_config: FontMetadata,
        character_manager: CharacterDataManager,
        mapping_manager: MappingDataManager,
    ):
        """Initialize glyph manager."""
        self.font_type = font_type
        self.font_config = font_config
        self.character_manager = character_manager
        self.mapping_manager = mapping_manager

        self.pinyin_generator = PinyinGlyphGenerator(font_type, font_config)
        self.hanzi_generator = HanziGlyphGenerator(
            font_config, character_manager, mapping_manager, self.pinyin_generator
        )
        self.logger = get_logger("mengshen.glyph_manager")

        self._all_glyphs: FontGlyphDict = {}
        self._pronunciation_glyphs: PinyinGlyphDict = {}
        self._alphabet_glyphs: FontGlyphDict = {}
        self._font_data: FontGlyphDict | None = None
        self._glyf_data: FontGlyphDict | None = None

    def initialize(
        self,
        font_data: FontGlyphDict,
        glyf_data: FontGlyphDict,
        alphabet_pinyin_path: Path,
    ) -> None:
        """Initialize with font data and templates."""
        # Use refactored pinyin generator
        self.pinyin_generator.load_alphabet_glyphs(alphabet_pinyin_path)

        # Reset instance variables (already initialized in __init__)
        self._pronunciation_glyphs = {}
        self._alphabet_glyphs = {}

        self._font_data = font_data
        self._glyf_data = glyf_data

    def generate_pinyin_glyphs(self) -> None:
        """Generate all pinyin-related glyphs."""
        all_pronunciations = set()

        # Collect pronunciations from single-pronunciation characters (only existing in font)
        for char_info in self.character_manager.iter_single_pronunciation_characters():
            if self.mapping_manager.has_glyph_for_character(char_info.character):
                pronunciation = char_info.pronunciations[0]  # Single pronunciation
                all_pronunciations.add(pronunciation)

        # Collect pronunciations from multiple-pronunciation characters (only existing in font)
        for (
            char_info
        ) in self.character_manager.iter_multiple_pronunciation_characters():
            if self.mapping_manager.has_glyph_for_character(char_info.character):
                for pronunciation in char_info.pronunciations:
                    all_pronunciations.add(pronunciation)

        self.logger.debug("Found %d unique pronunciations", len(all_pronunciations))

        # Get hanzi metrics for pronunciation glyph generation
        # レガシーコードコメント:
        # > マージ先のフォントの漢字サイズを返す
        # > なんでもいいが、とりあえず漢字の「一」でサイズを取得する
        sample_char = "一"  # Use "一" as reference
        sample_cid = self.mapping_manager.convert_hanzi_to_cid(sample_char)
        if sample_cid and self._glyf_data and sample_cid in self._glyf_data:
            glyph = self._glyf_data[sample_cid]
            width_raw = glyph.get("advanceWidth", 1000.0)
            hanzi_advance_width = (
                float(width_raw) if isinstance(width_raw, (int, float)) else 1000.0
            )
            height_raw = glyph.get("advanceHeight", hanzi_advance_width)
            hanzi_advance_height = (
                float(height_raw)
                if isinstance(height_raw, (int, float))
                else hanzi_advance_width
            )
        else:
            hanzi_advance_width = 1000.0
            hanzi_advance_height = 1000.0

        self.logger.debug(
            "Hanzi metrics - width: %f, height: %f",
            hanzi_advance_width,
            hanzi_advance_height,
        )

        # Generate pronunciation glyphs with proper parameters
        self.pinyin_generator.generate_pronunciation_glyphs(
            hanzi_advance_width=hanzi_advance_width,
            hanzi_advance_height=hanzi_advance_height,
            pinyin_canvas_width=self.font_config.pinyin_canvas.width,
            pinyin_canvas_height=self.font_config.pinyin_canvas.height,
            pinyin_canvas_base_line=self.font_config.pinyin_canvas.base_line,
            all_pronunciations=all_pronunciations,
        )

        # Add all generated glyphs to the collection
        pinyin_alphabets = self.pinyin_generator.get_pinyin_alphabets()
        pronunciation_glyphs = self.pinyin_generator.get_pronunciation_glyphs()

        self.logger.debug(
            "Generated %d alphabet glyphs and %d pronunciation glyphs",
            len(pinyin_alphabets),
            len(pronunciation_glyphs),
        )

        self._all_glyphs.update(pinyin_alphabets)
        # Store pronunciation glyphs separately for hanzi generator
        self._pronunciation_glyphs = pronunciation_glyphs

    def generate_hanzi_glyphs(self) -> None:
        """Generate all hanzi glyphs with pinyin."""
        if self._glyf_data is None:
            raise ValueError("Glyf data not loaded")
        if self._font_data is None:
            raise ValueError("Font data not loaded")

        # Set the pronunciation glyphs in the hanzi generator
        self.hanzi_generator.set_pronunciation_glyphs_for_hanzi(
            self._pronunciation_glyphs
        )

        # Get correct pinyin metrics
        pinyin_metrics = self.get_pinyin_metrics()

        single_glyphs = self.hanzi_generator.generate_single_pronunciation_glyphs(
            self._glyf_data, pinyin_metrics
        )
        multiple_glyphs = self.hanzi_generator.generate_multiple_pronunciation_glyphs(
            self._glyf_data, pinyin_metrics
        )

        self._all_glyphs.update(single_glyphs)
        self._all_glyphs.update(multiple_glyphs)

        # Validate glyph count (temporarily disabled for debugging)
        font_glyf_table = self._font_data.get(FontConstants.GLYF_TABLE, {})
        font_glyf_table_dict = (
            font_glyf_table if isinstance(font_glyf_table, dict) else {}
        )
        total_glyphs = len(font_glyf_table_dict) + len(self._all_glyphs)
        self.logger.debug("Base glyphs: %d", len(font_glyf_table_dict))
        self.logger.debug("Generated glyphs: %d", len(self._all_glyphs))
        self.logger.debug("Total glyphs: %d", total_glyphs)

        # Note: Glyph count validation is performed in check_glyph_limit after the glyf table is built

    def get_all_glyphs(self) -> FontGlyphDict:
        """Get all generated glyphs."""
        return self._all_glyphs.copy()

    def get_pinyin_glyph_names(self) -> set[str]:
        """Get names of pinyin glyphs."""
        return self.pinyin_generator.get_glyph_names()

    def get_pinyin_metrics(self) -> PinyinMetrics:
        """Get pinyin glyph metrics."""
        # Try to get metrics from generated pronunciation glyphs first
        if hasattr(self, "_pronunciation_glyphs") and self._pronunciation_glyphs:
            try:
                # Use a sample pronunciation to get metrics
                sample_pronunciation = next(iter(self._pronunciation_glyphs.keys()))
                sample_glyph = self._pronunciation_glyphs[sample_pronunciation]
                width_raw = sample_glyph["advanceWidth"]
                height_raw = sample_glyph["advanceHeight"]
                origin_raw = sample_glyph["verticalOrigin"]

                advance_width = (
                    float(width_raw) if isinstance(width_raw, (int, float)) else 1000.0
                )
                advance_height = (
                    float(height_raw)
                    if isinstance(height_raw, (int, float))
                    else 1000.0
                )
                vertical_origin = (
                    float(origin_raw) if isinstance(origin_raw, (int, float)) else 880.0
                )

                self.logger.debug(
                    "Pinyin metrics from %s - width: %f, height: %f, vertical_origin: %f",
                    sample_pronunciation,
                    advance_width,
                    advance_height,
                    vertical_origin,
                )
                return PinyinMetrics(
                    width=advance_width,
                    height=advance_height,
                    vertical_origin=vertical_origin,
                )

            except (OSError, ValueError, RuntimeError, KeyError, TypeError) as e:
                self.logger.warning(
                    "Could not get pinyin metrics from pronunciation glyphs: %s", e
                )

        # Fallback to pinyin generator metrics
        fallback = self.pinyin_generator.get_metrics()
        self.logger.debug(
            "Fallback pinyin metrics - width: %f, height: %f, vertical_origin: %f",
            fallback.width,
            fallback.height,
            fallback.vertical_origin,
        )
        return fallback
