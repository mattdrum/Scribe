## 18. Conformance profiles

A profile is a claim about which parts of this specification an implementation supports. The capability bits in the stream header are the sender's claim about which parts a message uses. The two meet in the mismatch algorithm of section 19.

**viewer-minimal.** MUST parse the file form and the stream form, the chunk frame, CRC-16, and per-chunk compression modes 0 and 1. MUST implement the H, D and S chunks and the opcodes in `0x00`–`0x01`, `0x10`–`0x1C`, `0x20`–`0x25`, `0x30`–`0x3B`, `0x40`–`0x50`, `0x60` (TEXT), `0x70`–`0x75` and `0x78`–`0x7A`, the standard palette, and Hershey font 0. MUST follow section 19. MAY omit templates, animation, audio, records, maps, 3D, schematics, QR drawing, charts, pages and raster images. A capability it does not implement is absent from its supported mask.

**full.** Everything in viewer-minimal, plus every opcode and chunk type defined for core version 1, libraries 1, 2, 3, 4, 5, 7, 8, 9 and 10, the curve formulas, the geodesy rules, schematic expansion, the 3D projector, the audio timing rules, and Ed25519 verification.

**mesh.** The full profile or the viewer-minimal profile, plus the PARTS transport in `spec/transport.md`: SINGLE, PART, Reed-Solomon repair, NACK/DONE, and the progressive-render rules.

**QR.** The full profile or the viewer-minimal profile, plus the QR container in section 17: byte mode, the `q` chunk, and merging a sequence back to the original stream. Drawing a QR symbol (opcode `0x64`) is part of the full profile, not of this container profile.

A product MUST state the profiles it implements. It MUST NOT draw a must-understand feature it does not implement as if the feature were absent without the notice in section 19.

`CHART` styles are line (0), bar (1) and scatter (2), with grid if bit 4 (value 16) is set. A pie and a sparkline in the sample gallery are ordinary drawing (PIE primitives, or a small line chart). They are not further `CHART` styles.

## 19. Mismatch algorithm

This is the reference decoder. A receiver MAY present the same outcomes with different words. It MUST NOT invent geometry for a feature it skipped.

The procedure applies to one buffer.

1. If the caller asked for a header and the first byte is `0x89`, require the eight-byte magic. If the magic does not match, fail the buffer as transfer damage (CRLF translation or a stripped high bit). Otherwise strip the magic and remember that the form was a file. Any other first byte is a stream.
2. Read `version` (one byte), `caps` (varint) and `libset` (varint). If `libset` is 0, read the explicit library list.
3. If `version` is greater than 1, record *Core version N (this decoder: 1). Some content may be missing. Upgrade recommended.* Force best-effort for the rest of this buffer. Unknown opcodes are then skipped as `code`, varint `len`, `len` bytes.
4. If `version` is less than 1, record the version and continue. Version 1 is a subset of what this decoder implements.
5. For each capability bit set in `caps` that this decoder's supported mask does not include:
   - If the bit is a known must-understand bit, or it is not a bit defined in section 3.1, and the policy is `reject`, and step 3 did not force best-effort: raise a rejection naming the capability.
   - Otherwise record *This receiver does not support … Upgrade recommended.* and continue.
6. Compare `libset` and any `REQLIB` operators with the local registry. A missing library, a different version, or a different hash prefix NEVER rejects. Record *Library mismatch: NAME vX required, vY installed. Upgrade recommended.* Render with the local library. An unknown symbol id draws a labelled box.
7. For each chunk, read the type byte, the length varint, the payload, and the CRC-16. If the CRC does not match, skip the chunk and continue. A lost chunk loses only its own drawing.
8. If bit 7 of the type byte is set, the payload is `cmode`, then a dictionary version if `cmode` is 2, then a zstd frame.
   - `cmode` 1 decompresses with no dictionary.
   - `cmode` 2 decompresses with standard library 4 at that version. If the dictionary is not available, skip the chunk, list it as undecodable, and record the library-mismatch notice.
   - Any other `cmode`, or a zstd failure, skips that chunk with a notice. It does not reject the buffer.
   - The reference decoder does not cap the decompressed size. Section 21 says what a receiver SHOULD do.
9. If the type letter is not one this decoder knows:
   - A lower-case letter (including `q`, which the core table does not list) is ancillary. Skip it. The QR profile parses `q` before this step.
   - An upper-case letter, under `reject`, and not forced to best-effort: reject.
   - An upper-case letter under best-effort: keep a placeholder so the picture can be marked incomplete.
10. Parse operators. On core version 1, an opcode this decoder does not define (including `0xE0`–`0xEF`) makes that chunk's parse stop. Chunks already accepted are kept. The reference decoder does not raise rejection for this case and does not record the "Skipped" notice; that notice is only for a newer core version that used the length-prefixed form. A report list, if the caller passed one, receives an error. A strict product MAY treat the stop as failure of the whole buffer.
11. On a newer core version, an unknown opcode is skipped by its length. If the length overruns the chunk, the rest of the chunk is abandoned and the skip is still recorded.
12. A length-prefixed operator whose body this decoder cannot parse (`SCHEM`, the map operators) is skipped by its length. The picture continues.
13. `XOP` and `PRIV_xx` are skipped. `XOPM`, and an `X` chunk, reject under policy `reject` on a same-version stream. Best-effort keeps the picture and records an incomplete notice.
14. A `D` chunk paints from the default state, then its operators. Pass numbers stack later passes on top.
15. After the buffer, the renderer draws the notices from steps 3–8 as a banner. It still paints every operator it understood.

`policy="best-effort"` skips steps that would reject (unknown must-understand capabilities, unknown critical chunks, unknown `XOPM`). Library mismatch, a missing dictionary, and a newer core version never reject under either policy.

## 20. Assembly grammar

The assembly text is defined by `scribe.asm`. `assemble(disassemble(buffer))` MUST equal the stream form of that buffer for every buffer the decoder accepts.

```
file        = [comment-line]* [header] chunk+
header      = ".scribe" SP dict comment? NL
chunk       = ".chunk" SP type SP dict comment? NL op*
type        = letter
op          = name [SP args] comment? NL
            | name [SP args] "{" comment? NL op* "}" NL
dict        = python-literal          ; a dict, ast.literal_eval
args        = python-literal-list     ; parsed as "(" args ",)"
comment     = ";" *CHAR
name        = opcode name in the registry, matched case-insensitively
```

A Python literal is what `ast.literal_eval` accepts (integers, strings, tuples, lists, dicts). Two extensions sit in front of that parse:

- `hex'HH…'` is a byte string.
- `{'raw': '…'}` forces the raw UTF-8 string form.

Points are absolute. The assembler re-derives pen deltas and nibble mode. One operator per line. A nested operator list (the last field `ops`) is a `{` block. Record keys MAY be written by name (`'TITLE'`) or by integer. `;` starts a comment, except inside a quoted string. The header dict keys are `version`, `caps`, `libset`, and optionally `form` (`file` or omitted) and `libs`.

## 21. Security considerations

SCRIBE is a drawing program that arrives from a radio, a QR symbol, or a file. A decoder is a parser of untrusted input.

**Signatures.** `SIG` is Ed25519 (algorithm 1) over every stream byte before the chunk that holds the signature. `HASH` is SHA-256 (algorithm 1) over the same prefix when the scope is 0. The key field is either the 32-byte public key or an 8-byte key id, the first 8 bytes of SHA-256 of the raw public key. A signature does not encrypt and does not hide the picture. A verifier MUST treat an unknown key as "not verified", not as success. The gallery's signed sample uses the public demo key whose private half is `00 01 … 1f`. That key signs the sample. It signs nothing else.

**Compression.** zstd expands. The reference decoder does not impose an output cap. A receiver SHOULD refuse to expand one chunk beyond 1 MiB or 64 times the compressed payload, whichever is smaller, skip that chunk, and record a notice. This cap is not yet enforced by the reference decoder (TBD).

**Text.** The STX1 decoder refuses an output longer than 100 000 symbols. Strings that are not in its alphabet are raw UTF-8. Table cells are raw UTF-8 with the length in the high bits of the cell header, not STX1.

**XML.** GPX and KML import MUST refuse a buffer whose text matches a `<!DOCTYPE` or `<!ENTITY` declaration, before the XML parser runs. The reference importer does this and does not resolve external entities. A receiver MUST NOT pass GPX or KML to a parser that honours DTDs.

**Pictures.** `IMAGE` carries a PNG, JPEG, WebP or AVIF blob. A receiver SHOULD bound the decoded pixel count. Map layers and the basemap are local data; a stream only names them. Schematic expansion and 3D projection are bounded by the operator counts in the file; a receiver SHOULD still cap operator count, chunk count and canvas area so a hostile file cannot ask for a billion-unit canvas.

**Transport.** PARTS keeps at most 4 incomplete messages and 32 KiB of shard bytes in the reference receiver, and drops the least recently updated message past that. It is not an authenticated channel. Use the link's own protection, or a SCRIBE signature, when the sender matters.

**Privacy.** A file can carry a callsign, a grid, a track and a contact. That is the point of the records. A viewer that logs decoded records SHOULD treat them as personal data when a person is identified.

## 22. Part 97

The project's reading of the amateur rules, as already stated in `SPEC.md` and `quill/REPORT.md`, is the one this draft relies on. Stations have to read the current text of 47 CFR Part 97 themselves. Nothing here is legal advice.

- **97.113.** The rule the format is written against forbids messages encoded for the purpose of obscuring their meaning, and it also restricts music and broadcasting. Compression, a binary drawing language, and an open signature do not obscure meaning when the grammar, the libraries and a disassembler are public. `scribe.py dump` is that disassembler. A tune carried by the audio operators is still subject to the music restriction if it is transmitted on an amateur frequency. The gallery's jingle is a synthesis example, not a suggested emission.
- **97.309.** An unspecified digital code is allowed where the rules allow it when the code is published and is not used to obscure meaning, and when the station can record what was sent if asked. This specification, the reference encoder and the reference decoder are that publication.
- **97.119.** Identification is in the service rules, not in the file format. A SCRIBE message can carry the callsign in text, in `META` or `VCARD`, or as a CW operator. QUILL's airtime cap is one way to keep a single transmission inside the ten-minute identification interval. It is not the only way.
- **Bandwidth, symbol rate, and automatic control** are properties of the emission. They are discussed for the QUILL designs in `spec/quill.md`. SCRIBE itself does not transmit.

## 23. Versioning and extension policy

The core grammar version is a single byte, currently 1, and it MUST be less than `0x80`. Version 2 is reserved for a change that a version-1 decoder cannot skip safely. From version 2 on, every opcode that version 1 does not define MUST be encoded as `code`, varint length, body, so a version-1 decoder can skip it.

Until that day, a new feature arrives as one of:

- a registered extension operator, `XOP` (ignorable) or `XOPM` (must-understand),
- a registered chunk, `x` (ignorable) or `X` (must-understand),
- a new library version, detected by `REQLIB` or by an explicit library list,
- a new symbol index inside an append-only library.

A must-understand extension sets capability bit 2048. An ignorable one does not. Senders SHOULD prefer an ignorable extension, a library, or a record. A must-understand bit is how a sender says "do not pretend you drew this."

Libraries are append-only inside a version. Removing or renumbering a symbol is a new library version, not a silent edit. The hash changes when the canonical bytes change, and receivers notice.

## 24. Registry procedure

The registry is this repository until a separate registry exists. Allocations that this draft already uses are listed in `spec/registry.md`.

- Extension ids, library ids, and record-key indexes use the same split: 0–47 or 1–63 are for the core, the middle band is assigned, and the high band is private.
- Opcode bytes `0xE0`–`0xEF` stay reserved. Private experiments use `0xF0`–`0xFF`, which every decoder skips.
- Symbol ids 640–4095 and library ids not listed in Appendix B are assigned, not taken.
- An assignment is a change to `spec/registry.md` that names the id, the owner (a callsign or a project), the semantics, and a test vector. Private ids (extension ≥ 4096, symbol ≥ 4096, record key index ≥ 96) need no assignment. A private payload SHOULD carry the owner's callsign so two experiments do not collide in silence.

## 25. Media type

The file extension is `.sbrd`. Assembly text uses `.scribe-asm`. The media type requested for registration is `application/vnd.scribe`.

```
Type name: application
Subtype name: vnd.scribe
Required parameters: none
Optional parameters: none
Encoding considerations: binary
Security considerations: section 21 of the SCRIBE 1.0 draft
Interoperability considerations:
  Two forms of the same stream. The file form begins with the eight bytes
  89 53 43 52 42 0D 0A 1A. The stream form begins with a version byte less
  than 0x80. A decoder distinguishes them by the first byte.
Published specification: the SCRIBE 1.0 draft in this repository
  (spec/scribe-1.0.md and the documents it names).
Applications that use this media type: SCRIBE encoders and viewers.
Fragment identifier considerations: none
Additional information:
  Deprecated alias names: none
  Magic number: 89 53 43 52 42 0D 0A 1A
  File extension: sbrd
  Macintosh file type code: none
  Object Identifiers: none
Intended usage: COMMON
Restrictions on usage: none
Author: SCRIBE project (github.com/mattdrum/Scribe)
Change controller: the registry in section 24
Provisional registration: this is a draft. The type is not registered with IANA.
```

A transport MUST send the stream form. A file, a mail attachment, and a QR symbol MUST use the file form. The magic is eight bytes and is not covered by a signature: signatures cover the stream, so they verify in either form.

## 26. Test vectors

`spec/vectors/VECTORS.md` is normative for the bytes it lists. `spec/vectors/build_vectors.py` regenerates it from the reference encoder. A change in those bytes is a change in the grammar and has to be intentional. The vectors cover the file magic, a painted rectangle, a nibble-packed polyline, a text operator, a table, a Maidenhead grid, a dataset and a chart, a CW clip, a skipped CRC failure, a `q` chunk that the core decoder skips, a one-part schematic, a waypoint, dictionary-free compression, and an Ed25519 signature over a known demo key.

## 27. Companion parts

These are part of the SCRIBE 1.0 draft:

- **Part 2, transport.** `spec/transport.md`. PARTS, the packet framing for lossy small-packet links. Independent of the drawing grammar: it can carry any byte string.
- **Part 3, QUILL.** `spec/quill.md`. QUILL-HF and QUILL-V. Status: design and feasibility. Not an on-air waveform, and not a conformance test. SCRIBE does not depend on it.
- **Appendices.** `spec/appendix-opcodes.md`, `spec/appendix-libraries.md`, `spec/appendix-schematics.md`. Generated from the reference code. Where this prose and an appendix disagree about a number that the code defines, the appendix (and therefore the code) wins, and the prose is corrected.
