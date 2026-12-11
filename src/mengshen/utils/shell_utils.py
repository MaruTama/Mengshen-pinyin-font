"""Run the external tools of the build (otfcc) without a shell."""

import subprocess
from typing import override


class SecurityError(Exception):
    """A command was refused."""


# Checked in this order, so `a || b` is reported as `||` and not as `|`.
SHELL_OPERATORS = (";", "&&", "||", "`", "$(", "|")

# A command is allowed when its file name starts with one of these.
ALLOWED_COMMANDS = ("otfccbuild", "otfccdump", "otfcc-build", "otfcc-dump")


def validate_command(command: object) -> None:
    """Raise SecurityError unless `command` is a list this build may run."""
    if isinstance(command, str):
        raise SecurityError("String commands not allowed - use list format")
    if not isinstance(command, list):
        raise SecurityError("Command must be a list of strings")
    if not all(isinstance(arg, str) for arg in command):
        raise SecurityError("All command arguments must be strings")
    if not command:
        raise SecurityError("Command must not be empty")

    for arg in command:
        for operator in SHELL_OPERATORS:
            if operator in arg:
                raise SecurityError(
                    f"Dangerous shell operator '{operator}' detected in: {arg}"
                )

    name = command[0].lower()
    if not name.split("/")[-1].startswith(ALLOWED_COMMANDS):
        raise SecurityError(f"Command not in allowlist: {name}")


class CommandFailedError(subprocess.CalledProcessError):
    """A command ran and exited with a non-zero status.

    `stderr` is what the command wrote there, as text.
    """

    @override
    def __str__(self) -> str:
        detail = self.stderr or "no error output"
        return f"{self.cmd[0]} exited with status {self.returncode}: {detail}"


class ShellExecutor:
    """Runs an allowed command and returns what it printed, as bytes."""

    def __init__(self, timeout: int = 300):
        self.timeout = timeout

    def execute(
        self, command: list[str], timeout: int | None = None
    ) -> subprocess.CompletedProcess[bytes]:
        """Run `command`. A non-zero exit status is returned, not raised.

        Raises SecurityError when the command is refused, FileNotFoundError
        when it is not installed, and subprocess.TimeoutExpired when it runs
        longer than the timeout.
        """
        validate_command(command)
        return subprocess.run(
            command,
            capture_output=True,
            shell=False,
            check=False,
            timeout=self.timeout if timeout is None else timeout,
        )

    def run(
        self, command: list[str], timeout: int | None = None
    ) -> subprocess.CompletedProcess[bytes]:
        """Run `command` as execute() does, and raise when it fails.

        Raises CommandFailedError when the exit status is not zero.
        """
        result = self.execute(command, timeout)
        if result.returncode != 0:
            stderr = result.stderr or b""
            if isinstance(stderr, bytes):
                stderr = stderr.decode("utf-8", "ignore")
            raise CommandFailedError(result.returncode, command, stderr=stderr.strip())
        return result
