"""Simplified logging configuration for the Mengshen Font project."""

import logging
import sys


def setup_logging(
    level: str = "INFO",
    verbose: bool = False,
) -> None:
    """Set up logging configuration for the application.

    Args:
        level: Base logging level (DEBUG, INFO, WARNING, ERROR)
        verbose: Enable verbose output (DEBUG level)
    """
    if verbose:
        effective_level = logging.DEBUG
    else:
        effective_level = getattr(logging, level.upper(), logging.INFO)

    formatter = logging.Formatter(fmt="%(levelname)s: %(message)s")

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(effective_level)
    console_handler.setFormatter(formatter)

    logging.basicConfig(
        level=logging.DEBUG,
        handlers=[console_handler],
        force=True,
    )


def get_logger(name: str = "mengshen") -> logging.Logger:
    """Get a logger instance.

    Args:
        name: Logger name (defaults to 'mengshen')

    Returns:
        Configured logger instance
    """
    return logging.getLogger(name)
