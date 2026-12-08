"""The variant glyphs of a hanzi, the selectors that pick them, and the glyph order.

A hanzi glyph `X` shows the default reading. Its variants are:

- `X.ss00`: the hanzi without pinyin.
- `X.ss01`: the default reading again. A variation selector picks it, so the
  GSUB phrase rules do not replace it.
- `X.ss02` and up: the other readings, in the order of the reading data.

A hanzi with one reading has only `X.ss00`.
"""

from collections.abc import Iterable, Iterator

from ..config import FontConstants
from ..data import MappingDataManager
from ..data.character_data import CharacterInfo


def variant_glyph_names(cid: str, pronunciations: list[str]) -> list[str]:
    """Names of the variant glyphs of the hanzi glyph `cid`."""
    if not pronunciations:
        return []
    count = 1 if len(pronunciations) == 1 else len(pronunciations) + 1
    return [f"{cid}.ss{index:02d}" for index in range(count)]


def _variants_in_font(
    characters: Iterable[CharacterInfo], mapping: MappingDataManager
) -> Iterator[tuple[str, list[str]]]:
    """(character, variant glyph names) for each character the font has."""
    for info in characters:
        cid = mapping.convert_hanzi_to_cid(info.character)
        if cid:
            yield info.character, variant_glyph_names(cid, info.pronunciations)


def build_cmap_uvs(
    characters: Iterable[CharacterInfo], mapping: MappingDataManager
) -> dict[str, str]:
    """cmap_uvs entries: variation selector `IVS_BASE + n` picks variant `ssNN`."""
    return {
        f"{ord(character)} {FontConstants.IVS_BASE + index}": name
        for character, names in _variants_in_font(characters, mapping)
        for index, name in enumerate(names)
    }


def build_glyph_order(
    template_order: Iterable[str],
    characters: Iterable[CharacterInfo],
    mapping: MappingDataManager,
    pinyin_glyph_names: Iterable[str],
) -> list[str]:
    """Every glyph name of the built font, sorted."""
    names = {*template_order, *pinyin_glyph_names}
    for _, variants in _variants_in_font(characters, mapping):
        names.update(variants)
    return sorted(names)
