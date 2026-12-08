"""Splitting the dumped font JSON into the two template files."""

import json
import subprocess
from typing import override

import pytest

from mengshen.scripts import make_template_jsons
from mengshen.scripts.make_template_jsons import TEMPLATE_TEMP_JSON, TemplateJsonMaker
from mengshen.utils.shell_utils import CommandFailedError, ShellExecutor

DUMPED_FONT = {
    "head": {"unitsPerEm": 1000},
    "glyf": {"a": {"advanceWidth": 500, "contours": [[1]]}},
}


class RecordingShell(ShellExecutor):
    """Stands in for the tools: records each command and answers jq with fixed text."""

    def __init__(self, failing: str | None = None):
        super().__init__()
        self.commands = []
        self.failing = failing

    @override
    def execute(self, command, timeout=None):
        self.commands.append(command)
        if command[0] == self.failing:
            return subprocess.CompletedProcess(command, 1, stdout=b"", stderr=b"boom")
        return subprocess.CompletedProcess(
            command, 0, stdout=f"output of {command[1]}", stderr=""
        )


@pytest.fixture
def temp_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(make_template_jsons, "DIR_TEMP", str(tmp_path))
    (tmp_path / TEMPLATE_TEMP_JSON).write_text(
        json.dumps(DUMPED_FONT), encoding="utf-8"
    )
    return tmp_path


@pytest.mark.parametrize("in_container", [False, True], ids=["host", "container"])
def test_templates_are_split_with_jq_wherever_the_build_runs(
    temp_dir, monkeypatch, in_container
):
    if in_container:
        monkeypatch.setenv("DOCKER_ENV", "true")
    else:
        monkeypatch.delenv("DOCKER_ENV", raising=False)
    shell = RecordingShell()
    maker = TemplateJsonMaker(shell)

    maker.make_new_glyf_table_json("han_serif")
    maker.delete_glyf_table_on_main_json("han_serif")

    assert [command[0] for command in shell.commands] == ["jq", "jq"]
    assert (temp_dir / "template_glyf_han_serif.json").read_text(
        encoding="utf-8"
    ) == "output of .glyf"
    assert (
        (temp_dir / "template_main_han_serif.json")
        .read_text(encoding="utf-8")
        .startswith("output of .glyf |=")
    )


def test_a_failing_jq_stops_instead_of_writing_an_empty_template(temp_dir):
    maker = TemplateJsonMaker(RecordingShell(failing="jq"))

    with pytest.raises(CommandFailedError, match="jq exited with status 1: boom"):
        maker.make_new_glyf_table_json("han_serif")

    assert not (temp_dir / "template_glyf_han_serif.json").exists()


def test_a_failing_otfccdump_stops_the_template_step(temp_dir):
    shell = RecordingShell(failing="otfccdump")

    with pytest.raises(CommandFailedError, match="otfccdump exited with status 1"):
        TemplateJsonMaker(shell).make_template("font.ttf", "han_serif")

    assert [command[0] for command in shell.commands] == ["otfccdump"]


def test_only_the_glyf_template_is_written_compact(temp_dir):
    """Pretty-printing the glyf table took most of the template step.

    The main template stays pretty: it is tracked, and read in diffs.
    """
    shell = RecordingShell()
    maker = TemplateJsonMaker(shell)

    maker.make_new_glyf_table_json("han_serif")
    maker.delete_glyf_table_on_main_json("han_serif")

    assert ["--compact-output" in command for command in shell.commands] == [
        True,
        False,
    ]
