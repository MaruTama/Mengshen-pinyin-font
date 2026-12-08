"""The glyphs of a hanzi: without pinyin, and with each of its readings."""

import copy
from dataclasses import dataclass

from ..config import FontConstants, FontMetadata
from ..data import CharacterDataManager, MappingDataManager
from ..font_types import (
    GlyphData,
    GlyphInstruction,
)
from ..utils.logging_config import get_logger
from ..utils.pinyin_utils import simplification_pronunciation
from .pinyin_glyphs import (
    FontGlyphDict,
    PinyinGlyphDict,
    PinyinGlyphGenerator,
    PinyinMetrics,
)


@dataclass(frozen=True)
class GlyphReference:
    """Reference to another glyph in font composition."""

    glyph: str
    x: float = 0.0
    y: float = 0.0
    a: float = 1.0
    b: float = 0.0
    c: float = 0.0
    d: float = 1.0

    def to_dict(self) -> dict[str, str | int | float]:
        """Convert to dictionary for JSON serialization."""
        return {
            "glyph": self.glyph,
            "x": self.x,
            "y": self.y,
            "a": self.a,
            "b": self.b,
            "c": self.c,
            "d": self.d,
        }


class HanziGlyphGenerator:
    """Generates hanzi glyphs with pinyin annotations."""

    def __init__(
        self,
        font_config: FontMetadata,
        character_manager: CharacterDataManager,
        mapping_manager: MappingDataManager,
        pinyin_generator: PinyinGlyphGenerator,
    ):
        """Initialize with dependencies."""
        self.font_config = font_config
        self.character_manager = character_manager
        self.mapping_manager = mapping_manager
        self.pinyin_generator = pinyin_generator
        self.logger = get_logger("mengshen.glyph_manager")

        # External pronunciation glyphs (set externally)
        self._pronunciation_glyphs_for_hanzi: PinyinGlyphDict | None = None

    def set_pronunciation_glyphs_for_hanzi(
        self, pronunciation_glyphs: PinyinGlyphDict
    ) -> None:
        """Set pronunciation glyphs for hanzi generation."""
        self._pronunciation_glyphs_for_hanzi = pronunciation_glyphs

    def _get_hanzi_metrics(
        self, sample_cid: str, glyf_data: FontGlyphDict
    ) -> tuple[float, float]:
        """Get hanzi glyph metrics from sample character."""
        if sample_cid not in glyf_data:
            # Use default metrics if sample not found
            return 1000.0, 1000.0

        glyph = glyf_data[sample_cid]
        advance_width_raw = glyph.get("advanceWidth", 1000)
        advance_width = (
            float(advance_width_raw)
            if isinstance(advance_width_raw, (int, float))
            else 1000.0
        )

        # Ensure advanceHeight exists
        if "advanceHeight" not in glyph:
            glyph["advanceHeight"] = advance_width

        advance_height_raw = glyph.get("advanceHeight", 1000)
        advance_height = (
            float(advance_height_raw)
            if isinstance(advance_height_raw, (int, float))
            else 1000.0
        )
        return advance_width, advance_height

    def _create_hanzi_with_pinyin_glyph(
        self,
        cid: str,
        pronunciation: str,
        advance_width: float,
        pinyin_metrics: PinyinMetrics,
    ) -> GlyphData:
        """Create hanzi glyph with pinyin annotation."""
        simplified_pronunciation = simplification_pronunciation(pronunciation)

        # Use external pronunciation glyphs if available
        if self._pronunciation_glyphs_for_hanzi is not None:
            pronunciation_glyphs = self._pronunciation_glyphs_for_hanzi
        else:
            # Only use pinyin_generator
            try:
                pronunciation_glyphs = self.pinyin_generator.get_pronunciation_glyphs()
            except RuntimeError:
                # Fallback to empty if pronunciation glyphs not available
                pronunciation_glyphs = {}

        if simplified_pronunciation not in pronunciation_glyphs:
            raise ValueError(
                f"Pronunciation glyph not found: {simplified_pronunciation}"
            )

        # Get pinyin glyph data and copy references
        pinyin_glyph_data = pronunciation_glyphs[simplified_pronunciation]
        refs_raw = pinyin_glyph_data.get("references", [])
        references: list[GlyphInstruction] = (
            copy.deepcopy(refs_raw) if isinstance(refs_raw, list) else []
        )

        # Add hanzi reference (ss00 = hanzi without pinyin)
        hanzi_ref: dict[str, str | int | float] = {
            "glyph": f"{cid}.ss00",
            "x": 0,
            "y": 0,
            "a": 1,
            "b": 0,
            "c": 0,
            "d": 1,
        }
        references.append(hanzi_ref)

        return {
            "advanceWidth": advance_width,
            "advanceHeight": pinyin_metrics.height,
            "verticalOrigin": pinyin_metrics.vertical_origin,
            "references": references,
        }

    def _create_hanzi_with_normal_pinyin_glyph(
        self, cid: str, advance_width: float, pinyin_metrics: PinyinMetrics
    ) -> GlyphData:
        """Create hanzi glyph referencing normal pinyin variant."""
        hanzi_ref = GlyphReference(glyph=f"{cid}.ss01")

        return {
            "advanceWidth": advance_width,
            "advanceHeight": pinyin_metrics.height,
            "verticalOrigin": pinyin_metrics.vertical_origin,
            "references": [hanzi_ref.to_dict()],
        }

    @staticmethod
    def _create_hanzi_without_pinyin_glyph(
        original_glyph: GlyphData, advance_width: float
    ) -> GlyphData:
        """Copy the source hanzi glyph (ss00) at the width of its pinyin glyphs.

        Only the width differs, so the contours are shared with the source
        glyph, not copied: nothing writes to them before the font is saved.
        """
        glyph = dict(original_glyph)
        glyph["advanceWidth"] = advance_width
        return glyph

    def generate_single_pronunciation_glyphs(
        self, glyf_data: FontGlyphDict, pinyin_metrics: PinyinMetrics
    ) -> FontGlyphDict:
        """Generate glyphs for characters with single pronunciation."""
        generated_glyphs = {}

        # Get sample hanzi metrics
        sample_char = "一"  # Use "一" as reference
        sample_cid = self.mapping_manager.convert_hanzi_to_cid(sample_char)
        if sample_cid:
            advance_width, _ = self._get_hanzi_metrics(sample_cid, glyf_data)
        else:
            advance_width = 1000.0  # Default

        processed_count = 0
        skipped_no_glyph = 0
        skipped_no_cid = 0

        for char_info in self.character_manager.iter_single_pronunciation_characters():
            # CRITICAL: Only process characters that exist in the font's cmap table
            if not self.mapping_manager.has_glyph_for_character(char_info.character):
                skipped_no_glyph += 1
                continue

            cid = self.mapping_manager.convert_hanzi_to_cid(char_info.character)
            if not cid or cid not in glyf_data:
                skipped_no_cid += 1
                continue

            generated_glyphs[f"{cid}.ss00"] = self._create_hanzi_without_pinyin_glyph(
                glyf_data[cid], advance_width
            )

            # Create main glyph (hanzi with pinyin)
            pronunciation = char_info.pronunciations[FontConstants.NORMAL_PRONUNCIATION]
            hanzi_with_pinyin = self._create_hanzi_with_pinyin_glyph(
                cid, pronunciation, advance_width, pinyin_metrics
            )
            generated_glyphs[cid] = hanzi_with_pinyin
            processed_count += 1

        self.logger.debug("Single pronunciation - processed: %d", processed_count)
        return generated_glyphs

    def generate_multiple_pronunciation_glyphs(
        self, glyf_data: FontGlyphDict, pinyin_metrics: PinyinMetrics
    ) -> FontGlyphDict:
        """Generate glyphs for characters with multiple pronunciations."""
        generated_glyphs = {}

        # Get sample hanzi metrics
        sample_char = "一"
        sample_cid = self.mapping_manager.convert_hanzi_to_cid(sample_char)
        if sample_cid:
            advance_width, _ = self._get_hanzi_metrics(sample_cid, glyf_data)
        else:
            advance_width = 1000.0

        skipped_no_glyph = 0
        skipped_no_cid = 0

        for (
            char_info
        ) in self.character_manager.iter_multiple_pronunciation_characters():
            # CRITICAL: Only process characters that exist in the font's cmap table
            if not self.mapping_manager.has_glyph_for_character(char_info.character):
                skipped_no_glyph += 1
                continue

            cid = self.mapping_manager.convert_hanzi_to_cid(char_info.character)
            if not cid or cid not in glyf_data:
                skipped_no_cid += 1
                continue

            generated_glyphs[f"{cid}.ss00"] = self._create_hanzi_without_pinyin_glyph(
                glyf_data[cid], advance_width
            )

            # Create ss01 (hanzi with normal pinyin)
            normal_pronunciation = char_info.pronunciations[
                FontConstants.NORMAL_PRONUNCIATION
            ]
            ss01_glyph = self._create_hanzi_with_pinyin_glyph(
                cid, normal_pronunciation, advance_width, pinyin_metrics
            )
            generated_glyphs[f"{cid}.ss01"] = ss01_glyph

            # Create main glyph (references ss01)
            main_glyph = self._create_hanzi_with_normal_pinyin_glyph(
                cid, advance_width, pinyin_metrics
            )
            generated_glyphs[cid] = main_glyph

            # Create ss02+ (hanzi with variant pronunciations)
            for i in range(1, len(char_info.pronunciations)):
                variant_pronunciation = char_info.pronunciations[i]
                variant_glyph = self._create_hanzi_with_pinyin_glyph(
                    cid, variant_pronunciation, advance_width, pinyin_metrics
                )
                ss_index = FontConstants.SS_VARIATIONAL_PRONUNCIATION + i - 1
                generated_glyphs[f"{cid}.ss{ss_index:02d}"] = variant_glyph

        return generated_glyphs
