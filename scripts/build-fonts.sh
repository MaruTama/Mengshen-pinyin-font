#!/usr/bin/env bash
# Build the fonts into outputs/ from the data and base fonts in this checkout.
#
#   scripts/build-fonts.sh [han_serif|handwritten ...]    (default: both)
#
# CI and the release workflow build the fonts with this script, so a local
# build takes the same steps:
#   1. regenerate outputs/merged-mapping-table.txt and outputs/duoyinzi_*,
#   2. for each style, dump the base font to tmp/json/ (make_template_jsons,
#      retrieve_latin_alphabet) and build outputs/Mengshen-<Style>.ttf.
#
# It needs python with the project's dependencies (uv sync) and jq on PATH
# (override python with PYTHON=...). otfcc-rs comes from scripts/otfcc-rs.sh.
# The template step rewrites the tracked tmp/json/template_main_<style>.json:
# run `git checkout -- tmp/json` afterwards unless you mean to commit them.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
python_bin="${PYTHON:-python}"
styles=()

for arg in "$@"; do
  case "$arg" in
    han_serif|handwritten) styles+=("$arg") ;;
    *) echo "usage: $0 [han_serif|handwritten ...]" >&2; exit 2 ;;
  esac
done
[ ${#styles[@]} -gt 0 ] || styles=(han_serif handwritten)

command -v jq >/dev/null 2>&1 || { echo "jq is not on PATH (docs/dev/BUILD.md)" >&2; exit 1; }
[ -f "$root/res/pinyin-data/pinyin.txt" ] || {
  echo "res/pinyin-data is empty: run git submodule update --init res/pinyin-data" >&2
  exit 1
}

otfcc_bin="$("$root/scripts/otfcc-rs.sh")"
export PATH="$otfcc_bin:$PATH"
export PYTHONPATH="$root/src"
cd "$root"
mkdir -p outputs tmp/json

echo "== tables"
(cd res/phonics/unicode_mapping_table && "$python_bin" make_unicode_pinyin_map_table.py)
"$python_bin" res/phonics/duo_yin_zi/scripts/make_pattern_table.py

for style in "${styles[@]}"; do
  echo "== $style"
  "$python_bin" -m refactored.scripts.make_template_jsons --style "$style"
  "$python_bin" -m refactored.scripts.retrieve_latin_alphabet --style "$style"
  "$python_bin" -m refactored.cli.main -t "$style"
done

ls -l outputs/*.ttf
