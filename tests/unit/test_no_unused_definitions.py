"""Every name src/refactored defines is used by code that is not a test.

A definition that only its own tests call is dead weight: it reads as part of
the build, and the next change has to keep it working. A re-export from a
package `__init__.py` is not a use. The check is by name, so it can miss a dead
definition whose name is also used elsewhere; it does not report a live one.
"""

import ast
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = "src/refactored/"
NOT_PRODUCT = (
    "src/legacy/",
    "res/pinyin-data/",
    "tests/",
    "tools/yomilint/tests/",
    # Old web scrapers that only src/legacy uses.
    "tools/createduoyinziJson.py",
    "res/phonics/duo_yin_zi/scripts/pinyin_getter.py",
)


def _tracked_python() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "*.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return [f for f in out.stdout.split() if not f.startswith(NOT_PRODUCT)]


def _assigned_names(node: ast.stmt) -> list[str]:
    if isinstance(node, ast.Assign):
        return [t.id for t in node.targets if isinstance(t, ast.Name)]
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return [node.target.id]
    return []


def _defined_names(tree: ast.Module) -> list[str]:
    """Module-level names, and the methods, constants and fields of classes."""
    names: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            names.append(node.name)
            for member in node.body:
                if isinstance(member, ast.FunctionDef | ast.AsyncFunctionDef):
                    names.append(member.name)
                names += _assigned_names(member)
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            names.append(node.name)
        elif isinstance(node, ast.TypeAlias):
            names.append(node.name.id)
        names += _assigned_names(node)
    return [n for n in names if not (n.startswith("__") and n.endswith("__"))]


def test_every_definition_is_used_outside_the_tests():
    sources = {f: (ROOT / f).read_text(encoding="utf-8") for f in _tracked_python()}
    words: dict[str, int] = {}
    for path, text in sources.items():
        if path.startswith(PACKAGE) and path.endswith("/__init__.py"):
            continue
        for word in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text):
            words[word] = words.get(word, 0) + 1

    unused = [
        f"{path}: {name}"
        for path, text in sources.items()
        if path.startswith(PACKAGE)
        for name in _defined_names(ast.parse(text))
        if not path.endswith("/__init__.py") and words.get(name, 0) < 2
    ]

    assert unused == [], "defined but never used outside the tests:\n" + "\n".join(
        unused
    )
