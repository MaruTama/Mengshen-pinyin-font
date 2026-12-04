# -*- coding: utf-8 -*-
"""scripts/check_pr_title.py のテスト。

PR はスカッシュでマージするので、PR の題名が master のコミットになる。
release-please はその型で変更履歴と次の版を決める。知らない型の題名は
変更履歴から黙って落ちる。
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
SCRIPT = PROJECT_ROOT / "scripts" / "check_pr_title.py"
CONFIG = PROJECT_ROOT / "release-please-config.json"


def check(title: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), title],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(
    "title",
    [
        "fix(version): give every project version its own font version",
        "data(phrases): add 差点儿",
        "ci: check the built fonts before the release is created",
        "feat(cli)!: drop the legacy flag",
        "chore(master): release 2.0.1",
        "chore(deps-dev): bump postcss-selector-parser from 6.1.4 to 6.1.6 in /webapp/frontend",
    ],
)
def test_accepts_a_title_release_please_can_file(title):
    result = check(title)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    "title",
    [
        "Fix the handwritten baseline",
        "fix handwritten baseline",
        "bugfix(version): map the version",
        "Fix(version): map the version",
        "fix(version):map the version",
        "fix(version): ",
        "DO NOT MERGE: show the built-font gate failing (reverts #124)",
    ],
)
def test_rejects_a_title_release_please_would_drop(title):
    result = check(title)
    assert result.returncode == 1
    assert "type(scope): subject" in result.stderr


def test_every_type_in_the_release_config_is_accepted():
    sections = json.loads(CONFIG.read_text(encoding="utf-8"))["changelog-sections"]
    for section in sections:
        result = check(f"{section['type']}: subject")
        assert result.returncode == 0, section["type"]


def test_the_error_lists_the_types_from_the_release_config():
    result = check("bugfix: something")
    assert "data" in result.stderr and "yomilint" in result.stderr
