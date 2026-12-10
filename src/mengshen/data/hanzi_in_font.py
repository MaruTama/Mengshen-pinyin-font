"""The hanzi a font gets pinyin for: in the reading data and in the base font."""

from collections.abc import Iterable
from dataclasses import dataclass

from ..variant_glyphs import variant_glyph_names
from .character_data import CharacterInfo
from .mapping_data import MappingDataManager


@dataclass(frozen=True)
class HanziGlyph:
    """A hanzi of the font: its glyph in the base font and its readings.

    The first reading is the default one. Two code points can share a glyph
    (U+5140 and U+FA0C in HanSerif); each is a HanziGlyph of its own.
    """

    cid: str
    character: str
    pronunciations: tuple[str, ...]

    def variant_names(self) -> list[str]:
        return variant_glyph_names(self.cid, len(self.pronunciations))


def hanzi_in_font(
    characters: Iterable[CharacterInfo], mapping: MappingDataManager
) -> tuple[HanziGlyph, ...]:
    """The characters with readings that the base font has a glyph for.

    Hanzi with one reading come first, then the others, each in the order of
    `characters`: the order the build has always made the glyphs and tables in.
    """
    found = [
        HanziGlyph(cid, info.character, tuple(info.pronunciations))
        for info in characters
        if info.pronunciations and (cid := mapping.convert_hanzi_to_cid(info.character))
    ]
    return tuple(sorted(found, key=lambda hanzi: len(hanzi.pronunciations) > 1))
