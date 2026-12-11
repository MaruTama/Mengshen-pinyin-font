"""Extracting the pinyin letters from the font that otfccdump dumped."""

import json
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import override

import pytest

from mengshen.config import ProjectPaths
from mengshen.scripts.retrieve_latin_alphabet import LatinAlphabetRetriever
from mengshen.utils.shell_utils import CommandFailedError, ShellExecutor

A_GLYPH = {"advanceWidth": 500, "contours": [[{"x": 0, "y": 0, "on": True}]]}


class DumpOnlyShell(ShellExecutor):
    """Stands in for otfccdump by writing `dump`; any other command fails."""

    def __init__(self, dump: Mapping[str, object]):
        super().__init__()
        self.dump = dump
        self.dumped_to: list[Path] = []

    @override
    def execute(self, command, timeout=None):
        if command[0] != "otfccdump":
            return subprocess.CompletedProcess(command, 127, stdout=b"", stderr=b"")
        target = Path(command[command.index("-o") + 1])
        target.write_text(json.dumps(self.dump), encoding="utf-8")
        self.dumped_to.append(target)
        return subprocess.CompletedProcess(command, 0, stdout=b"", stderr=b"")


@pytest.mark.unit
def test_letters_come_from_the_dump_with_no_other_command(tmp_path):
    dump = {"cmap": {str(ord("a")): "glyph1"}, "glyf": {"glyph1": A_GLYPH}}
    output = tmp_path / "alphabet.json"

    LatinAlphabetRetriever(DumpOnlyShell(dump)).retrieve_alphabet("font.ttf", output)

    assert json.loads(output.read_text(encoding="utf-8")) == {"a": A_GLYPH}


@pytest.mark.unit
def test_the_alphabet_is_written_with_two_space_indent_and_unescaped_letters(
    tmp_path,
):
    dump = {"cmap": {str(ord("ā")): "glyph1"}, "glyf": {"glyph1": A_GLYPH}}
    output = tmp_path / "alphabet.json"

    LatinAlphabetRetriever(DumpOnlyShell(dump)).retrieve_alphabet("font.ttf", output)

    expected = json.dumps({"ā": A_GLYPH}, ensure_ascii=False, indent=2)
    assert output.read_text(encoding="utf-8") == expected


@pytest.mark.unit
def test_the_dump_is_removed_and_never_written_into_the_project(tmp_path):
    dump = {"cmap": {str(ord("a")): "glyph1"}, "glyf": {"glyph1": A_GLYPH}}
    shell = DumpOnlyShell(dump)

    LatinAlphabetRetriever(shell).retrieve_alphabet("font.ttf", tmp_path / "a.json")

    [dumped] = shell.dumped_to
    assert not dumped.exists()
    assert not dumped.is_relative_to(ProjectPaths().project_root)


@pytest.mark.unit
def test_a_dump_without_the_tables_stops_instead_of_writing_no_letters(tmp_path):
    retriever = LatinAlphabetRetriever(DumpOnlyShell({"name": []}))
    output = tmp_path / "alphabet.json"

    with pytest.raises(KeyError):
        retriever.retrieve_alphabet("font.ttf", output)

    assert not output.exists()


@pytest.mark.unit
def test_a_failing_otfccdump_is_reported_as_such(tmp_path):
    class FailingShell(ShellExecutor):
        @override
        def execute(self, command, timeout=None):
            return subprocess.CompletedProcess(command, 1, stdout=b"", stderr=b"boom")

    retriever = LatinAlphabetRetriever(FailingShell())

    with pytest.raises(CommandFailedError, match="otfccdump exited with status 1"):
        retriever.retrieve_alphabet("font.ttf", tmp_path / "alphabet.json")
