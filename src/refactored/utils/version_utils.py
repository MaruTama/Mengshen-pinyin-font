# -*- coding: utf-8 -*-
"""Version utility functions for font metadata and project version management."""

from __future__ import annotations

import re
from importlib.metadata import version
from pathlib import Path


def get_project_version() -> str:
    """Get the project version.

    A source checkout's pyproject.toml wins: a release bumps it, and an
    editable install keeps the version it was installed with. An installed
    package without the file falls back to its metadata.

    Examples:
        >>> get_project_version()  # doctest: +SKIP
        "2.0.0"
    """
    # utils -> refactored -> src -> project_root
    pyproject_path = Path(__file__).parent.parent.parent.parent / "pyproject.toml"
    try:
        if pyproject_path.exists():
            content = pyproject_path.read_text(encoding="utf-8")
            match = re.search(r'version\s*=\s*["\']([^"\']+)["\']', content)
            if match:
                return match.group(1)
    except (OSError, UnicodeDecodeError):
        pass

    try:
        pkg_version = version("mengshen-pinyin-font")
        if pkg_version:
            return pkg_version
    except (ImportError, OSError):
        # Package not installed or metadata not accessible
        pass

    # Final fallback
    return "2.0.0"


def parse_version_to_float(version_str: str | None) -> float:
    """Convert semantic version string to float for font metadata.

    Args:
        version_str: Semantic version string (e.g., "2.0.0", "1.04", "2.0.1") or None

    Returns:
        Float representation including patch version (e.g., "2.0.1" -> 2.01)

    Examples:
        >>> parse_version_to_float("2.0.0")
        2.0
        >>> parse_version_to_float("2.0.1")
        2.01
        >>> parse_version_to_float("1.04")
        1.04
        >>> parse_version_to_float("3")
        3.0
        >>> parse_version_to_float("invalid")
        1.0
        >>> parse_version_to_float(None)
        1.0
    """
    # Handle None input
    if version_str is None:
        return 1.0

    try:
        # Split version and include patch version
        parts = version_str.split(".")
        if len(parts) >= 3:
            # Include patch version: "2.0.1" -> 2.01
            major = int(parts[0])
            minor = int(parts[1])
            patch = int(parts[2])
            # Format as font-appropriate version: 2.01
            if patch == 0:
                return float(f"{major}.{minor}")
            return float(f"{major}.{minor:01d}{patch}")
        if len(parts) >= 2:
            return float(f"{parts[0]}.{parts[1]}")
        if len(parts) == 1:
            return float(parts[0])
        return 1.0  # fallback
    except (ValueError, IndexError, AttributeError):
        return 1.0  # fallback
