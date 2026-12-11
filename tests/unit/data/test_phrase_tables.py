"""Loading the three generated polyphone tables."""

import json
from pathlib import Path
from typing import Any

import pytest

from mengshen.config.paths import ProjectPaths

OUTPUTS_DIR = ProjectPaths().outputs_dir
from mengshen.data import PhraseTables

EMPTY_JSON = '{"lookup_table": {}, "patterns": {}}'


def _write(tmp_path: Path, single="", multi=EMPTY_JSON, overlap=EMPTY_JSON):
    paths = {
        "single": tmp_path / "duoyinzi_single.txt",
        "multi": tmp_path / "duoyinzi_multi.json",
        "overlap": tmp_path / "duoyinzi_overlap.json",
    }
    for name, content in (("single", single), ("multi", multi), ("overlap", overlap)):
        paths[name].write_text(content, encoding="utf-8")
    return paths


def _load(paths) -> PhraseTables:
    return PhraseTables.load(paths["single"], paths["multi"], paths["overlap"])


@pytest.mark.unit
def test_without_arguments_the_tables_are_empty():
    tables = PhraseTables()

    assert tables.single == [{}]
    assert tables.multi == {"lookup_table": {}, "patterns": {}}
    assert tables.overlap == {"lookup_table": {}, "patterns": {}}


@pytest.mark.unit
def test_single_table_is_indexed_by_reading_order_from_the_second(tmp_path):
    paths = _write(
        tmp_path,
        single="1, 中, zhōng, [~的~之]\n2, 中, zhòng, [~心~央]\n3, 中, zhòng, [打~|中~意]\n",
    )

    tables = _load(paths)

    assert tables.single == [
        {"中": {"variational_pronunciation": "zhòng", "patterns": "[~心~央]"}},
        {"中": {"variational_pronunciation": "zhòng", "patterns": "[打~|中~意]"}},
    ]


@pytest.mark.unit
def test_the_default_reading_of_the_single_table_is_left_out(tmp_path):
    paths = _write(tmp_path, single="1, 行, xíng, [~走]\n2, 行, háng, [银~]\n")

    assert _load(paths).single == [
        {"行": {"variational_pronunciation": "háng", "patterns": "[银~]"}}
    ]


@pytest.mark.unit
def test_a_single_table_line_without_four_fields_is_skipped(tmp_path):
    paths = _write(tmp_path, single="2, 中, zhòng\ninvalid line\n2, 行, háng, [银~]\n")

    assert list(_load(paths).single[0]) == ["行"]


@pytest.mark.unit
def test_multi_and_overlap_tables_are_read_as_they_are(tmp_path):
    multi = {
        "lookup_table": {"lookup_0": {"中": "中.ss02"}},
        "patterns": {"中国": [{"中": "lookup_0"}, {"国": None}]},
    }
    overlap = {
        "lookup_table": {"lookup_exception_0": {"特": "特.ss10"}},
        "patterns": {
            "特别": {"ignore": "特' 别", "pattern": [{"特": "lookup_exception_0"}]}
        },
    }
    paths = _write(
        tmp_path,
        multi=json.dumps(multi, ensure_ascii=False),
        overlap=json.dumps(overlap, ensure_ascii=False),
    )

    tables = _load(paths)

    assert tables.multi == multi
    assert tables.overlap == overlap


@pytest.mark.unit
@pytest.mark.parametrize("missing", ["single", "multi", "overlap"])
def test_a_missing_table_stops_with_its_path_and_how_to_make_it(tmp_path, missing):
    paths = _write(tmp_path)
    paths[missing].unlink()

    with pytest.raises(FileNotFoundError) as raised:
        _load(paths)

    assert str(paths[missing]) in str(raised.value)
    assert "python -m mengshen.phonics.make_pattern_table" in str(raised.value)


@pytest.mark.unit
def test_malformed_json_is_an_error_not_an_empty_table(tmp_path):
    paths = _write(tmp_path, multi="{ invalid json")

    with pytest.raises(ValueError):
        _load(paths)


@pytest.mark.unit
def test_the_committed_tables_load_in_the_shape_the_rules_read():
    """The outputs make_pattern_table.py wrote pass the check at the boundary."""
    tables = PhraseTables.load(
        OUTPUTS_DIR / "duoyinzi_single.txt",
        OUTPUTS_DIR / "duoyinzi_multi.json",
        OUTPUTS_DIR / "duoyinzi_overlap.json",
    )
    multi: Any = tables.multi
    overlap: Any = tables.overlap

    assert multi.keys() == overlap.keys() == {"lookup_table", "patterns"}
    for table in (multi, overlap):
        for substitutions in table["lookup_table"].values():
            assert all(isinstance(glyph, str) for glyph in substitutions.values())
    assert all(
        rule.keys() == {"ignore", "pattern"} for rule in overlap["patterns"].values()
    )
    patterns = [
        *multi["patterns"].values(),
        *(rule["pattern"] for rule in overlap["patterns"].values()),
    ]
    assert patterns
    for pattern in patterns:
        for cell in pattern:
            ((char, lookup),) = cell.items()
            assert len(char) == 1
            assert lookup is None or lookup.startswith("lookup_")


MALFORMED = {
    "no patterns": ("multi", {"lookup_table": {}}, "patterns"),
    "a lookup maps to a number": (
        "multi",
        {"lookup_table": {"lookup_multi_0": {"中": 2}}, "patterns": {}},
        "lookup_multi_0",
    ),
    "a pattern cell with two characters": (
        "multi",
        {"lookup_table": {}, "patterns": {"中国": [{"中": None, "国": None}]}},
        "中国",
    ),
    "a pattern that is not a list": (
        "multi",
        {"lookup_table": {}, "patterns": {"中国": {"中": None}}},
        "中国",
    ),
    "an overlap rule without ignore": (
        "overlap",
        {"lookup_table": {}, "patterns": {"着手": {"pattern": [{"着": None}]}}},
        "着手",
    ),
    "an overlap ignore that is not a string": (
        "overlap",
        {"lookup_table": {}, "patterns": {"着手": {"ignore": 1, "pattern": []}}},
        "着手",
    ),
}


@pytest.mark.unit
@pytest.mark.parametrize(
    ("table", "content", "where"), MALFORMED.values(), ids=MALFORMED.keys()
)
def test_a_table_in_another_shape_stops_with_its_path_and_the_place(
    tmp_path, table, content, where
):
    paths = _write(tmp_path, **{table: json.dumps(content, ensure_ascii=False)})

    with pytest.raises(ValueError) as raised:
        _load(paths)

    assert str(paths[table]) in str(raised.value)
    assert where in str(raised.value)
