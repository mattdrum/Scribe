# SCRIBE alpha

The alpha is the core engine: the format, the Python reference and Rust decoder/renderer, and the
viewer/editor app (Android APK, desktop, web). See `ROADMAP.md` for what is stable and what is not.

## In the alpha

- The format and spec (`spec/scribe-1.0.md`), with conformance vectors in `conformance/` that the
  Python and Rust decoders both pass.
- Decoder hardening: fuzzed (Rust and Python) with the findings fixed and kept as regression tests;
  resource limits are normative (SPEC §21, `docs/adr/0009-decoder-resource-limits.md`).
- Viewer and editor in one app (`app/`), the Rust core compiled for native and WASM.
- Bundled basemap (Natural Earth) and the Tennessee regional pack; templates, themes and the
  starter pack.
- The FM audio modem, when its PR (`cursor/fm-vhf-bulletin-f3ed`) merges. Not part of this PR.

## Not in the alpha

- Dictionary and regional-pack expansion: frozen until after the alpha.
- QUILL: paused.
- A bundled POTA park list: fetched on the device instead, pending a read of the POTA terms.

## Known limits

- The Rust viewer does not yet draw form records (ext 68) or annotation overlays (REF `annotate`), and
  draws placeholders where the Python renderer draws basemap tiles. It tells the user with a notice
  rather than staying silent. `app/tools/parity.py` reports the rest.
- A REF'd message (reply, correction) is shown on its own, without threading.
- Desktop builds are produced by CI but not yet uploaded as artifacts or release assets
  (`.github/workflows/viewer.yml` needs an upload step or tauri-action's `releaseId` on a tag).
- Unknown lower-case chunks are kept by the Rust editor so a file saves back byte for byte; the
  conformance summary leaves them out because the specification says a viewer skips them.

## Checks before tagging

```
python -m pytest -q scribe/tests scribe/scribe/transport/tests
python conformance/build.py --check
cd app/core && cargo test --release
python app/tools/parity.py
node app/tools/wasm_smoke.mjs          # after building the WASM core
```
