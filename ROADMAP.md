# SCRIBE roadmap

Status as of the first alpha. The overarching objective: maximise SCRIBE's long-term extensibility
and useful information per transmitted bit, while keeping its permanent core as small as possible.
Measured results decide; speculative complexity does not.

"Stable" means the bytes and the receiver behaviour are under the **alpha compatibility freeze**: they
will not change between alphas wherever that is practical, and the conformance vectors in
`conformance/` and `spec/vectors/` pin them. It is not yet the permanent 1.0 freeze (see "Two freezes"). "Experimental" means it works and is tested but may change between alpha releases.
"In progress" means it is not in this alpha's spec yet.

## Stable vs experimental, per spec section

| § | Section | Status | Notes |
|---|---|---|---|
| 1 | Design principles | stable | |
| 2 | Primitive encodings | stable | varints, zigzag, nibble packing |
| 3 | Stream and chunks (incl. 3.1.1 capability classes, 3.3 compression) | stable (alpha compatibility) | Chunk framing and CRC: ADR 0001. Capability classes: ADR 0002. The permanent grammar freeze waits for SMPL (ADR 0010) |
| 3.4 | STX1 short text | stable | |
| 3.5 | Opcode space | stable | 0xE0-0xEF stay reserved; 0xF0-0xFF private |
| 4-9 | Defaults, opcodes, tables, curves | stable (alpha compatibility) | Which ops stay native is re-evaluated after SMPL (step 5) |
| 10 | Audio (`u` chunk) | experimental | General-MIDI-style synth, library 7 |
| 11, 20 | Assembly language | experimental | A tool, not a wire format |
| 12 | Typed data records (`r`) | experimental | Key indexes may be added, never reused |
| 13 | Simple 3D, 13.1 dimensions | experimental | Dimension annotations are ext 64, ignorable |
| 14, 18 | Conformance, profiles | stable | Now backed by `conformance/` |
| 15 | Maps, waypoints, tracks, areas | experimental | Basemap: ADR 0006 |
| 16 | Schematics (SCHEM, libraries 5 and 9) | experimental | Autorouter limits are fixed (ADR 0009); wire layout may still move |
| 17 | QR, NFC, paper | stable | `q` chunk is ancillary |
| 19 | Mismatch algorithm | stable | Never rejects for a library mismatch |
| 21 | Security considerations | stable | Resource limits are normative; enforced values and known gaps in ADR 0009 |
| 22 | Part 97 | informational | |
| 23-24 | Versioning, registry procedure | stable | Reserved namespaces and publishing vs distribution authority: `spec/registry.md`, ADR 0008 |
| 25-27 | Media type, vectors, companion parts | stable | |
| 28 | References, threads, store-and-forward (REF `p`, message ID) | experimental | Message ID is final (ADR 0003); relays and FETCH are not |
| 29 | Equipment dictionary (ext 65) | experimental | Dictionary versions are append-only (ADR 0004) |
| 30 | Lexicon text (ext 66) | experimental | |
| 31 | Starter pack, template-by-reference (ext 67) | experimental | ADR 0005 |
| 32 | Dictionaries: registry, signed manifest, updates; forms (ext 68) | experimental | ADR 0004. Content frozen: see below. §32.3.1 (distribution over RF) is normative but not implemented yet (step 4) |
| 33 | FM audio bulletin (Rattlegram OFDM, bulletin framing, RS parity, CW ID) | experimental | ADR 0007. Merged in PR #15; tested on simulated channels, not yet on a real radio |

## Two freezes (ADR 0010)

- **Alpha compatibility freeze (now).** Streams that decode under this alpha keep decoding, with the
  same meaning, wherever practical. A change that breaks a conformance vector needs a reason, a new
  vector and a release-notes entry.
- **1.0 architectural freeze (later).** The permanent freeze of the core grammar happens only after the
  SMPL proof of concept (step 3) and the re-evaluation of the native instruction set (step 5). SMPL
  may show that some operations belong in composable definitions rather than in the native core.

## Alpha

The core engine: the format, the Python reference and Rust decoder/renderer, the viewer/editor app
(Android APK and desktop), the conformance vectors, and the FM bulletin modem (§33, merged in PR #15). The
reproducible baseline (pinned toolchains, exact commands, vector hashes) is `BASELINE.md`.

**Frozen until SMPL has been evaluated:** dictionary and regional-pack expansion (new dictionaries,
new places, forms, phrases, regional map packs) and new specialized native instructions. Fixes to what
already exists are allowed. The reserved id ranges in `spec/registry.md` stay as they are.

**QUILL** (round-robin chat, `spec/quill.md`) stays paused (step 8).

## Development priorities

In this order:

1. **Alpha correctness and security.** Resolve the outstanding correctness and security issues. The
   resource-limit audit (ADR 0009) is part of this: every documented limit is enforced in both
   implementations and tested by a vector; the gaps are written down.
2. **Alpha preparation and a reproducible baseline.** Tag the alpha from a commit whose toolchains,
   dependency versions, commands and conformance-vector hashes are recorded (`BASELINE.md`).
3. **SMPL architectural research and proof of concept** (ADR 0011). SMPL is investigated as a
   foundational capability, not as one more extension. See "SMPL" below.
4. **Canonical resource governance and contingency OTA distribution** (ADR 0008, SPEC §32.3.1): the
   wire format for requesting a dictionary, pack or definition over RF; the quarantine store;
   provisional namespaces; promotion by hash match.
5. **Re-evaluate the native instruction set** from the step 3 measurements: what stays native, what
   becomes a definition, what is missing. Then, and only then, the 1.0 architectural freeze.
6. **Interoperability and comparative benchmarks**: reproducible comparisons with CBOR, TinyVG,
   compressed SVG and FLMSG.
7. **Practical integrations and reference applications**: FLAMP, Winlink and Meshtastic adapters; an
   emergency-communications reference app; a QEX/TAPR technical paper.
8. **Resume QUILL** when appropriate.

## SMPL (step 3)

**Objective.** A minimal, stable set of composable primitives capable of expressing future application
protocols without modifying the native receiver.

**The proof of concept must demonstrate:**

- Creation of an entirely new application protocol without modifying the receiver implementation.
- Composition of existing tools into new reusable tools.
- Recursive composition of tools, subject to bounded execution and dependency constraints.
- Compact binary representation of protocol definitions.
- Acquisition of missing definitions over a simulated bandwidth-constrained transport.
- Deterministic semantic interpretation across Python and Rust.
- Continued operation without access to the authoritative registry.
- Graceful degradation when definitions or dependencies are unavailable.
- Preservation of the original meaning of historical documents.

**Investigate the trade-off** between computational expressiveness, interpreter complexity, security,
definition size and runtime efficiency, and report every option on all five.

**Guard rails.** Avoid unnecessarily specialized primitives. Do not pursue computational universality at
the expense of practical communications efficiency.

**Metric.** The total lifetime transmission cost of a protocol: initial definition acquisition, plus
its dependencies, plus every subsequent message, compared with a native extension and with generic
encodings, including the break-even message count.

Go or no-go from the numbers. No SMPL code is in the alpha.

Open question that is not on the list: bundling the POTA park list. Fetching it on the device is the
default until the POTA terms are confirmed.
