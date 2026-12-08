"""Running the external tools of the build: which commands are refused, and how one runs."""

import subprocess
from unittest.mock import patch

import pytest

from mengshen.utils.shell_utils import (
    CommandFailedError,
    SecurityError,
    ShellExecutor,
    validate_command,
)


class TestRunning:
    def test_returns_what_the_command_printed(self):
        result = ShellExecutor().execute(["echo", "-n", "hello world"])

        assert result.returncode == 0
        assert result.stdout == b"hello world"

    def test_a_failing_command_is_returned_not_raised(self):
        assert ShellExecutor().execute(["false"]).returncode != 0

    def test_run_returns_the_result_of_a_command_that_succeeds(self):
        assert ShellExecutor().run(["echo", "-n", "hello"]).stdout == b"hello"

    def test_run_raises_when_the_command_fails(self):
        with pytest.raises(CommandFailedError) as raised:
            ShellExecutor().run(["false"])

        assert raised.value.returncode != 0
        assert str(raised.value).startswith("false exited with status ")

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
        completed = subprocess.CompletedProcess(["echo", "test"], 0, b"", b"")
        with patch("subprocess.run", return_value=completed) as run:
            result = ShellExecutor().execute(["echo", "test"])

        assert result is completed
        assert run.call_args.args[0] == ["echo", "test"]
        assert run.call_args.kwargs["shell"] is False
        assert run.call_args.kwargs["capture_output"] is True

    def test_the_timeout_of_one_call_replaces_the_default(self):
        completed = subprocess.CompletedProcess(["echo"], 0, b"", b"")
        with patch("subprocess.run", return_value=completed) as run:
            executor = ShellExecutor(timeout=300)
            executor.execute(["echo"])
            executor.execute(["echo"], timeout=600)

        assert [call.kwargs["timeout"] for call in run.call_args_list] == [300, 600]

    def test_a_command_that_runs_too_long_times_out(self):
        with pytest.raises(subprocess.TimeoutExpired):
            ShellExecutor().execute(["sleep", "5"], timeout=1)

    def test_a_tool_that_is_not_installed_is_reported(self):
        with (
            patch("subprocess.run", side_effect=FileNotFoundError("otfccbuild")),
            pytest.raises(SecurityError, match="Command execution failed"),
        ):
            ShellExecutor().execute(["otfccbuild", "in.json", "-o", "out.ttf"])

    def test_a_refused_command_is_not_run(self):
        with patch("subprocess.run") as run, pytest.raises(SecurityError):
            ShellExecutor().execute(["rm", "-rf", "/"])

        run.assert_not_called()


class TestRefusedCommands:
    @pytest.mark.parametrize(
        ("command", "message"),
        [
            ("echo hello", "String commands not allowed"),
            (123, "Command must be a list"),
            (None, "Command must be a list"),
            (["echo", 123], "All command arguments must be strings"),
            (["echo", None], "All command arguments must be strings"),
            ([], "Command must not be empty"),
            (["non_existent_command_12345"], "Command not in allowlist"),
            (["rm", "-rf", "/"], "Command not in allowlist"),
            (["echo", "hello && world"], "Dangerous shell operator '&&'"),
            (["echo", "hello; world"], "Dangerous shell operator ';'"),
            (["echo", "a || b"], r"Dangerous shell operator '\|\|'"),
            (["echo", "a | b"], r"Dangerous shell operator '\|'"),
            (["echo", "`id`"], "Dangerous shell operator '`'"),
            (["echo", "$(id)"], r"Dangerous shell operator '\$\('"),
            (["jq", ".glyf", "font.json"], "Command not in allowlist"),
            (["python", "-c", "print(1)"], "Python -c"),
            (["python3", "-m", "http.server"], "Python module not in allowlist"),
            (["cat", "/etc/passwd"], "Access to sensitive file not allowed"),
            (["cat", "../../../secret"], "Access to sensitive file not allowed"),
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
            ["python", "-m", "mengshen.cli.main", "-t", "han_serif"],
            ["python3", "-m", "pytest", "tests/unit"],
            ["echo", "special!@#%chars"],
            ["cat", "tmp/json/template.json"],
        ],
    )
    def test_allows(self, command):
        validate_command(command)
