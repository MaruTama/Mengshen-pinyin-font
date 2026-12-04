# -*- coding: utf-8 -*-
"""The console script in pyproject.toml must point at something importable."""

from __future__ import annotations

import importlib
import tomllib
from pathlib import Path
from typing import cast

PYPROJECT = Path(__file__).resolve().parents[3] / "pyproject.toml"


def console_scripts() -> dict[str, str]:
    with PYPROJECT.open("rb") as handle:
        scripts = tomllib.load(handle)["project"]["scripts"]
    assert isinstance(scripts, dict)
    return cast(dict[str, str], scripts)


def test_mengshen_font_points_at_a_callable() -> None:
    module_name, _, attribute = console_scripts()["mengshen-font"].partition(":")

    target = getattr(importlib.import_module(module_name), attribute)

    assert callable(target)


def test_mengshen_font_is_the_cli_main() -> None:
    from refactored.cli.main import main

    module_name, _, attribute = console_scripts()["mengshen-font"].partition(":")

    assert getattr(importlib.import_module(module_name), attribute) is main
