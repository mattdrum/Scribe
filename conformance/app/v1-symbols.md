# V1 symbol compatibility cards

[Eight fixed cards](v1-symbols.json) capture the installed schematic and map libraries at [262ccdcb](https://github.com/mattdrum/Scribe/commit/262ccdcbce48dd555e69a3396129c469d94a9b3a). Keep them available after the [proposed library update](../../docs/adr/proposed-symbol-library-v2.md). They contain fictional positions and ordinary drawing operations. They allocate no IDs.

Each hex string is a complete 900 × 320 Scribe file. Light and dark paper alternate so one rendering session sees changes in palette, grammar and library selection. Both grammars use library set 1 and an explicit header with v1 pins for libraries 1, 3, 5 and 10. The respective two-byte prefixes are `933d`, `93a2`, `8fc6` and `e76b`.

- The top row draws USE 276, 277, 544, 545, 547 and 555. The capacitor and person are unchanged controls.
- The lower row draws the dish, person, fire truck and food waypoints at latitude zero on a plain equirectangular map. Their waypoint indices are 32, 33, 35 and 43.
- The pixel samples are interior RGB colours at integer positions from the top left. They deliberately preserve the old black junction centre and dish on dark paper. Any improved art belongs in separate versioned examples.
- The SVG digests cover the full canonical Rust renderer output, including text and serialization. Review differences in the actual drawing before changing any expected digest. Python and browser rasterizers share the interior samples, avoiding platform-specific differences at antialiased edges.

## Running the checks

Run from the checkout with project dependencies installed. The browser test uses the built preview and the checked-in packaged WASM module.

```sh
PYTHONPATH=scribe python -m pytest -q scribe/tests/test_v1_symbol_art.py
cargo test --locked --manifest-path app/core/Cargo.toml --test v1_symbol_art
node web/build.mjs
cd web && npx playwright test v1-symbol-art.spec.js
```

Python and native Rust also check a fictional unavailable version and an incorrect prefix independently for each library. Each mismatch must leave the drawing and waypoint records readable and identify the affected library. These are v1 reader checks. Mixed v1/v2 fixtures, v2 artwork approval, receiver selection and rollout remain open.
