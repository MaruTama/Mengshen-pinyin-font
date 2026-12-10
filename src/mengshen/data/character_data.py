"""Character data management."""

from collections.abc import Iterator
from dataclasses import dataclass

from .pinyin_data import PinyinDataManager


@dataclass(frozen=True)
class CharacterInfo:
    """Information about a Chinese character."""

    character: str
    pronunciations: list[str]


class CharacterDataManager:
    """Iterates the characters of the reading data with their readings."""

    def __init__(self, pinyin_manager: PinyinDataManager | None = None):
        """Initialize with optional pinyin data manager."""
        self._pinyin_manager = pinyin_manager or PinyinDataManager()

    def iter_all_characters(self) -> Iterator[CharacterInfo]:
        """Memory-efficient iterator over all characters."""
        mappings = self._pinyin_manager.get_all_mappings()
        for character, pronunciations in mappings.items():
            yield CharacterInfo(character=character, pronunciations=pronunciations)
