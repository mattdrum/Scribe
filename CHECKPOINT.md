# LBOX implementation checkpoint (branch feature/label-box-0.2)

Numbering: XOP ext 70 (alpha carrier), native 0xD1 (0.2 skippable block; alpha 0xD1 is IMAGE, so only
recorded, not emitted), advisory bit 2^20. No clash with FLAG (0xD0 / XOP 71 / 2^22) or TUNE (0x95/0x96).

- [x] (1) encoder: scribe/scribe/lbox.py (payload encode/decode), Builder.lbox(), format.py constants
- [ ] (2) Python decoder and renderer
- [ ] (3) vectors
- [ ] (4) JS/Rust decoders (+ reproducible WASM)
- [ ] (5) editor Label Box tool
- [ ] (6) release-notes line
