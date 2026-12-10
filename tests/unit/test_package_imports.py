"""Importing one helper module does not load the whole font build.

The webapp and the phonics scripts import single modules such as
`mengshen.utils.pinyin_utils`. If a package `__init__.py` re-exports the CLI or
the builder, every such import pays for loading them, and an import cycle
anywhere in the build breaks code that never uses it.
"""

import os
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src"


def test_importing_pinyin_utils_does_not_load_the_build():
    code = (
        "import sys, mengshen.utils.pinyin_utils\n"
        "print(sorted(m for m in sys.modules"
        " if m.startswith(('mengshen.cli', 'mengshen.generation'))))"
    )
    env = {**os.environ, "PYTHONPATH": str(SRC)}
    out = subprocess.run(
        [sys.executable, "-c", code],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert out.stdout.strip() == "[]"
