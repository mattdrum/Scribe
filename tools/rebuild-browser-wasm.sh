#!/usr/bin/env bash
# Canonical build for the checked-in app/web viewer (not the separate Pages bundle).
set -euo pipefail

case "${1:-}" in
  --check|--write) mode="$1" ;;
  *) echo "usage: $0 --check|--write" >&2; exit 2 ;;
esac
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
toolchain="1.100.1"
target="wasm32-unknown-unknown"
scratch="$(mktemp -d)"
trap 'rm -rf -- "$scratch"' EXIT
cargo_home="$(cd -- "${CARGO_HOME:-$HOME/.cargo}" && pwd -P)"
# Normalize paths across machines and remove linker symbol/debug sections.
# Build in an empty target directory; package versions come from Cargo.lock.
unset RUSTFLAGS
export CARGO_INCREMENTAL=0 SOURCE_DATE_EPOCH=0
export CARGO_TARGET_DIR="$scratch/target"
export CARGO_ENCODED_RUSTFLAGS
CARGO_ENCODED_RUSTFLAGS="$(printf '%s\037%s\037%s\037%s\037%s' \
  "--remap-path-prefix=$root=/scribe" "--remap-path-prefix=$cargo_home=/scribe-cargo" \
  "--remap-path-prefix=$scratch=/scribe-build" "-Clink-arg=--strip-all" "-Clink-arg=--max-memory=536870912")"
cargo "+$toolchain" build --manifest-path "$root/app/core/Cargo.toml" \
  --locked --release --target "$target"
fresh="$CARGO_TARGET_DIR/$target/release/scribe_core.wasm"
tracked="$root/app/web/scribe_core.wasm"
if [[ "$mode" == --write ]]; then
  cat -- "$fresh" > "$tracked"
elif ! cmp -s -- "$fresh" "$tracked"; then
  echo "Checked-in browser WASM differs from the fresh reproducible build." >&2
  echo "Run bash tools/rebuild-browser-wasm.sh --write with Rust $toolchain and commit the binary." >&2
  exit 1
fi
sha256sum -- "$tracked"
