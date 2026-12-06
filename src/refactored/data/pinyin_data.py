"""Pinyin data management with clean architecture."""

from functools import lru_cache
from typing import Protocol

from ..config import FontConstants, ProjectPaths
from ..font_types import PinyinMappings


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

    def __init__(self, paths: ProjectPaths | None = None):
        """Initialize with project paths."""
        self.paths = paths or ProjectPaths()
        self._data: PinyinMappings | None = None

    def _load_data(self) -> None:
        """Load pinyin mapping data from merged-mapping-table.txt."""
        if self._data is not None:
            return

        merged_file = self.paths.get_output_path("merged-mapping-table.txt")

        if not merged_file.exists():
            raise FileNotFoundError(f"Merged mapping table not found: {merged_file}")

        self._data = {}

        with open(merged_file, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue

                # Parse format: U+4E2D: zhōng,zhòng  # 中
                parts = line.split(":")
                if len(parts) < 2:
                    continue

                str_unicode = parts[0].strip()
                int_unicode = int(str_unicode[2:], 16)
                hanzi = chr(int_unicode)

                # Extract pinyin part (before comment if any)
                pinyin_part = parts[1].split("#")[0].strip()
                if pinyin_part:
                    pinyins = [p.strip() for p in pinyin_part.split(",") if p.strip()]
                    if pinyins:
                        self._data[hanzi] = pinyins

    def get_pinyin(self, hanzi: str) -> list[str] | None:
        """Get pinyin pronunciations for a character."""
        self._load_data()
        if self._data is None:
            return None
        return self._data.get(hanzi)

    def get_all_mappings(self) -> PinyinMappings:
        """Get all character to pinyin mappings."""
        self._load_data()
        if self._data is None:
            return {}
        return self._data.copy()


class PinyinDataManager:
    """Manages pinyin data access with pluggable data sources."""

    def __init__(self, data_source: PinyinDataSource | None = None):
        """Initialize with optional data source."""
        self._data_source = data_source or MergedMappingPinyinDataSource()

    @lru_cache(maxsize=FontConstants.LRU_CACHE_SIZE_LARGE)  # noqa: B019 (the object lives for the whole build)
    def get_pinyin(self, hanzi: str) -> list[str] | None:
        """Get pinyin pronunciations for a character (cached)."""
        return self._data_source.get_pinyin(hanzi)

    def get_all_mappings(self) -> PinyinMappings:
        """Get all character to pinyin mappings."""
        return self._data_source.get_all_mappings()
