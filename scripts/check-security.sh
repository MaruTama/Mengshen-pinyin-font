#!/usr/bin/env bash
# Security checks: bandit on src/mengshen, then pip-audit on the installed
# dependencies. hk (pre-push, with --no-audit) and
# .github/workflows/code-quality.yml both call this.
#
#   scripts/check-security.sh             # bandit and pip-audit
#   scripts/check-security.sh --no-audit  # bandit only (no network needed)
set -euo pipefail

cd "$(dirname "$0")/.."

python -m bandit -r src/mengshen/ -c bandit.yaml -q

if [ "${1:-}" != "--no-audit" ]; then
  # The project itself is an editable install and is not on PyPI.
  #
  # The four ignored reports are on orjson 3.13.0, the newest release, and
  # have no fixed version yet (checked 2026-12-11). The build serializes only
  # the fonts and tables the user chose. Remove each line once a fixed orjson
  # is in uv.lock.
  python -m pip_audit --skip-editable --progress-spinner off \
    --ignore-vuln PYSEC-2026-4403 \
    --ignore-vuln PYSEC-2026-4404 \
    --ignore-vuln PYSEC-2026-4405 \
    --ignore-vuln PYSEC-2026-4406
fi
