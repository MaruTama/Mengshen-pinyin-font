"""The name records each font is built with."""

import pytest

from refactored.config.font_name_tables import HAN_SERIF, HANDWRITTEN

MACINTOSH = 1
MAC_ROMAN = 0
WINDOWS = 3
WINDOWS_UNICODE_BMP = 1


@pytest.mark.parametrize(
    "table", [HAN_SERIF, HANDWRITTEN], ids=["han_serif", "handwritten"]
)
def test_mac_roman_records_hold_only_mac_roman_text(table):
    """A Mac Roman record is written in Mac Roman: other characters turn into "?"."""
    lost = {
        entry["nameID"]: entry["nameString"]
        for entry in table
        if (entry["platformID"], entry["encodingID"]) == (MACINTOSH, MAC_ROMAN)
        and entry["nameString"].encode("mac_roman", "replace").decode("mac_roman")
        != entry["nameString"]
    }

    assert lost == {}


@pytest.mark.parametrize(
    "table", [HAN_SERIF, HANDWRITTEN], ids=["han_serif", "handwritten"]
)
def test_windows_copyright_keeps_the_project_name_in_hanzi(table):
    copyrights = [
        entry["nameString"]
        for entry in table
        if entry["platformID"] == WINDOWS and entry["nameID"] == 0
    ]

    assert copyrights
    assert all("萌神" in text for text in copyrights)


@pytest.mark.parametrize(
    "table", [HAN_SERIF, HANDWRITTEN], ids=["han_serif", "handwritten"]
)
def test_windows_records_use_the_unicode_encoding(table):
    """Encoding 0 is for symbol fonts: a reader that picks the Unicode records skips it."""
    other = {
        (entry["nameID"], entry["languageID"]): entry["encodingID"]
        for entry in table
        if entry["platformID"] == WINDOWS and entry["encodingID"] != WINDOWS_UNICODE_BMP
    }

    assert other == {}
