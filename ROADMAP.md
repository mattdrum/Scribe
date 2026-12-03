# SCRIBE roadmap

Status as of the first alpha. "Stable" means the bytes and the receiver behaviour will not change
without a version bump (SPEC §23) and the conformance vectors in `conformance/` and `spec/vectors/`
pin them. "Experimental" means it works and is tested but may change between alpha releases.
"In progress" means it is not in this alpha's spec yet.

## Stable vs experimental, per spec section

| § | Section | Status | Notes |
|---|---|---|---|
| 1 | Design principles | stable | |
| 2 | Primitive encodings | stable | varints, zigzag, nibble packing |
| 3 | Stream and chunks (incl. 3.1.1 capability classes, 3.3 compression) | stable | Chunk framing and CRC: ADR 0001. Capability classes: ADR 0002. The core grammar is frozen; new features are extensions |
| 3.4 | STX1 short text | stable | |
| 3.5 | Opcode space | stable | 0xE0-0xEF stay reserved; 0xF0-0xFF private |
| 4-9 | Defaults, opcodes, tables, curves | stable | |
| 10 | Audio (`u` chunk) | experimental | General-MIDI-style synth, library 7 |
| 11, 20 | Assembly language | experimental | A tool, not a wire format |
| 12 | Typed data records (`r`) | experimental | Key indexes may be added, never reused |
| 13 | Simple 3D, 13.1 dimensions | experimental | Dimension annotations are ext 64, ignorable |
| 14, 18 | Conformance, profiles | stable | Now backed by `conformance/` |
| 15 | Maps, waypoints, tracks, areas | experimental | Basemap: ADR 0006 |
| 16 | Schematics (SCHEM, libraries 5 and 9) | experimental | Autorouter limits are fixed (ADR 0009); wire layout may still move |
| 17 | QR, NFC, paper | stable | `q` chunk is ancillary |
| 19 | Mismatch algorithm | stable | Never rejects for a library mismatch |
| 21 | Security considerations | stable | Resource limits are normative from this alpha (ADR 0009) |
| 22 | Part 97 | informational | |
| 23-24 | Versioning, registry procedure | stable | Namespaces reserved in `spec/registry.md` (ADR 0008) |
| 25-27 | Media type, vectors, companion parts | stable | |
| 28 | References, threads, store-and-forward (REF `p`, message ID) | experimental | Message ID is final (ADR 0003); relays and FETCH are not |
| 29 | Equipment dictionary (ext 65) | experimental | Dictionary versions are append-only (ADR 0004) |
| 30 | Lexicon text (ext 66) | experimental | |
| 31 | Starter pack, template-by-reference (ext 67) | experimental | ADR 0005 |
| 32 | Dictionaries: registry, signed manifest, updates; forms (ext 68) | experimental | ADR 0004. Frozen: see below |
| 33 | FM audio bulletin | **in progress** | ADR 0007. Not in the alpha spec; the modem is built in a separate PR |

QUILL (round-robin chat, `spec/quill.md`) is paused and is not part of the alpha.

## Alpha

The core engine: the format, the Python reference and Rust decoder/renderer, the viewer/editor app
(Android APK and desktop), the conformance vectors, and the FM modem once its PR lands.

**Frozen until after the alpha:** dictionary and regional-pack expansion (new dictionaries, new
places, forms, phrases, regional map packs). Fixes to what already exists are allowed.

## After alpha

In this order:

1. **SMPL**, a meta-protocol definition language. A time-boxed proof of concept: measure the
   break-even point against native encoding, the size of the interpreter, and the security limits it
   needs. Go or no-go from the numbers.
2. **Reproducible benchmarks** against CBOR, TinyVG, compressed SVG and FLMSG.
3. **Transport adapters** for FLAMP, Winlink and Meshtastic.
4. **An emergency-communications reference app.**
5. **A QEX/TAPR technical paper.**

Open question that is not on the list: bundling the POTA park list. Fetching it on the device is the
default until the POTA terms are confirmed.
