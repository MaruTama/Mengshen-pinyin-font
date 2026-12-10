"""The glyphs of a hanzi: without pinyin, and with each of its readings."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from ..config import FontMetadata
from ..data import HanziGlyph, MappingDataManager
from ..font_types import (
    GlyphData,
    GlyphInstruction,
)
from ..utils.logging_config import get_logger
from ..utils.pinyin_utils import simplification_pronunciation
from ..variant_glyphs import DEFAULT_READING, no_pinyin_glyph, reading_glyph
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
        mapping_manager: MappingDataManager,
        pinyin_generator: PinyinGlyphGenerator,
    ):
        """Initialize with dependencies."""
        self.font_config = font_config
        self.mapping_manager = mapping_manager
        self.pinyin_generator = pinyin_generator
        self.logger = get_logger("mengshen.glyph_manager")

        self._pronunciation_glyphs_for_hanzi: PinyinGlyphDict | None = None

    def set_pronunciation_glyphs_for_hanzi(
        self, pronunciation_glyphs: PinyinGlyphDict
    ) -> None:
        """Set pronunciation glyphs for hanzi generation."""
        self._pronunciation_glyphs_for_hanzi = pronunciation_glyphs

    def _get_hanzi_metrics(
        self, sample_cid: str, glyf_data: Mapping[str, GlyphData]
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

        if self._pronunciation_glyphs_for_hanzi is not None:
            pronunciation_glyphs = self._pronunciation_glyphs_for_hanzi
        else:
            pronunciation_glyphs = self.pinyin_generator.get_pronunciation_glyphs()

        if simplified_pronunciation not in pronunciation_glyphs:
            raise ValueError(
                f"Pronunciation glyph not found: {simplified_pronunciation}"
            )

        pinyin_glyph_data = pronunciation_glyphs[simplified_pronunciation]
        refs_raw = pinyin_glyph_data.get("references", [])
        # The letters are shared with the pinyin glyph; no build step changes them.
        letters: list[GlyphInstruction] = refs_raw if isinstance(refs_raw, list) else []

        hanzi_ref: dict[str, str | int | float] = {
            "glyph": no_pinyin_glyph(cid),
            "x": 0,
            "y": 0,
            "a": 1,
            "b": 0,
            "c": 0,
            "d": 1,
        }
        references = [*letters, hanzi_ref]

        return {
            "advanceWidth": advance_width,
            "advanceHeight": pinyin_metrics.height,
            "verticalOrigin": pinyin_metrics.vertical_origin,
            "references": references,
        }

    def _create_hanzi_with_normal_pinyin_glyph(
        self, cid: str, advance_width: float, pinyin_metrics: PinyinMetrics
    ) -> GlyphData:
        """Create hanzi glyph referencing its default reading variant."""
        hanzi_ref = GlyphReference(glyph=reading_glyph(cid, DEFAULT_READING))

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

    def generate_hanzi_glyphs(
        self,
        hanzi: Iterable[HanziGlyph],
        glyf_data: Mapping[str, GlyphData],
        pinyin_metrics: PinyinMetrics,
    ) -> FontGlyphDict:
        """The glyph of each hanzi and its variants (mengshen.variant_glyphs).

        A hanzi with one reading: its glyph shows the reading. A hanzi with
        several: each reading has a variant, and its glyph refers to the
        variant of the default reading.
        """
        sample_cid = self.mapping_manager.convert_hanzi_to_cid("一")
        if sample_cid:
            advance_width, _ = self._get_hanzi_metrics(sample_cid, glyf_data)
        else:
            advance_width = 1000.0

        generated_glyphs: FontGlyphDict = {}
        for hanzi_glyph in hanzi:
            cid = hanzi_glyph.cid
            if cid not in glyf_data:
                continue

            generated_glyphs[no_pinyin_glyph(cid)] = (
                self._create_hanzi_without_pinyin_glyph(glyf_data[cid], advance_width)
            )
            with_pinyin = [
                self._create_hanzi_with_pinyin_glyph(
                    cid, pronunciation, advance_width, pinyin_metrics
                )
                for pronunciation in hanzi_glyph.pronunciations
            ]
            if len(with_pinyin) == 1:
                generated_glyphs[cid] = with_pinyin[DEFAULT_READING]
                continue
            for reading, variant in enumerate(with_pinyin):
                generated_glyphs[reading_glyph(cid, reading)] = variant
            generated_glyphs[cid] = self._create_hanzi_with_normal_pinyin_glyph(
                cid, advance_width, pinyin_metrics
            )

        self.logger.debug("Hanzi glyphs generated: %d", len(generated_glyphs))
        return generated_glyphs
