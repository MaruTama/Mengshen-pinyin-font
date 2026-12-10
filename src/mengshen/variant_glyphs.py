"""How the variant glyphs of a hanzi are named.

A hanzi glyph `X` shows the default reading, the first of the hanzi's
readings. Its variants are:

- `X.ss00`: the hanzi without pinyin.
- `X.ss01`: the default reading again. A variation selector picks it, so the
  GSUB phrase rules do not replace it.
- `X.ss02` and up: the other readings, in the order of the reading data, so
  `X.ssNN` shows reading NN - 1.

A hanzi with one reading has only `X.ss00`. GSUB (rclt, aalt), cmap_uvs, the
phrase tables (which name the variants of the character itself, `着.ss03`)
and Font Studio all use these names.
"""

import re
from typing import Final

# The position of the default reading in a hanzi's readings
DEFAULT_READING: Final = 0

# Two digits: ss00 without pinyin, ss01 to ss99 for readings 0 to 98
_LAST_READING: Final = 98
_VARIANT: Final = re.compile(r"(.+)\.ss(\d{2})")


def no_pinyin_glyph(base: str) -> str:
    """The glyph of hanzi `base` without pinyin."""
    return f"{base}.ss00"


def reading_glyph(base: str, reading: int) -> str:
    """The glyph of hanzi `base` that shows its reading at position `reading`."""
    if not 0 <= reading <= _LAST_READING:
        raise ValueError(f"No variant glyph name for reading {reading} of {base}")
    return f"{base}.ss{reading + 1:02d}"


def variant_glyph_names(base: str, reading_count: int) -> list[str]:
    """Every variant glyph of hanzi `base`, in variation selector order."""
    if reading_count == 0:
        return []
    if reading_count == 1:
        return [no_pinyin_glyph(base)]
    return [
        no_pinyin_glyph(base),
        *(reading_glyph(base, reading) for reading in range(reading_count)),
    ]


def split_variant_glyph(name: str) -> tuple[str, int | None] | None:
    """(hanzi glyph, reading position) of a variant; None for any other glyph.

    The reading position is None for the glyph without pinyin.
    """
    match = _VARIANT.fullmatch(name)
    if match is None:
        return None
    base: str = match[1]
    number = int(match[2])
    return base, number - 1 if number else None
