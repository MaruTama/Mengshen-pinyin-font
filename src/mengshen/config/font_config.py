"""Font configuration management with type safety."""

from dataclasses import dataclass
from enum import Enum


class FontType(Enum):
    """Font type enumeration for type safety."""

    HAN_SERIF = "han_serif"
    HANDWRITTEN = "handwritten"
    # A Font Studio project's own fonts: it passes its FontMetadata and name
    # table, since there is no built-in style for it
    CUSTOM = "custom"


@dataclass(frozen=True)
class PinyinCanvas:
    """Pinyin canvas configuration."""

    width: float
    height: float
    base_line: float
    tracking: float


@dataclass(frozen=True)
class HanziCanvas:
    """Hanzi canvas configuration."""

    width: float
    height: float


@dataclass(frozen=True)
class FontMetadata:
    """Font metadata configuration."""

    pinyin_canvas: PinyinCanvas
    hanzi_canvas: HanziCanvas
    is_avoid_overlapping_mode: bool
    x_scale_reduction_for_avoid_overlapping: float


class FontConstants:
    """Constants used throughout the font generation process."""

    # Pronunciation indices
    NORMAL_PRONUNCIATION = 0

    # Stylistic set indices
    SS_NORMAL_PRONUNCIATION = 1
    SS_VARIATIONAL_PRONUNCIATION = 2

    # Unicode IVS (Ideographic Variant Selector)
    IVS_BASE = 0xE01E0  # 917984

    # Font limits
    # maxp.numGlyphs is a uint16
    MAX_GLYPHS = 65535

    # Performance settings
    LRU_CACHE_SIZE_LARGE = 1024
