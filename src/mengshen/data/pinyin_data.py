"""Pinyin data management with clean architecture."""

from functools import cached_property
from types import MappingProxyType
from typing import Protocol

from ..config import ProjectPaths
from ..font_types import PinyinMappings
from ..phonics.reading_table import iter_reading_lines


class PinyinDataSource(Protocol):
    """Protocol for pinyin data sources."""

    def get_pinyin(self, hanzi: str) -> list[str] | None:
        """Get pinyin pronunciations for a character."""
        raise NotImplementedError

    def get_all_mappings(self) -> PinyinMappings:
        """Get all character to pinyin mappings."""
        raise NotImplementedError


class MergedMappingPinyinDataSource:
    """Pinyin data source using merged-mapping-table.txt."""

    def __init__(self, paths: ProjectPaths | None = None) -> None:
        self.paths = paths or ProjectPaths()

    @cached_property
    def _mappings(self) -> PinyinMappings:
        """The table, read on first use and shared read-only after that."""
        path = self.paths.get_output_path("merged-mapping-table.txt")
        return MappingProxyType(dict(iter_reading_lines(path)))

    def get_pinyin(self, hanzi: str) -> list[str] | None:
        return self._mappings.get(hanzi)

    def get_all_mappings(self) -> PinyinMappings:
        return self._mappings


class PinyinDataManager:
    """Manages pinyin data access with pluggable data sources."""

    def __init__(self, data_source: PinyinDataSource | None = None):
        """Initialize with optional data source."""
        self._data_source = data_source or MergedMappingPinyinDataSource()

    def get_pinyin(self, hanzi: str) -> list[str] | None:
        """Get pinyin pronunciations for a character."""
        return self._data_source.get_pinyin(hanzi)

    def get_all_mappings(self) -> PinyinMappings:
        """Get all character to pinyin mappings."""
        return self._data_source.get_all_mappings()
