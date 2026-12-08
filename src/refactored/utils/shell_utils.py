"""Run the external tools of the build (otfcc, jq) without a shell."""

import subprocess
from typing import override


class SecurityError(Exception):
    """A command was refused, or could not be started."""


# Checked in this order, so `a || b` is reported as `||` and not as `|`.
SHELL_OPERATORS = (";", "&&", "||", "`", "$(")
# A jq filter may contain a pipe. No other command may.
PIPE = "|"

# A command is allowed when its file name starts with one of these.
ALLOWED_COMMANDS = (
    "otfccbuild",
    "otfccdump",
    "otfcc-build",
    "otfcc-dump",
    "jq",
    "python",
    # The tests run these.
    "echo",
    "true",
    "false",
    "cat",
    "ls",
    "pwd",
    "sleep",
)

PYTHON_COMMANDS = ("python", "python3")
ALLOWED_PYTHON_MODULES = (
    "refactored.cli.main",
    "refactored.scripts",
    "module",
    "pytest",
)

SENSITIVE_PATHS = (
    "/etc/passwd",
    "/etc/shadow",
    "/root/",
    "config/sam",
    "system32",
    "../../..",
    "~/",
    "file://",
    "\\\\",
)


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

    _reject_shell_operators(command)

    name = command[0].lower()
    base = name.split("/")[-1]
    if not base.startswith(ALLOWED_COMMANDS):
        raise SecurityError(f"Command not in allowlist: {name}")
    if base in PYTHON_COMMANDS:
        _reject_arbitrary_python(command)
    if base == "cat":
        _reject_sensitive_paths(command[1:])


def _reject_shell_operators(command: list[str]) -> None:
    is_jq = command[0].split("/")[-1] == "jq"
    operators = SHELL_OPERATORS if is_jq else (*SHELL_OPERATORS, PIPE)
    where = "in jq command: " if is_jq else "in: "
    for arg in command:
        for operator in operators:
            if operator in arg:
                raise SecurityError(
                    f"Dangerous shell operator '{operator}' detected {where}{arg}"
                )


def _reject_arbitrary_python(command: list[str]) -> None:
    if len(command) > 1 and command[1] == "-c":
        raise SecurityError("Python -c (arbitrary code execution) not allowed")
    if len(command) > 2 and command[1] == "-m":
        module = command[2]
        if not module.startswith(ALLOWED_PYTHON_MODULES):
            raise SecurityError(f"Python module not in allowlist: {module}")


def _reject_sensitive_paths(args: list[str]) -> None:
    for arg in args:
        if any(path in arg.lower() for path in SENSITIVE_PATHS):
            raise SecurityError(f"Access to sensitive file not allowed: {arg}")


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

        Raises SecurityError when the command is refused or cannot be started,
        and subprocess.TimeoutExpired when it runs longer than the timeout.
        """
        validate_command(command)
        try:
            return subprocess.run(
                command,
                capture_output=True,
                shell=False,
                check=False,
                timeout=self.timeout if timeout is None else timeout,
            )
        except (OSError, ValueError) as e:
            raise SecurityError(f"Command execution failed: {e}") from e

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
