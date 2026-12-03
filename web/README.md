# SCRIBE alpha preview

One page is the viewer and the editor. No server. The Rust core in `app/core` is compiled to WebAssembly by `scribe-wasm/`, with the 3.8 MB Natural Earth pack left out of the binary. The viewer fetches that pack only when a file uses basemap 2.

```
rustup target add wasm32-unknown-unknown
# Zig 0.14.1 on PATH (or set ZIG to its executable) for the WASI FM receiver
# wasm-bindgen 0.2.100 on PATH, matching the crate
# optional: wasm-opt from binaryen
node web/build.mjs --parity
python3 -m http.server 4173 -d web/dist
```

Open `http://127.0.0.1:4173`. `--parity` checks that four samples rasterise to the same pixels as the native renderer.

GitHub Pages publishes `web/dist` from `.github/workflows/pages.yml` on pushes to `main`. In the repository settings, set **Pages → Build and deployment → Source** to **GitHub Actions**. The workflow does not change that setting.
