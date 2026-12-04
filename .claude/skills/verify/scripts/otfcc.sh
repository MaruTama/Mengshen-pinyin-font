#!/bin/sh
# Print the directory that holds otfcc-rs otfccbuild/otfccdump at the commit
# docker/Dockerfile pins (ARG OTFCC_RS_REF), building it once if needed.
#
#   OTFCC_BIN="$(sh .claude/skills/verify/scripts/otfcc.sh)"
#
# Cache: ${MENGSHEN_VERIFY_CACHE:-$HOME/.cache/mengshen-verify}/otfcc-rs-<sha>.
# Progress goes to stderr; stdout is only the bin dir. Run from the repo root.
# caryll otfcc 0.10.4 (Homebrew otfcc-mac64) writes a GSUB fontTools cannot
# read, so a bare `otfccbuild` on PATH is never used.
set -eu

case "${1:-}" in
-h | --help)
  sed -n '2,10p' "$0"
  exit 0
  ;;
esac

sha=$(sed -n 's/^ARG OTFCC_RS_REF=\([0-9a-f]\{40\}\).*/\1/p' docker/Dockerfile)
[ -n "$sha" ] || {
  echo "no ARG OTFCC_RS_REF=<sha> in docker/Dockerfile (run from the repo root)" >&2
  exit 2
}
dir="${MENGSHEN_VERIFY_CACHE:-$HOME/.cache/mengshen-verify}/otfcc-rs-$sha"
bin="$dir/target/release"

if [ ! -x "$bin/otfccbuild" ] || [ ! -x "$bin/otfccdump" ]; then
  echo "building otfcc-rs $sha in $dir" >&2
  if [ ! -d "$dir/.git" ]; then
    mkdir -p "$(dirname "$dir")"
    git clone -q https://github.com/MaruTama/otfcc-rs.git "$dir" >&2
  fi
  git -C "$dir" checkout -q "$sha" >&2
  # rust-toolchain.toml in otfcc-rs pins the toolchain. On an arm64 Mac whose
  # rustup proxies are x86_64 ("bad CPU type"), use the native toolchain dir.
  cargo=cargo
  ver=$(sed -n 's/^channel *= *"\(.*\)"/\1/p' "$dir/rust-toolchain.toml" 2>/dev/null || true)
  native="$HOME/.rustup/toolchains/$ver-aarch64-apple-darwin/bin"
  if [ "$(uname -sm)" = "Darwin arm64" ] && [ -n "$ver" ] && [ -x "$native/cargo" ]; then
    cargo="$native/cargo"
    PATH="$native:$PATH"
    export PATH
  fi
  (cd "$dir" && "$cargo" build -q --release --locked) >&2
fi

"$bin/otfccbuild" --version >/dev/null 2>&1 || {
  echo "$bin/otfccbuild does not run" >&2
  exit 1
}
echo "$bin"
