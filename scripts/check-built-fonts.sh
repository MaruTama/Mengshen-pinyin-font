#!/usr/bin/env bash
# Built-font gate: every reading shows and the GSUB parses.
#
#   scripts/check-built-fonts.sh [--fonts-dir DIR] [STYLE ...]
#
# STYLE is serif, handwritten or sans (default: all three). The fonts are
# DIR/Mengshen-Serif.ttf, DIR/Mengshen-Handwritten.ttf and
# DIR/Mengshen-Sans.ttf (DIR defaults to outputs/). For each requested style
# it runs
#   1. tests/integration/test_built_font_gsub.py (GSUB parses, aalt covers the
#      homographs), and
#   2. yomilint check with that style's baseline (a missing reading is an ERROR).
# A missing font is a failure, and so is a skipped test: a gate that skips is
# not a gate. It installs nothing: it needs python with only fonttools,
# uharfbuzz >= 0.56.3 and pytest on PATH (override with PYTHON=...).
set -u

root="$(cd "$(dirname "$0")/.." && pwd)"
python_bin="${PYTHON:-python}"
fonts_dir="$root/outputs"
styles=()

while [ $# -gt 0 ]; do
  case "$1" in
    --fonts-dir)
      [ $# -ge 2 ] || { echo "error: --fonts-dir needs a directory" >&2; exit 2; }
      fonts_dir="$(cd "$2" 2>/dev/null && pwd)" || { echo "error: no such directory: $2" >&2; exit 2; }
      shift 2 ;;
    serif|handwritten|sans) styles+=("$1"); shift ;;
    *) echo "usage: $0 [--fonts-dir DIR] [serif|handwritten|sans ...]" >&2; exit 2 ;;
  esac
done
[ ${#styles[@]} -gt 0 ] || styles=(serif handwritten sans)

failed=0
for style in "${styles[@]}"; do
  case "$style" in
    serif)   name=Mengshen-Serif;   select=Serif ;;
    handwritten) name=Mengshen-Handwritten; select=Handwritten ;;
    sans) name=Mengshen-Sans; select=Sans ;;
  esac
  font="$fonts_dir/$name.ttf"
  echo "== $style: $font"
  if [ ! -f "$font" ]; then
    echo "FAIL [$style] font file missing: $font"
    failed=1
    continue
  fi

  # --noconftest: tests/conftest.py imports the build package, whose
  # dependencies the gate does not need and the CI runner does not install.
  out="$(cd "$root" && MENGSHEN_FONT_DIR="$fonts_dir" "$python_bin" -m pytest \
    tests/integration/test_built_font_gsub.py -k "$select" -q --noconftest -p no:cacheprovider 2>&1)"
  rc=$?
  echo "$out" | tail -n 15
  if [ $rc -ne 0 ]; then
    echo "FAIL [$style] check 1/2 built-font GSUB test (test_built_font_gsub.py)"
    failed=1
  elif echo "$out" | grep -q "skipped"; then
    echo "FAIL [$style] check 1/2 built-font GSUB test skipped; a skip is not a pass"
    failed=1
  fi

  if ! (cd "$root/tools/yomilint" && "$python_bin" -m yomilint check "$font" --spec mengshen.toml \
    --baseline "baselines/$name.json"); then
    echo "FAIL [$style] check 2/2 yomilint (readings, phrases, geometry)"
    failed=1
  fi
done

if [ $failed -ne 0 ]; then
  echo "BUILT FONT CHECK FAILED"
  exit 1
fi
echo "BUILT FONT CHECK PASSED (${styles[*]})"
