"""Configuration management module."""

from . import font_name_tables
from .build_inputs import BuildInputs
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
    "BuildInputs",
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
