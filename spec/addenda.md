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

`spec/vectors/VECTORS.md` is normative for the bytes it lists. `spec/vectors/build_vectors.py` regenerates it from the reference encoder. A change in those bytes is a change in the grammar and has to be intentional. The vectors cover the file magic, a painted rectangle, a nibble-packed polyline, a text operator, a table, a Maidenhead grid, a dataset and a chart, a CW clip, a skipped CRC failure, a `q` chunk that the core decoder skips, a one-part schematic, a waypoint, dictionary-free compression, an Ed25519 signature over a known demo key, the message-ID known answer (§28.2), the REF chunk in its forms (reply, annotate with a geo selector, correction of a field, several entries, a bare acknowledgement), and capability bits in the advisory and the unassigned-optional class (§3.1.1).

## 27. Companion parts

These are part of the SCRIBE 1.0 draft:

- **Part 2, transport.** `spec/transport.md`. PARTS, the packet framing for lossy small-packet links. Independent of the drawing grammar: it can carry any byte string.
- **Part 3, QUILL.** `spec/quill.md`. QUILL-HF and QUILL-V. Status: design and feasibility. Not an on-air waveform, and not a conformance test. SCRIBE does not depend on it.
- **Appendices.** `spec/appendix-opcodes.md`, `spec/appendix-libraries.md`, `spec/appendix-schematics.md`. Generated from the reference code. Where this prose and an appendix disagree about a number that the code defines, the appendix (and therefore the code) wins, and the prose is corrected.

## 28. References, threads and store-and-forward

A message can point at an earlier message: reply to it, quote it, mark it up, correct it, acknowledge it or forward it. Nothing in this section changes the core grammar. The pointer is one ancillary chunk, `p`, which every v1 decoder skips, and the identity of a message is a truncated hash that costs nothing to carry. The cost of a reply that names its parent is **9 bytes**.

The reference code is `scribe/refs.py` (IDs, REF codec, store, patching), `scribe/threadview.py` (rendering), `scribe/transport/wire.py` (FETCH, HAVE, RELAY), `scribe/transport/storefwd.py` (cache) and `scribe/transport/sfsim.py` (simulator). Vectors: `id_kat`, `ref_*`, `caps_*` in `spec/vectors/VECTORS.md`. Where this prose and the code disagree about a number, the code wins and the prose is corrected.

### 28.1 Overhead at a glance

| item | bytes on air |
|---|---:|
| REF chunk, one reply, 4-byte parent ID, no origin (`70 05` + 5 + CRC) | **9** |
| the same with a 16-bit origin hash | 12 |
| the same with a callsign origin (`K4XYZ`) | 15 |
| 6-byte instead of 4-byte ID | +2 |
| a selector (field range 3, 1) | +4 |
| an acknowledgement and nothing else (3-byte header + REF chunk) | **12** |
| a second entry that inherits the origin | +5 |
| capability bit 16384 | 0 (not set by default, §3.1.1) |
| the message's own ID | 0 (computed, never sent) |
| RELAY envelope per packet (store-and-forward only) | +2 |
| FETCH for one message, with sender tag / for two | 7 / 11 |
| HAVE, 48-byte Bloom summary, with sender tag | 52 |

Measured examples (`samples/refs/bytes.json`): a field team's annotation of a 278-byte SAR map is **141 bytes** against 385 for re-sending the map with the additions (63% less, 2.7 times smaller); a typo correction is **27 bytes** against 59 for re-sending the whole report (54% less).

### 28.2 Message ID

The **ID** of a message is the first *n* bytes of a SHA-256 over its canonical bytes:

```
id(n)      = SHA-256( "SCRIBE-ID1" || canonical )[0 : n]            n in {4, 5, 6, 8}
canonical  = version(1 byte)
             || libset [ liblist ]          exactly the header bytes after `caps`
             || for each chunk, in stream order:  typ  u len  payload
```

* `typ` is the chunk type byte **including the compression flag** (bit 7). `u len` and `payload` are exactly as they were framed. The payload is **not decompressed**, so no dictionary is needed to compute an ID, and the same drawing compressed two ways is two different messages.
* Left out: the file magic (so a file and its stream form share an ID), the `caps` field (a gateway may rewrite it, §3.1.1), and the 2-byte chunk CRCs (they depend only on the bytes above). A message that arrives with a chunk missing or a CRC failure has **no** ID (a receiver can still show what it has, but cannot be referenced by or answer a FETCH for it until it holds the whole message).
* The REF chunk is a chunk like any other, so it is hashed: a child's ID depends on its parent's ID, and two replies to different parents never collide.
* A message has no mutable fields. Time-to-live and hop count live in the RELAY envelope (§28.9), outside the stream.
* Lengths: 4 bytes costs nothing and suffices in a small scope. The probability that two of *N* messages in one scope share a 4-byte ID is about *N*²/2³³: 1 in 8,000 at N = 1,000, 1 in 80 at N = 10,000. At 6 bytes the figure is *N*²/2⁹⁷ (about 1 in 5.6 million at N = 10,000), at 8 bytes 1 in 3·10¹¹. A sender picks the length per reference. A receiver resolves a reference by **prefix**: if the reference matches two or more different messages it is *ambiguous* and counts as not found.
* **Scope.** The key of a message is (originator, ID). The originator is the `META AUTHOR` record if the message has one, otherwise the sender the transport reports. A reference may carry an originator (a callsign, or its 16-bit hash, CRC-16/CCITT-FALSE of the upper-case callsign), which narrows the match and makes a 4-byte ID safe on a busy channel: a collision now has to occur inside one station's messages. An ID is **not** a signature and not a proof of origin.
* Known answer (`id_kat`): the stream `0100014803201802b5cb440a00100111003402040a0817e4` (a 32 by 24 white canvas and a black rectangle) has canonical bytes `01014803201802440a00100111003402040a08` and ID(8) = `1e47b3b2b95ee1be`, ID(4) = `1e47b3b2`.

### 28.3 REF chunk (`p`)

Chunk type `p` (0x70), lower case: **ancillary**. The payload is a list of entries until the end of the chunk. An encoder SHOULD put it right after `H` (or first), so a receiver that has to shed chunks sees it early. A message may carry any number of entries, in one chunk or several; entries are processed in order. A truncated last entry is dropped. A message whose only chunk besides the header is `p` is valid (an acknowledgement).

```
entry  = b0  [u ext]  id[n]  [origin]  [selector]

b0     = rel(3 bits) << 5 | idlen(2 bits) << 3 | O << 2 | T << 1 | I
         rel      0 reply  1 quote  2 annotate  3 supersede  4 ack  5 forward  6 root  7 ext
                  (rel 7: `u e` follows, relation = 7 + e)
         idlen    0 -> 4 bytes, 1 -> 5, 2 -> 6, 3 -> 8
         O        an origin follows the id
         T        a selector follows (after the origin)
         I        with O = 0: the origin is the previous entry's origin ("same origin")

origin   = u olen  bytes        olen = 2: 16-bit origin hash (big-endian)
                                olen >= 3: ASCII callsign, upper case, no padding
selector = u slen  b kind  body
```

Selectors say *which part* of the parent the child talks about:

| kind | name | body | addresses |
|---:|---|---|---|
| 0 | `ops` | `u first, u count` | operators, counted across all `D` chunks in stream order, from 0 |
| 1 | `records` | `u first, u count` | records in `r` chunks, in order, from 0 |
| 2 | `bbox` | `b e, s lat0, s lon0, u dlat, u dlon` | geographic box: unit 10^-(4+e) degree (e = 0: about 11 m), (lat0, lon0) the south-west corner, dlat and dlon the extents |
| 3 | `time` | `u start_ms, u dur_ms` | span of the parent's timeline (animation or audio) |
| 4 | `cell` | `u table, u row, u col` | a table cell: the *table*th TABLE operator, row, column, from 0 |
| 5 | `rect` | `s x, s y, u w, u h` | rectangle in the parent's canvas grid units |
| 6 | `fields` | `u first, u count` | values of the first `F` chunk |

A selector with an unknown kind, or a relation number a receiver does not know, is **kept and shown** ("reply", "rel9"), never an error. A receiver that does not understand a selector treats the entry as if it had none.

Byte layout of the smallest message: `70` (type `p`) `05` (length) `00` (reply, 4-byte id, no origin, no selector) `i0 i1 i2 i3` `c0 c1` (CRC-16). With the 3-byte header (version 1, `caps` 0, libset 1) that is 12 bytes: the acknowledgement.

### 28.4 Relations

| rel | name | meaning | rendering |
|---:|---|---|---|
| 0 | reply | a message that answers the parent | own content under a header line "reply  re: CALL #id" and the parent's title, if it has one |
| 1 | quote | the same, and the selected part of the parent is quoted | as reply, with the quoted part (or the parent's first text) under the header |
| 2 | annotate | the child's drawing is an **overlay** on the parent's | §28.5 |
| 3 | supersede | the child replaces the parent (or the selected part of it) | §28.6 |
| 4 | ack | "received" | a small card "ack: re: CALL #id"; **no other content is needed** |
| 5 | forward | the child carries a copy of the parent's content (the parent is not required), so a node can pass it on or move it to another channel | as reply; the carried copy is rendered |
| 6 | root | names the thread's first message | not drawn; lets a receiver group the thread |
| 7+ | ext | registered in the registry | unknown: shown as `relN` |

### 28.5 Overlay (annotate)

When the parent is present, the receiver draws **the parent's chunks, then a translucent white wash over them (alpha 120 of 255), then the child's `D` chunks**, on the parent's canvas. The wash makes the child's marks stand out; the child's drawing uses its own colours. Rules:

1. The child's first `D` chunk starts from the **parent's final map frame**: the `map` and `mapopt` state (MAPVIEW, projection, scale) with which the parent's last `D` chunk ended is inherited, so the child can draw a circle with `lat/lon` coordinates or a new waypoint without resending the view. (Every other drawing-state field still resets at the start of a `D` chunk, §3.) Inheritance happens at render time; there is no new opcode.
2. The child's `H` chunk contributes only its palette operators. The canvas size and background are the parent's. A child that has no `H` at all is valid.
3. A header line "re: CALL #id   annotation by CALL2" is drawn at the top in a distinct colour (teal), and with the selector, if any, in brackets.
4. Several annotations of one parent are drawn in the order of arrival; an annotation of an annotation is drawn over the annotated overlay.

### 28.6 Corrections (supersede)

* **With a selector** the child is a patch. `ops`: the parent's operators in that range are replaced by the operators of the child's `D` chunks. `records`: the same for `r` records. `fields`: the values of the child's first `F` chunk replace that range of the parent's first `F` chunk (so a typo in one field costs an `F` chunk with one value). Any other selector kind is not usable for a correction: the child is shown as a reply with that note. A range beyond the end of the parent is not applied, and a note says so.
* **Without a selector** the child replaces the whole parent.
* The corrected message is rendered as the **head** of the chain: its banner reads "correction of CALL #id" in green. The *original*, if the user opens it, is stamped **SUPERSEDED by #id** in red.
* **Who may correct.** A correction is honoured only if its originator equals the parent's originator, or the child carries a SIG whose signature the receiver has verified (the reference code only checks that a SIG is present; a deployment SHOULD verify it). Otherwise the child is shown as a reply with the note "correction not from the original sender". The originator comes from `META AUTHOR` or, if there is none, from the transport.
* **Chains and forks.** A correction may itself be corrected; the receiver follows valid supersede links to the newest version. If two valid corrections name one parent, that is a **conflict**: the receiver picks the one with the greater digest (so every receiver picks the same one), shows it, and flags "[conflicting corrections]".

### 28.7 Missing parents (orphans)

If the parent is not held (or the reference is ambiguous), the receiver:

1. renders the message **on its own**, as if it had no REF chunk, so it is never worse than a plain message; an overlay is drawn on a blank white canvas of the child's size, with any map-frame operators listed as text because there is no frame to place them on;
2. shows an amber banner **"ORIGINAL NOT RECEIVED: showing this message on its own"** under the header "re: CALL #id (relation)", and for a bbox selector, a line with the box in degrees;
3. MAY send a **FETCH** (§28.9) for the parent, subject to the back-off rules there, and re-render when the parent arrives.

A correction whose original is missing is shown as "correction of CALL #id (original not received)" with its own content. An ack whose original is missing says so on its card.

### 28.8 Relation between PARTS and SCRIBE IDs

A PARTS message ID (`msgid`, 16 bits, transport.md §2) names **one transmission**: it is chosen by the sender of that transmission and means something only with the sender tag. The SCRIBE ID names **the content**. After a PARTS message is reassembled, the receiver hashes the result (§28.2) and keeps a table (sender, `msgid`) → SCRIBE ID until the PARTS key expires, so that repair packets that arrive late are matched and do not restart the message. A node that relays a message sends it again with a **fresh** `msgid`; the SCRIBE ID does not change, which is what lets the next node discard a duplicate that arrives with a different `msgid` from a different neighbour. A SINGLE packet has no `msgid`; its SCRIBE ID is computed from the packet body. The IDs of parts and messages are never mixed: `FETCH` and `HAVE` carry SCRIBE IDs only.

### 28.9 Store-and-forward

All of this is optional and ignored by a node that does not implement it. It uses three PARTS additions (transport.md §8): the RELAY envelope (kind 2), FETCH (control subtype 2) and HAVE (control subtype 3). Receivers built before them ignore the packets (§28.10).

**Dedupe.** A node keeps a *seen set* of 4-byte IDs, which outlives the payload: 1,024 IDs take 4 KiB. A message whose ID is in the set is dropped after its first copy, is not forwarded again, and never costs a re-render. A message that was seen but evicted and arrives again is stored again (that is how a FETCH reply gets cached) but is not re-announced.

**TTL and hop count.** In the RELAY envelope, `hop = ttl << 4 | hops` (4 bits each). The originator sends `ttl` = the allowed number of hops (default 6) and `hops` = 0. A relay forwards a message only if `hops < ttl`, and adds 1 to `hops`. The envelope is **not** part of the ID: it adds 2 bytes to each packet and nothing to the message. A node on a link that already carries hop information (Meshtastic `hop_limit`) uses that and omits RELAY.

**Orphan hold.** A message whose parent is missing is kept (default one hour) and displayed standalone (§28.7). The node sends FETCH for the parent, with an exponential back-off: the first request as soon as the orphan is stored, then after 3, 6, 12, 24 and 48 minutes, then every 60 minutes (the schedule `3 x 2^n` minutes, capped at 60, that the simulation uses) until the hold expires. A request is cancelled when the parent arrives. On a broadcast channel, wait a random 0 to 30 s first, and cancel if you overhear a FETCH for the same ID (as for NACK, transport.md §4).

**FETCH.** `CONTROL`, subtype 2 (header byte `C8` or `C9` with a sender tag):

```
FETCH  byte0 [src] b  [u olen, origin]  id[n] x count
       b = idlen << 6 | O << 5 | (count - 1)         idlen as in §28.3, count 1..32, all ids one length
```

A node that holds a requested message answers with the message (as an ordinary SINGLE or PARTS transmission, unicast if the link has it), at most 4 per FETCH (the simulation answers 2), and SHOULD skip it if it has just heard the same message sent. One FETCH for one 4-byte ID with a sender tag is **7 bytes**; two IDs, 11.

**HAVE.** `CONTROL`, subtype 3 (header byte `CC` or `CD`): what the sender holds, so a neighbour pushes only what is missing. Two forms, chosen by the top two bits of the byte after the header:

```
list   b = 0<<6 | idlen<<4 | (n-1)      id[n] x count        n = 1..16 newest IDs
Bloom  b = 1<<6 | (k-1)<<3 | seed       m   bits[m]          k = 1..8, seed = 0..7, m = 1..255 bytes
```

Bloom positions use only the **first four bytes of the ID**, so every ID length hashes alike: `x = u32be(id[0:4]) xor (seed * 0x11111111)`, position *i* (0 to k-1) = `fmix32((x + i * 0x9E3779B9) mod 2³²) mod (8m)`, where `fmix32` is the Murmur3 finalizer (`h ^= h>>16; h *= 0x85EBCA6B; h ^= h>>13; h *= 0xC2B2AE35; h ^= h>>16`, all mod 2³²). Bit *p* is byte `p>>3`, bit `p&7`. Different seeds give different filters, so a node SHOULD vary the seed between exchanges; a false positive then does not hide a message for ever. A Bloom filter has no false negatives: everything the filter does *not* contain is really missing at the sender, and a false positive only delays a message by one exchange.

| summary | bytes on air (with sender tag) | false positives at 16 / 32 / 64 / 128 held IDs |
|---|---:|---|
| list of 16 IDs | 67 | none |
| Bloom 32 bytes | 36 | 0.14% / 2.2% / 18% / 65% |
| **Bloom 48 bytes** (default, k = 5) | **52** | 0.02% / 0.5% / 5.8% / 35% |
| Bloom 96 bytes | 100 | 0% / 0.02% / 0.5% / 5.8% |

A node sends HAVE at most every 6 minutes and **only if its cache or its neighbours changed**, or after 30 quiet minutes (the simulation's schedule). The Bloom summary covers the 64 newest IDs; use a seed that changes between exchanges (`minute mod 8` in the simulation). When 64 IDs are too many for the filter size, send the list form of the 16 newest or raise m. A node that receives a HAVE pushes the messages the sender lacks, newest first, at most 4 (the simulation pushes 2).

**Cache size and eviction.** Two stores, as in `storefwd.Cache`:

| store | size | rule |
|---|---|---|
| seen set | 4 bytes per ID, 4,096 IDs = **16 KiB** (1,024 IDs = 4 KiB on a small node) | oldest out |
| payload cache | the node's budget, **16 KiB** default | policy `thread` (default): evict superseded originals first, then the oldest message of the least recently active thread. Policy `fifo`: oldest arrival first |
| orphan holds | inside the payload cache | 1 hour, then dropped |

In the simulation (40 messages, about 16 KiB in all, per-packet loss 5% to 60%) a cache of 1 KiB per node held 10% of the messages, 4 KiB 45%, 8 KiB 89% and 16 KiB 97%, with the orphan share falling from 90% to 5%. The two policies differ by a few percent and neither wins everywhere in this workload (at 4 KiB `thread` leaves 43% orphans against 51% for `fifo`; at 8 KiB `fifo` leaves 10% against 19%), so `fifo` is acceptable on a node that cannot track threads. A node with less than 4 KiB should keep only the seen set and relay without storing.

**Gateways.** A gateway to a text link (APRS) sends FETCH and HAVE as ASCII85 like any PARTS packet. A Winlink or e-mail gateway needs none of this: it carries the file form and the receiver computes the ID (the IDs of a stream and of its file form are equal). An email subject MAY carry the 8-byte ID in hex, so a mail client can thread messages.

**Simulation** (`sfsim.py`, `samples/refs/sfsim/`): 36 moving nodes, 2.2 km radio range, 8 hours, 40 messages (sizes 90 to 1,100 bytes; 45% of them replies, annotations or corrections of a recent message, 90 to 260 bytes), TTL 6, per-packet loss 5% to 60% by distance, a budget of 1,200 bytes per node per minute, packets counted as in PARTS with the RELAY envelope, mean of 8 seeds.

| behaviour | pairs delivered | bytes on air | per delivery | duplicate copies per delivery | orphan share | median latency |
|---|---:|---:|---:|---:|---:|---:|
| flood, no ID (rebroadcast every copy) | 88.5% | 16.9 MB | 13,331 B | 190.6 | 8.4% | 9 min |
| dedupe by ID | 55.5% | 248 kB | 308 B | 2.8 | 45% | 1 min |
| dedupe + HAVE/FETCH + cache | **96.7%** | 795 kB (657 kB messages, 138 kB HAVE and FETCH) | 570 B | 2.5 | **3.5%** | 2.1 min |

Deduping by ID alone cuts the traffic by a factor of 68 but delivers fewer messages, because a message that was lost on its single pass is gone. Adding HAVE and FETCH raises delivery to 97% for 3.2 times that cost; HAVE and FETCH are 17% of the bytes.

### 28.10 Compatibility and the mismatch policy

* **Nothing in this section breaks a v1 stream or packet.** `p` is lower case, so every v1 decoder skips it. A decoder that does not know it draws the message as a plain message; the reference to the parent is lost, nothing else. The default encoder does not set capability bit 16384 (§3.1.1); the capability class of 16384 is *ignorable*, so a decoder built to §3.1.1 accepts it whether or not it knows it.
* **PARTS.** Kind 2 was reserved and *ignored*; control subtypes 2 and 3 were unassigned. A receiver built before this section ignores RELAY, FETCH and HAVE (it returns "unknown", at most a notice). A RELAY envelope that fails to parse is ignored, never forwarded.
* **Mismatch policy.** An unknown relation, selector kind or ID length is *kept and shown*, not rejected. A parent that is missing, ambiguous, or in a different library version is rendered standalone, with the notice, as in §3.1. An overlay of a parent whose map the receiver cannot draw (no MAPVIEW) lists the map items as text. Nothing here makes a message *must-understand*: a stream whose renderer does not understand the reference is still a complete picture.
* **Security.** An ID is not secret and proves nothing; a correction that matters is signed. A forwarded or fetched message is the original bytes, so a SIG on it still verifies (SIG covers the stream prefix, so do not rewrite `caps` on a signed message). A FETCH that cannot be answered costs the asker 7 bytes; nodes SHOULD rate-limit answers (at most 4 messages per FETCH, one answer per ID per 10 s). A node MUST NOT follow a reference automatically to a *remote* resource; every reference is to a message the node already holds or fetches over the same link.
