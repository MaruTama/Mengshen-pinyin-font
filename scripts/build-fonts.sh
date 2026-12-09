#!/usr/bin/env bash
# Build the fonts into outputs/ from the data and base fonts in this checkout.
#
#   scripts/build-fonts.sh [serif|handwritten|sans ...]    (default: all three)
#
# CI and the release workflow build the fonts with this script, so a local
# build takes the same steps:
#   1. regenerate outputs/merged-mapping-table.txt and outputs/duoyinzi_*,
#   2. for each style, dump the base font to tmp/json/template_<style>/
#      (make_template_jsons), take the pinyin letters (retrieve_latin_alphabet)
#      and build outputs/Mengshen-<Style>.ttf.
#
# The dump is kept: the next build of the same base font skips it and writes
# only the glyphs that changed. Delete tmp/json/template_<style> to start over.
#
# It needs python with the project's dependencies (uv sync; override python
# with PYTHON=...). otfcc-rs comes from scripts/otfcc-rs.sh.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
python_bin="${PYTHON:-python}"
styles=()

for arg in "$@"; do
  case "$arg" in
    serif|handwritten|sans) styles+=("$arg") ;;
    *) echo "usage: $0 [serif|handwritten|sans ...]" >&2; exit 2 ;;
  esac
done
[ ${#styles[@]} -gt 0 ] || styles=(serif handwritten sans)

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
"$python_bin" -m mengshen.phonics.make_unicode_pinyin_map_table
"$python_bin" -m mengshen.phonics.make_pattern_table

for style in "${styles[@]}"; do
  echo "== $style"
  "$python_bin" -m mengshen.scripts.make_template_jsons --style "$style"
  "$python_bin" -m mengshen.scripts.retrieve_latin_alphabet --style "$style"
  "$python_bin" -m mengshen.cli.main -t "$style"
done

ls -l outputs/*.ttf
