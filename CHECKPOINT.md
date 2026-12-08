# LBOX implementation checkpoint (branch feature/label-box-0.2)

Numbering: XOP ext 70 (alpha carrier), native 0xD1 (0.2 skippable block; alpha 0xD1 is IMAGE, so only
recorded, not emitted), advisory bit 2^20. No clash with FLAG (0xD0 / XOP 71 / 2^22) or TUNE (0x95/0x96).

- [x] (1) encoder: scribe/scribe/lbox.py (payload encode/decode), Builder.lbox(), format.py constants
- [x] (2) Python decoder and renderer: XOP 70 hook, modal + one-shot groups (canvas TEXT/FIELD), MTEXT, MWPT, GEOMARK labels, anchors, nosym, ink. Open: shape-0 halo, icon in ink paint (drawn with symbol's own paint), tail base not cut from outline.
- [x] (3) vectors: lbox_pill, lbox_callout, lbox_malformed in spec/vectors
- [x] (4) Rust core decoder/renderer (app/core/src/lbox.rs) + browser WASM rebuilt; Python tests in scribe/tests/test_lbox.py
- [x] (5) editor Label Box tool (shape select, Auto ink)
- [x] (6) release-notes line + registry rows (ext 70, bit 2^20)
