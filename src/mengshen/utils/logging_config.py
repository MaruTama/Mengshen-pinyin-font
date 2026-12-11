"""How the command line entry points print their log."""

import logging
import sys


def setup_logging(verbose: bool = False) -> None:
    """Print INFO and above to stdout as `LEVEL: message`; DEBUG too when verbose."""
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
        stream=sys.stdout,
        force=True,
    )
