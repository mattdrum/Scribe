# Getting Started

Part of the [[Home|SCRIBE 1.0 draft]]. [[File-Format]] [[Opcodes]] [[Mismatch-Policy]] [[Samples-Gallery]]

## 1. Design principles

1. **Draw commands, not pixels.** The receiver renders. Output is resolution-independent.
2. **Small integers everywhere.** One integer coordinate grid per picture; every position
   is a delta from the "pen" (the last point used). Deltas are zigzag varints, so
   |d| < 64 costs 1 byte. Long point chains can drop to 4-bit nibble pairs (1 byte per point).
3. **State, not attributes.** Fill, stroke, width, font and so on are sticky state set by
   1-2 byte ops, so a style is never repeated per shape.
4. **Receiver-side assets.** A 16-colour standard palette, a table of Hershey stroke fonts, a
   standard symbol library (ids ≥128) and an optional standard zstd dictionary are part of the
   standard and pre-installed. Templates are cached after first receipt.
5. **Independently decodable chunks**, each with a CRC-16. A lost chunk loses only its
   own drawing. Chunks are ordered coarse to fine (background → shapes → text/detail), so a
   partial copy is still useful, as in SSTV.
6. **Deterministic geometry.** All curve forms are defined by exact formulas (below), so
   every receiver draws the same curve. Anti-aliasing and pixel snapping are left to
   the renderer.

## 14. Conformance

A conforming decoder must: parse the stream header and apply §3.1; parse all opcodes; skip
ignorable unknowns, bad-CRC chunks, and chunks it cannot decompress; reset state per D chunk;
implement the curve formulas in §7; use the standard libraries in §3.2/§6 with their fallback
rules (render with the local copy, overlay the mismatch notice, draw a placeholder box for an
unknown symbol id); and follow the timing rules in §10.2 if it plays audio. On a same-version
stream, capabilities it lacks must be declared, so that it rejects must-understand content
instead of rendering it wrongly. A newer core version, a library mismatch and a missing
zstd dictionary are never a reason to reject the stream.

## 18. Conformance profiles

A profile is a claim about which parts of this specification an implementation supports. The capability bits in the stream header are the sender's claim about which parts a message uses. The two meet in the mismatch algorithm of section 19.

**viewer-minimal.** MUST parse the file form and the stream form, the chunk frame, CRC-16, and per-chunk compression modes 0 and 1. MUST implement the H, D and S chunks and the opcodes in `0x00`–`0x01`, `0x10`–`0x1C`, `0x20`–`0x25`, `0x30`–`0x3B`, `0x40`–`0x50`, `0x60` (TEXT), `0x70`–`0x75` and `0x78`–`0x7A`, the standard palette, and Hershey font 0. MUST follow section 19. MAY omit templates, animation, audio, records, maps, 3D, schematics, QR drawing, charts, pages and raster images. A capability it does not implement is absent from its supported mask.

**full.** Everything in viewer-minimal, plus every opcode and chunk type defined for core version 1, libraries 1, 2, 3, 4, 5, 7, 8, 9 and 10, the curve formulas, the geodesy rules, schematic expansion, the 3D projector, the audio timing rules, and Ed25519 verification.

**mesh.** The full profile or the viewer-minimal profile, plus the PARTS transport in `spec/transport.md`: SINGLE, PART, Reed-Solomon repair, NACK/DONE, and the progressive-render rules.

**QR.** The full profile or the viewer-minimal profile, plus the QR container in section 17: byte mode, the `q` chunk, and merging a sequence back to the original stream. Drawing a QR symbol (opcode `0x64`) is part of the full profile, not of this container profile.

A product MUST state the profiles it implements. It MUST NOT draw a must-understand feature it does not implement as if the feature were absent without the notice in section 19.

`CHART` styles are line (0), bar (1) and scatter (2), with grid if bit 4 (value 16) is set. A pie and a sparkline in the sample gallery are ordinary drawing (PIE primitives, or a small line chart). They are not further `CHART` styles.
