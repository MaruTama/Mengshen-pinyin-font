"""Running the external tools of the build: which commands are refused, and how one runs."""

import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from mengshen.utils.shell_utils import (
    CommandFailedError,
    SecurityError,
    ShellExecutor,
    validate_command,
)


def _tool(tmp_path: Path, body: str) -> str:
    """Path of a script named otfccdump, the only kind of command that may run."""
    script = tmp_path / "otfccdump"
    script.write_text(f"#!/bin/sh\n{body}\n")
    script.chmod(0o755)
    return str(script)


class TestRunning:
    def test_returns_what_the_command_printed(self, tmp_path):
        result = ShellExecutor().execute(
            [_tool(tmp_path, 'printf "%s" "$*"'), "a", "b"]
        )

        assert result.returncode == 0
        assert result.stdout == b"a b"

    def test_a_failing_command_is_returned_not_raised(self, tmp_path):
        assert ShellExecutor().execute([_tool(tmp_path, "exit 3")]).returncode == 3

    def test_run_returns_the_result_of_a_command_that_succeeds(self, tmp_path):
        assert ShellExecutor().run([_tool(tmp_path, "printf hello")]).stdout == b"hello"

    def test_run_raises_when_the_command_fails(self, tmp_path):
        tool = _tool(tmp_path, "exit 3")
        with pytest.raises(CommandFailedError) as raised:
            ShellExecutor().run([tool])

        assert raised.value.returncode == 3
        assert str(raised.value).startswith(f"{tool} exited with status 3")

    def test_the_error_of_run_carries_what_the_command_wrote_to_stderr(self):
        failed = subprocess.CompletedProcess(["otfccdump"], 2, b"", b"parse error\n")
        with (
            patch("subprocess.run", return_value=failed),
            pytest.raises(CommandFailedError) as raised,
        ):
            ShellExecutor().run(["otfccdump"])

        assert raised.value.stderr == "parse error"
        assert str(raised.value) == "otfccdump exited with status 2: parse error"

    def test_runs_without_a_shell(self):
        completed = subprocess.CompletedProcess(["otfccdump", "test"], 0, b"", b"")
        with patch("subprocess.run", return_value=completed) as run:
            result = ShellExecutor().execute(["otfccdump", "test"])

        assert result is completed
        assert run.call_args.args[0] == ["otfccdump", "test"]
        assert run.call_args.kwargs["shell"] is False
        assert run.call_args.kwargs["capture_output"] is True

    def test_the_timeout_of_one_call_replaces_the_default(self):
        completed = subprocess.CompletedProcess(["otfccdump"], 0, b"", b"")
        with patch("subprocess.run", return_value=completed) as run:
            executor = ShellExecutor(timeout=300)
            executor.execute(["otfccdump"])
            executor.execute(["otfccdump"], timeout=600)

        assert [call.kwargs["timeout"] for call in run.call_args_list] == [300, 600]

    def test_a_command_that_runs_too_long_times_out(self, tmp_path):
        with pytest.raises(subprocess.TimeoutExpired):
            ShellExecutor().execute([_tool(tmp_path, "sleep 5")], timeout=1)

    def test_a_tool_that_is_not_installed_raises_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            ShellExecutor().execute(["otfccbuild-not-installed", "in.json"])

    def test_a_refused_command_is_not_run(self):
        with patch("subprocess.run") as run, pytest.raises(SecurityError):
            ShellExecutor().execute(["rm", "-rf", "/"])

        run.assert_not_called()


class TestRefusedCommands:
    @pytest.mark.parametrize(
        ("command", "message"),
        [
            ("otfccdump font.ttf", "String commands not allowed"),
            (123, "Command must be a list"),
            (None, "Command must be a list"),
            (["otfccdump", 123], "All command arguments must be strings"),
            (["otfccdump", None], "All command arguments must be strings"),
            ([], "Command must not be empty"),
            (["non_existent_command_12345"], "Command not in allowlist"),
            (["rm", "-rf", "/"], "Command not in allowlist"),
            (["jq", ".glyf", "font.json"], "Command not in allowlist"),
            (["echo", "hello"], "Command not in allowlist"),
            (["cat", "tmp/json/template.json"], "Command not in allowlist"),
            (["sleep", "5"], "Command not in allowlist"),
            (["python", "-m", "mengshen.cli.main"], "Command not in allowlist"),
            (["python3", "-m", "pytest", "tests/unit"], "Command not in allowlist"),
            (["otfccdump", "a && b"], "Dangerous shell operator '&&'"),
            (["otfccdump", "a; b"], "Dangerous shell operator ';'"),
            (["otfccdump", "a || b"], r"Dangerous shell operator '\|\|'"),
            (["otfccdump", "a | b"], r"Dangerous shell operator '\|'"),
            (["otfccdump", "`id`"], "Dangerous shell operator '`'"),
            (["otfccdump", "$(id)"], r"Dangerous shell operator '\$\('"),
        ],
    )
    def test_refuses(self, command, message):
        with pytest.raises(SecurityError, match=message):
            validate_command(command)

    @pytest.mark.parametrize(
        "command",
        [
            ["otfccdump", "-o", "tmp/json/template.json", "--ugly", "font.ttf"],
            ["otfccbuild", "tmp/json/font.json", "-o", "outputs/font.ttf"],
            ["/usr/local/bin/otfccbuild", "font.json", "-o", "font.ttf"],
            ["otfccdump", "--format", "v2", "-o", "tmp/json/template", "font.ttf"],
            ["otfccdump", "--version"],
        ],
    )
    def test_allows(self, command):
        validate_command(command)
