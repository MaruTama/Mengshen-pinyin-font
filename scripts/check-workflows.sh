#!/usr/bin/env bash
# Checks the GitHub Actions workflows in .github/workflows/ and the Dependabot
# configuration (.github/dependabot.yml, zizmor only).
#
#   scripts/check-workflows.sh
#
# actionlint finds mistakes (unknown keys, bad expressions, retired action
# versions) and runs shellcheck on each `run:` script. zizmor finds unsafe patterns: an action not pinned to a commit, a
# checkout that keeps its credentials, a job with more permissions than it
# needs, untrusted input in a script. An exception goes on the offending line
# as `# zizmor: ignore[rule]` with its reason.
#
# The pre-commit hook (lefthook.yml) and CI (.github/workflows/code-quality.yml)
# call this script. The tools are pinned in the dev extra: install with
# `uv sync --all-extras`.
set -euo pipefail

cd "$(dirname "$0")/.."

for tool in actionlint zizmor shellcheck; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "$tool is not installed. Run: uv sync --all-extras" >&2
    exit 2
  fi
done

# actionlint runs shellcheck (from the dev extra) on each `run:` script.
# -pyflakes=: the same result whether or not pyflakes is on PATH
actionlint -pyflakes=
# --offline: no GitHub API calls, so no token is needed
zizmor --offline .github/workflows .github/dependabot.yml
