"""`tmp/json` tracks a few small inputs, never the dump of a base font.

The dump of a base font is tens of thousands of glyph files under
`tmp/json/template_<style>/`. `git add -A` once committed one whose style
name `.gitignore` did not list.
"""

import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


def test_tmp_json_tracks_only_top_level_files():
    if not (ROOT / ".git").exists():
        pytest.skip("not a git checkout")
    tracked = subprocess.run(
        ["git", "ls-files", "tmp/json"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    nested = [path for path in tracked if path.count("/") > 2]
    assert nested[:5] == []
    assert len(tracked) < 20
