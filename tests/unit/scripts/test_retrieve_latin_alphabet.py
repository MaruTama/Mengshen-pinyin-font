"""Extracting the pinyin letters from the font that otfccdump dumped."""

import json
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import override

import pytest

from refactored.scripts import retrieve_latin_alphabet
from refactored.scripts.retrieve_latin_alphabet import LatinAlphabetRetriever
from refactored.utils.shell_utils import CommandFailedError, ShellExecutor

A_GLYPH = {"advanceWidth": 500, "contours": [[{"x": 0, "y": 0, "on": True}]]}


class DumpOnlyShell(ShellExecutor):
    """Stands in for otfccdump by writing `dump`; any other command fails."""

    def __init__(self, dump: Mapping[str, object]):
        super().__init__()
        self.dump = dump

    @override
    def execute(self, command, timeout=None):
        if command[0] != "otfccdump":
            return subprocess.CompletedProcess(command, 127, stdout=b"", stderr=b"")
        Path(command[command.index("-o") + 1]).write_text(
            json.dumps(self.dump), encoding="utf-8"
        )
        return subprocess.CompletedProcess(command, 0, stdout=b"", stderr=b"")


@pytest.fixture
def temp_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(retrieve_latin_alphabet, "DIR_TEMP", str(tmp_path))
    return tmp_path


@pytest.mark.unit
def test_letters_come_from_the_dump_with_no_other_command(temp_dir):
    dump = {"cmap": {str(ord("a")): "glyph1"}, "glyf": {"glyph1": A_GLYPH}}

    LatinAlphabetRetriever(DumpOnlyShell(dump)).retrieve_alphabet("font.ttf", "test")

    written = json.loads(
        (temp_dir / "alphabet_for_pinyin_test.json").read_text(encoding="utf-8")
    )
    assert written == {"a": A_GLYPH}


@pytest.mark.unit
def test_a_dump_without_the_tables_stops_instead_of_writing_no_letters(temp_dir):
    retriever = LatinAlphabetRetriever(DumpOnlyShell({"name": []}))

    with pytest.raises(KeyError):
        retriever.retrieve_alphabet("font.ttf", "test")

    assert not (temp_dir / "alphabet_for_pinyin_test.json").exists()


@pytest.mark.unit
def test_a_failing_otfccdump_is_reported_as_such(temp_dir):
    class FailingShell(ShellExecutor):
        @override
        def execute(self, command, timeout=None):
            return subprocess.CompletedProcess(command, 1, stdout=b"", stderr=b"boom")

    retriever = LatinAlphabetRetriever(FailingShell())

    with pytest.raises(CommandFailedError, match="otfccdump exited with status 1"):
        retriever.retrieve_alphabet("font.ttf", "test")
