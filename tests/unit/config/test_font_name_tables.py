"""The name records each font is built with."""

import pytest

from mengshen.config.font_name_tables import HANDWRITTEN, SANS, SERIF, NameID

WINDOWS = 3
WINDOWS_UNICODE_BMP = 1
ENGLISH, SIMPLIFIED_CHINESE, TRADITIONAL_CHINESE, JAPANESE = 1033, 2052, 1028, 1041

TABLES = pytest.mark.parametrize(
    "table", [SERIF, HANDWRITTEN, SANS], ids=["serif", "handwritten", "sans"]
)


@TABLES
def test_every_record_is_a_windows_unicode_record(table):
    """Current macOS reads the Windows records too, so the Mac ones only repeat them."""
    other = {
        (entry["platformID"], entry["encodingID"], entry["nameID"]) for entry in table
    } - {(WINDOWS, WINDOWS_UNICODE_BMP, entry["nameID"]) for entry in table}

    assert other == set()


@TABLES
def test_records_are_sorted_by_language_then_name_id(table):
    keys = [(entry["languageID"], entry["nameID"]) for entry in table]

    assert keys == sorted(keys)
    assert len(keys) == len(set(keys))


@TABLES
def test_the_family_and_full_name_are_given_in_each_language(table):
    names = {
        (entry["languageID"], entry["nameID"]): entry["nameString"] for entry in table
    }

    for language in (ENGLISH, SIMPLIFIED_CHINESE, TRADITIONAL_CHINESE, JAPANESE):
        assert names[language, NameID.FAMILY] == names[language, NameID.FULL_NAME]


@TABLES
def test_the_postscript_name_is_the_family_without_spaces_and_the_weight(table):
    names = {
        entry["nameID"]: entry["nameString"]
        for entry in table
        if entry["languageID"] == ENGLISH
    }

    family = names[NameID.FAMILY].replace(" ", "")
    assert names[NameID.POSTSCRIPT_NAME] == f"{family}-{names[NameID.SUBFAMILY]}"
    assert names[NameID.UNIQUE_ID].endswith(";" + names[NameID.POSTSCRIPT_NAME])


@TABLES
def test_the_copyright_keeps_the_project_name_in_hanzi(table):
    copyrights = [entry["nameString"] for entry in table if entry["nameID"] == 0]

    assert copyrights
    assert all("萌神" in text for text in copyrights)
