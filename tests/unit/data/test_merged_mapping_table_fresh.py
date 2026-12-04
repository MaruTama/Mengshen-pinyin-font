# -*- coding: utf-8 -*-
"""outputs/merged-mapping-table.txt is what the generator makes from the sources.

The table is generated from overwrite.txt, the two download tables and the
res/pinyin-data submodule. This regenerates it with the real script in a temp
tree and compares it with the committed file, so an edit to overwrite.txt (or a
moved submodule pointer) without a regeneration fails here.
"""

from __future__ import annotations

import difflib
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT_DIR = ROOT / "res" / "phonics" / "unicode_mapping_table"
SCRIPT = SCRIPT_DIR / "make_unicode_pinyin_map_table.py"
DOWNLOADS = ROOT / "res" / "download_unicode_tables"
PINYIN_TXT = ROOT / "res" / "pinyin-data" / "pinyin.txt"
COMMITTED = ROOT / "outputs" / "merged-mapping-table.txt"

pytestmark = pytest.mark.skipif(
    not PINYIN_TXT.exists(),
    reason="res/pinyin-data submodule is not checked out",
)


def _regenerate(tmp_path: Path) -> str:
    """Run the generator against a copy of the tree layout it expects.

    The script resolves every path relative to its working directory, so a temp
    tree with the same shape keeps the real outputs/ untouched.
    """
    work = tmp_path / "res" / "phonics" / "unicode_mapping_table"
    work.mkdir(parents=True)
    (work / "overwrite.txt").write_bytes((SCRIPT_DIR / "overwrite.txt").read_bytes())
    (tmp_path / "outputs").mkdir()
    (tmp_path / "res" / "download_unicode_tables").symlink_to(DOWNLOADS)
    (tmp_path / "res" / "pinyin-data").symlink_to(PINYIN_TXT.parent)

    subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=work,
        check=True,
        capture_output=True,
        text=True,
    )
    return (tmp_path / "outputs" / "merged-mapping-table.txt").read_text(
        encoding="utf-8"
    )


def test_committed_merged_mapping_table_matches_generator(tmp_path):
    regenerated = _regenerate(tmp_path)
    committed = COMMITTED.read_text(encoding="utf-8")
    if regenerated != committed:
        diff = list(
            difflib.unified_diff(
                committed.splitlines(),
                regenerated.splitlines(),
                "committed",
                "regenerated",
                lineterm="",
                n=0,
            )
        )
        pytest.fail(
            "outputs/merged-mapping-table.txt is stale. Regenerate with "
            "`(cd res/phonics/unicode_mapping_table && "
            "python make_unicode_pinyin_map_table.py)`, then make_pattern_table.py "
            "and tools/make_duoyinzi_dictionary.py.\n" + "\n".join(diff[:20])
        )
