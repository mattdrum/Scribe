# SCRIBE alpha

The alpha is the core engine: the format, the Python reference and Rust decoder/renderer, and the
viewer/editor app (Android APK, desktop, web). See `ROADMAP.md` for what is stable and what is not.

## In the alpha

- The format and spec (`spec/scribe-1.0.md`), with conformance vectors in `conformance/` that the
  Python and Rust decoders both pass.
- Decoder hardening: fuzzed (Rust and Python) with the findings fixed and kept as regression tests;
  resource limits are normative and enforced in both implementations (SPEC §21,
  `docs/adr/0009-decoder-resource-limits.md`, which also lists what is not bounded). Fuzzing is
  evidence of resilience, not proof of security.
- A reproducible baseline: pinned toolchains, exact commands and vector hashes (`BASELINE.md`).
- Viewer and editor in one app (`app/`), the Rust core compiled for native and WASM.
- Bundled basemap (Natural Earth) and the Tennessee regional pack; templates, themes and the
  starter pack. The template library is unsigned and app-bundled only. Update the app to get a new library. Alpha apps must refuse separate downloads, imported packs and over-the-air library objects.
- The FM audio bulletin (SPEC §33, ADR 0007, `app/fm/`), merged in PR #15: tested on simulated FM and
  acoustic channels. Start with the [2.88-second receiver test](samples/fm/README.md), then run the [two-handheld test](app/fm-browser/README.md) for physical verification.

## Not in the alpha

- Dictionary and regional-pack expansion, and new specialized native instructions: frozen until the
  SMPL research has been evaluated (ADR 0010, 0011).
- SMPL: research only (ADR 0011, ROADMAP step 3).
- Retrieving dictionaries or packs over RF, quarantine and provisional installs: specified
  (SPEC §32.3.1, ADR 0008), not implemented (ROADMAP step 4).
- QUILL: paused.
- A bundled POTA park list: fetched on the device instead, pending a read of the POTA terms.
- Decoder-parity tests from PR #142, the sample-identity refresh in PR #140, and WP2 PR #93.

## Known limits

- The Rust viewer does not yet draw form records (ext 68) or annotation overlays (REF `annotate`), and
  draws placeholders where the Python renderer draws basemap tiles. It tells the user with a notice
  rather than staying silent. `app/tools/parity.py` reports the rest.
- A REF'd message (reply, correction) is shown on its own, without threading.
- Pre-alpha test installers and SHA-256 checksums are workflow artifacts. The Android arm64 APK uses a disposable test key. See [installation instructions](app/README.md#installing-the-pre-alpha-test-builds).
- Credits are on the app's About screen only (ADR 0006, 0012); the app no longer draws them on maps.
  The Python reference renderer still paints a credit plate; that and its reference images are a
  follow-up.
- Resource-limit gaps (ADR 0009): input length is not capped by the decoders, and limits count
  operations rather than seconds. A REPEAT whose worst-case expansion would exceed the step budget
  is refused up front (PR #149). A REPEAT that still fits that budget can draw up to the
  100,000-command cap, which takes about 3 s in the Python renderer. Embedded raster images are
  bounded only by Pillow or the webview.
- Reference-map place labels (town, county and state names) are sized in map units, so they grow
  with the map's zoom and can be oversized on zoomed-in template maps. The v0.1.0-alpha binaries
  still have this limit. It is fixed on main in PR #152 and will ship in the next build.
- Unknown lower-case chunks are kept by the Rust editor so a file saves back byte for byte; the
  conformance summary leaves them out because the specification says a viewer skips them.

## Checks before tagging

The full list, with the pinned versions, is in `BASELINE.md`.

```
python -m pytest -q scribe/tests scribe/scribe/transport/tests
python conformance/build.py --check
cd conformance && sha256sum -c SHA256SUMS && cd ..
cd app/core && cargo test --release
python app/tools/parity.py
node app/tools/wasm_smoke.mjs          # after building the WASM core
```
