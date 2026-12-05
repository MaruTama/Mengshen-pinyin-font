#!/bin/sh
# Build both fonts from the working tree and check phrase interference.
# Usage: sh .claude/skills/phrase-interference/scripts/run.sh [check.py options]
# The fonts stay in .claude/tmp/phrase-interference/<time>/ (gitignored).
set -eu

cd "$(git rev-parse --show-toplevel)"
PATH="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin:$PATH"
OTFCC_BIN="${OTFCC_BIN:-$(sh .claude/skills/verify/scripts/otfcc.sh)}"
LC_ALL=en_US.UTF-8
export PATH OTFCC_BIN LC_ALL

out="$PWD/.claude/tmp/phrase-interference/$(date +%Y%m%d-%H%M%S)"
templates="$HOME/.cache/mengshen-verify/templates-$(git rev-parse HEAD:res/fonts | cut -c1-12)"
python .claude/skills/reading-triage/scripts/phrase_check.py build . \
  --out "$out" --template-cache "$templates"
python .claude/skills/phrase-interference/scripts/check.py --fonts "$out" "$@"
