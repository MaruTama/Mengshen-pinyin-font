#!/usr/bin/env bash
# Fail when a change touches src/legacy/, which is frozen.
#
# Usage: scripts/check-legacy-frozen.sh <git diff arguments>
#   CI:       scripts/check-legacy-frozen.sh origin/master...HEAD
#   pre-commit: scripts/check-legacy-frozen.sh --cached
set -euo pipefail

if [ "$#" -eq 0 ]; then
  echo "usage: $0 <git diff arguments>" >&2
  exit 2
fi

touched=$(git diff --name-only "$@" -- src/legacy/)

if [ -n "$touched" ]; then
  echo "src/legacy/ is frozen. This change touches:" >&2
  # shellcheck disable=SC2001
  echo "$touched" | sed 's/^/  /' >&2
  echo "Change src/refactored/ instead." >&2
  exit 1
fi
