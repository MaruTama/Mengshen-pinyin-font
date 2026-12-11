"""Importing one helper module does not load the whole font build.

The webapp and the phonics scripts import single modules such as
`mengshen.utils.pinyin_utils`. If a package `__init__.py` re-exports the CLI or
the builder, every such import pays for loading them, and an import cycle
anywhere in the build breaks code that never uses it.
"""

import ast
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


def _package_imports() -> dict[str, set[str]]:
    """For each package of mengshen, the other packages its modules import."""
    package_root = SRC / "mengshen"
    imports: dict[str, set[str]] = {}
    for path in package_root.rglob("*.py"):
        parts = path.relative_to(package_root).with_suffix("").parts
        package = parts[0]
        here = list(parts[:-1])
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.ImportFrom):
                continue
            if node.level:
                base = here[: len(here) - node.level + 1]
                target = base + (node.module.split(".") if node.module else [])
            elif node.module and node.module.startswith("mengshen."):
                target = node.module.split(".")[1:]
            else:
                continue
            if target and target[0] != package:
                imports.setdefault(package, set()).add(target[0])
    return imports


def test_no_two_packages_import_each_other():
    imports = _package_imports()

    def reaches(start: str, goal: str, seen: set[str]) -> bool:
        for nxt in imports.get(start, set()) - seen:
            if nxt == goal or reaches(nxt, goal, seen | {nxt}):
                return True
        return False

    cycles = sorted(p for p in imports if reaches(p, p, set()))
    assert cycles == []
