"""Run the external tools of the build (otfcc) without a shell."""

import subprocess
from typing import override


class CommandFailedError(subprocess.CalledProcessError):
    """A command ran and exited with a non-zero status.

    `stderr` is what the command wrote there, as text.
    """

    @override
    def __str__(self) -> str:
        detail = self.stderr or "no error output"
        return f"{self.cmd[0]} exited with status {self.returncode}: {detail}"


class ShellExecutor:
    """Runs a command and returns what it printed, as bytes."""

    def __init__(self, timeout: int = 300):
        self.timeout = timeout

    def execute(
        self, command: list[str], timeout: int | None = None
    ) -> subprocess.CompletedProcess[bytes]:
        """Run `command`. A non-zero exit status is returned, not raised.

        The arguments go to the command as they are: no shell reads them.
        Raises FileNotFoundError when the command is not installed, and
        subprocess.TimeoutExpired when it runs longer than the timeout.
        """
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
