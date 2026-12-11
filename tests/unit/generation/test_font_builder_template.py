"""A build turns the dumped base font into the source of the pinyin font.

The fixture is a dumped font with two hanzi: 中 with two readings and 一 with
one. The build runs as it does for a real font, with otfccbuild recorded
instead of run, and the tests read what it wrote into the template directory.
"""

import subprocess
from pathlib import Path
from typing import override
from unittest.mock import Mock

import orjson
import pytest

from mengshen.config import BuildInputs, FontConstants, FontType
from mengshen.data import CharacterDataManager, CharacterInfo
from mengshen.generation.font_builder import FontBuilder
from mengshen.utils.shell_utils import ShellExecutor

OUTLINE = [[[100, 100], [900, 100], [900, 900]]]
ZHONG = {"advanceWidth": 1000, "advanceHeight": 1000, "contours": OUTLINE}
# Like the handwritten base font: no advanceHeight
YI = {"advanceWidth": 1000, "contours": OUTLINE}
DUMPED_FONT = {
    "cmap": {"20013": "cid00001", "19968": "cid00002"},
    "glyf": {"cid00001": "glyf/cid00001.json", "cid00002": "glyf/cid00002.json"},
    "glyph_order": ["cid00001", "cid00002"],
    "head": {"yMax": 900},
    "hhea": {"ascender": 880},
    "OS_2": {"usWinAscent": 880},
}
CHARACTERS = [CharacterInfo("中", ["zhōng", "zhòng"]), CharacterInfo("一", ["yī"])]
LETTER_OUTLINE = [[[0, 0], [5, 0], [5, 5]]]
ALPHABET = {
    letter: {"advanceWidth": 500, "contours": LETTER_OUTLINE}
    for letter in ["z", "h", "ō", "ò", "n", "g", "y", "ī"]
} | {"ǚ": {"advanceWidth": 500, "advanceHeight": 700, "contours": LETTER_OUTLINE}}
LETTER_GLYPHS = {
    "py_alphabet_z",
    "py_alphabet_h",
    "py_alphabet_o1",
    "py_alphabet_o4",
    "py_alphabet_n",
    "py_alphabet_g",
    "py_alphabet_y",
    "py_alphabet_i1",
    "py_alphabet_v3",
}
EMPTY_TABLE = '{"lookup_table": {}, "patterns": {}}'


class RecordingShell(ShellExecutor):
    def __init__(self, returncode: int = 0, stderr: bytes = b""):
        super().__init__()
        self.returncode = returncode
        self.stderr = stderr
        self.commands = []

    @override
    def execute(self, command, timeout=None):
        self.commands.append((command, timeout))
        return subprocess.CompletedProcess(
            command, self.returncode, stdout=b"", stderr=self.stderr
        )


@pytest.fixture
def inputs(tmp_path) -> BuildInputs:
    template = tmp_path / "template"
    (template / "glyf").mkdir(parents=True)
    (template / "glyf" / "cid00001.json").write_bytes(orjson.dumps(ZHONG))
    (template / "glyf" / "cid00002.json").write_bytes(orjson.dumps(YI))
    (template / "font.template.json").write_bytes(orjson.dumps(DUMPED_FONT))
    (tmp_path / "alphabet.json").write_bytes(orjson.dumps(ALPHABET))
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


def _build(inputs: BuildInputs, shell: RecordingShell | None = None) -> RecordingShell:
    shell = shell or RecordingShell()
    characters = Mock(spec=CharacterDataManager)
    characters.iter_all_characters.return_value = CHARACTERS
    builder = FontBuilder(
        FontType.SERIF, inputs, character_manager=characters, shell=shell
    )
    builder.build(Path("/out/font.ttf"))
    return shell


def _json(path: Path):
    return orjson.loads(path.read_bytes())


def _font(inputs: BuildInputs) -> dict:
    return _json(inputs.template / "font.json")


def _glyph(inputs: BuildInputs, name: str) -> dict:
    return _json(inputs.template / "glyf" / f"{name}.json")


def test_otfccbuild_reads_the_template_directory(inputs):
    shell = _build(inputs)

    assert shell.commands == [
        (["otfccbuild", str(inputs.template), "-o", "/out/font.ttf"], 600)
    ]


def test_a_failing_otfccbuild_stops_the_build(inputs):
    shell = RecordingShell(returncode=1, stderr=b"bad glyph")

    with pytest.raises(subprocess.CalledProcessError) as raised:
        _build(inputs, shell)

    assert raised.value.stderr == "bad glyph"


def test_a_missing_template_stops_the_build(inputs):
    (inputs.template / "font.template.json").unlink()

    with pytest.raises(FileNotFoundError):
        _build(inputs)


def test_the_font_lists_the_template_glyphs_and_the_generated_ones(inputs):
    _build(inputs)

    font = _font(inputs)
    assert set(font["glyf"]) == {
        "cid00001",
        "cid00002",
        "cid00001.ss00",
        "cid00001.ss01",
        "cid00001.ss02",
        "cid00002.ss00",
        *LETTER_GLYPHS,
    }
    assert font["glyf"]["cid00001.ss02"] == "glyf/cid00001.ss02.json"
    assert _json(inputs.template / "font.template.json") == DUMPED_FONT


def test_the_glyph_order_names_the_variants_and_the_letters(inputs):
    _build(inputs)

    assert _font(inputs)["glyph_order"] == sorted(_font(inputs)["glyf"])


def test_a_selector_picks_each_variant(inputs):
    _build(inputs)

    ivs = FontConstants.IVS_BASE
    assert _font(inputs)["cmap_uvs"] == {
        f"20013 {ivs}": "cid00001.ss00",
        f"20013 {ivs + 1}": "cid00001.ss01",
        f"20013 {ivs + 2}": "cid00001.ss02",
        f"19968 {ivs}": "cid00002.ss00",
    }


def test_aalt_offers_each_variant(inputs):
    _build(inputs)

    lookups = _font(inputs)["GSUB"]["lookups"]
    assert lookups["lookup_aalt_0"]["subtables"] == [{"cid00002": "cid00002.ss00"}]
    assert lookups["lookup_aalt_1"]["subtables"] == [
        {"cid00001": ["cid00001.ss00", "cid00001.ss01", "cid00001.ss02"]}
    ]


def test_a_hanzi_glyph_is_its_letters_over_the_bare_hanzi(inputs):
    _build(inputs)

    def references(name: str) -> list[str]:
        return [ref["glyph"] for ref in _glyph(inputs, name)["references"]]

    assert references("cid00001.ss01") == [
        "py_alphabet_z",
        "py_alphabet_h",
        "py_alphabet_o1",
        "py_alphabet_n",
        "py_alphabet_g",
        "cid00001.ss00",
    ]
    assert references("cid00001") == ["cid00001.ss01"]
    assert references("cid00002") == [
        "py_alphabet_y",
        "py_alphabet_i1",
        "cid00002.ss00",
    ]


def test_the_ascent_makes_room_for_the_pinyin(inputs):
    _build(inputs)

    height = _glyph(inputs, "cid00002")["advanceHeight"]
    assert height > 1000
    assert _font(inputs)["hhea"] == {"ascender": height}


def test_each_letter_glyph_is_stored_as_read(inputs):
    _build(inputs)

    assert _glyph(inputs, "py_alphabet_z") == ALPHABET["z"]


def test_the_glyph_without_pinyin_is_the_template_glyph(inputs):
    _build(inputs)

    assert _glyph(inputs, "cid00001.ss00") == ZHONG


def test_the_glyph_without_pinyin_gets_no_metric_the_template_lacks(inputs):
    """The width of 一 sizes the pinyin; reading it changes no glyph."""
    _build(inputs)

    assert _glyph(inputs, "cid00002.ss00") == YI


def test_the_next_build_starts_from_the_font_as_dumped(inputs):
    _build(inputs)
    inputs.alphabet_pinyin.write_bytes(
        orjson.dumps(ALPHABET | {"z": {"advanceWidth": 401}})
    )

    _build(inputs)

    assert _glyph(inputs, "py_alphabet_z") == {"advanceWidth": 401}
    assert _glyph(inputs, "cid00001.ss00") == ZHONG
    assert _glyph(inputs, "cid00001")["references"] == [
        {
            "glyph": "cid00001.ss01",
            "x": 0.0,
            "y": 0.0,
            "a": 1.0,
            "b": 0.0,
            "c": 0.0,
            "d": 1.0,
        }
    ]


def test_the_build_reports_its_stages_on_the_logger_of_its_module(inputs, caplog):
    with caplog.at_level("INFO"):
        _build(inputs)

    stages = [r for r in caplog.records if r.getMessage() == "Adding GSUB table..."]
    assert [r.name for r in stages] == ["mengshen.generation.font_builder"]
