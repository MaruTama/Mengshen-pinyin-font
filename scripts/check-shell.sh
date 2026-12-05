#!/usr/bin/env bash
# Checks every tracked shell script (*.sh) with shellcheck.
#
#   scripts/check-shell.sh
#
# An exception goes on the line above the offending one as
# `# shellcheck disable=SC2086` (the rule number) with its reason. The `run:` scripts inside the
# workflows are checked by scripts/check-workflows.sh, where actionlint calls
# the same tool.
#
# The pre-commit hook (lefthook.yml) and CI (.github/workflows/code-quality.yml)
# call this script. shellcheck is pinned in the dev extra: install with
# `uv sync --all-extras`.
set -euo pipefail

cd "$(dirname "$0")/.."

if ! command -v shellcheck >/dev/null 2>&1; then
  echo "shellcheck is not installed. Run: uv sync --all-extras" >&2
  exit 2
fi

git ls-files -z -- '*.sh' | xargs -0 shellcheck
echo "shellcheck: $(git ls-files -- '*.sh' | wc -l | tr -d ' ') scripts checked"
