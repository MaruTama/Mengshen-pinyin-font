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
                declared: str = match.group(1)
                return declared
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


_PROJECT_VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)")

# The font version is "major.NNN": the minor version is the first decimal and
# the patch version the next two, so each project version maps to one font
# version as long as they fit.
MAX_MINOR = 9
MAX_PATCH = 99


def font_version(project_version: str) -> str:
    """The version the font shows (name ID 5) for a project version.

    Examples:
        >>> font_version("2.0.1")
        '2.001'
        >>> font_version("2.1.0")
        '2.100'

    Raises:
        ValueError: the version is not major.minor.patch, or its minor or
            patch does not fit. Two project versions never share a font
            version; one that would is rejected instead.
    """
    match = _PROJECT_VERSION.fullmatch(project_version)
    if match is None:
        raise ValueError(
            f"project version {project_version!r} is not major.minor.patch"
        )
    major, minor, patch = (int(part) for part in match.groups())
    if minor > MAX_MINOR or patch > MAX_PATCH:
        raise ValueError(
            f"project version {project_version} does not fit the font version "
            f"major.NNN (minor up to {MAX_MINOR}, patch up to {MAX_PATCH})"
        )
    return f"{major}.{minor * 100 + patch:03d}"


def font_revision(project_version: str) -> float:
    """head.fontRevision: the number that font_version() shows."""
    return float(font_version(project_version))
