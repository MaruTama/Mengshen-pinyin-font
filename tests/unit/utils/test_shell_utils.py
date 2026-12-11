"""Running the external tools of the build."""

import subprocess
from unittest.mock import patch

import pytest

from mengshen.utils.shell_utils import CommandFailedError, ShellExecutor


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

    def test_a_tool_that_is_not_installed_raises_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            ShellExecutor().execute(["otfccbuild-not-installed", "in.json"])

    def test_arguments_reach_the_command_as_they_are(self):
        result = ShellExecutor().run(["echo", "-n", "a;b && $(c) | `d`"])

        assert result.stdout == b"a;b && $(c) | `d`"
