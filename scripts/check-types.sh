#!/usr/bin/env bash
# Type-check the code listed under [tool.ty.src] in pyproject.toml with ty.
# With `--project tools/yomilint`, check yomilint with its own ty.toml.
# lefthook (pre-commit) and .github/workflows/code-quality.yml both call this,
# so a commit and a pull request are checked by the same command.
#
# ty reads third-party types from the environment of the `python` on PATH:
# install the dev and webapp dependencies there first
# (pip install -e ".[dev,webapp]").
set -euo pipefail

cd "$(dirname "$0")/.."

if ! python -m ty --version >/dev/null 2>&1; then
  echo "ty is not installed for $(command -v python). Run: pip install -e \".[dev,webapp]\"" >&2
  exit 2
fi

exec python -m ty check --python "$(python -c 'import sys; print(sys.prefix)')" "$@"
