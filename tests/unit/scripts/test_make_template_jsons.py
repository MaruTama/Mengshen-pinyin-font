"""Dumping the base font into the directory a build works in."""

import subprocess
from pathlib import Path
from typing import override

import pytest

from mengshen.scripts.make_template_jsons import TemplateJsonMaker
from mengshen.utils.shell_utils import CommandFailedError, ShellExecutor


class FakeOtfccdump(ShellExecutor):
    """Stands in for otfccdump: writes a font.json where a v2 dump would."""

    def __init__(self, version: str = "otfccdump, version 1"):
        super().__init__()
        self.version = version
        self.failing = False
        self.dumps = []

    @override
    def execute(self, command, timeout=None):
        assert command[0] == "otfccdump"
        if command[1:] == ["--version"]:
            return subprocess.CompletedProcess(command, 0, self.version.encode(), b"")
        self.dumps.append(command)
        if self.failing:
            return subprocess.CompletedProcess(command, 1, stdout=b"", stderr=b"boom")
        directory = Path(command[command.index("-o") + 1])
        (directory / "glyf").mkdir(parents=True)
        (directory / "font.json").write_text('{"glyf": {}}', encoding="utf-8")
        return subprocess.CompletedProcess(command, 0, stdout=b"", stderr=b"")


@pytest.fixture
def font(tmp_path: Path) -> Path:
    path = tmp_path / "base.ttf"
    path.write_bytes(b"font")
    return path


@pytest.fixture
def directory(tmp_path: Path) -> Path:
    return tmp_path / "template_han_serif"


def test_the_font_is_dumped_as_one_file_per_glyph(font, directory):
    shell = FakeOtfccdump()

    TemplateJsonMaker(shell).make_template(str(font), directory)

    assert shell.dumps == [
        ["otfccdump", "--format", "v2", "-o", str(directory), str(font)]
    ]
    assert (directory / "font.template.json").read_text(encoding="utf-8") == (
        '{"glyf": {}}'
    )
    assert not (directory / "font.json").exists()


def test_a_dump_of_the_same_font_is_kept(font, directory):
    shell = FakeOtfccdump()
    maker = TemplateJsonMaker(shell)
    maker.make_template(str(font), directory)
    (directory / "generated.json").write_text("{}", encoding="utf-8")

    maker.make_template(str(font), directory)

    assert len(shell.dumps) == 1
    assert (directory / "generated.json").exists()


def test_a_changed_font_is_dumped_again_into_an_empty_directory(font, directory):
    shell = FakeOtfccdump()
    maker = TemplateJsonMaker(shell)
    maker.make_template(str(font), directory)
    (directory / "generated.json").write_text("{}", encoding="utf-8")
    font.write_bytes(b"another font")

    maker.make_template(str(font), directory)

    assert len(shell.dumps) == 2
    assert not (directory / "generated.json").exists()
    assert (directory / "font.template.json").exists()


def test_the_same_font_at_another_path_is_not_dumped_again(font, directory, tmp_path):
    shell = FakeOtfccdump()
    maker = TemplateJsonMaker(shell)
    maker.make_template(str(font), directory)
    copy = tmp_path / "checkout" / "base.ttf"
    copy.parent.mkdir()
    copy.write_bytes(font.read_bytes())

    maker.make_template(str(copy), directory)

    assert len(shell.dumps) == 1


def test_a_linked_directory_is_emptied_before_a_new_dump(font, tmp_path):
    cache = tmp_path / "cache" / "template_han_serif"
    cache.mkdir(parents=True)
    (cache / "generated.json").write_text("{}", encoding="utf-8")
    link = tmp_path / "template_han_serif"
    link.symlink_to(cache)

    TemplateJsonMaker(FakeOtfccdump()).make_template(str(font), link)

    assert link.is_symlink()
    assert sorted(entry.name for entry in cache.iterdir()) == [
        "font.template.json",
        "glyf",
        "source.json",
    ]


def test_another_otfccdump_dumps_again(font, directory):
    TemplateJsonMaker(FakeOtfccdump()).make_template(str(font), directory)
    newer = FakeOtfccdump(version="otfccdump, version 2")

    TemplateJsonMaker(newer).make_template(str(font), directory)

    assert len(newer.dumps) == 1


def test_a_failing_otfccdump_stops_and_the_next_run_dumps_again(font, directory):
    shell = FakeOtfccdump()
    maker = TemplateJsonMaker(shell)
    shell.failing = True

    with pytest.raises(CommandFailedError, match="otfccdump exited with status 1"):
        maker.make_template(str(font), directory)

    shell.failing = False
    maker.make_template(str(font), directory)
    assert len(shell.dumps) == 2
    assert (directory / "font.template.json").exists()
