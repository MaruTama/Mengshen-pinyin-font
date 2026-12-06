#!/usr/bin/env bash
# Print the directory that holds the pinned otfcc-rs otfccbuild and otfccdump,
# downloading the release once if it is not there yet.
#
#   scripts/otfcc-rs.sh            # prints the directory
#   scripts/otfcc-rs.sh --tag      # prints the pinned release tag
#
# The release archive is checked against the SHA-256 recorded below, so the
# binaries cannot change without a change to this file. To move to another
# release, change TAG and both SHA-256 values (each is the content of the
# release's <archive>.sha256 file).
#
# Releases exist for Linux x64 and macOS arm64. Elsewhere, build otfcc-rs from
# source (docs/dev/BUILD.md) and set OTFCC_BIN to the directory with the two
# tools: this script then prints that directory.
#
# Cache: ${MENGSHEN_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/mengshen}/otfcc-rs/.
# Progress goes to stderr; stdout is only the directory (or the tag).
set -euo pipefail

TAG=v0.10.5
SHA256_LINUX_X64=1f129a5c3e03764c03b23aed7630b8331f8aa13d6cf63dac2cb837bd5e43084c
SHA256_MACOS_ARM64=f84717d363a4b2755681afc0066b89d4aa030cb53276fb57d261f92051aa4666

case "${1:-}" in
  --tag) echo "$TAG"; exit 0 ;;
  -h|--help) sed -n '2,18p' "$0"; exit 0 ;;
  "") ;;
  *) echo "usage: $0 [--tag]" >&2; exit 2 ;;
esac

runs() {
  [ -x "$1/otfccbuild" ] && [ -x "$1/otfccdump" ] && "$1/otfccbuild" --version >/dev/null 2>&1
}

if [ -n "${OTFCC_BIN:-}" ]; then
  runs "$OTFCC_BIN" || { echo "OTFCC_BIN=$OTFCC_BIN has no working otfccbuild and otfccdump" >&2; exit 1; }
  echo "$OTFCC_BIN"
  exit 0
fi

case "$(uname -sm)" in
  "Linux x86_64") target=x86_64-unknown-linux-gnu; sha256=$SHA256_LINUX_X64 ;;
  "Darwin arm64") target=aarch64-apple-darwin; sha256=$SHA256_MACOS_ARM64 ;;
  *)
    echo "otfcc-rs $TAG has no release for $(uname -sm)." >&2
    echo "Build it from source (docs/dev/BUILD.md) and set OTFCC_BIN to the directory with otfccbuild and otfccdump." >&2
    exit 1
    ;;
esac

dir="${MENGSHEN_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/mengshen}/otfcc-rs/$TAG-$target"

if ! runs "$dir"; then
  archive="otfcc-rs-$TAG-$target.tar.gz"
  work="$(mktemp -d)"
  trap 'rm -rf "$work"' EXIT
  echo "downloading otfcc-rs $TAG ($target)" >&2
  curl -fsSL --retry 3 -o "$work/$archive" \
    "https://github.com/MaruTama/otfcc-rs/releases/download/$TAG/$archive"
  if command -v sha256sum >/dev/null 2>&1; then
    actual="$(sha256sum "$work/$archive" | cut -d' ' -f1)"
  else
    actual="$(shasum -a 256 "$work/$archive" | cut -d' ' -f1)"
  fi
  if [ "$actual" != "$sha256" ]; then
    echo "SHA-256 of $archive is $actual, expected $sha256" >&2
    exit 1
  fi
  mkdir -p "$dir"
  tar -xzf "$work/$archive" -C "$dir"
  runs "$dir" || { echo "$dir/otfccbuild does not run" >&2; exit 1; }
fi

echo "$dir"
