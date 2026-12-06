# SCRIBE alpha: reproducible baseline

What it takes to rebuild and re-test the alpha and get the same answers. ROADMAP step 2. The tag
`v0.1.0-alpha` (not created yet) will point at the commit that carries this file.

## Toolchains

| what | baseline version | pinned where | enforced in CI |
|---|---|---|---|
| CI runner | `ubuntu-24.04` (core, pytest and Android jobs) | `.github/workflows/*.yml` | yes |
| Python | 3.12 | `actions/setup-python` in both workflows | yes |
| Python packages | exact versions, the set the green CI run of PR #16 resolved | `scribe/constraints-alpha.txt`, installed with `-c` in both workflows | yes |
| System libraries | `libcairo2`, `libcairo2-dev`, `pkg-config`, `python3-dev` from the runner's apt | workflows | runner's apt versions |
| Rust, core (decoder, renderer, conformance, WASM) | 1.100.1 | `.github/workflows/viewer.yml` (core job) | yes |
| Rust crates of the core | exact versions | `app/core/Cargo.lock` | yes |
| Rust, app builds (desktop, Android) | stable | not pinned | no; `app/src-tauri` has no `Cargo.lock` yet |

The baseline was also verified outside CI with Python 3.13.5 and rustc 1.85.1 (same results), so the
pins are the reference, not a requirement for a passing build.

CI enforces these pins. The pytest job and the viewer core job install Python with
`-c scribe/constraints-alpha.txt`. The core job uses Rust 1.100.1 (`dtolnay/rust-toolchain`, toolchain
`1.100.1`, target `wasm32-unknown-unknown`). Desktop and Android jobs stay on stable Rust.

## Rebuild and test

From a clean checkout, on Linux:

```
sudo apt-get install -y libcairo2-dev pkg-config python3-dev
python3.12 -m venv .venv && . .venv/bin/activate
grep -vi '^pycairo' scribe/requirements.txt | pip install -c scribe/constraints-alpha.txt -r /dev/stdin
pip install -c scribe/constraints-alpha.txt pycairo cairosvg

python tools/emit_appendices.py --check            # spec appendices match the code
python spec/vectors/build_vectors.py --check       # spec/vectors match the encoder
python conformance/build.py --check                # conformance vectors and SHA256SUMS are current
python conformance/run.py                          # Python reference over all conformance vectors
python -m pytest -q scribe/tests scribe/scribe/transport/tests

rustup toolchain install 1.100.1 --target wasm32-unknown-unknown
cd app/core
cargo +1.100.1 test                                # includes tests/conformance_vectors.rs
cargo +1.100.1 build --release --target wasm32-unknown-unknown
```

Expected at the baseline: pytest 900+ passed, 0 failed; every `cargo test` suite ok; `conformance/run.py`
prints `57 vectors, 0 failures`.

## Hashes

`conformance/SHA256SUMS` lists the SHA-256 of every conformance `.sbrd` and `.json` (114 files). Check it
with `cd conformance && sha256sum -c SHA256SUMS`. The expected PNGs are not hashed: they are compared
with a tolerance, because cairo builds anti-alias differently. `scribe/tests/test_conformance.py`
checks the digests below.

```digests
0da5ab92fcacea78104b53f5faf008e60a6f91cb465ff1693c721dbf6062bc4a  conformance/SHA256SUMS
509a2153482010b3d14ce2c49521babe861100979eae7d8341b115067abd09cf  app/core/Cargo.lock
4f982cb6d5edc45b7b5701e2965e3035691277c1f63c2476b3259a5d68d7a8d3  scribe/constraints-alpha.txt
3cdd96c6809cda5a2b3fe11fd5db935516a67055479d1ca028e8c0ee47fef97f  scribe/dict/scribe_std_4k.zdict
```

A change to any of these files is a change to the baseline: update the digest here in the same commit
and say why.

The conformance corpus is regenerated from the refreshed demonstration files. Its digest changed with those fixture bytes, not with a wire-format change. Historical crash captures were left intact.

## Not reproducible yet

- The app builds (desktop installers, APK) use stable Rust and unlocked crates.
- The expected PNGs depend on the local cairo build (tolerance: mean absolute error under 1.0).
- The macOS and Windows desktop runners move with `macos-latest` and `windows-latest`.
