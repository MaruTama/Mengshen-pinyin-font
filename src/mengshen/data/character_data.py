"""Character data management."""

from collections.abc import Iterator
from dataclasses import dataclass
from functools import lru_cache

from .pinyin_data import PinyinDataManager


@dataclass(frozen=True)
class CharacterInfo:
    """Information about a Chinese character."""

    character: str
    pronunciations: list[str]


class CharacterDataManager:
    """Manages character data and provides classification services."""

    def __init__(self, pinyin_manager: PinyinDataManager | None = None):
        """Initialize with optional pinyin data manager."""
        self._pinyin_manager = pinyin_manager or PinyinDataManager()

    def iter_all_characters(self) -> Iterator[CharacterInfo]:
        """Memory-efficient iterator over all characters."""
        mappings = self._pinyin_manager.get_all_mappings()
        for character, pronunciations in mappings.items():
            yield CharacterInfo(character=character, pronunciations=pronunciations)

    def iter_single_pronunciation_characters(self) -> Iterator[CharacterInfo]:
        """Iterate over characters with single pronunciation."""
        return (c for c in self.iter_all_characters() if len(c.pronunciations) == 1)

    def iter_multiple_pronunciation_characters(self) -> Iterator[CharacterInfo]:
        """Iterate over characters with multiple pronunciations."""
        return (c for c in self.iter_all_characters() if len(c.pronunciations) > 1)

    @lru_cache(maxsize=1)  # noqa: B019 (the object lives for the whole build)
    def get_single_pronunciation_characters(self) -> list[CharacterInfo]:
        """Get all characters with single pronunciation (cached)."""
        return list(self.iter_single_pronunciation_characters())
