"""The files one font build reads."""

from dataclasses import fields
from pathlib import Path

import pytest

from mengshen.config import BuildInputs, FontType
from mengshen.generation.font_builder import FontBuilder


def _inputs(directory: Path) -> BuildInputs:
    return BuildInputs(
        template=directory / "template",
        alphabet_pinyin=directory / "alphabet.json",
        single_table=directory / "duoyinzi_single.txt",
        multi_table=directory / "duoyinzi_multi.json",
        overlap_table=directory / "duoyinzi_overlap.json",
    )


@pytest.mark.unit
def test_missing_is_empty_when_every_file_exists(tmp_path):
    inputs = _inputs(tmp_path)
    for field in fields(inputs):
        getattr(inputs, field.name).write_text("")

    assert inputs.missing() == []


@pytest.mark.unit
def test_missing_names_each_absent_file(tmp_path):
    inputs = _inputs(tmp_path)
    for field in fields(inputs):
        getattr(inputs, field.name).write_text("")
    inputs.template.unlink()
    inputs.overlap_table.unlink()

    assert inputs.missing() == [
        f"template: {inputs.template}",
        f"overlap_table: {inputs.overlap_table}",
    ]


@pytest.mark.unit
def test_font_builder_reads_the_template_cmap_from_its_inputs(tmp_path):
    inputs = _inputs(tmp_path)
    inputs.template.mkdir()
    (inputs.template / "font.template.json").write_text(
        '{"cmap": {"19968": "cid00001"}}', encoding="utf-8"
    )

    builder = FontBuilder(FontType.HAN_SERIF, inputs)

    assert builder.inputs is inputs
    assert builder.mapping_manager.convert_hanzi_to_cid("一") == "cid00001"
