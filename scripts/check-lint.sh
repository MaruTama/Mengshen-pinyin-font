#!/usr/bin/env bash
# Lint and format check with Ruff, configured in pyproject.toml ([tool.ruff]).
#
#   scripts/check-lint.sh [--fix] [PATH ...]
#
# Without PATH it covers the repository. --fix applies the safe fixes and
# formats instead of only reporting. The pre-commit and pre-push hooks
# (lefthook.yml) and CI (.github/workflows/code-quality.yml, yomilint.yml) all
# call this script, so a commit and a pull request are checked by the same
# command. Ruff is pinned in the dev extra: install with `uv sync --all-extras`.
set -euo pipefail

cd "$(dirname "$0")/.."

if ! python -m ruff --version >/dev/null 2>&1; then
  echo "ruff is not installed for $(command -v python). Run: uv sync --all-extras" >&2
  exit 2
fi

if [ "${1:-}" = "--fix" ]; then
  shift
  status=0
  python -m ruff check --fix "$@" || status=$?
  python -m ruff format "$@"
  exit "$status"
else
  python -m ruff check "$@"
  python -m ruff format --check "$@"
fi
