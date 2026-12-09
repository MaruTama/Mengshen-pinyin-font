"""Loading the three generated polyphone tables."""

import json
from pathlib import Path

import pytest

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
    assert tables.multi == {}
    assert tables.overlap == {}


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
