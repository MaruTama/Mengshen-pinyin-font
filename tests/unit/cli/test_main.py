"""The mengshen-font command: its arguments, what it prints and its exit status.

The checkout is a temporary directory (PROJECT_ROOT), and FontBuilder is
replaced, so a run builds nothing.
"""

from pathlib import Path

import pytest

from mengshen.cli import main as cli
from mengshen.config import paths

INPUTS = (
    "tmp/json/alphabet_for_pinyin_{style}.json",
    "outputs/duoyinzi_single.txt",
    "outputs/duoyinzi_multi.json",
    "outputs/duoyinzi_overlap.json",
)


class FakeBuilder:
    """Writes the output path instead of building a font."""

    built: list[tuple[str, Path]] = []

    def __init__(self, font_type, inputs):
        self.font_type = font_type
        self.inputs = inputs

    def build(self, output_path: Path) -> None:
        output_path.write_bytes(b"font")
        FakeBuilder.built.append((self.inputs.template.name, output_path))


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(cli, "FontBuilder", FakeBuilder)
    FakeBuilder.built = []
    return tmp_path


def make_inputs(root: Path, style: str) -> None:
    (root / "tmp" / "json" / f"template_{style}").mkdir(parents=True)
    for name in INPUTS:
        path = root / name.format(style=style)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}")


def test_builds_serif_into_outputs_by_default(root, capsys):
    make_inputs(root, "serif")

    assert cli.main([]) == 0

    output = root / "outputs" / "Mengshen-Serif.ttf"
    assert FakeBuilder.built == [("template_serif", output)]
    assert capsys.readouterr().out == (
        f"INFO: Font generation completed successfully: {output}\n"
    )


def test_builds_the_style_it_is_given_into_the_path_it_is_given(root):
    make_inputs(root, "handwritten")
    output = root / "elsewhere" / "font.ttf"

    assert cli.main(["-t", "handwritten", "-o", str(output)]) == 0

    assert FakeBuilder.built == [("template_handwritten", output)]


def test_the_handwritten_font_goes_to_its_own_file(root):
    make_inputs(root, "handwritten")

    assert cli.main(["--style", "handwritten"]) == 0

    assert FakeBuilder.built == [
        ("template_handwritten", root / "outputs" / "Mengshen-Handwritten.ttf")
    ]


def test_the_sans_font_goes_to_its_own_file(root):
    make_inputs(root, "sans")

    assert cli.main(["--style", "sans"]) == 0

    assert FakeBuilder.built == [
        ("template_sans", root / "outputs" / "Mengshen-Sans.ttf")
    ]


def test_dry_run_names_the_sans_type(root, capsys):
    make_inputs(root, "sans")

    assert cli.main(["--style", "sans", "--dry-run"]) == 0

    assert capsys.readouterr().out == (
        "INFO: Dry run mode - would generate font with these settings:\n"
        "INFO:   Type: SANS\n"
        f"INFO:   Output: {root / 'outputs' / 'Mengshen-Sans.ttf'}\n"
    )


def test_dry_run_prints_the_settings_and_builds_nothing(root, capsys):
    make_inputs(root, "serif")

    assert cli.main(["--dry-run"]) == 0

    assert FakeBuilder.built == []
    assert capsys.readouterr().out == (
        "INFO: Dry run mode - would generate font with these settings:\n"
        "INFO:   Type: SERIF\n"
        f"INFO:   Output: {root / 'outputs' / 'Mengshen-Serif.ttf'}\n"
    )


def test_dry_run_lists_the_missing_inputs(root, capsys):
    assert cli.main(["--dry-run"]) == 0

    out = capsys.readouterr().out
    json_dir = root / "tmp" / "json"
    assert out.startswith("WARNING: Dry run - Missing required files:\n")
    assert f"WARNING:   template: {json_dir / 'template_serif'}\n" in out
    assert (
        f"WARNING:   alphabet_pinyin: {json_dir / 'alphabet_for_pinyin_serif.json'}\n"
        in out
    )
    assert f"overlap_table: {root / 'outputs' / 'duoyinzi_overlap.json'}" in out


def test_verbose_prints_the_font_type_and_output_first(root, capsys):
    make_inputs(root, "serif")

    assert cli.main(["--verbose", "--dry-run"]) == 0

    lines = capsys.readouterr().out.splitlines()
    assert lines[:2] == [
        "INFO: Font type: SERIF",
        f"INFO: Output path: {root / 'outputs' / 'Mengshen-Serif.ttf'}",
    ]


def test_missing_inputs_fail_the_build(root, capsys):
    assert cli.main([]) == 1

    out = capsys.readouterr().out
    assert out.startswith("ERROR: Error: Missing required files: ['template: ")
    assert FakeBuilder.built == []


def test_a_build_error_fails_with_its_message(root, capsys, monkeypatch):
    make_inputs(root, "serif")

    def fail(self, output_path):
        raise RuntimeError("otfccbuild exited with status 1: bad glyph")

    monkeypatch.setattr(FakeBuilder, "build", fail)

    assert cli.main([]) == 1
    assert capsys.readouterr().out == (
        "ERROR: Error: otfccbuild exited with status 1: bad glyph\n"
    )


def test_an_unexpected_error_fails_as_unexpected(root, capsys, monkeypatch):
    make_inputs(root, "serif")

    def fail(self, output_path):
        raise LookupError("no such table")

    monkeypatch.setattr(FakeBuilder, "build", fail)

    assert cli.main([]) == 1
    assert capsys.readouterr().out == "ERROR: Unexpected error: no such table\n"


def test_an_interrupted_build_exits_130(root, capsys, monkeypatch):
    make_inputs(root, "serif")

    def interrupt(self, output_path):
        raise KeyboardInterrupt

    monkeypatch.setattr(FakeBuilder, "build", interrupt)

    assert cli.main([]) == 130
    assert capsys.readouterr().out == "WARNING: Operation cancelled by user\n"


@pytest.mark.parametrize("args", [["-t", "bold"], ["--unknown"]])
def test_bad_arguments_exit_2(root, args):
    with pytest.raises(SystemExit) as exited:
        cli.main(args)

    assert exited.value.code == 2
