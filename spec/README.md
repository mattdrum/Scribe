# SCRIBE 1.0 draft

Normative text for the file format, the PARTS transport, and the QUILL feasibility study. The reference implementation in `scribe/scribe/` wins if a sentence and the code disagree. Appendices A–C are generated from that code (`python tools/emit_appendices.py`).

The keywords MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are used as in RFC 2119 and RFC 8174, and they apply only when capitalised.

## Documents

| Part | File | What it specifies |
|---|---|---|
| 1 | [scribe-1.0.md](scribe-1.0.md) | Core grammar: file and stream, chunks, opcodes, records, maps, schematics, audio, 3D, profiles, mismatch algorithm, assembly grammar, security, Part 97, versioning, registry procedure, media type, test-vector rule |
| 2 | [transport.md](transport.md) | PARTS framing, Reed-Solomon, NACK, presets |
| 3 | [quill.md](quill.md) | QUILL-HF and QUILL-V. **Design and feasibility only.** Not an on-air waveform |
| A | [appendix-opcodes.md](appendix-opcodes.md) | Every opcode and its fields |
| B | [appendix-libraries.md](appendix-libraries.md) | Fonts, palettes, symbols, part numbers, pin names, library hashes |
| C | [appendix-schematics.md](appendix-schematics.md) | All 145 schematic types, with pins |
| — | [registry.md](registry.md) | The assignment list |
| — | [vectors/VECTORS.md](vectors/VECTORS.md) | Hex dumps and the listing each one decodes to |

`scribe/SPEC.md`, `scribe/scribe/schematic/SCHEM_SPEC.md` and `scribe/scribe/transport/TRANSPORT_SPEC.md` are the prototype notes this draft was assembled from.

## Profiles

- **viewer-minimal** parses the container and draws the basic operators.
- **full** implements every core-version-1 operator, the libraries, and signature verification.
- **mesh** adds PARTS.
- **QR** adds the multi-symbol container.

Section 18 of Part 1 is the normative text.

## Regenerating

```
python tools/assemble_spec.py
python tools/assemble_companions.py
python tools/emit_appendices.py
python spec/vectors/build_vectors.py
python tools/build_wiki.py
python samples/gallery/build.py
```

`tools/publish_wiki.sh` copies `docs/wiki/` into `https://github.com/mattdrum/Scribe.wiki.git` and pushes. It is not run here; that wiki repository may not exist yet.

## Corrections against the prototype notes

These are the places the prototype text and the code disagreed. The draft follows the code.

1. **Schematic header order.** `SPEC.md` section 16.1 listed the extent (`u w`, `u h`) before the flags byte. `schem.encode` writes the flags byte immediately after `u step`, then the extent. Section 16.6 already described the code's order. The draft uses the encoder's order.
2. **Placeholder label.** Section 16.6 said the box is labelled "schematic (needs a newer decoder)". The reference draws three lines: `SCHEMATIC`, `needs SCRIBE schematic support`, `upgrade this receiver`.
3. **Library 10 range.** The prototype said ids 512–767. The registry allocates 512–639, and 49 symbols are defined (512–560). The same section called 512–4095 "future", which overlapped library 10. The draft splits 512–639 (library 10) from 640–4095 (future).
4. **Unknown opcode on a version-1 stream.** The prototype said the stream is rejected. The reference decoder stops parsing that chunk, keeps chunks already accepted, and does not raise `ScribeReject`. The "Skipped" notice is only for a newer core version, whose unknown opcodes carry a length.
5. **`q` chunk.** The prototype lists `q` as a known chunk. `CHUNK_TYPES` does not include it, so a core decoder skips it as an unknown lower-case chunk. `scribe/qr.py` parses the index, the total and the big-endian set id. The draft says both.
6. **`M3_DRAW` mode.** A comment in `format.py` mentioned bit 2 ("outline", value 4). The renderer uses bit 0 (shaded) and bit 1 (edges). The comment was corrected. The specification does not define bit 2.
7. **Library 5 versus library 9.** `symlib.py` introduced itself as "library 5 version 2". Library 5 is the 24 USE symbols in `stdlib.py` (ids 256–279). Library 9 is the 145-type schematic set. The docstring was corrected. `schematic/__init__.py` pointed at section 15; schematics are section 16.
8. **QUILL code path.** `quill/REPORT.md` said the study code was in `/workspace/vecrad_modem`. It is `quill/`. The report and Part 3 now say so.
9. **Decompressed-size cap.** The prototype did not require one, and the reference decoder does not enforce one. Part 1 section 21 says a receiver SHOULD cap a chunk at 1 MiB or 64 times the compressed size, and marks enforcement in the reference decoder as not done yet.
10. **Capability classes.** The first draft said an unknown cap bit is must-understand, which made a decoder reject a stream that set an *ignorable* bit added later (8192, dimensions). Section 3.1.1 now fixes the class of a bit by its position: bits 14–29 are ignorable, bit 30 and up must-understand. The encoder no longer sets the advisory bits 8192 and 16384 by default. A decoder built before the rule still rejects a stream that carries them, so the draft fixes the sending side (omit them, or rewrite `caps` with `set_caps`); the three dimensioned gallery models were re-issued without bit 8192.

`CHART` has no pie style and no sparkline style. The gallery draws a pie with `PIE` and a sparkline as a small line chart. That is a limit of the opcode, recorded in section 18, not a disagreement between the prototype and the code.
