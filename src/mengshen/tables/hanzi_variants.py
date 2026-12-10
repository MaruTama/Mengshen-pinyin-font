"""The selectors that pick the variant glyphs of a hanzi, and the glyph order.

mengshen.variant_glyphs names the variants.
"""

from collections.abc import Iterable

from ..config import FontConstants
from ..data import HanziGlyph


def build_cmap_uvs(hanzi: Iterable[HanziGlyph]) -> dict[str, str]:
    """cmap_uvs entries: variation selector `IVS_BASE + n` picks variant `ssNN`."""
    return {
        f"{ord(glyph.character)} {FontConstants.IVS_BASE + index}": name
        for glyph in hanzi
        for index, name in enumerate(glyph.variant_names())
    }


def build_glyph_order(
    template_order: Iterable[str],
    hanzi: Iterable[HanziGlyph],
    pinyin_glyph_names: Iterable[str],
) -> list[str]:
    """Every glyph name of the built font, sorted."""
    names = {*template_order, *pinyin_glyph_names}
    for glyph in hanzi:
        names.update(glyph.variant_names())
    return sorted(names)
