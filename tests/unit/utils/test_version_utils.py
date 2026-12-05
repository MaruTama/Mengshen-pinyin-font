"""Tests for version utility functions."""

import tomllib
from pathlib import Path
from unittest.mock import mock_open, patch

import pytest

from refactored.utils.version_utils import (
    font_revision,
    font_version,
    get_project_version,
)


def _pyproject_version() -> str:
    root = Path(__file__).resolve().parents[3]
    with open(root / "pyproject.toml", "rb") as f:
        version = tomllib.load(f)["project"]["version"]
    assert isinstance(version, str)
    return version


class TestGetProjectVersion:
    """Test get_project_version function."""

    def test_get_project_version_from_pyproject_toml(self) -> None:
        """Test that version is loaded from pyproject.toml."""
        assert get_project_version() == _pyproject_version()

    def test_checkout_version_wins_over_installed_metadata(self) -> None:
        """A release bumps pyproject.toml; an older editable install must not hide it."""
        with patch("refactored.utils.version_utils.version", return_value="0.0.1"):
            assert get_project_version() == _pyproject_version()

    def test_get_project_version_with_mock_content(self) -> None:
        """Test version parsing from mock pyproject.toml content."""
        mock_content = """
[project]
name = "test-project"
version = "1.5.3"
description = "Test project"
"""

        with patch("pathlib.Path.exists", return_value=True):
            with patch("pathlib.Path.read_text", return_value=mock_content):
                version = get_project_version()
                assert version == "1.5.3"

    def test_get_project_version_fallback_when_file_not_found(self) -> None:
        """Test fallback behavior when pyproject.toml is not found."""
        with (
            patch("pathlib.Path.exists", return_value=False),
            patch(
                "refactored.utils.version_utils.version",
                side_effect=ModuleNotFoundError("Not installed"),
            ),
        ):
            version = get_project_version()
            assert version == "2.0.0"

    def test_get_project_version_fallback_when_parsing_fails(self) -> None:
        """Test fallback behavior when version parsing fails."""
        mock_content = """
[project]
name = "test"
# No version field
"""

        with patch("pathlib.Path.exists", return_value=True):
            with patch("pathlib.Path.read_text", return_value=mock_content):
                with patch(
                    "refactored.utils.version_utils.version",
                    side_effect=ModuleNotFoundError("Not installed"),
                ):
                    version = get_project_version()
                    assert version == "2.0.0"


class TestFontVersion:
    """A project version maps to one font version, and no two share one."""

    @pytest.mark.parametrize(
        ("project", "font"),
        [
            ("2.0.0", "2.000"),
            ("2.0.1", "2.001"),
            ("2.0.10", "2.010"),
            ("2.1.0", "2.100"),
            ("2.9.99", "2.999"),
            ("10.3.12", "10.312"),
        ],
    )
    def test_minor_and_patch_fill_three_decimals(self, project: str, font: str) -> None:
        assert font_version(project) == font

    def test_no_two_project_versions_share_a_font_version(self) -> None:
        versions = [f"2.{minor}.{patch}" for minor in range(10) for patch in range(100)]
        assert len({font_version(v) for v in versions}) == len(versions)
        assert len({font_revision(v) for v in versions}) == len(versions)

    def test_revision_is_the_number_the_name_table_shows(self) -> None:
        assert font_revision("2.0.1") == 2.001
        assert font_revision("2.1.0") == 2.1

    @pytest.mark.parametrize(
        "project", ["2.10.0", "2.0.100", "2.0", "3", "", "invalid", "2.0.x", "2.-1.0"]
    )
    def test_a_version_that_does_not_fit_is_rejected(self, project: str) -> None:
        with pytest.raises(ValueError):
            font_version(project)


class TestFontCarriesTheProjectVersion:
    """Both styles name the version of pyproject.toml."""

    def test_name_tables_show_the_font_version(self) -> None:
        from refactored.config.font_name_tables import HAN_SERIF, HANDWRITTEN

        expected = font_version(_pyproject_version())
        for table in (HAN_SERIF, HANDWRITTEN):
            shown = [e["nameString"] for e in table if e["nameID"] == 5]
            assert shown
            assert set(shown) == {f"Version {expected}"}
            unique_ids = [e["nameString"] for e in table if e["nameID"] == 3]
            assert unique_ids
            assert all(u.startswith(f"{expected};") for u in unique_ids)
