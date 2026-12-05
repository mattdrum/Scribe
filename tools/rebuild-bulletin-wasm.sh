#!/usr/bin/env bash
# Canonical build for the Rust browser transport (not the C++ modem).
set -euo pipefail
case "${1:-}" in
  --check|--write) mode="$1" ;;
  *) echo "usage: $0 --check|--write" >&2; exit 2 ;;
esac
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
toolchain=1.100.1
target=wasm32-unknown-unknown
[[ "$(wasm-bindgen --version)" == "wasm-bindgen 0.2.100" ]] || {
  echo "Install wasm-bindgen CLI 0.2.100 for the reproducible bulletin build." >&2; exit 2;
}
scratch="$(mktemp -d)"
trap 'rm -rf -- "$scratch"' EXIT
cargo_home="$(cd -- "${CARGO_HOME:-$HOME/.cargo}" && pwd -P)"
unset RUSTFLAGS
export CARGO_INCREMENTAL=0 SOURCE_DATE_EPOCH=0 CARGO_TARGET_DIR="$scratch/target"
export CARGO_ENCODED_RUSTFLAGS
# Unlike the plain core binary, wasm-bindgen needs the metadata of its input.
CARGO_ENCODED_RUSTFLAGS="$(printf '%s\037%s\037%s' \
  "--remap-path-prefix=$root=/scribe" "--remap-path-prefix=$cargo_home=/scribe-cargo" \
  "--remap-path-prefix=$scratch=/scribe-build")"
cargo "+$toolchain" build --locked --release --target "$target" --manifest-path "$root/app/fm-browser/Cargo.toml"
wasm-bindgen --target web --no-typescript --out-dir "$scratch/out" "$CARGO_TARGET_DIR/$target/release/bulletin.wasm"
for name in bulletin.js bulletin_bg.wasm; do
  tracked="$root/app/web/radio/$name"
  if [[ "$mode" == --write ]]; then
    cat -- "$scratch/out/$name" > "$tracked"
  elif ! cmp -s -- "$scratch/out/$name" "$tracked"; then
    echo "Checked-in $name differs from the fresh build. Use $0 --write." >&2; exit 1
  fi
  sha256sum -- "$tracked"
done
