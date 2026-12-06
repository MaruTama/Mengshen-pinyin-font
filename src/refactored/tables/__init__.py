"""OpenType table processing module."""

from .cmap_manager import CmapTableManager
from .gsub_table_generator import GSUBTableGenerator

__all__ = [
    "CmapTableManager",
    "GSUBTableGenerator",
]
