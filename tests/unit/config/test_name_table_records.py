"""The name records of the two fonts, record by record."""

import json
from pathlib import Path

import pytest

from mengshen.config import VERSION
from mengshen.config.font_name_tables import HANDWRITTEN, SANS, SERIF

EXPECTED = json.loads(
    (Path(__file__).parent / "name_tables.json").read_text(encoding="utf-8")
)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("style", "table"),
    [("serif", SERIF), ("handwritten", HANDWRITTEN), ("sans", SANS)],
)
def test_name_records_are_the_recorded_ones_in_the_same_order(style, table):
    """name_tables.json holds every record, with the version as `{VERSION}`."""
    expected = [
        {**record, "nameString": record["nameString"].replace("{VERSION}", VERSION)}
        for record in EXPECTED[style]
    ]

    assert table == expected
