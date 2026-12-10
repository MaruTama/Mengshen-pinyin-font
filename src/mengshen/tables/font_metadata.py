"""The head, hhea, OS/2 and name tables of the built font."""

from datetime import UTC, datetime

from ..config import FONT_REVISION, FontType, style_of
from ..font_types import FontJson, HeadTable, NameTable

# A font counts time in seconds from this moment, not from 1970.
FONT_EPOCH = datetime(1904, 1, 1, tzinfo=UTC)


def font_timestamp(moment: datetime) -> int:
    """`moment` as a font stores it in head.created and head.modified."""
    return round((moment - FONT_EPOCH).total_seconds())


def stamp_head(head: HeadTable, built_at: datetime) -> None:
    """Write the font revision and the build time into the head table."""
    head["fontRevision"] = FONT_REVISION
    head["created"] = head["modified"] = font_timestamp(built_at)


def name_table_for(font_type: FontType, given: NameTable | None) -> NameTable:
    """The given name table, or the preset of a built-in style."""
    if given is not None:
        return given
    return style_of(font_type).name_table


def raise_ascent_for_pinyin(font_data: FontJson, height_with_pinyin: float) -> None:
    """Make room above the hanzi for the pinyin.

    head.yMax (the box around every outline) and hhea.ascender only grow.
    OS/2.usWinAscent is set to the height even when it was larger. A value the
    template lacks is left out.
    """
    head = font_data.get("head", {})
    if "yMax" in head and height_with_pinyin > head["yMax"]:
        head["yMax"] = height_with_pinyin
    hhea = font_data.get("hhea", {})
    if "ascender" in hhea and height_with_pinyin > hhea["ascender"]:
        hhea["ascender"] = height_with_pinyin
    os2 = font_data.get("OS_2", {})
    if "usWinAscent" in os2:
        os2["usWinAscent"] = height_with_pinyin
