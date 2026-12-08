"""A build turns the dumped base font into the source of the pinyin font."""

import subprocess
from pathlib import Path
from typing import override

import orjson
import pytest

from mengshen.config import BuildInputs, FontType
from mengshen.generation.font_builder import FontBuilder
from mengshen.generation.pinyin_glyphs import PinyinMetrics
from mengshen.utils.shell_utils import ShellExecutor

OUTLINE = [[[100, 100], [900, 100], [900, 900]]]
HANZI = {"advanceWidth": 1000, "advanceHeight": 1000, "contours": OUTLINE}
WITH_PINYIN = {"advanceWidth": 1000, "references": [{"glyph": "py_alphabet_a"}]}
LETTER = {"advanceWidth": 400, "contours": [[[0, 0], [5, 0], [5, 5]]]}
DUMPED_FONT = {
    "cmap": {"20013": "cid00001"},
    "glyf": {"cid00001": "glyf/cid00001.json"},
    "glyph_order": ["cid00001"],
    "head": {"yMax": 900},
    "hhea": {"ascender": 880},
    "OS_2": {"usWinAscent": 880},
}
EMPTY_TABLE = '{"lookup_table": {}, "patterns": {}}'


class RecordingShell(ShellExecutor):
    def __init__(self):
        super().__init__()
        self.commands = []

    @override
    def execute(self, command, timeout=None):
        self.commands.append(command)
        return subprocess.CompletedProcess(command, 0, stdout=b"", stderr=b"")


class GlyphsOfOneHanzi:
    """Stands in for the glyph manager: 中 with pinyin, and without."""

    def __init__(self, letter=LETTER):
        self.letter = letter

    def initialize(self, glyf_data, alphabet_pinyin_path):
        pass

    def generate_pinyin_glyphs(self):
        pass

    def generate_hanzi_glyphs(self):
        pass

    def get_all_glyphs(self):
        return {
            "py_alphabet_a": self.letter,
            "cid00001": WITH_PINYIN,
            "cid00001.ss00": {"advanceWidth": 1000, "contours": []},
        }

    def get_pinyin_glyph_names(self):
        return {"py_alphabet_a"}

    def get_pinyin_metrics(self):
        return PinyinMetrics(width=1000, height=1200, vertical_origin=1000)


@pytest.fixture
def inputs(tmp_path) -> BuildInputs:
    template = tmp_path / "template"
    (template / "glyf").mkdir(parents=True)
    (template / "glyf" / "cid00001.json").write_bytes(orjson.dumps(HANZI))
    (template / "font.template.json").write_bytes(orjson.dumps(DUMPED_FONT))
    (tmp_path / "single.txt").write_text("", encoding="utf-8")
    (tmp_path / "multi.json").write_text(EMPTY_TABLE, encoding="utf-8")
    (tmp_path / "overlap.json").write_text(EMPTY_TABLE, encoding="utf-8")
    return BuildInputs(
        template=template,
        alphabet_pinyin=tmp_path / "alphabet.json",
        single_table=tmp_path / "single.txt",
        multi_table=tmp_path / "multi.json",
        overlap_table=tmp_path / "overlap.json",
    )


def _build(inputs: BuildInputs, glyphs: GlyphsOfOneHanzi | None = None) -> list:
    shell = RecordingShell()
    builder = FontBuilder(FontType.HAN_SERIF, inputs, shell=shell)
    builder.glyph_manager = glyphs or GlyphsOfOneHanzi()  # ty: ignore[invalid-assignment]
    builder.build(Path("/out/font.ttf"))
    return shell.commands


def _json(path: Path):
    return orjson.loads(path.read_bytes())


def test_otfccbuild_reads_the_template_directory(inputs):
    commands = _build(inputs)

    assert commands == [["otfccbuild", str(inputs.template), "-o", "/out/font.ttf"]]


def test_the_font_lists_the_template_glyphs_and_the_generated_ones(inputs):
    _build(inputs)

    font = _json(inputs.template / "font.json")
    assert font["glyf"] == {
        "cid00001": "glyf/cid00001.json",
        "py_alphabet_a": "glyf/py_alphabet_a.json",
        "cid00001.ss00": "glyf/cid00001.ss00.json",
    }
    assert font["hhea"] == {"ascender": 1200}
    assert _json(inputs.template / "font.template.json") == DUMPED_FONT


def test_each_generated_glyph_is_a_file_otfccbuild_reads(inputs):
    _build(inputs)

    glyf = inputs.template / "glyf"
    assert _json(glyf / "cid00001.json") == WITH_PINYIN
    assert _json(glyf / "py_alphabet_a.json") == LETTER
    assert _json(glyf / "cid00001.ss00.json") == {
        "advanceWidth": 1000,
        "advanceHeight": 1000,
        "contours": OUTLINE,
    }


def test_the_next_build_starts_from_the_font_as_dumped(inputs):
    _build(inputs)

    _build(inputs, GlyphsOfOneHanzi(letter={"advanceWidth": 401}))

    glyf = inputs.template / "glyf"
    assert _json(glyf / "py_alphabet_a.json") == {"advanceWidth": 401}
    assert _json(glyf / "cid00001.ss00.json")["contours"] == OUTLINE
    assert _json(glyf / "cid00001.json") == WITH_PINYIN
