"""The head, hhea, OS/2 and name tables of the built font."""

from collections.abc import MutableMapping
from datetime import UTC, datetime
from typing import Any, cast

from ..config import FONT_REVISION, HAN_SERIF, HANDWRITTEN, FontType
from ..font_types import NameTable

# A font counts time in seconds from this moment, not from 1970.
FONT_EPOCH = datetime(1904, 1, 1, tzinfo=UTC)

PRESET_NAME_TABLES = {
    FontType.HAN_SERIF: HAN_SERIF,
    FontType.HANDWRITTEN: HANDWRITTEN,
}


def font_timestamp(moment: datetime) -> int:
    """`moment` as a font stores it in head.created and head.modified."""
    return round((moment - FONT_EPOCH).total_seconds())


def stamp_head(head: MutableMapping[str, Any], built_at: datetime) -> None:
    """Write the font revision and the build time into the head table."""
    head["fontRevision"] = FONT_REVISION
    head["created"] = head["modified"] = font_timestamp(built_at)


def name_table_for(font_type: FontType, given: NameTable | None) -> NameTable:
    """The given name table, or the preset of a built-in style."""
    if given is not None:
        return given
    if font_type not in PRESET_NAME_TABLES:
        raise ValueError(f"Unsupported font type: {font_type}")
    return cast(NameTable, PRESET_NAME_TABLES[font_type])


def raise_ascent_for_pinyin(
    font_data: MutableMapping[str, Any], height_with_pinyin: float
) -> None:
    """Make room above the hanzi for the pinyin.

    head.yMax (the box around every outline) and hhea.ascender only grow.
    OS/2.usWinAscent is set to the height even when it was larger. A value the
    template lacks is left out.
    """
    _raise(font_data.get("head"), "yMax", height_with_pinyin)
    _raise(font_data.get("hhea"), "ascender", height_with_pinyin)

    os2 = font_data.get("OS_2")
    if isinstance(os2, dict) and "usWinAscent" in os2:
        os2["usWinAscent"] = height_with_pinyin


def _raise(table: object, key: str, minimum: float) -> None:
    if not isinstance(table, dict):
        return
    current = table.get(key)
    if isinstance(current, (int, float)) and minimum > current:
        table[key] = minimum
