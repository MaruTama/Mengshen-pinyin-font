#!/usr/bin/env bash
# Security checks: bandit on src/refactored, then pip-audit on the installed
# dependencies. lefthook (pre-push, with --no-audit) and
# .github/workflows/code-quality.yml both call this.
#
#   scripts/check-security.sh             # bandit and pip-audit
#   scripts/check-security.sh --no-audit  # bandit only (no network needed)
set -euo pipefail

cd "$(dirname "$0")/.."

python -m bandit -r src/refactored/ -c bandit.yaml -q

if [ "${1:-}" != "--no-audit" ]; then
  # The project itself is an editable install and is not on PyPI.
  python -m pip_audit --skip-editable --progress-spinner off
fi
