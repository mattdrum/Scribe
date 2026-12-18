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

## When the receiver has different libraries

[Six mismatch cases](v1-symbol-fallbacks.json) apply to each explicit-header card. Each replacement gives the library ID, requested version and two-byte hash prefix in hex. Version 99 is fictional. A zero prefix deliberately differs from both installed hashes. The last two cases combine an unavailable version in one library with a wrong prefix in the other. No case assigns a v2 hash.

Python, native Rust and both browser readers must report the affected libraries and the reason for each mismatch. They keep all explicit pins, the drawing and the waypoint records. Saving the decoded model must preserve the sender's bytes. The browser check compares the two SVGs and samples the installed artwork on every card. It skips only the paper sample at (0, 0) while the warning banner covers it. Each explicit series ends by reading the original card in the same instances and checking for the original SVG and no warnings.

These cases cover older readers falling back to installed v1 artwork. Testing a receiver with two installed versions still requires separate v2 fixtures, version selection and a rollout decision.
