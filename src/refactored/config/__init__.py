"""Configuration management module."""

from __future__ import annotations

from . import font_name_tables
from .font_config import (
    FontConfig,
    FontConstants,
    FontMetadata,
    FontType,
    HanziCanvas,
    PinyinCanvas,
)
from .font_name_tables import (
    FONT_REVISION,
    HAN_SERIF,
    HANDWRITTEN,
    VERSION,
    FontNameEntry,
)
from .paths import ProjectPaths

__all__ = [
    "FONT_REVISION",
    "HANDWRITTEN",
    "HAN_SERIF",
    "VERSION",
    "FontConfig",
    "FontConstants",
    "FontMetadata",
    "FontNameEntry",
    "FontType",
    "HanziCanvas",
    "PinyinCanvas",
    "ProjectPaths",
    "font_name_tables",
]
