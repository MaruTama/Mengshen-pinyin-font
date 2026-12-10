"""The head, hhea, OS/2 and name tables of the built font."""

from datetime import UTC, datetime
from typing import Any

import pytest

from mengshen.config import FONT_REVISION, HANDWRITTEN, SERIF, FontType
from mengshen.font_types import FontJson, HeadTable
from mengshen.tables.font_metadata import (
    font_timestamp,
    name_table_for,
    raise_ascent_for_pinyin,
    stamp_head,
)


def test_font_time_counts_seconds_from_1904():
    assert font_timestamp(datetime(1904, 1, 1, tzinfo=UTC)) == 0
    assert font_timestamp(datetime(1904, 1, 2, tzinfo=UTC)) == 86400
    assert font_timestamp(datetime(1970, 1, 1, tzinfo=UTC)) == 2082844800


def test_head_gets_the_revision_and_the_build_time():
    head: HeadTable = {
        "fontRevision": 1.0,
        "created": 1,
        "modified": 2,
        "yMax": 880,
    }

    stamp_head(head, datetime(1904, 1, 2, tzinfo=UTC))

    assert head == {
        "fontRevision": FONT_REVISION,
        "created": 86400,
        "modified": 86400,
        "yMax": 880,
    }


@pytest.mark.parametrize(
    ("font_type", "preset"),
    [(FontType.SERIF, SERIF), (FontType.HANDWRITTEN, HANDWRITTEN)],
)
def test_a_builtin_style_uses_its_preset_name_table(font_type, preset):
    assert name_table_for(font_type, None) is preset


def test_a_given_name_table_replaces_the_preset():
    given: Any = [{"nameID": 1, "nameString": "My Font"}]

    assert name_table_for(FontType.SERIF, given) is given
    assert name_table_for(FontType.CUSTOM, given) is given


def test_a_custom_font_needs_a_name_table():
    with pytest.raises(ValueError, match="Unsupported font type"):
        name_table_for(FontType.CUSTOM, None)


def tables(y_max: float, ascender: float, win_ascent: float) -> FontJson:
    return {
        "head": {"yMax": y_max},
        "hhea": {"ascender": ascender},
        "OS_2": {"usWinAscent": win_ascent},
    }


def test_the_font_grows_to_the_height_of_a_hanzi_with_pinyin():
    font = tables(y_max=880, ascender=880, win_ascent=880)

    raise_ascent_for_pinyin(font, 1400.0)

    assert font == tables(y_max=1400.0, ascender=1400.0, win_ascent=1400.0)


def test_a_font_already_taller_keeps_its_bounds_but_not_its_windows_ascent():
    font = tables(y_max=2000, ascender=1900, win_ascent=1800)

    raise_ascent_for_pinyin(font, 1400.0)

    assert font == tables(y_max=2000, ascender=1900, win_ascent=1400.0)


def test_a_table_the_template_lacks_is_not_created():
    font: FontJson = {"head": {}}

    raise_ascent_for_pinyin(font, 1400.0)

    assert font == {"head": {}}
