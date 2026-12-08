# SCRIBE: Symbolic Compact Radio Instruction-Based Exchange, core version 1 (draft)

<!-- PROTOTYPE: the normative SCRIBE 1.0 draft is spec/scribe-1.0.md. This file is the source the draft is assembled from. -->

**Status:** prototype draft, December 2026. This is an open, fully documented encoding,
published so that any station can decode it, as required by FCC Part 97.113(a)(4), which
prohibits messages "encoded for the purpose of obscuring their meaning". Compression
(zstd, optionally with the published standard dictionary) is a documented,
openly available algorithm and does not obscure meaning. The reference decoder is
`scribe/` in this repository, and `scribe.py dump` prints a human-readable disassembly of any
stream.

SCRIBE (media type `application/vnd.scribe`, file extension `.sbrd`, assembly text `.scribe-asm`)
is the *picture/message encoding only*. It is a general-purpose, ultra-compact multimedia format
(vector pictures, schematics, maps, animation, audio, records) for anyone who has to move a rich
document over a very small channel. **Amateur radio is its flagship, natural-fit target**, because
airtime there is measured in bytes per minute, so the first transports listed are radio ones:
VARA, ARDOP, PACTOR, AX.25 (connected or UI), M17 packet, HamDRM/EasyPal file transfer, KG-STV,
D-STAR slow data, Winlink attachments, or even typed as base64 over JS8Call/FSQ. It is not limited to radio:
the same bytes fit in a **QR code** (`scribe qr`, section 17), a **LoRa / Meshtastic** packet sequence,
a **satellite / IoT / other low-bandwidth link**, an **NFC tag**, or an **offline paper archive**
(print the QR codes). The format is transport-agnostic and never depends on the carrier.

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

## 2. Primitive encodings

| name | encoding |
|---|---|
| `u` | unsigned LEB128 varint (7 bits/byte, MSB = continue) |
| `s` | signed: zigzag (`(v<<1) ^ (v>>63)`) then `u`. -64..63 → 1 byte, -8192..8191 → 2 bytes |
| `b` | one unsigned byte |
| `str` | **tstr**: header `u (n<<1 \| coded)` then n bytes. coded=0: UTF-8. coded=1: STX1 short-text code (§3.4). Encoders choose the shorter form (tie → raw) and may always send raw. |
| `bytes` | `u n` + n raw bytes |
| `h4` | 4 raw bytes (library hash prefix) |
| `kv` | `u n`, n × (`u key`, value). Key bit 0 = 1: value is `str`; else `s` integer. Key ids per record type (§12). Unknown keys can still be parsed and skipped. |
| `rows` | `u n`, n × `kv` |
| `slist` | delta list: header `u (n<<1 \| nib)`, then n signed deltas (first from 0), nibble-packed two per byte when all fit in -8..7 |
| `SER` | `u n`, n × (`str` name, `slist` values) |
| `PL` | 2D point list without the pen: same as `L` but starting from (0,0) and SHIFT 0; empty = single byte 0 |
| `P3L` | `u n`, then an `slist`-style delta block of 3n values (x,y,z per point, delta from the previous point) |
| `P3LL` | `u n`, n × `P3L` |
| `FL` | faces: `u n`, n × (`u k`, k × `s` index delta from the previous index, running across faces) |
| `GL` | geo chain: `b q`, then an `slist`-style block of (lat, lon) deltas in units of 2^q × 1e-5 degree |
| `P` | point: `s dx, s dy` relative to the pen; the pen moves to the point |
| `L` (chain) | header `u (n<<1 \| nib)`, then n points, each relative to the previous one (the first relative to the pen). If `nib=1`, each point is one byte `(dx&15)<<4 \| (dy&15)` with dx, dy in -8..7; otherwise `s dx, s dy`. Every delta is multiplied by `2^SHIFT`. The pen ends at the last point. The encoder picks nib automatically. |
| `C3` | cubic segment (c1, c2, e) sent in **handle-relative order**: `c1-P0`, `e-P0`, `c2-e`. Handles are short, so they are mostly 1-byte deltas. |
| `S2` | smooth cubic (c2, e) sent as `e-P0`, `c2-e`. c1 = reflection of the previous cubic's c2 about P0, or P0 if the previous segment was not a cubic (SVG `S` rule). |
| `Q2` | quadratic (c, e) sent as `c-P0`, `e-c` |
| `LC3/LS2/LQ2` | chain of the above with the same `(n<<1\|nib)` header and nibble/SHIFT rules |
| `stops` | `u n`, then n × (`b offset 0..255`, `u paint`) |

**Paint reference** (`u`): 0 = none, k = palette slot k-1. Slots 0-15 are the standard palette
(black, white, gray, silver, red, maroon, yellow, olive, lime, green, aqua, teal, blue, navy,
fuchsia, purple: the 16 HTML/VGA colours). Slots ≥16 are defined by `COLOR`, `COLORA`, `LINGRAD` and `RADGRAD`.
A gradient occupies a slot and can be used anywhere a colour can.

## 3. Stream and chunks

There are two forms of the same data. The **stream form** is what goes over the air: it has the
shortest possible header. The **file form** is what is stored on disk or attached to a message:
the same bytes behind an 8-byte file magic, so that a file can be recognised by `file(1)`, by a
mail client or by a hexdump, and so that damage from a text-mode transfer is detected.

```
stream  = version caps libset [liblist] chunk*            on-air form
file    = magic stream                                    file form
magic   = 89 53 43 52 42 0D 0A 1A                         "\x89SCRB\r\n\x1a" (PNG-style)
version = b 0x01                 core grammar version (this document); MUST be < 0x80
caps    = u                      capability flags, §3.1
libset  = u                      standard-library set: 0 = explicit list follows, 1 = set 2026.1
liblist = u n, n × (u lib_id, u lib_version, 2 bytes = first 2 bytes of the library SHA-256)
chunk   = b typ  u len  payload[len]  crc16_be
typ     = ASCII type letter; bit 7 clear = raw payload, bit 7 set = compressed (§3.3)
crc16   = CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF) over typ+len+payload
```

Byte diagram of the default case:

```
file form   (11-byte header)
 byte  0    1    2    3    4    5    6    7    8        9        10
     +----+----+----+----+----+----+----+----+--------+--------+--------+---------
     | 89 | 53 | 43 | 52 | 42 | 0D | 0A | 1A | version|  caps  | libset | chunks...
     |    |'S' |'C' |'R' |'B' |CR  |LF  |^Z  |  0x01  |  <128  |  0x01  |
     +----+----+----+----+----+----+----+----+--------+--------+--------+---------
       |                                       \______ identical in both forms ______/
       +- high bit set: not text, not a valid UTF-8 start byte
stream form (3-byte header)
                                              +--------+--------+--------+---------
                                              | version|  caps  | libset | chunks...
                                              +--------+--------+--------+---------
```

* **Auto-detection.** A decoder reads the first byte. `0x89` means file form: the full 8-byte
  magic must follow, then the stream. Anything else is the version byte of a stream. The two
  cannot collide because a version byte is always < 0x80. A first byte of `0x89` followed by a
  wrong magic is reported as transfer damage (CRLF translation, 7-bit stripping), not as
  an unknown format.
* The magic follows PNG's design: the high bit catches 7-bit channels, `SCRB` names the format,
  `CR LF` catches CR/LF translation in either direction, and `^Z` stops `type` on DOS.
* **Overhead.** On the air the header is 3 bytes (version, caps, libset); the file magic adds
  8 bytes on disk only. Converting between the forms is a prefix/strip and never touches a
  chunk, CRC or signature (SIG/HASH cover the stream form, so a signature verifies in either
  form). A decoder that is handed a file MUST accept it; an encoder that writes a file MUST add
  the magic; a transport MUST NOT add the magic.
* The earlier experimental two-byte `"VR"` prefix and the `"VZ"` whole-stream container are
  **removed**: `"VZ"` collided with the UEFI Terse Executable signature, and per-chunk
  compression (§3.3) is what is used on the air.

| type | payload | meaning |
|---|---|---|
| `H` 0x48 | `u W, u H, u bg_paint`, ops (palette ops only) | canvas size in grid units, background, palette |
| `S` 0x53 | ops (`SYMDEF`) | user symbol definitions (ids 0-127) |
| `D` 0x44 | `b pass`, ops | drawing. **Each D chunk starts from the default state** (pen (0,0), fill none, stroke black, width 1, font 0, size 20, align left/baseline, text colour black, SHIFT 0). Higher pass numbers draw on top. |
| `T` 0x54 | `u tid, u W, u H, u bg`, ops | template definition (palette ops + drawing with `FIELD` ops and field-ref table cells). Receivers cache it. |
| `F` 0x46 | `u tid, crc16 of T payload (2 B), u n, n × str` | field values. Renders template `tid`; a CRC mismatch means a stale cache, so ask for the T chunk again. |
| `A` 0x41 | ops (`TIMELINE`, `TRACK`) | animation timeline |
| `G` 0x47 | `u page, str title` | page break: following D chunks belong to this page (page 0 = before the first G). H, S, T, A and palette are shared |
| `X` 0x58 | `u ext_id`, bytes | registered extension chunk, **must-understand** |
| `u` 0x75 | ops (0x90-0x9C) | audio clip synthesized by the receiver (§10). Ancillary |
| `r` 0x72 | ops (0xA0-0xBF) | typed data records (§12). Ancillary |
| `x` 0x78 | `u ext_id`, bytes | registered extension chunk, ignorable |
| `q` 0x71 | `u index (1-based), u total, u2 set id` | QR-sequence part marker (§17). Ancillary: decoders that do not know it skip it |
| `p` 0x70 | list of REF entries (§28.3) | reference to earlier messages: reply, quote, annotate, correct, acknowledge, forward. Ancillary: decoders that do not know it skip it |

**Chunk class by letter case** (as in PNG): an UPPER-case type changes what is drawn and is
*must-understand*; a lower-case type is *ancillary* and may be skipped. A chunk with a bad
CRC is skipped and the rest of the picture still renders. For broadcast (non-ARQ) links, put
one chunk in each link-layer frame so a corrupted length field cannot desynchronise the stream.

### 3.1 Stream header, versions and capabilities

The stream header is the core grammar version byte, `caps` and `libset`. In the default case
(`caps` < 128, standard library set) it is **3 bytes** (11 in file form). An explicit library
list costs 4 bytes per library (all 9 libraries of set 2026.1: 40 bytes of header in all).

`caps` lists what a receiver must support to render the stream. It is computed by the encoder:

| bit | capability | class |
|---|---|---|
| 1 | text (Hershey / TEXT, FIELD, TABLE, TEXTPATH, CHART labels) | must-understand |
| 2 | templates (T/F) | must-understand |
| 4 | animation (A) | must-understand |
| 8 | audio (u) | ignorable |
| 16 | 3D (M3_*) | must-understand |
| 32 | records (r) | ignorable |
| 64 | geo / maps | must-understand |
| 128 | raster blobs (IMAGE) | must-understand |
| 256 | interactive (LINK) | ignorable |
| 512 | pages (G) | must-understand |
| 1024 | signatures (SIG/HASH) | ignorable |
| 2048 | must-understand extensions present (X chunks, XOPM) | must-understand |
| 4096 | schematics (SCHEM, §16) | ignorable (draws a labelled placeholder box, §16) |
| 8192 | dimensions (XOP 64, §13.1) | ignorable, **advisory** (the model is drawn without its dimension lines; the notice says so) |
| 16384 | refs (`p` chunk, §28) | ignorable, **advisory** (the message is drawn on its own; the reference is not followed) |
| 32768 | equipment dictionary (`x` chunk, ext 65, §29) | ignorable, **advisory** (the list is not shown; the picture is drawn as before) |
| 65536 | lexicon text (`x` chunk, ext 66, §30) | ignorable, **advisory** (the text is not shown; the picture is drawn as before) |
| 131072 | starter-pack template reference (`x` chunk, ext 67, §31) | ignorable, **advisory** (the card is not drawn from the pack; the sender's map, QR and equipment chunks are, and the slot values are listed) |
| 262144 | form record (`x` chunk, ext 68, §32.6) | ignorable, **advisory** (the form is not drawn; the picture is drawn as before) |
| 2^14 … 2^29 | not yet assigned (other than 16384, 32768, 65536, 131072 and 262144) | ignorable by position (§3.1.1) |
| 2^30 and up | not defined in core v1 | must-understand (§3.1.1) |

**Decoder behaviour (normative):**

| situation | action |
|---|---|
| version byte **newer** than this decoder | **never reject**. Render known ops; skip later ops by length (`code  u len  body`, required of every opcode added after v1); notice *Core version N (this decoder: 1). Some content may be missing. Upgrade recommended.* Unknown cap bits and unknown chunks on a newer stream are treated as best-effort. |
| version byte older than this decoder | render (v1 is a subset); notice the version if it is unexpected |
| caps bit set that the decoder lacks, must-understand class (a bit below 2^14 marked so in the table, or any bit at 2^30 or above), **same** core version | **reject** with reason ("needs capability '3d'") |
| caps bit set that the decoder lacks, ignorable class (a bit marked so in the table, or any unassigned bit from 2^14 to 2^29, §3.1.1) | skip that content, note it, **never reject** |
| unknown UPPER-case chunk type / X chunk with an unknown ext id, same core version | **reject** with reason |
| unknown lower-case chunk / x chunk | skip silently |
| `XOPM` op with an unknown ext id, same core version | **reject** with reason |
| `XOP` op with an unknown ext id, or `PRIV_xx` op | skip (its length is known) |
| opcode in 0xE0-0xEF in a **v1** stream | stream invalid → reject |
| opcode not in v1, in a **newer** stream | skip by length (`code  u len  body`); notice the skipped op |
| bad CRC | skip that chunk, render the rest (radio loss is normal) |
| library missing, version differs, or hash differs | **never reject**. Render with the local copy; notice *Library mismatch: NAME vX required, vY installed. Upgrade recommended.* Unknown symbol ids draw a placeholder box. |
| chunk compressed with a zstd dictionary the receiver lacks | skip that chunk, list it as undecodable, render the rest, same mismatch notice |

#### 3.1.1 Capability classes (the position of a bit decides)

*Problem this rule fixes.* The first v1 decoders treated every cap bit they did not know as
must-understand. A sender that set an *ignorable* bit for a feature added later (8192 for
dimensions, §13.1) was therefore rejected by those decoders under policy `reject`, although
every v1 decoder already skips the content by length. The class of a bit has to be readable by
a decoder that has never heard of it, so the class is now fixed by the bit's **position**.

| bit index (value) | class | decoder that does not know the bit |
|---|---|---|
| 0 to 13 (1 to 8192) | assigned, class in the table above | as in the table |
| **14 to 29 (16384 to 2^29)** | **ignorable** | renders, never rejects, notes it: *This message uses optional capability bits 0x… that this receiver does not know. That content is skipped. Upgrade recommended.* |
| 30 to 62 (2^30 and up) | must-understand | rejects under `reject` (best-effort renders and shows the INCOMPLETE badge) |
| 63 and up | reserved, must-understand | as above |

Rules for registering a bit: a feature whose content a v1 decoder can skip by length (an
`XOP`, a lower-case chunk, a skippable opcode) takes the next free bit in 14 to 29. A feature
that changes what the rest of the stream means takes a bit at 30 or above (or a bit below 14
only if one is still free; none is). Bits are never reused.

**Advisory bits.** Bits 8192, 16384, 32768, 65536, 131072 and 262144 describe content that announces itself (`XOP` id 64,
chunk type `p`, `x` chunk ids 65, 66, 67 and 68). They add nothing a receiver needs in order to render, so an encoder
**SHOULD NOT set them**: the reference encoder omits them by default
(`compute_caps`; `doc.advisory_caps = True` sets them). A receiver that knows the content
renders it whether or not the bit is set. A sender sets an advisory bit only when it knows its
receivers follow this section and it wants them to *name* what they skip.

**What this means for decoders that already exist.**

| decoder | stream **without** advisory bits (new encoder default) | stream **with** bit 8192 or 16384 |
|---|---|---|
| built before this rule, unknown bit = must-understand | renders, as before (the `XOP` and the `p` chunk are skipped by length) | **rejects** under `reject`; renders under `best-effort` with its unsupported-capability notice |
| built to this section | renders; a receiver that knows `p` or XOP 64 follows them | renders; notes the bit if it does not know it |

A rule cannot change a decoder that is already deployed. The fix for that population is on
the sending side: new encoders omit the advisory bits, and a **gateway** that forwards a file
to an older receiver rewrites only the `caps` field with `set_caps(data, remove=ADVISORY_CAPS)`.
The `caps` field is not covered by chunk CRCs, and is not part of the message ID (§28.2). It
**is** covered by a signature over the stream prefix, so a gateway cannot strip bits from a
signed stream. Sign a stream only after deciding its `caps`. The reference decoder takes
`caps_rule="classed"` (this section, the default) or `caps_rule="legacy"` (the old behaviour,
kept so that tests can show what an old receiver does). `samples/gallery/model_*` were
re-issued without bit 8192 for this reason; each file is one byte shorter.

A viewer may offer a *best-effort* mode instead of rejecting unknown **extensions** (XOPM,
unknown critical chunks, missing must-understand caps on a v1 stream): it renders what it
understands and shows an "INCOMPLETE: needs …" badge (`samples/p2/ext_demo_best_effort.png`).
The reference decoder does this with `decode(..., policy="best-effort")`.

Library mismatch, a missing zstd dictionary, and a core version newer than the decoder are
**always** best-effort, even under `policy="reject"`. The renderer overlays a clear notice
naming the library or version and suggesting an upgrade (`samples/p2/lib_mismatch.png`).

**The core grammar is frozen.** Every later feature arrives as a registered extension
(XOP/XOPM/X/x, with `caps` bit 2048 when it is must-understand) or as a new library version.
Version byte 2 is reserved for a genuinely breaking grammar change; starting with that
version, every opcode not defined in v1 **must** be encoded as `code  u len  body[len]` so
a v1 decoder can skip it.

### 3.2 Standard libraries (versioned separately from the core)

| id | library | content ids | in set 1 | fallback if missing or hash differs |
|---|---|---|---|---|
| 1 | Hershey fonts v1 | fonts 0-19 | yes | warn; draw with the local font (widths may differ slightly) |
| 2 | general symbols v1 | 128-255 | yes | warn; use local; an unknown id draws a labelled box |
| 3 | palette v1 | slots 0-15 | yes | warn; use the local palette |
| 4 | zstd dictionary v1 | - | yes | never reject; skip dictionary-compressed chunks and list them as undecodable; suggest `--robust` or an upgrade |
| 5 | schematic symbols v1 | 256-511 | yes | as 2 |
| 7 | GM synth map + Morse table v1 | programs, drum keys | yes | warn; play with the local synth |
| 8 | Natural Earth 110m land v1 | basemap 2 | yes | warn; draw the map frame without the basemap |
| 9 | schematic-std v1 (145 IEEE 315 / IEC 60617 symbols with pin maps) | SCHEM type indices 0-1023 | yes | never reject; render with the local set; a type the receiver lacks uses the definition carried in the SCHEM payload (§16.4), otherwise the SCHEM op is noted as incomplete |
| 10 | map symbols v1 | 512-767 (49 used) | yes | as 2; an unknown id draws a labelled box. APRS primary-table codes and GPX symbol names are part of the library (§15.4) |
| 6 | STX1 text model | - | **core** | frozen with grammar v1, never versioned separately (strings must always decode) |

`libset = 1` names the whole 2026.1 set in a single byte. A stream that needs other versions
uses `libset = 0` with an explicit list, or adds `REQLIB` ops (with 4-byte hashes) in its H
chunk. Library hashes are the SHA-256 of the canonical library data (`scribe/libs.py`; for library 8 the stream-form bytes of `lib/ne110_land.sbrd`);
the 2-byte prefix in the header is enough to *detect* a mismatch, not to authenticate.
Symbol id ranges: 0-127 user (S chunk), 128-255 lib 2, 256-511 lib 5, 512-4095 future
registered libraries, ≥4096 private.

### 3.3 Compression (per-chunk and whole-stream)

Two layers are defined. **Per-chunk compression is the one to use on the air**, because a
missing dictionary or a lost frame then only drops the chunks that actually need it.

**Per-chunk.** If bit 7 of the type byte is set, the payload is a compressed unit:

```
cpayload = u cmode  [u dict_version if cmode = 2]  zstd_frame
cmode    = 1  zstd, no dictionary (always decodable)
         | 2  zstd with standard library 4 at `dict_version`
```

The CRC covers the type byte (including bit 7), the length, and `cpayload`. A decoder that
lacks the requested dictionary **skips that chunk**, lists it as undecodable with the
library-mismatch notice, and renders every other chunk. It never rejects the stream.

The encoder option `--robust` (`encode(..., compress="robust")`, also `scribe.py pack --robust`)
picks, for each chunk, whichever of uncompressed or plain zstd is smaller. The resulting
stream stays fully decodable when the receiver's dictionary is missing or is a different
version. `compress="dict"` also considers cmode 2 and is smaller, but those chunks become
undecodable under a mismatch. A typical policy is: critical (UPPER-case) chunks use
`--robust`; optional (lower-case) chunks may use the dictionary if the sender accepts that
they may be listed as undecodable.

There is no whole-stream container; compressing the entire stream is left to the transport
(e.g. the file-transfer protocol's own compression).
The SCRIBE standard dictionary is library 4 (`dict/scribe_std_4k.zdict`).

### 3.4 Short text (STX1)

Free-text strings are coded with a static order-2/order-1 character model and a 32-bit binary
arithmetic coder (`scribe/textcode.py`, tables in `lib/stx1.bin`, SHA-256 prefix `201c66ea`).
The alphabet is printable ASCII, newline and an end-of-string symbol. A string containing any
other character is sent raw. The model was trained on public-domain English (Norvig
big.txt / Project Gutenberg) plus a generic radio phrasebook; none of the sample messages
are in the training text. On the canonical ICS-213 message the field values shrink from
463 to about 260 bytes.

### 3.5 Opcode space and registry

| range | use |
|---|---|
| 0x00-0x0F | control: NOP, END, REQLIB, LAYER, XOP (0E), XOPM (0F) |
| 0x10-0x2F | state, palette, paints |
| 0x30-0x5F | primitives, paths, clipping |
| 0x60-0x6F | text, tables, data visuals (QR, chart, maps; 0x6A SCHEM, §16) |
| 0x70-0x7F | grouping, transforms, symbols, REPEAT |
| 0x80-0x8F | animation |
| 0x90-0x9F | audio |
| 0xA0-0xBF | typed data records |
| 0xC0-0xCF | 3D |
| 0xD0-0xDF | interactive and media |
| 0xE0-0xEF | **reserved**, never valid in v1 |
| 0xF0-0xFF | private/experimental `PRIV_xx`: always `bytes`, so any decoder can skip them |

Extension ids (`XOP`/`XOPM`/`X`/`x`) come from one registry: 1-63 reserved for the core
editors, 64-4095 assigned on request (a public list, like the APRS tocall list),
≥4096 private (use your callsign in the payload). Record kv keys and library ids use the same
"core / registered / private" split.

## 4. Default state and coordinate model

* Grid units are integers. y points down, angles are clockwise from +x, and the canvas is `W×H`.
  The renderer scales the canvas to its output size.
* Widths are in half grid units (`WIDTH 2` = 1 unit).
* Text size is the **cap height** in grid units. Hershey glyphs have cap line -12 and
  baseline 9 (21 font units), so scale = size/21. Text is drawn as strokes with the `TCOLOR` paint,
  current `WIDTH`, and round caps and joins.
* `PUSH` saves the whole state including the transform and the pen; `POP` restores it.

## 5. Opcodes

| code | op | args | notes |
|---|---|---|---|
| 00 | NOP | | |
| 01 | END | | optional terminator |
| 10 | FILL | u paint | |
| 11 | STROKE | u paint | |
| 12 | WIDTH | u halfunits | |
| 13 | FONT | u id | standard Hershey font table, §6 |
| 14 | TSIZE | u cap height | |
| 15 | TALIGN | b | bits0-1: 0 left, 1 centre, 2 right; bits2-3: 0 baseline, 1 middle, 2 top |
| 16 | TCOLOR | u paint | text paint |
| 17 | CAPJOIN | b | bits0-1 cap (butt/round/square), bits2-3 join (miter/round/bevel) |
| 18 | DASH | u n, n×u | dash pattern in grid units; n=0 = solid |
| 19 | SHIFT | u s | chain deltas ×2^s (coarse grid for long freehand data) |
| 1A | ALPHA | b | sets scope opacity to the byte value (initially 255). PUSH inherits it and POP restores it. Repeating a value has no effect. Paint alpha and animated object opacity still multiply the result. |
| 1B | MARKERS | b start, b end, u size | line-end markers for stroked open shapes: 0 none, 1 arrow, 2 open arrow, 3 dot, 4 bar, 5 diamond |
| 1C | DASHOFF | u | dash phase |
| 03 | REQLIB | u id, u version, h4 hash | pins a library version (H chunk) |
| 04 | LAYER | b pass, b flags, str name | names a pass. flags: 1 hidden by default, 2 locked, 4 non-printing (H chunk) |
| 0E | XOP | u ext_id, bytes | ignorable extension op |
| 0F | XOPM | u ext_id, bytes | must-understand extension op |
| 20 | COLOR | u slot, b r, b g, b b | |
| 21 | COLORA | u slot, b r g b a | |
| 22 | LINGRAD | u slot, s x1 y1 x2 y2 (absolute), stops | |
| 23 | RADGRAD | u slot, s cx cy (absolute), u r, stops | |
| 24 | HATCH | u slot, b style, u spacing, u width/2, u fg, u bg | style 0 horizontal, 1 vertical, 2 /, 3 \\, 4 cross, 5 diagonal cross, 6 dots. Anchored to the canvas origin |
| 25 | PATTERN | u slot, u tw, u th, ops | tile drawn with ops, repeated; anchored to the canvas origin |
| 30 | MOVE | P | set the pen only |
| 31 | LINE | P | stroke from the pen to P |
| 32 | POLYLINE | L | from the pen through the points |
| 33 | POLYGON | L | closed; fill + stroke |
| 34 | RECT | P, u w, u h | P = top-left |
| 35 | RRECT | P, u w, u h, u r | rounded |
| 36 | CIRCLE | P, u r | |
| 37 | ELLIPSE | P, u rx, u ry | |
| 38 | ARC | P centre, u r, s start, s sweep | angles in 1/1024 turn; stroke only |
| 39 | PIE | same | filled wedge |
| 3A | CLIP | b flags | the current path (built with P_ ops) becomes a clip, intersected with the current clip, until POP. bit0 even-odd |
| 3B | CLIPRECT | P, u w, u h | |
| 40 | P_MOVE | P | path ops build a path that starts at the pen |
| 41 | P_LINE | P | |
| 42 | P_LINES | L | |
| 43 | P_CUBIC | C3 | |
| 44 | P_CUBICS | LC3 | |
| 45 | P_SCUBIC | S2 | smooth cubic (SVG S) |
| 46 | P_SCUBICS | LS2 | |
| 47 | P_QUAD | Q2 | |
| 48 | P_QUADS | LQ2 | |
| 49 | P_TQUAD | P | smooth quadratic (SVG T): control = reflection of the previous control |
| 4A | P_TQUADS | L | chain of T: **only end points are sent** (ideal for waves) |
| 4B | P_CATMULL | L | Catmull-Rom spline through the pen and all points, §7 |
| 4C | P_CATMULL_CL | L | closed Catmull-Rom loop (closes the subpath) |
| 4D | P_BSPLINE | L | uniform cubic B-spline, clamped (passes through the first and last points) |
| 4E | P_BSPLINE_CL | L | periodic closed B-spline (starts its own subpath) |
| 4F | P_CLOSE | | |
| 50 | P_END | b flags | draw the path: bit0 fill, bit1 stroke, bit2 even-odd |
| 60 | TEXT | P, str | Hershey text with the current font, size, alignment and paint |
| 61 | FIELD | P, u fid | like TEXT with the template field value (templates only) |
| 62 | TABLE | P, b flags, u ncols, u nrows, u rowh, ncols×u colw, cells | cell = `u h`: if h&1 it is a field ref `h>>1`; otherwise a UTF-8 string of length `h>>1`. flags: bit0 header row (shaded with the fill paint, bold), bit1 zebra rows. Grid lines use the stroke paint; text uses TCOLOR/TSIZE/FONT, left-aligned, padded 0.4×size and vertically centred. |
| 63 | TEXTPATH | b align, s offset, str | Hershey text along the current path (consumes it). align 0 start, 1 middle, 2 end; glyphs are centred on the path tangent and extend along the end tangents |
| 64 | QR | P, u module, b ecc, str | QR code generated at the receiver (ISO/IEC 18004, byte mode, smallest version, standard mask selection, ecc 0 L … 3 H), dark modules in FILL (black if none), white 4-module quiet zone |
| 65 | CHART | P, u w, u h, u dataset, b style | draws DATASET record `dataset`: 0 line, 1 bar, 2 scatter; +16 grid. Series colours are a fixed table |
| 66 | MAPVIEW | P, u w, u h, s lat0 lon0 lat1 lon1 (1e-5°), b proj, b basemap | opens a map frame (and clips to it). proj 0 equirectangular, 1 Web Mercator (the default of the builder), 2 azimuthal equidistant (§15.2). basemap bits0-3: 0 none, 1 raster tiles from the receiver's own cache (drawn as **labelled placeholders** when the receiver has no tiles), 2 the bundled Natural Earth basemap (§15.10); +16 graticule; +32 no frame |
| 67 | GEOPATH | b flags, GL | polyline/polygon in lat/lon inside the map frame; flags 1 closed, 2 fill |
| 68 | GEOMARK | s lat, s lon, u symbol, str label | |
| 69 | GROUNDTRACK | u orbit id, u start (unix minutes), u minutes, u step s | sub-satellite track of an ORBIT record, propagated with SGP4 at the receiver |
| 70 | PUSH | | |
| 71 | POP | | |
| 72 | TRANSLATE | s dx, s dy | |
| 73 | SCALE | s sx, s sy | 1/256 units |
| 74 | ROTATE | s a | 1/1024 turn |
| 75 | MATRIX | s a b c d (1/1024), s e f | full affine |
| 78 | SYMDEF | u id, u len, ops | body uses its own pen (starts at 0,0) and inherits the caller's state |
| 79 | USE | u id, P, u scale16 | draws a symbol at P, scaled by scale16/16. Ids ≥128 are the standard library |
| 7A | REPEAT | u n, s dx, s dy, s drot, ops | runs the body n times; copy i is drawn with `translate(i·dx, i·dy)·rotate(i·drot)` about the current origin, and its state is local |
| 80 | OBJ | u id, P pivot | starts an animatable object (wrap it in PUSH/POP) |
| 81 | OBJ_END | | |
| 82 | TIMELINE | u duration (10 ms ticks), b fps, b loop | |
| 83 | TRACK | u obj, b prop, b ease, u n, n×(u dt ticks, s dvalue) | keys are delta-coded |

Animation properties: 0 tx, 1 ty (grid units); 2 rotation (1/1024 turn); 3 scale (1/256);
4 opacity (0-255); 5 visible (0/1). Ease: 0 linear, 1 step (hold), 2 smoothstep. The object's
transform at time t is `T(pivot + (tx,ty)) · R(rot) · S(scale) · T(-pivot)`. Before the
first key a property holds the first value; after the last key it holds the last value.
**Cycle flag**: if bit 7 of the ease byte is set, then after the last key the track repeats
with period `t_last - t_first`. Rocking, blinking and spinning loops then cost 3-4 keys.
Sequences (slides, blinking, reveals) are `visible` tracks with step ease.

| C0-C8 | M3_* | | 3D, §13 |
| D0 | LINK | P, u w, u h, b action, str target | hot region: 0 URI, 1 go to page, 2 play audio clip, 3 toggle layer |
| D1 | IMAGE | P, u w, u h, b codec, bytes | raster escape hatch: 1 PNG, 2 JPEG, 3 WebP, 4 AVIF |
| F0-FF | PRIV_xx | bytes | private/experimental, skippable |

Animation properties 6, 7 and 8 (rx, ry, rz in 1/1024 turn) rotate the 3D content drawn
inside the object.

TRACK property 9 reserves object color. Its absolute key value is the §2 paint reference
(0 = none, otherwise palette slot + 1). Property 10 reserves progressive stroke reveal.
Its absolute key is an integer `q` from 0 through 255, denoting `q / 255` of path length.
Both use the existing signed value deltas, key times, easing and cycle rules. A reader
MUST silently consume the counted keys of any unsupported property and continue with
following content. Unsupported color leaves the authored paints intact. Unsupported
reveal leaves the stroke fully drawn. Independently supported tracks still apply.
The two reservations and their conformance vectors are specified in [ADR 0053](../docs/adr/0053-animation-color-and-path-reveal.md).

## 6. Standard tables (pre-installed)

**Fonts** (Hershey, public domain): 0 futural, 1 futuram (bold), 2 rowmans, 3 rowmand,
4 rowmant, 5 timesr, 6 timesrb, 7 timesi, 8 timesib, 9 scripts, 10 scriptc, 11 cursive,
12 gothiceng, 13 greek, 14 cyrillic, 15 markers, 16 meteorology, 17 symbolic, 18 japanese,
19 music. The glyph advance is the Hershey `right-left` width.

**Symbols** (ids 128+): 128 tower, 129 yagi, 130 dipole, 131 radio, 132 star, 133 arrow,
134 house, 135 tent, 136 tree, 137 bolt, 138 check, 139 warning, 140 globe, 141 sun,
142 cloud, 143 mic. Each is drawn in a 64×64 box centred on (0,0). Their
definitions are themselves SCRIBE op lists (`scribe/stdlib.py`).

## 7. Curve definitions (normative)

Let `P0` be the current point and `p1..pn` the listed points.

* **Catmull-Rom** (uniform, tension ½), through `K = [P0, p1, ..., pn]`. Segment i goes from
  `K[i]` to `K[i+1]` as a cubic with `c1 = K[i] + (K[i+1]-K[i-1])/6` and
  `c2 = K[i+1] - (K[i+2]-K[i])/6`. Open: `K[-1] := K[0]`, `K[n+1] := K[n]`. Closed: indices
  wrap and the loop returns to P0.
* **B-spline** (uniform cubic) with control points `Q = [P0, p1, ..., pn]`. Open: pad as
  `[Q0, Q0, Q..., Qn, Qn]` (clamped), so the curve starts at P0 and ends at pn.
  Closed: periodic. Each window `b0..b3` is the Bézier with
  `P0=(b0+4b1+b2)/6, C1=(2b1+b2)/3, C2=(b1+2b2)/3, P3=(b1+4b2+b3)/6`.
* Arcs and ellipses may be drawn as true conics or as 4-segment cubic approximations
  (k = 0.5523). The difference is below 0.03% of the radius.

## 8. Choosing a curve form (encoder guidance, from measurements)

* Freehand or traced organic shapes: **P_CATMULL**, about 2 bytes per knot.
* Repeating waves and scallops: **P_TQUADS** (1 byte per half period with nibbles).
* Hand-designed smooth shapes in an editor: **P_BSPLINE** (control polygon UI) or S-chains.
* Exact SVG import: explicit/smooth cubics. The SVG compiler detects runs of cubics that are
  exactly Catmull-Rom (±1 unit) and re-emits them as P_CATMULL.
* Dense tablet strokes: P_LINES. Nibble mode gives 1 byte per point automatically.

## 9. Other commands, and what is core vs extension

Rule for the frozen core: a feature goes in the core if (a) many kinds of picture need it,
(b) a receiver can implement it in well under a day, deterministically, with no large data or
external service, and (c) leaving it out would force senders to fall back to rasters. Anything
else is an extension or a library, so the core never needs a breaking change.

| feature | ops | core / ext | why |
|---|---|---|---|
| clip | CLIP, CLIPRECT | core | needed for maps, frames and insets; cheap with any 2D library |
| soft/alpha mask | - | **extension** (reserved id 1) | needs offscreen compositing; rare in radio pictures |
| hatch / tile pattern | HATCH, PATTERN | core | maps, schematics, forms (shaded areas) with no raster |
| dash, dash offset | DASH, DASHOFF | core | |
| arrow markers | MARKERS | core | diagrams are full of arrows; saves 10-20 bytes per arrow |
| text on path | TEXTPATH | core | map labels on roads and rivers, QSL lettering |
| layers | D-chunk passes + LAYER names/flags | core | editor layers map one-to-one; hidden construction layers |
| opacity | ALPHA, COLORA, object opacity track | core | |
| instancing / repeat | USE, REPEAT, M3_REPEAT, audio PATDEF/PLAY | core | fences, dial ticks, lattice sections, drum loops |
| interactive regions | LINK (URI / page / play audio / toggle layer) | core, ignorable cap | needed for multipage forms and QSL links; a still-image receiver ignores it |
| multipage | G chunk | core | forms with continuation pages, slide decks |
| raster escape hatch | IMAGE (PNG/JPEG/WebP/AVIF) | core, cap 128 | a photo inset must stay possible; the cap bit tells a vector-only receiver in advance |
| QR code | QR | core | 30 bytes vs ~200 for the smallest PNG; regenerated exactly by any QR library |
| charts | DATASET record + CHART | core | telemetry, SWR sweeps, propagation plots |
| maps | MAPVIEW, GEOPATH, GEOMARK | core (cap 64) | EMCOMM; the basemap is a *library* or the receiver's own tile cache, never sent |
| orbit ground track | ORBIT record + GROUNDTRACK | core (cap 64) | SGP4 is public, deterministic and small |
| schematic symbols | library 5 (ids 256+) | library | grows by versions without touching the grammar |
| Unicode text | tstr (UTF-8) | core | Hershey glyphs where they exist; other characters are drawn with any receiver font at the same cap height (shape not normative) |
| signatures | SIG / HASH records | core, ignorable | authentication, not encryption (Part 97.113 allows it; the content stays readable) |
| gradient meshes, filters, blur, embedded fonts | - | extension | heavy, rarely needed |

## 10. Audio (u chunk, ancillary)

A `u` chunk is a short clip that the **receiver synthesizes**. No audio samples are sent: it
carries note events (MIDI-like), CW text, and tone/chirp primitives. A document may have
several `u` chunks; they mix together.

### 10.1 Opcodes

| hex | op | args | meaning |
|---|---|---|---|
| 90 | TEMPO | u bpm | default 120 |
| 91 | TPQ | u | ticks per quarter note, default 4 (one tick = a 16th note) |
| 92 | PROGRAM | b ch, u prog | General MIDI program 0-127 for channel 0-15. **Channel 9 = GM percussion** (note number = GM drum key) |
| 93 | NOTES | b ch, u n, n × (u dt, b note′, [b vel], u dur) | a note block. `note′` bit 7 set means a velocity byte follows; otherwise the previous velocity in this block is reused (initial value 100). dt and dur are in ticks |
| 94 | CW | u dt, u wpm, u Hz, b vol, str | Morse text, keyed by the receiver |
| 95 | TONE | u dt, u Hz, u dur, b vol, b wave | wave 0 sine, 1 square, 2 triangle, 3 saw, 4 noise |
| 96 | CHIRP | u dt, u f0, u f1, u dur, b vol | linear frequency sweep |
| 97 | WAIT | u dt | advances the cursor |
| 98 | START | u t | the clip starts at timeline time t (10 ms ticks) |
| 99 | START_KEY | u obj, b prop, u k | the clip starts at the time of key #k of animation track (obj, prop) |
| 9A | VOLUME | b | clip master volume, 0-255 (default 255) |
| 9B | PATDEF | u id, b ch, NOTES-list | defines a note pattern (not played) |
| 9C | PLAY | u dt, u id, u count, u period | plays pattern `id` `count` times, every `period` ticks, from the cursor + dt (dt moves the cursor; the pattern does not) |

Pattern loops cut the Jingle Bells clip from 309 to 202 bytes (−35%); the notes are identical (tested).

### 10.2 Timing (normative)
* TEMPO and TPQ are constant for the whole clip: `tick = 60 / (bpm × tpq)` seconds. If the
  tempo changes, send another `u` chunk with its own START.
* The clip has one **cursor** in ticks, starting at 0. CW, TONE, CHIRP and WAIT add `dt` to the
  cursor first; the event then starts at the cursor. CW/TONE/CHIRP do *not* advance the
  cursor by their own length.
* A NOTES block starts at the current cursor. Within the block each note starts `dt` after
  the previous note's start (so chords use dt = 0). The block **does not move the cursor**,
  so consecutive blocks play in parallel, like MIDI tracks.
* Clip time 0 is placed on the animation timeline by START or START_KEY (default 0). This
  ties music to picture events: "start the jingle when the tree starts to rock".
* CW: PARIS timing, one unit = 1.2 / wpm s; dah = 3 units, letter gap 3, word gap 7. Edges are
  shaped with a 5 ms raised cosine (no key clicks). Characters not in ITU Morse are skipped.

### 10.3 Synthesis
The format fixes *what* plays (pitch, time, GM instrument family, level), not the exact
timbre, just as MIDI does. Receivers may use any GM-compatible synth (a SoundFont, or the
small additive synth in `scribe/audio.py`). Pitch: `440 × 2^((note-69)/12)` Hz. Loudness: velocity/127
(the reference synth uses (v/127)^1.5).

### 10.4 Standard MIDI files
`scribe/midi.py` converts NOTES/TEMPO/PROGRAM to SMF format 1 (one track per channel,
division = TPQ) and back, quantising to the TPQ grid. CW, TONE and CHIRP have no SMF
equivalent and are dropped on export.

## 11. Assembly language (SCRIBE ASM)

`scribe/asm.py` and `scribe.py asm|disasm` convert between the binary stream and a text form.
`assemble(disassemble(b)) == b` holds **byte for byte** for every valid stream (tested on
all samples), because the text carries every choice the encoder makes: absolute
coordinates (the encoder re-derives deltas and nibble mode deterministically),
raw-versus-STX strings (`{'raw': '...'}` forces raw), and the header fields. One op per line;
arguments are literals; a nested op list (SYMDEF, PATTERN, REPEAT) ends the line with `{`
and closes with `}`; `;` starts a comment. Record kv keys may be written by name.

```
; SCRIBE assembly (490 bytes)
.sbrd {'version': 1, 'caps': 1, 'libset': 1}  ; caps: text
.chunk H {'w': 640, 'h': 512, 'bg': 0}
COLOR 16, 11, 29, 81  ; #0b1d51
COLOR 17, 91, 42, 134  ; #5b2a86
LINGRAD 18, 0, 0, 640, 512, [(0, 17), (255, 18)]
.chunk D {'pass_': 0}
FILL 19
STROKE 0
RECT (0, 0), 640, 512
P_MOVE (0, 300)
P_QUAD ((20, 270), (40, 300))
P_TQUADS [(80, 300), (120, 300), (160, 300), (200, 300)]
P_END 2
USE 128, (600, 395), 18
FONT 1
TSIZE 100
TALIGN 1
TEXT (320, 192), 'N1VEC'
```
The full QSL listing is `samples/p2/qsl.scribe-asm`. It is about 3.9× the binary size, but it is
what an editor, a diff tool or a human on the air reads.

## 12. Typed data records (r chunk, ancillary)

Records carry *data*, not drawing. A receiver can file them in a log, a map or a calendar
even if it never renders the picture. Each record is one op. kv keys are
`(index << 1) | is_string` from the per-type tables below (`scribe/records.py`). Indexes
0-47 are core, 48-95 registered, 96+ private.

| op | fields | kv keys (index order) | text equivalent |
|---|---|---|---|
| A0 META | kv | TITLE s, AUTHOR s, CREATED i (unix min), DESC s, LICENSE s, LANG s, SOFTWARE s, SERIAL i, URL s, KEYWORDS s | JSON |
| A1 GEO | u id, s lat, s lon (1e-5° ≈ 1.1 m), kv | NAME s, ALT i (m), ACC i, TIME i, NOTE s | |
| A2 GRID | u value, b chars | - | Maidenhead, mixed radix 18,18,10,10,24,24,10,10,24,24 |
| A3 APRS | s lat, s lon, b symbol table, b symbol code, kv | COURSE, SPEED, ALT, COMMENT s, WIND_DIR, WIND, GUST, TEMP (°F), RAIN_1H, RAIN_24H, RAIN_MID (0.01 in), HUM, BARO (0.1 hPa), SRC s, DST s, PATH s | APRS101 position + weather |
| A4 VCARD | kv | FN, N, ORG, TITLE, TEL, EMAIL, URL, ADR, NOTE (s), CALL s, GRID i, TZ s | vCard 4.0 |
| A5 QSO | kv | CALL s, QSO_DATE i (days since 1970), TIME_ON i (min), FREQ i (Hz), MODE i (enum), MODE_STR s, RST_SENT s, RST_RCVD s, GRIDSQUARE i, NAME, QTH s, TX_PWR i (W), COMMENT, STATION_CALLSIGN, OPERATOR s, TIME_OFF i, SUBMODE, PROP_MODE, SAT_NAME s | ADIF 3 |
| A6 SCHED | u id, u base (unix min), rows | START i (min from base), DUR i, FREQ i (Hz), MODE i, LABEL s, EVERY i (min), NET s | iCal / CSV |
| A7 DATASET | u id, kv, SER | TITLE, XLABEL, YLABEL s, X0, DX, YEXP (values × 10^YEXP), UNIT s, XEXP | CSV |
| A8 ORBIT | u satnum, u yy, u day×1e8, u incl×1e4, u raan×1e4, u ecc×1e7, u argp×1e4, u M×1e4, u n×1e8 (rev/day), u rev, s ndot×1e8, s nddot mant, s exp, s bstar mant, s exp, u elset, str intl designator, str name | - | NORAD two-line elements; **rebuilds the exact TLE lines incl. checksums** |
| A9 HASH | b alg (1 SHA-256), u scope (0 = all stream bytes before this chunk), bytes digest (may be truncated) | | |
| AA SIG | b alg (1 Ed25519), str signer, bytes key (8-byte key id = SHA-256(pubkey)[:8], or the 32-byte key), bytes signature | | signs every stream byte before the r chunk that holds the SIG |

MODE enum: CW SSB USB LSB AM FM RTTY PSK31 FT8 FT4 JS8 SSTV OLIVIA MFSK DIGITALVOICE PKT VARA ARDOP
PACTOR M17 DSTAR DMR C4FM FSQ JT65 WSPR MSK144 Q65 HELL THOR SCRIBE DATA (index = code); other modes use MODE_STR.

## 13. Simple 3D (for animation)

Meant for rotating trees, towers, antennas and logos, not CAD. Model space is integer units, **y up**.
Rotations are 1/1024 turn, applied as Rz·Ry·Rx.

| op | args | builds |
|---|---|---|
| C0 M3_LATHE | u id, u segments, b caps (1 bottom, 2 top), u paint, PL profile (r, y) | surface of revolution about y (cones, cylinders, spheres, bells) |
| C1 M3_EXTRUDE | u id, u depth, b flags, u paint, PL polygon (x, y) | prism centred on z = 0 (stars, boxes, plates) |
| C2 M3_MESH | u id, u paint, P3L vertices, FL faces | explicit low-poly mesh (fallback) |
| C3 M3_WIRE | u id, u paint, u width/2, P3LL polylines | line geometry (lattice, elements, guys) |
| C4 M3_PLACE | u group, u child, s tx ty tz, s rx ry rz, u scale/256, u paint (0 = keep), u anim obj | adds a transformed child to a group. If anim obj ≠ 0, that object's rx/ry/rz tracks are added to the child's rotation (rotator!) |
| C5 M3_REPEAT | u group, u child, u n, s step tx ty tz, s step rx ry rz, u paint | n copies with cumulative steps (tower sections, ornament rings) |
| C6 M3_CAMERA | s yaw, s pitch, u distance (0 = orthographic), b reserved | |
| C7 M3_LIGHT | s yaw, s pitch (view space), b ambient | directional light |
| C8 M3_DRAW | u group, P screen centre, u scale/16, b mode | renders now: mode bit0 flat Lambert shading (else wireframe), bit1 face edges |

Rendering (normative for geometry, informative for pixels): transform → view
(`R_pitch · R_-yaw`) → perspective `x' = cx + s·x·d/(d+z)`, `y' = cy − s·y·d/(d+z)` →
painter's sort by mean depth → two-sided flat shading
`colour × (ambient + (1−ambient)·max(0, n·L))`. M3_DRAW inside an OBJ uses the object's
rx/ry/rz animation tracks; a cyclic track (ease bit 7) gives an endless rotation with 2 keys.

### 13.1 Dimension annotations (XOP 64, capability bit 8192)

A model that stands for a real object should say how big it is. A **dimension annotation** is a
linear, chain, radius/diameter, angular, leader-note or parameter-table item attached to a 3D
model. Values are **measured by the receiver** from the model geometry and are never sent, so a
dimension line cannot disagree with the drawing and an item typically costs 7 to 12 bytes.

**Carriage.** Annotations are one `XOP` with extension id **64**: `XOP 64, len, items`. An `XOP`
with an unknown id is skipped by its length in every v1 decoder (§3.1), so the model always
renders. Capability bit 8192 (`dimensions`, *ignorable*, **advisory**, §3.1.1) is available so that a
receiver that does know the bit can say plainly what it left out; the encoder leaves it unset
unless asked. Binding: the items annotate the
**most recent `M3_DRAW` in the same OBJ context** and are drawn straight after it with that draw's
camera, scale and rotation (including an animated rotation), so the dimension lines turn with the
model. Put the `XOP` immediately after its `M3_DRAW`, inside the same `OBJ`/`PUSH` block. A later
`M3_CAMERA` + `M3_DRAW` pair (a detail view, a drawing view) takes its own `XOP`. An `XOP 64`
with no preceding `M3_DRAW`, or one whose draw is hidden, draws nothing. Items are drawn with
the current `STROKE` paint (lines, arrowheads), `TCOLOR` paint (text) and alpha, in the current
transform and clip; text uses the built-in stroke font and the symbols `°` `±` `⌀` `Ω` `λ`.

**Older receivers.** A receiver that predates this addendum knows no id 64 and skips the
`XOP`, so the model always renders. The encoder **does not set capability bit 8192 by default**
(§3.1.1): a receiver built before the capability-class rule treats an unknown bit as
must-understand and would reject a stream that carries it under policy `reject`. Under
`best-effort` it renders the whole picture without dimensions and shows its unsupported-capability
notice. A sender that wants receivers to name what they skip sets the bit on purpose
(`doc.advisory_caps`); a gateway removes it with `set_caps` (§3.1.1). A receiver that knows the
bit but chooses not to implement the
renderer (`doc.unsupported & 8192`) MUST skip the items and overlay the notice
*This receiver does not support dimensions content: it is skipped or drawn as a placeholder.
Upgrade recommended.* The picture is complete either way; only the dimensions are missing.

**Payload.** A sequence of items until the end of the `XOP`. Integers use the stream's `u`/`s`
varints. `3s` is three `s` values (x, y, z in model units). Each item is `b head` (kind = low
4 bits, flags = high 4 bits) and a body.

| kind | name | body | flags |
|---:|---|---|---|
| 0 | SETUP | `b model_unit \| display_unit<<3`, `b precision \| text_size<<4`, `[u multiplier×100]`, `[u design frequency kHz]` | 1 multiplier present, 2 frequency present, 4 no unit suffix by default |
| 1 | LIN | `3s a` (from the pen), `3s b` (from a), offset, `[opts]` | bits 0-2 offset mode: 0 none, 1 x, 2 y, 3 z (one `s` distance), 4 general (`3s` vector); bit 3 opts |
| 2 | CHAIN | `3s base` (from the pen), `u n<<2 \| offset axis`, `s offset`, `n × s gap`, `[opts]` | bits 0-1 gap axis (0 x, 1 y, 2 z); 4 also draw the overall dimension; 8 opts |
| 3 | RAD | `3s centre` (from the pen), `u r`, `b angle` (1/256 turn), `[opts]` | 1 diameter; bits 1-2 circle normal axis; 8 opts |
| 4 | ANG | `3s vertex` (from the pen), `3s arm1`, `3s arm2` (both from the vertex), `u arc radius` (0 = 60 % of the shorter arm), `[opts]` | 8 opts |
| 5 | NOTE | `3s anchor` (from the pen), `s dx`, `s dy` (canvas units), `str text` | 1 arrowhead, 2 no leader line |
| 6 | PARAM | `[str title]`, `u x`, `u y`, `u n`, `n × entry` | 1 title, 2 x is the right edge |
| 15 | EXT | `u len`, bytes (skipped by length) | |

Kinds 7-14 are reserved. A receiver that meets a kind (or a PARAM key) it does not know stops
reading that payload, keeps what it has drawn, and adds a notice. **The pen:** every `3s` marked
"from the pen" is relative to the last point of the previous item (start: 0,0,0); LIN leaves the
pen at `b`, CHAIN at `base`, RAD at the centre, ANG at the vertex, NOTE at the anchor.

*SETUP* (optional, may repeat; applies to the following items, default mm, 0 decimals, 7-unit text).
Unit codes (model and display): 0 mm, 1 cm, 2 m, 3 in, 4 ft, 5 λ (display only), 6 km, 7 mil
(1/1000 in). `multiplier` is the size of one model unit in the model unit, ×100 (omitted = 1):
unit mil with multiplier 6250 means one model unit is 1/16 in. `precision` (0-15) is decimals
shown. Text size 0 is 7 canvas units, otherwise 4 + n. λ needs the design frequency; without it
a receiver shows millimetres, and the wavelength is c/f with c = 299 792.458 km/s (λ is shown with
at least 2 decimals).

*opts* (`b mask` then the fields in this order): bit 0 `b unit`; bit 1 `b precision`; bit 2
`u tol` (symmetric ±); bit 3 `u plus`, `u minus`; bit 4 `str text` (override; `<>` is replaced by
the measured text, so `"<> (x1.05)"` keeps the number); bit 5 reference dimension (parentheses);
bit 6 toggle the unit suffix. Tolerances are in units of 10^-precision of the display unit.

*Measured value* (the label a receiver MUST produce; `dims.labels()` in the reference code
and the vectors `dims_linear` and `dims_all` are the conformance surface):

| item | measured | label |
|---|---|---|
| LIN | \|b − a\| in model units | `N unit`; tolerance `N ±T unit` or `N +P/-M unit`; reference `(N unit)` |
| CHAIN | each gap, and (flag 4) their sum, as separate labels | as LIN, drawn at offsets d and 2d |
| RAD | r, or 2r for a diameter | `R` or `⌀` then the value |
| ANG | the angle between the arms, 0-180° | `N°` (decimals from precision) |
| NOTE | none | the text |

Numbers use `.` for the decimal point and as printf `%.Nf` (a negative zero prints as zero).

*Drawing* (informative; the reference renderer is `scribe/dims.py`): a linear dimension
offsets its endpoints by the offset vector, draws extension lines from the model points, a
dimension line with arrowheads (outside the points with stub lines when it is too short to hold
them), and the label above the line, rotated along it and never upside down. A chain draws
the gaps at offset d and the overall dimension at 2d. RAD draws a leader from the circle to a
shelf and the label beside it. ANG draws an arc of radius `arc` with arrowheads and extension
lines. NOTE draws a leader from the anchor to the text, which sits at (dx, dy). Text carries a
halo in the page background colour so that labels stay legible over the model.

*PARAM table.* A compact two-column table at canvas position (x, y), drawn after the other items.
Entry: `b key`. Key 0 is custom: `str label`, `str value`. Keys 1-127 are registered (below);
bit 7 set means the value is a `str` (overriding the number). Otherwise the value is `u` or
`s` as listed. An unregistered key stops reading.

| key | label | value | shown as |
|---:|---|---|---|
| 1 | Freq | `u` kHz | `145.0 MHz` |
| 2 | Gain | `s` ×0.1 | `5.0 dBd` |
| 3 | Gain | `s` ×0.1 | `7.1 dBi` |
| 4 | F/B | `u` ×0.1 | `19.0 dB` |
| 5 | SWR | `u` ×0.01 | `1.28:1` |
| 6 | Feed Z | `u` ×0.1 | `50 Ω` |
| 7 | Element dia | `u` ×0.01 | `6 mm` |
| 8 | Material | enum | aluminium, copper, steel, galvanized steel, stainless steel, brass, fibreglass, PVC, copper-clad steel, wood |
| 9, 10 | H beamwidth, V beamwidth | `u` | `67 °` |
| 11 | Boom | `str` | |
| 12 | Height | `u` ×0.01 | `12.19 m` |
| 13 | Polarization | enum | horizontal, vertical, RHCP, LHCP, slant 45 |
| 14 | Bandwidth | `u` kHz | |
| 15 | Weight | `u` g | `g`, or `kg` from 1000 g |
| 16 | Rated wind | `u` km/h | |
| 17 | Match | enum | direct 50 ohm, gamma, hairpin, beta, T-match, 1:1 balun, 4:1 balun, 9:1 unun, 49:1 unun, folded dipole, none |
| 18, 19 | Source, Note | `str` | |
| 20 | Takeoff | `u` ×0.1 | `°` |
| 21-25 | Elements, Max power (W), Wire (AWG), Sections, Radials | `u` | |
| 26 | Model | `u` equipment-dictionary code (`index << 4 \| cat`, §29.2) | the entry name, or `unknown model #N (dict vV)` |

**Size.** A SETUP is 3 bytes (4 with a frequency). The gallery Yagi carries eight measured dimensions
(three element lengths, three spacings, the boom, the element diameter), a leader note and an
8-row parameter table in 147 bytes of payload; the whole file is 535 bytes.

## 14. Conformance

A conforming decoder must: parse the stream header and apply §3.1; parse all opcodes; skip
ignorable unknowns, bad-CRC chunks, and chunks it cannot decompress; reset state per D chunk;
implement the curve formulas in §7; use the standard libraries in §3.2/§6 with their fallback
rules (render with the local copy, overlay the mismatch notice, draw a placeholder box for an
unknown symbol id); and follow the timing rules in §10.2 if it plays audio. On a same-version
stream, capabilities it lacks must be declared, so that it rejects must-understand content
instead of rendering it wrongly. A newer core version, a library mismatch and a missing
zstd dictionary are never a reason to reject the stream.

## 15. Maps: waypoints, routes, tracks, areas and map tools

Everything here is *additive* (`scribe/maps.py`, `mapdraw.py`, `mapsyms.py`; `geo_import.py` imports GPX/KML/GeoJSON into these primitives via `scribe geo2sbrd`). Data lives in
**records** (r chunk, ancillary, like §12). Drawing lives in **map ops** in the D chunk, which refer to
the records by id and to the nearest preceding MAPVIEW. The receiver computes everything that can be
computed (leg distances and bearings, areas, ring radii, scale bar, grid lines, coordinate text), so
none of it is transmitted.

**Wire form.** Every op in this section is `code  u len  body[len]`. A decoder that does not know an
op, or cannot parse its body, skips it by `len` and goes on (the same rule as §3.1 for newer cores).
Drawing ops need capability `geo` (64). Records need nothing. Opcodes AB-AE and B0-BF are allocated here.

Default units (no precision byte): lat/lon `s` 1e-5° (≈1.1 m), elevation decimetres, time seconds, datum WGS84;
§15.8 lets any record choose finer units. In the stream, time is a signed
varint of seconds since 2025-01-01T00:00:00Z; the IR and GPX use Unix time. Distances carry a unit code:
0 km, 1 mile (1.609344 km), 2 nautical mile (1.852 km). **All geodesy is ellipsoidal** (Karney's algorithms on the
datum's ellipsoid, WGS84 by default, §15.7); a sphere is an explicit option, never the default.

### 15.1 Records

| op | fields | notes |
|---|---|---|
| AB WPT | u id, b flags, s lat, s lon, [s ele], [s time], u sym, str name, [str comment] | flags: b0 elevation, b1 time, b2 comment. `sym` is an index into library 10 (id = 512 + sym) |
| AC ROUTE | u id, str name, b flags, u n, n × item | item: `u (id<<1)|1` = waypoint reference, or `u 0, s dlat, s dlon` = inline point (delta from the previous inline point) |
| AD GTRACK | u id, str name, b flags, [u dt], u nseg, nseg × segment | flags: b0 elevation, b1 time, b2 *regular* (set by the encoder when all dt are equal; one `dt` follows and per-point time is dropped). Segment: `u n`, the first point absolute (`s lat, s lon, [s ele], [s t]`), then the delta series lat, lon, [ele], [dt]; each series in blocks of ≤32 deltas, 4-bit packed when every delta is in -8..7, else varints |
| AE AREA | u id, str name, b flags, u nrings, rings | a ring is `u n`, first vertex absolute, then delta series lat, lon. Several rings = outer ring + holes (even-odd fill) |

The recorded-track encoding costs about 3 bytes per fix for a noisy 10 s walking track (1 662 B for
540 fixes, 1 197 B after the per-chunk zstd of `--robust`), against 97 B per fix for GPX text. *Simplification*
is a sender-side option: Douglas-Peucker in a local plane with a tolerance in metres (the receiver cannot undo it,
so the tolerance is the stated worst-case error). `elev_res_m` rounds elevation to a coarser step.

### 15.2 Projections (MAPVIEW `proj`)

0 equirectangular; **1 Web Mercator** (default; y = ln tan(π/4 + φ/2), the same math as OSM tiles, clamped at ±85.05°);
**2 azimuthal equidistant** centred on `(lat0, lon0)`. For proj 2, `lat1` is the *radius in degrees of arc* (1e-5°; 180° = whole
globe), `lon1` is 0, the frame is a circle inscribed in the w×h box, and distances and bearings measured from the centre are true:
`x = R·c·sin(az)`, `y = R·c·cos(az)` (c = angular distance, az = azimuth). Great circles through the centre are straight
lines; the scale bar is exact only along radii. Basemap 2 (land) is drawn clipped to the circle; with basemap 0 the circle is
filled paper-white. Map furniture (scale bar, north arrow, legend) is not clipped to the circle.

### 15.3 Drawing ops

State is the usual one (fill, stroke, width, dash, text size/colour). `MOPT` (B0: `b flags, b units, b coordfmt`) sets
options for the map frame: flag b0 collision avoidance, b1 no label halo, b7 extension byte follows (§15.7-15.9); default units (0 km, 1 mi, 2 nm); default
coordinate display (0 DD, 1 DDM, 2 DMS, 3 UTM, 4 MGRS, 5 Maidenhead).

| op | fields | draws |
|---|---|---|
| B1 MWPT | u id (0 = all), b flags, u size | waypoint symbols (size in px, pin tip on the position) with labels. flags: b0 name, b1 elevation, b2 comment, b3 time, b4 coordinates |
| B2 MROUTE | u id, b flags | polyline through the route; per-leg labels computed at the receiver. b0 leg distance, b1 leg bearing, b2 arrows, b3 total, b4 leg numbers, b5 geodesic legs |
| B3 MTRACK | u id, b flags | recorded track. b0 start/end markers, b1 elevation-ramp colour (blue→green→yellow→red between track min and max), b2 stats label (distance, ascent, duration), b3 time ticks |
| B4 MAREA | u id, b flags, u rows, u cols | polygon in the current FILL (solid, hatch, pattern) and STROKE. b0 name, b1 area, b2 perimeter. rows×cols > 0 draws a search-sector grid over the bounding box, clipped to the polygon, cells labelled A1, B1, … |
| B5 MRINGS | s lat, s lon, u step, u count, b unit, b flags | `count` circles on the ground (not on the screen) at `k·step/10` units. flags b0 labels |
| B6 MLINE | s lat1, s lon1, s lat2, s lon2, b flags, str label, [prec] | flags b0-1 mode (0 straight on the map, 1 great circle, 2 rhumb), b2 distance, b3 bearing (initial), b4 arrow, b5 label at the midpoint, b6 label the bearing *magnetic* (§15.11), b7 precision byte follows |
| B7 MRAY | s lat, s lon, u bearing (1/10°), u length (0 = to the frame edge), b unit, b flags, str label, [prec] | bearing line; b0 great circle (else rhumb), b2 bearing label, b4 arrow, b6 the bearing is *magnetic*: the receiver converts it to true with the declination (§15.11), b7 precision byte follows |
| B8 MGRID | b kind, u step, b flags | kind 0 lat/lon, step in 1/100° (0 = automatic); kind 1 Maidenhead, step 1 field, 2 square, 3 subsquare. flags b0 labels, b1 dashed, b2 *labels only* (no lines; send it last so the labels sit on top and avoid the drawn features) |
| B9 MSCALE | b corner, b flags | scale bar in the MOPT units with a "nice" length (1/2/5×10ⁿ), about 22% of the frame width |
| BA MNORTH | b corner, u size | north arrow. Points up on projections 0 and 1; on projection 2 it is rotated to the local meridian at the arrow's position, because north is not "up" away from the centre |
| BB MLEGEND | b corner, u n, n × (b kind, u arg, str text) | legend box. kind 0 line, 1 area, 2 dot, 3 library-10 symbol, 4 dashed line; `arg` is a paint (palette slot + 1) or a symbol index |
| BC MCOORD | s lat, s lon, b fmt, b flags, str label | position as text in the chosen format (255 = MOPT default); b0 draws a cross |
| BD MTEXT | s lat, s lon, b flags, str text | a label at a position; b0 dot |
| BE MDECL | b corner, u size, b flags, [u days] | declination diagram (§15.11). flags b0 diagram, b1 map date follows, b2 print the annual change |
| BF MLAYER | b layer, b flags, u param, [area] | receiver-side basemap layer reference (§15.10) |

Corner codes: 0 bottom-left, 1 bottom-right, 2 top-left, 3 top-right. All furniture is inset 18 px.
Coordinate display formats: DD `36.19170°N 82.70000°W`; DDM `36°11.502'N 082°42.000'W`; DMS `36°11'30.1"N 082°42'00.0"W`; UTM `17S 347148E 4006550N`; MGRS `18S UJ 23394 07395`
(1 m, truncated); Maidenhead 6 characters.

**Label collision avoidance** (`MOPT` b0) is a *rendering* rule. Labels are placed in order of drawing, trying the positions
E, NE, SE, N, S, W, NW, SW round the anchor. The first position that overlaps nothing already placed (symbols,
earlier labels, furniture) and fits inside the frame wins; if none is free the least-overlapping one is used. Receivers may do better, but
must not move a label further than a few label heights from its anchor. Without b0 labels go east of the anchor.

### 15.4 Symbol library 10 (map symbols v1)

49 symbols in a ±16 box, pin tip or centre at the origin, ids 512-560. Names and the codes below are the *registry*; the
drawing is part of the library data. It covers the commonly used APRS primary-table symbols (`/` dot, `-` house, `>` car,
`k` truck, `b` bike, `s` boat, `'` aircraft, `X` helicopter, `h` hospital, `P` police, `K` school, `;` tent, `c` command post,
`o` EOC, `r` antenna, `#` digipeater, `n` repeater, `O` balloon, `_` weather, `[` person, `a` ambulance, `f` fire truck, `H` hotel,
`A` aid station, `E` eyeball, `G` grid, `V` ATV, `` ` `` dish, `y` yagi, `w` water, `z` shelter, `:` fire, `+` red cross, `\` triangle, `.` x-mark)
plus general waypoint shapes (pin, flags, square, diamond, star, summit, trailhead, parking, danger, fuel, food, restroom, camera).
The index in a WPT record is the position in the registry. Each symbol also has a GPX `<sym>` name (Garmin-style, e.g.
`Campground`, `First Aid`, `Flag, Blue`), used on export and import. On import the GPX name wins over the APRS code (so `X` is the Garmin
x-mark); unknown strings become the pin. APRS secondary-table symbols are not included.

### 15.5 GPX and KML

`maps.gpx_export` and `gpx_import` convert waypoints, routes and tracks. Waypoint name, comment, elevation, time and symbol,
route points (a route point equal to a named waypoint becomes a reference on import), track segments with elevation and time. Not carried:
GPX extensions, `desc`, links, waypoint sorting. The pair is a fixed point: records → GPX → records is the identity, and
GPX text exported by this tool re-exports byte-identically. Tracks from third-party files can be simplified on import
(`simplify_m`). `kml_export` and `kml_import` handle the subset Placemark Point / LineString / Polygon (no time or symbols). The XML parser
refuses DTDs and external entities.

### 15.6 Conformance for maps

A receiver that implements the `geo` capability must render all ops of §15.3 using §15.2, and compute distance, bearing, great-circle
interpolation, rhumb lines and polygon area on the ellipsoid of §15.7 to at least the accuracy stated there, and UTM (Krüger series). It need not
match another receiver's label *placement* pixel for pixel. It must still show every label's text, which is fully determined by the data.
A receiver without `geo` skips the drawing ops by length and still files the records. A receiver that lacks a *layer* or *data*
(§15.10) never rejects the picture: it follows the mismatch policy of §3.1 (render the rest, draw the grid, overlay a notice).

### 15.7 Geodesy

Distance, azimuth, great-circle points, range-ring radii, polygon area and perimeter use **geodesics on the reference ellipsoid**
(Karney 2013, "Algorithms for geodesics"; the reference implementation uses `geographiclib`, accurate to about 15 nm). MOPT extension b0 selects the
model: **0 ellipsoid** (default) or 1 sphere of radius 6371.0088 km (up to 0.5% off, kept for comparing with older tools). An MRAY or MLINE
of mode 1 is a true geodesic; mode 2 is a rhumb line, which on the ellipsoid is computed from the isometric latitude and the meridian
arc (not a spherical approximation). The azimuthal equidistant projection of §15.2 is the exact ellipsoidal one: `x = s·sin α`,
`y = s·cos α` with `s` and `α` the geodesic distance and azimuth from the centre. Areas are geodesic polygon areas (Karney), so they
are exact on the ellipsoid. The verification set in `tests/test_geodesy_precision.py` includes the worked example of the geographiclib
documentation (JFK to Singapore Changi), the Flinders Peak to Buninyong line of the GDA94 technical manual, and a parity run against PROJ (`pyproj.Geod`).

### 15.8 Precision selector

Bit 7 of the flags byte of a record (WPT, ROUTE, GTRACK, AREA) or of a coordinate draw op (MLINE, MRAY, MRINGS, MCOORD, MTEXT)
announces one **precision byte** at the end of the op body. Without it the defaults apply and the op costs nothing extra.

| bits | field | 0 | 1 | 2 | 3 |
|---|---|---|---|---|---|
| 0-1 | coordinate unit | 1e-5° (1.11 m) | 1e-6° (11.1 cm) | 1e-7° (1.11 cm) | 1e-8° (1.11 mm) |
| 2-3 | elevation unit | 0.1 m | 0.01 m | 1 m | 0.001 m |
| 4-5 | time unit | 1 s | 0.1 s | 0.01 s | 0.001 s |
| 6 | datum | WGS84 | a datum code `u` follows | | |

Every `s lat`, `s lon`, `s ele` and `s t` of that op (including the delta series of a track or area) is then an integer in the chosen unit.
A receiver converts to the default units (floating point) before rendering, so a drawing op never needs to know the unit. Presets: *standard* (default,
1.1 m), *fine* (1, 1, 1: 11 cm, 1 cm, 0.1 s) and *survey* (2, 3, 3: 1.1 cm, 1 mm, 1 ms). Measured cost on the 540-fix SAR track
(2 m GPS noise, `results.md` section 9.1): 2.2 B per fix standard, 3.9 fine, 5.4 survey; one waypoint is 35, 38 and 41 B.
Time resolution is almost free because a regular interval is sent once (§15.1 flag b2). GPX and KML export keep the digits (7 decimals at 1e-7°).

### 15.9 Datums

The datum names the ellipsoid and the label of the coordinates; **it does not shift them**. Datum code `u`: 0 WGS84 (default), 1 NAD83 (GRS80),
2 NAD27 (Clarke 1866), 3 ETRS89 (GRS80), 4 GDA2020 (GRS80), 5 OSGB36 (Airy 1830), 6 ED50 (International 1924), 7 JGD2011 (GRS80). It can be set
for the whole map (MOPT extension b3, `u` follows) or for one record (precision byte b6). WGS84, NAD83, ETRS89, GDA2020 and JGD2011 agree to about 1-2 m
and are treated as identical for drawing. For the others a receiver with a transformation library converts to WGS84 (`geodesy.to_wgs84`, via PROJ when installed)
before drawing a basemap; without it the points are drawn as they are and a notice states the datum. Distances and areas between points of one datum are
computed on that datum's ellipsoid.

### 15.10 Layers: basemap data stays at the receiver

`MLAYER` (BF: `b layer, b flags, u param, [s lat0, s lon0, s lat1, s lon1]`) names a layer the receiver already holds and
sends **no geometry**. flags b0 explicit area follows (else the current MAPVIEW), b1 labels. `param` is the contour interval in tenths of a metre,
or the zoom level for tile layers.

| id | layer | | id | layer |
|---|---|---|---|---|
| 1 | land | | 6 | hillshade |
| 2 | coast | | 7 | relief |
| 3 | water | | 8 | buildings |
| 4 | roads | | 9 | places |
| 5 | contours (`param` = interval) | | 10 | emops (`param` = US state FIPS) |

Basemap 2 is the receiver's bundled Natural Earth set (public domain; 1:110m and 1:50m when the frame spans more than 12° or 45°, 1:10m otherwise): coastlines, admin-0 and admin-1 borders, lakes, rivers and populated places. It replaces the coarse library-8 land outline as the default land basemap. The card still sends only the basemap code and the frame; the coordinates stay in the app. Library 8 remains the coarse land polygons used when a receiver has no NEB1 file.

Layer 10 asks for an optional regional emergency-ops pack (REB1) for that FIPS code. Version 1 ships Tennessee (FIPS 47): Census TIGER/Line 2023 primary roads, places, hospitals (K1231), fire stations (K2193) and landmarks whose names contain SHELTER. Those files are public domain (17 U.S.C. § 105). They are **not** in the app binary. `dictupdate` skips a dictionary marked `optional` unless that name is requested; the editor's "Download Tennessee detail" does that request, checks the size and SHA-256, and keeps the version. A receiver without the pack draws Natural Earth and adds a notice. OpenStreetMap is not a source.

The reference receiver has land and coast (library 8) and contours from SRTM 1-arcsecond DEM crops (`layers/dem`, 3×3 smoothed, index contour every fifth line;
only for the equirectangular and Mercator views). A receiver without the layer, or without data for the area, follows the **mismatch policy**: it draws a labelled
lat/lon grid in the layer's place and overlays a notice ("Map layer 'roads' is not available on this receiver ... Upgrade recommended"). The rest of the map is unaffected.
The byte cost of a contour layer is 4-5 B.

### 15.11 Declination: true, grid and magnetic north

The receiver computes the **magnetic declination** `D` (positive east) from the World Magnetic Model **WMM2025** (valid 2025.0-2030.0; outside that range it is still evaluated, with a notice) at the map centre and the map date. The map date is the MOPT date (extension b2, days since 2025-01-01), else
the newest record time, else the receiver's clock; the sender transmits nothing else. `MDECL` draws the diagram: true north (star), magnetic north (half arrow), and,
on UTM and MGRS maps, grid north, with the angles as text (declination in degrees and E/W, model and date, `grid conv.` on UTM/MGRS maps, optionally the annual change). A bearing label on MLINE or MRAY is true by default; with flag b6 it is
a **magnetic bearing**: `magnetic = true − D`, and the label carries the suffix `M`. For MRAY with b6 the *sent* bearing is magnetic and the receiver converts it to true to draw the ray.
Grid convergence for UTM is computed from the Krüger series. The implementation matches all 100 official NOAA WMM2025 test rows to 0.01°.

## 16. Schematics (SCHEM op, library 9)

A schematic is sent as a **circuit description**, not as drawing ops: placed parts from a
standard symbol library, then *either* a netlist (the receiver draws orthogonal wires) *or*
the sender's explicit wires, or both. The receiver expands it into ordinary SCRIBE drawing ops,
so a schematic composes with titles, notes, templates and pages like any other content.
Reference code: `scribe/schematic/` (registered on import, like maps). Full payload grammar,
design notes and measurements: `scribe/schematic/SCHEM_SPEC.md`.

| item | value |
|---|---|
| opcode | `0x6A SCHEM`, length-prefixed (`0x6A  u len  body`); a decoder without it skips it by length |
| capability | bit 4096 `schematic`, **not** must-understand: a receiver without it renders everything else, overlays *This receiver does not support schematic content ... Upgrade recommended*, and draws a labelled placeholder box where the schematic would go (§16.6) |
| library | 9 `schematic-std` v1, in library set 1; hash = SHA-256 over every type's name, pins and both bodies as encoded ops |
| symbol grid | 8 symbol units = 1 schematic grid step = 1 pin pitch; `step` canvas units per grid step; two-terminal parts are horizontal with pins at (−32, 0) and (32, 0) |
| styles | flag bit 0 selects IEC 60617 bodies (zig-zag ↔ box resistor, distinctive ↔ rectangular gates, ...). Type index, pins and connectivity are **identical** in both styles |

### 16.1 Payload

```
s ox  s oy          origin (canvas units), SHOULD be the top-left of the drawing
u step              canvas units per grid step
u w   u h           extent in grid steps (the placeholder box of a receiver without SCHEM; 0 = unknown)
b flags             0 IEC | 1 RKM values (4k7) | 2 hop crossings | 3 hide refdes
                    | 4 hide values | 5 extension list | 6 nets | 7 wires
[ext]               u n, n x (u tag  u len  body); unknown tags are skipped by length
                      tag 1 u tsize   tag 2 symbol definition (16.4)
u nparts, n x part:
  u type            library 9 index (0-127 one byte); 1024+ = defined in this payload (tag 2)
  b o               bits 0-1 rotation (x 90 deg clockwise), 2 mirror (x -> -x, before rotation),
                    3-4 value kind (0 none 1 number 2 text 3 number + text),
                    5 explicit refdes number, 6 labels on the other side, 7 param follows
  s dx  s dy        grid position, delta from the previous part
  [u param]         gate inputs, switch positions, header pins, IC box geometry, port direction
  [pin names]       generic IC only: one per pin, u k (k > 0 standard pin-name table) or 0 + str
  [value]           number: u (zz(m) << 5 | e + 15) meaning m x 10^e; text: u k (k > 0 part
                    table entry k-1, e.g. 2N2222A, T37-2, 6C4) or 0 + str
  [u ref << 3 | unit]  explicit refdes number and unit letter (U1A = 1, 1)
nets  (bit 6):  u n, n x ( u (k << 1 | named) [str]  u pin0  (k-1) x u (gap - 1) )
wires (bit 7):  u n, n x ( u (nseg << 2 | from_pin << 1 | vertical_first)
                           from_pin ? u pin : s dx s dy (from the previous wire end)
                           nseg x s length   (grid steps, alternating H and V) )
                nseg = 0: free polyline  u k, k x (s dx s dy)
```

Pins are numbered globally, part by part, in each type's pin order (table 16.5). Refdes are
implicit: parts with a prefix are numbered 1, 2, ... per prefix in part order unless bit 5 gives
a number (later parts continue from it). Values carry no unit; the type implies it.

### 16.2 Connectivity (normative)

Two pins are connected if they share a net, touch (same grid point), or are joined by wires
(a wire end on a pin or on another wire's segment joins it; a plain crossing does not). Ground,
rail and net-label parts with the same type/value form one global net (all `ground` symbols
are one net, every `+12V` rail is one net, labels join by text). Junction dots are drawn
where three or more wire arms and pins meet. With bit 2, non-connecting crossings are drawn
with a hop.

### 16.3 Autorouting (informative)

When a net has no explicit wires, the receiver draws orthogonal wires itself. Only the
connectivity is normative; two receivers may draw different (equally correct) wires. The
reference router is deterministic grid A* on the schematic grid: part bodies are obstacles,
bends and crossings cost extra, wires leave pins along the pin direction, nets are routed
shortest first, and rail/label clusters connect each pin to its nearest rail symbol.
Senders that need an exact appearance send wires (bit 7); hybrid streams send wires for the
nets that matter and a netlist for the rest (nets already joined by wires are not routed).

### 16.4 Extensibility

* Library 9 is append-only within a version; new symbols get new type indices. A receiver
  with an older library meets an unknown index. The sender **should** include a tag-2
  definition for every type above the oldest library version it targets; without one the
  receiver cannot number pins, notes the SCHEM op as incomplete and draws nothing for it.
* Tag 2 also defines **user symbols** (type 1024+): `u type, str name, str refdes prefix,
  b label side (0 n 1 e 2 s 3 w), s x0 y0 x1 y1 body box, u npins, npins x (str name,
  s gx, s gy, b dir 0 L 1 R 2 U 3 D), u len, SCRIBE drawing ops` (len 0 = draw a labelled box).
* Unknown extension tags are skipped by length.

### 16.6 Receivers without SCHEM (normative)

Capability bit 4096 is ignorable and the `0x6A` op is length-prefixed, so any receiver can
step over it. Following the library/dictionary mismatch policy (§3.1), such a receiver

1. renders everything else in the stream,
2. overlays the notice *This receiver does not support schematic content: it is skipped or
   drawn as a placeholder. Upgrade recommended.*, and
3. if it can read the payload header (`ox oy step flags`, then the extent `w h`), draws a dashed
   box of `w × step` by `h × step` canvas units at `(ox, oy)` labelled "schematic (needs a newer
   decoder)"; otherwise it draws nothing there.

A receiver that has SCHEM but a library 9 older than the sender's follows §16.4 for the unknown
types and draws the labelled placeholder for the parts it cannot number.

### 16.5 Library 9 symbols (schematic-std v1)

145 types; first 24 in library-5 order. Categories: passive 20, rf 12, transistor 11, diode 10,
connector 10, tube 8, logic 8, power 7, antenna 7, audio 7, source 6, switch 6, magnetic 6,
annotation 6, meter 4, analog 3, protection 3, indicator 3, relay 3, block 2, ic 2, misc 1.
45 types have a distinct IEC 60617 body. The catalog is in `samples/schematic/catalog_ieee.png`
and `catalog_iec_variants.png`.

Type indices 0-127 cost one byte in a part record. The two most common non-electrical marks,
`test_point` (73) and `no_connect` (64), sit in that range; rarely used `tube_rect_fw` (128) and
`nmos_dualgate` (129) were moved out of it before library 9 was frozen.

| type | name | category | refdes | pins (in index order) | IEC body |
|---|---|---|---|---|---|
| 0 | resistor | passive | R | 1 2 | IEC |
| 1 | capacitor | passive | C | 1 2 |  |
| 2 | capacitor_pol | passive | C | + - | IEC |
| 3 | inductor | passive | L | 1 2 |  |
| 4 | diode | diode | D | A K | IEC |
| 5 | led | diode | D | A K | IEC |
| 6 | npn | transistor | Q | B C E | IEC |
| 7 | pnp | transistor | Q | B C E | IEC |
| 8 | ground | power | - | 1 |  |
| 9 | antenna | antenna | ANT | 1 |  |
| 10 | battery | source | BT | + - |  |
| 11 | switch | switch | SW | 1 2 |  |
| 12 | opamp | analog | U | - + OUT | IEC |
| 13 | crystal | passive | Y | 1 2 |  |
| 14 | transformer | magnetic | T | P1 P2 S1 S2 |  |
| 15 | fuse | protection | F | 1 2 | IEC |
| 16 | speaker | audio | LS | 1 2 |  |
| 17 | coax | connector | J | C S |  |
| 18 | lamp | indicator | DS | 1 2 |  |
| 19 | potentiometer | passive | RV | 1 2 W | IEC |
| 20 | varcap | passive | C | 1 2 |  |
| 21 | junction | annotation | - | 1 |  |
| 22 | mic | audio | MK | 1 2 |  |
| 23 | rx_tx | block | U | ANT |  |
| 24 | resistor_var | passive | R | 1 2 | IEC |
| 25 | trimpot | passive | RV | 1 2 W | IEC |
| 26 | thermistor | passive | TH | 1 2 | IEC |
| 27 | ldr | passive | R | 1 2 | IEC |
| 28 | cap_trim | passive | C | 1 2 |  |
| 29 | cap_feedthru | passive | C | 1 2 G |  |
| 30 | inductor_iron | passive | L | 1 2 |  |
| 31 | inductor_ferrite | passive | L | 1 2 |  |
| 32 | inductor_tapped | passive | L | 1 2 T |  |
| 33 | inductor_var | passive | L | 1 2 |  |
| 34 | inductor_toroid | passive | L | 1 2 |  |
| 35 | transformer_air | magnetic | T | P1 P2 S1 S2 |  |
| 36 | transformer_ferrite | magnetic | T | P1 P2 S1 S2 |  |
| 37 | transformer_ct | magnetic | T | P1 P2 S1 CT S2 |  |
| 38 | transformer_multi | magnetic | T | P1 P2 S1 S2 S3 S4 |  |
| 39 | balun | magnetic | T | P1 P2 S1 S2 |  |
| 40 | ferrite_bead | passive | FB | 1 2 |  |
| 41 | resonator | passive | Y | 1 2 G |  |
| 42 | breaker | protection | CB | 1 2 |  |
| 43 | switch_spdt | switch | SW | C A B |  |
| 44 | switch_dpdt | switch | SW | 1C 1A 1B 2C 2A 2B |  |
| 45 | push_no | switch | SW | 1 2 |  |
| 46 | push_nc | switch | SW | 1 2 |  |
| 47 | switch_rotary | switch | SW | C 1 2 3 4 |  |
| 48 | relay_coil | relay | K | A1 A2 | IEC |
| 49 | relay_spst | relay | K | A1 A2 COM NO | IEC |
| 50 | relay_spdt | relay | K | A1 A2 COM NC NO | IEC |
| 51 | zener | diode | D | A K | IEC |
| 52 | schottky | diode | D | A K | IEC |
| 53 | photodiode | diode | D | A K | IEC |
| 54 | varactor | diode | D | A K | IEC |
| 55 | tvs | diode | D | 1 2 | IEC |
| 56 | bridge | diode | D | AC1 AC2 - + | IEC |
| 57 | scr | diode | Q | A K G | IEC |
| 58 | njfet | transistor | Q | D S G | IEC |
| 59 | pjfet | transistor | Q | D S G | IEC |
| 60 | nmos | transistor | Q | D S G | IEC |
| 61 | pmos | transistor | Q | D S G | IEC |
| 62 | nmos_depl | transistor | Q | D S G | IEC |
| 63 | pmos_depl | transistor | Q | D S G | IEC |
| 64 | no_connect | annotation | - | 1 |  |
| 65 | nmos_power | transistor | Q | D S G | IEC |
| 66 | tube_diode | tube | V | P K |  |
| 67 | triode | tube | V | P G K |  |
| 68 | tetrode | tube | V | P G1 G2 K |  |
| 69 | pentode | tube | V | P G3 G2 G1 K |  |
| 70 | beam_tetrode | tube | V | P G2 G1 K |  |
| 71 | heater | tube | V | H1 H2 |  |
| 72 | triode_dh | tube | V | P G F1 F2 |  |
| 73 | test_point | annotation | TP | 1 |  |
| 74 | neon | indicator | DS | 1 2 |  |
| 75 | comparator | analog | U | - + OUT | IEC |
| 76 | opamp_pwr | analog | U | - + OUT V+ V- | IEC |
| 77 | gate_and | logic | U | I1 I2 O | IEC |
| 78 | gate_nand | logic | U | I1 I2 O | IEC |
| 79 | gate_or | logic | U | I1 I2 O | IEC |
| 80 | gate_nor | logic | U | I1 I2 O | IEC |
| 81 | gate_xor | logic | U | I1 I2 O | IEC |
| 82 | gate_xnor | logic | U | I1 I2 O | IEC |
| 83 | gate_not | logic | U | I O | IEC |
| 84 | gate_buf | logic | U | I O | IEC |
| 85 | ic | ic | U | 1 2 3 4 5 6 7 8 |  |
| 86 | reg_fixed | power | U | IN OUT GND |  |
| 87 | reg_adj | power | U | IN OUT ADJ |  |
| 88 | vsrc_dc | source | V | + - | IEC |
| 89 | vsrc_ac | source | V | 1 2 |  |
| 90 | isrc | source | I | + - | IEC |
| 91 | battery_multi | source | BT | + - |  |
| 92 | ground_chassis | power | - | 1 |  |
| 93 | ground_signal | power | - | 1 | IEC |
| 94 | rail_up | power | - | 1 |  |
| 95 | rail_down | power | - | 1 |  |
| 96 | net_label | annotation | - | 1 |  |
| 97 | port | annotation | - | 1 |  |
| 98 | offpage | annotation | - | 1 |  |
| 99 | meter_v | meter | M | 1 2 |  |
| 100 | meter_a | meter | M | 1 2 |  |
| 101 | meter_ma | meter | M | 1 2 |  |
| 102 | meter | meter | M | 1 2 |  |
| 103 | headphones | audio | J | 1 2 |  |
| 104 | key | audio | S | 1 2 |  |
| 105 | paddle | audio | S | DIT DAH COM |  |
| 106 | motor | misc | M | 1 2 |  |
| 107 | buzzer | audio | BZ | + - |  |
| 108 | antenna_dipole | antenna | ANT | 1 2 |  |
| 109 | antenna_loop | antenna | ANT | 1 2 |  |
| 110 | antenna_yagi | antenna | ANT | 1 |  |
| 111 | antenna_vertical | antenna | ANT | 1 |  |
| 112 | antenna_gp | antenna | ANT | 1 |  |
| 113 | antenna_loopstick | antenna | L | 1 2 |  |
| 114 | coax_cable | connector | W | 1 2 S |  |
| 115 | conn_bnc | connector | J | C S |  |
| 116 | conn_so239 | connector | J | C S |  |
| 117 | conn_sma | connector | J | C S |  |
| 118 | jack_mono | connector | J | T S |  |
| 119 | jack_stereo | connector | J | T R S |  |
| 120 | header | connector | J | 1 2 |  |
| 121 | terminal | connector | TB | 1 |  |
| 122 | rf_amp | rf | U | IN OUT |  |
| 123 | mixer | rf | U | RF IF LO |  |
| 124 | oscillator | rf | U | OUT |  |
| 125 | filter_lp | rf | FL | IN OUT |  |
| 126 | filter_hp | rf | FL | IN OUT |  |
| 127 | filter_bp | rf | FL | IN OUT |  |
| 128 | tube_rect_fw | tube | V | P1 P2 F1 F2 |  |
| 129 | nmos_dualgate | transistor | Q | D S G1 G2 | IEC |
| 130 | block | block | U | IN OUT |  |
| 131 | dummy_load | rf | R | 1 |  |
| 132 | filter_bs | rf | FL | IN OUT |  |
| 133 | attenuator | rf | AT | IN OUT |  |
| 134 | coupler | rf | DC | IN OUT REF FWD |  |
| 135 | circulator | rf | U | 1 2 3 |  |
| 136 | spark_gap | protection | E | 1 2 |  |
| 137 | optocoupler | ic | U | A K C E |  |
| 138 | lamp_incand | indicator | DS | 1 2 |  |
| 139 | triac | diode | Q | MT1 MT2 G |  |
| 140 | phototransistor | transistor | Q | C E | IEC |
| 141 | dc_jack | connector | J | + - |  |
| 142 | crystal_filter | rf | FL | IN OUT |  |
| 143 | vsrc_pulse | source | V | 1 2 |  |
| 144 | earphone | audio | J | 1 2 |  |

## 17. SCRIBE in QR codes, NFC tags and on paper

A SCRIBE file is small enough for a QR code, which makes the format useful far from any radio: a printed QSL card whose QR holds the
rig schematic, a paper archive of a field log, a trail-head sign with the local map, an NFC tag, a LoRa/Meshtastic packet. The reference tool is
`scribe qr` (export) and `scribe qr-decode` (scan back); `scribe/qr.py` is the library.

* **Payload.** The QR holds the **file form** (§3: the 8-byte magic plus the stream), in **byte mode** (no text encoding, no ECI), so a scanned code is a complete `.sbrd`.
  Generic phone scanners will show it as binary garbage; a SCRIBE reader recognises the magic. The magic costs 8 bytes, which moves a
  symbol up one version in about one case in five (28 of 127 sample/ECC combinations measured).
* **Version.** The encoder picks the smallest QR version (1-40) that holds the data at the chosen error-correction level; micro QR is not used.
  Default ECC is **M** (15% recovery); use **Q** or **H** for printed material that will be folded, stained or photographed at an angle,
  **L** for the screen. Byte-mode capacity of a version-40 symbol: L 2953, M 2331, Q 1663, H 1273 bytes.
* **More than version 40: a sequence.** The exporter warns and deals the stream's **chunks** (§3) out to several codes; the chunks are self-delimiting and CRC-checked,
  so nothing is re-encoded. Each code is itself a complete SCRIBE file: magic, header, a `q` chunk `u index, u total, u2 set id` (the CRC-16 of the original
  stream, used to keep two sets apart), the canvas `H` chunk repeated, and its share of the other chunks. So any one code renders alone as a partial picture (a lost chunk loses
  only its own drawing, as in §3), and `qr-decode` merges a complete set, scanned in any order and with repeats, back into the **original stream byte for byte**.
  A records chunk (`r`) that is too large is cut at record boundaries. A single chunk or record that cannot fit one code is reported (rebuild the picture with a
  smaller `--chunk`, or simplify the track); a part may be limited to a smaller symbol with `--max-version`, which is easier to scan from a screen.
* **Scanning.** `qr-decode` reads PNG files with zxing-cpp, falling back to OpenCV and then pyzbar, all of which can return the raw bytes.
* **Not the same as the QR draw op.** SCRIBE can also *draw* a QR code inside a picture (op 64 `QR`, used by `samples/p2/qr_card`); that is a picture of a code. This section is about carrying a whole
  SCRIBE file inside one.

Measured versions (file form, byte mode, `samples/qr/qr_results.md`): the QRP transmitter schematic (313 B) needs version 11 / 13 / 16 / 19 at L / M / Q / H; the ham map (458 B) 14 / 17 / 20 / 23;
the 3D tree animation (772 B) 19 / 22 / 27 / 31. The SAR map (2 386 B) needs version 36 at L and a two-code sequence at M.

## 29. Equipment dictionary (x chunk, ext id 65, capability bit 32768)

Hams describe a station with the same few hundred names: the rig, the beam, the tower, the program. An **equipment
list** replaces those names with short codes into a **dictionary the receiver already has**, so `Icom IC-7300, 100 W`
costs about 8 bytes instead of 19, and a viewer can show the facts behind the name (bands, power, loss per 100 ft)
without any of them being sent. The dictionary is optional, versioned, append-only and ignorable: a receiver without it
draws the picture exactly as before.

### 29.1 Carriage

An equipment list is one lower-case **`x` chunk** with extension id **65** (`u ext_id`, then the payload below). Any
number of lists may appear in a stream (a field day has one per station). `x` is ancillary: every v1 decoder skips an
`x` chunk whose id it does not know (§3.1), so the picture always renders. The reference encoder does **not** set the
capability bit by default, because bits at or above 16384 grow the `caps` varint to three bytes. Setting
`doc.advisory_caps = True` adds **bit 32768** (`equipment`, *ignorable*), so a receiver that knows the bit can say what
it left out. A list is drawn only when it carries a layout box (29.3); otherwise the receiver offers the lines in a side
panel or tap sheet. A damaged or newer-than-understood payload is skipped with a notice and never blocks the picture.

### 29.2 The dictionary

Dictionary **id 0, version 1** is `spec/equipment/equipment-dict-v1.json` (all data, with a source URL per entry where
one exists) and `equipment-dict-v1.sbeq` (a compact binary form of the names and main numeric facts). Entries are
grouped by **category** and addressed by `index` within it. Ids are **frozen**: a later version only appends entries.

| cat | name | what an entry is | key fields |
|---:|---|---|---|
| 1 | rig | transceiver, receiver, SDR, handheld, mobile, LoRa node | make, model, type, bands, modes, max power, years, source |
| 2 | computer | generic class (laptop, mini PC, Raspberry Pi 5/4B/3B+/Zero 2 W, SBC, tablet, phone) | CPU class, RAM, OS, interfaces |
| 3 | antenna | generic type (dipole, EFHW, Yagi, vertical, loop, ...) and common commercial models | type, bands, elements, gain, boom |
| 4 | tower | tower, mast, push-up, crank-up, tilt-over (ROHN 25G/45G/55G, ...) | face width, section, guyed height, load |
| 5 | rotator | Hy-Gain HAM-IV, T2X, Yaesu G-450/800/1000/2800 and others | vertical load, mast, brake |
| 6 | software | WSJT-X, JS8Call, fldigi, Winlink Express, VARA, Pat, N1MM+, Log4OM, HRD, SDR++, SDR#, GQRX, CHIRP, Direwolf, ... | kind, platforms, modes (only those the project page states), URL |
| 7 | amplifier | HF/VHF power amplifiers | max output |
| 8 | tuner | antenna tuners | power, range |
| 9 | feedline | coax and ladder line types | Z, loss per 100 ft at 30/50/150/450/900 MHz |
| 10 | power | power supplies and batteries | max current |
| 11 | interface | SignaLink, DigiRig, RigExpert, CAT cables | ports, PTT |
| 12 | accessory | microphones, keys, paddles, headsets | kind |
| 13 | mode | CW, SSB, FT8, VARA, Packet, ... | family |

Fields the sources did not state are **blank**. Nothing is estimated. `spec/equipment/README.md` lists the sources and
caveats per category and `STATS.md` the counts.

**Code.** `code = index << 4 | cat`. It is used by link attributes and by dimension PARAM key 26 (13.1). Inside a list the
category is in the item header, so the index alone is written (a LEB128 `u`: indexes 0 to 127 cost one byte; the 128
most common rigs are numbered first, so the popular ones do).

### 29.3 Payload

```
u8   dict_version        version of the dictionary the sender used
u8   flags               1 box, 2 user table, 4 dict_id, 8 title; bits 4-7 reserved (reject the payload)
[u   dict_id]            when flag 4 (0 = the SCRIBE dictionary; any other id is a private or third-party table)
[str title]              when flag 8
[u x, u y, u w, u h]     when flag 1: layout box in canvas units
[u n, n x user item]     when flag 2: the inline user table (29.5)
u    count
count x item
```

Item:

```
u8  header      bits 0-3 category | 16 has attributes | 32 has note | form << 6   (form 3 reserved: reject)
form 0 (dictionary)  u index
form 1 (free text)   str text
form 2 (user table)  u user_index
[attrs]  when 16
[str note]  when 32
```

User item: `u8 (category | 16 if attrs)`, `str text`, `[attrs]`. Attributes: `u n`, then `n` times `u key` and a value.
`key = id << 2 | class`; class 0 `u`, 1 `s` (zigzag), 2 `str`, 3 list (`u count`, count x `u`). A reader
skips an id it does not know **by class**, so the registry can grow without a version bump.

| id | name | class | meaning (shown as) |
|---:|---|---|---|
| 1 | power_w | u | `100 W` |
| 2 | height_dm | u | decimetres, `12 m high` |
| 3 | bands | u | bitmask over BANDS (below), `40m/20m` |
| 4 | elements | u | `3-el` |
| 5 | gain_dbi_x10 | s | `-3.5 dBi` |
| 6 | boom_cm | u | |
| 7 | length_dm | u | feedline or wire length, `30 m` |
| 8 | count | u | quantity |
| 9, 10, 11 | version, os, cpu | str | |
| 12 | ram_mb | u | |
| 13 | iface | u | bitmask over IFACES |
| 14 | modes | list | mode-category indexes |
| 15 | sections | u | `4 sections` |
| 16 | wind_area_dft2 | u | tenths of ft2 |
| 17-20, 27 | rotator, feedline, antenna, tower, link | u | a full code (29.2) |
| 21 | freq_khz | u | |
| 22 | name | str | a label ("main", "club") shown in front |
| 23 | role | u | index of ROLES (main, backup, portable, mobile, base, repeater, receive only, contest, emergency) |
| 24 | power_mw | u | |
| 25 | serial | str | |
| 26 | year | u | |
| 28, 29, 30 | capacity_kg, mast_mm, tilt_deg | u | |
| 31 | custom | str, str | **generic key/value**: `str key`, `str value`; may repeat |

BANDS (bit 0 first): 2200 m, 630 m, 160 m, 80 m, 60 m, 40 m, 30 m, 20 m, 17 m, 15 m, 12 m, 10 m, 6 m, 4 m, 2 m, 1.25 m,
70 cm, 33 cm, 23 cm, 13 cm, 9 cm, 5 cm, 3 cm, other. IFACES: USB, CAT, soundcard, serial, Ethernet, WiFi,
Bluetooth, GPIO, USB-OTG, GPS, CI-V, PTT, I2C.

Strings are `str` as in §2 (raw UTF-8 or STX1). The layout box is optional: without one the receiver decides how to show
the list. A box makes the list a drawn element: lines are `- ` plus the expanded item, the title (if any) first and larger,
the type size fitted to the box and never above 9 units.

### 29.4 Receiver behaviour (normative)

| situation | action |
|---|---|
| receiver has no equipment extension | skip the `x` chunk (it is ancillary); draw the picture |
| `dict_id` is not installed | show every code item as *unknown model #N (dict vV)*; show free-text and user items normally; notice *Equipment dictionary id N is not installed*; suggest installing it |
| `dict_version` newer than the receiver's | resolve the codes it has; for a code it lacks show *unknown model #N (dict vV): upgrade the equipment dictionary*; notice *Upgrade recommended* (the mismatch policy of §19) |
| `dict_version` older | resolve normally (ids are never reused) |
| attribute id unknown, class known | parse and ignore |
| reserved flag bit or reserved item form | skip the whole list with a notice |
| payload truncated or malformed | skip the list with a notice |

The receiver MAY show the entry's own facts from its dictionary (`spec_summary`) and, for a coax item with a length, the loss at
a stated frequency by log-log interpolation of the dictionary's datasheet points (30 to 900 MHz only; no extrapolation).
The sender MUST NOT rely on a receiver showing more than the lines.

### 29.5 Custom entries

Nothing about a piece of gear has to be in the dictionary:

1. **Free text.** Form 1 carries the name as a string with the category in the header and the same attributes, so a
   homebrew receiver is `{cat rig, text "Homebrew DC receiver", bands 40 m, custom IF=none}`.
2. **Generic attributes.** Attribute 31 carries any `key`/`value` pair, and may repeat.
3. **Inline user table** (flag 2). The sender defines its own entries once (category, name, attributes) and refers to them with
   form 2 as many times as it likes. This is how a club sends its own gear list (or an editor's "my equipment" table) and
   how a private dictionary extension travels: entries are local to the file and use no registry id.
4. **Another dictionary** (`dict_id` > 0) for a table a group publishes itself. A receiver that does not hold it falls back to
   the lines it can show (free text, user items) and says so.

Editors should offer the dictionary for matching and fall back to a custom entry rather than losing the text:
`equip.suggest("IC-7300 100 W into a 3 el Yagi 12 m up")` returns an item for the best dictionary match with `power_w`
and, separately, a free-text item for what does not match.

### 29.6 Integration with other features

- **Station and QSL cards.** A list in a box replaces the `Rig / Ant / Pwr` text line (`samples/gallery/station_card`,
  `fieldday_setup`). A separate list can sit beside the QSO table.
- **Dimension models.** Dimension PARAM key **26** (`Model`, a `u` code) names the dictionary entry behind a dimensioned
  model, for example the ROHN 25G tower (`samples/gallery/model_tower_equip`). The receiver prints the entry name; a code it lacks
  prints *unknown model #N (dict vV)*.

### 29.7 Size

`spec/equipment/SAVINGS.md` (generated by `tools/equipment_savings.py`) compares the list as a dictionary payload, as plain UTF-8,
as SCRIBE strings, and as zlib and brotli of the plain text. The 15-item home station is 367 bytes of plain text and
95 bytes as an `x` chunk (26 %); `Icom IC-7300, 100 W` is 19 bytes of text and 13 bytes in a file, 8 of them the payload.
A list whose entries are all free text costs about what the strings cost (3 items: 54 bytes of payload, 75 bytes of plain text), plus the chunk framing.
Test vectors are in `spec/equipment/VECTORS.md` (payloads, and what a receiver shows) and the core vector `equipment_list`.
The dictionary is built by `tools/build_equipment.py` from `spec/equipment/*.csv`; its `--check` refuses any change that
renumbers or removes an entry.

## 30. Lexicon text: ham terms, names, park references, greetings (x chunk, ext id 66, capability bit 65536)

Radio text repeats a small vocabulary: `CQ`, `DE`, `TNX`, `QTH`, `73`, section and state abbreviations, the
operator's name, `NO TRAFFIC`, `Merry Christmas`. **Lexicon text** writes such a text as a list of segments, each
either a literal string or a short token into tables the receiver already has. A token decodes to **exactly** the
characters it replaced, so the coding is **lossless**: what the sender typed is what the receiver shows. The tables are
optional, versioned and append-only, and the chunk is ignorable: a receiver without them never sees a different
picture, only a skipped chunk.

### 30.1 Carriage

One lower-case **`x` chunk** with extension id **66**. Like ext 65 (§29) it is ancillary and its capability bit
**65536** (`lexicon`, *ignorable*, bit index 16) is **advisory** (§3.1.1): the reference encoder leaves it unset unless
`doc.advisory_caps = True`. A text with a layout box is drawn there in the default font, sized to fit; a text without
one is offered beside the picture. A damaged, truncated or newer-than-understood payload is skipped with a notice.

### 30.2 Tables (lexicon version 1, `spec/lexicon/lexicon-v1.json`)

| table | entries | content | order |
|---|---:|---|---|
| terms | 807 | Q codes (ITU-R M.1172 QOA–QUZ and the ARRL amateur set, each also with `?`), QN net signals and HX handling codes (ARRL FSD-218), prosigns and CW abbreviations, ITU phonetics (`Alfa` and `ALFA`), precedences and ARL numbered texts (`ARL FIFTY`, ARRL FSD-3), net phrases, ARRL/RAC sections, US state and Canadian province codes, bands (47 CFR 97.301), modes, greetings and ham variants, holiday names, the generic words of park names | the commonest tokens of CW, FT8 and net traffic first |
| names | 13,897 | the top 5,000 US given names (SSA, births 1880–2017) merged with the top 10,000 surnames (2010 Census); a name in both lists appears once | by population share, so `James`, `John`, `Smith` are one byte |

Every term carries a kind, a meaning where the source gives one, and a source key (`term_sources`: title and URL).
`spec/lexicon/SOURCES.md` cites each source. Coverage: the 5,000 given names cover **94.20 %** of SSA births, the
10,000 surnames **68.36 %** of the 2010 population. Anything else (rarer names, `O'Brien`, which the Census lists
without the apostrophe) stays literal. Indexes are **wire codes**: a later version only appends.

Contest-exchange fields (Field Day classes, CQ zones 1–40, ITU zones 1–90, RST) are listed under `fields` for editor
forms. They are numbers or one- or two-letter codes that plain text already carries in a byte or two, so they are not
tokens. A token is worth having only when it is strictly shorter than the text; many two-letter terms are not, and the
encoder then simply leaves them literal (30.6).

### 30.3 Payload

```
u8   version            1
u8   flags              bit 0 box, bit 1 table versions present, bit 2 names upper case, bit 3 dictionary
                        version list (§32.2); bits 4-7 reserved (0)
[u x, u y, u w, u h]    if bit 0
[u lexicon_version, u equipment_dict_version]   if bit 1 (absent = 1, 1)
[u n, n x (u dict_id, u version)]               if bit 3
u    nseg
nseg x segment:  u v, then
  v == 0          literal: str (§2; raw or STX1, whichever is shorter)
  v & 3 == 1      term  index v >> 3; bit 2 = one space before the token
  v & 3 == 2      name  index v >> 3; bit 2 = one space before; upper case when flag bit 2 is set
  v & 3 == 3      extension sub = v >> 3, bit 2 = one space before:
                    sub 0  equipment, display name   u code (§29.2: index << 4 | cat)
                    sub 1  equipment, model only     u code
                    sub 2  park / award reference    u (prefix << 1 | five_digits), u number
                    sub 3-6  place, phrase, weather, other dictionary (§32.4)
```

A term or name index below 16 costs one byte with its space; below 2,048 two bytes. The park reference
`PP-NNNN` / `PP-NNNNN` (POTA, WWFF style) writes the 1–3 letter prefix in base 27 (`A` = 1) and the number, with the
digit count in the low bit, so `US-2942` is 5 bytes **and needs no park table**. Only canonical spellings are tokens:
a term exactly as listed, a name in Title case (or all upper case with flag bit 2). `jOHN` stays literal.

### 30.4 Receiver behaviour (normative)

| situation | action |
|---|---|
| no lexicon extension | skip the chunk (ancillary) |
| index beyond the receiver's table | show `[term #N]` / `[name #N]` / `[equipment #N]` in place; notice *Upgrade recommended* |
| unknown extension sub, reserved flag, truncated payload | skip the text with a notice |
| a park reference | show it as sent; a receiver MAY add name, location and grid from a park table it imported itself (30.7) |
| a term | MAY offer its meaning (tap to explain); MUST show the text as decoded |

### 30.5 Holidays and greetings

`holidays` lists 34 holidays with a **date rule**: `fixed MM-DD`, `nth N DAY MM`, `last DAY MM`, `easter ±d`
(Gregorian computus) or `orthodox-easter ±d` (Julian computus, shown on the Gregorian calendar, 1900–2099). US
federal holidays (5 U.S.C. 6103, per OPM) carry the Saturday→Friday, Sunday→Monday observed rule. Lunar and lunisolar
holidays (Eid al-Fitr, Eid al-Adha, Ramadan, Hanukkah, Passover, Rosh Hashanah, Yom Kippur, Diwali, Holi, Lunar New Year,
Vesak) carry a note instead of a rule, because their dates depend on a calendar or a moon sighting that this table does
not compute. `lexicon.holiday_date(name, year)` returns the date or `None`.

Greetings are terms: *Merry Christmas, Happy New Year, Happy holidays, Happy birthday, Congratulations, Get well soon,
Condolences, Best wishes, Season's greetings* and others, in Title and upper case, plus ham variants such as `73 and
Merry Christmas`, `73 ES HNY` and `Happy New Year de`. A greeting with a **slot** (`call`, `name`, `year`) is followed by
ordinary text, so `Happy New Year 2027 de N0SIM` is one token and a literal, losslessly.

### 30.6 Smallest on air (encoder rule)

The encoder **SHOULD** send each text in whichever lossless form is smallest on air: plain `TEXT` ops in the draw chunk,
or the lexicon chunk; each with every chunk-compression mode it supports (raw, robust, dict; §3.3). The reference
`lexicon.place(doc, text, box)` encodes the whole stream every way and keeps the minimum; `lexicon.segment` is a
dynamic program over token matches and literal runs that picks the cheapest segmentation. Because every option is
lossless the choice never changes what is shown. Measured (`spec/lexicon/SAVINGS.md`, whole stream holding only the text):

| text | plain | chosen |
|---|---:|---:|
| `John Smith` | 25 | 20 (lexicon) |
| `Cameron Callahan` | 30 | 23 (lexicon) |
| CW exchange (85 characters) | 80 | 74 (lexicon) |
| net check-in (67 characters) | 60 | 46 (lexicon) |
| `73 and Merry Christmas de N0SIM` | 40 | 30 (lexicon) |
| FT8 QSO log (6 lines) | 116 | 84 (lexicon + robust) |
| `TEST` × 60 | 160 | 41 (lexicon + robust) |

### 30.7 Optional receiver-side lookups (not bundled)

* **Parks.** The POTA park list is not bundled (its terms of use could not be confirmed to allow redistribution;
  `spec/lexicon/POTA.md`). `tools/pota_import.py` builds a local table from the user's own download of
  `all_parks_ext.csv`; `lexicon.park_info(ref, table)` reads it.
* **Callsign to name.** `tools/uls_hint.py` reads the user's own copy of the FCC ULS `EN.dat` and keeps only call sign,
  first and last name. The hint is shown only on the receiver, marked *per FCC ULS*, next to the call that was actually
  sent; it is never sent, never required and never bundled. ULS is public record but personal data; delete the file to
  remove the feature.

### 30.8 Suggest or replace (non-normative encoder guidance)

Coding is lossless and needs no policy. A **replacement** changes the wording (`ic7300` → `Icom IC-7300`) and is
governed by one shared matcher (`scribe.matcher`), used for equipment, places and the phrase book alike:

* **replace** automatically only on an exact, normalised-exact (case and punctuation only) or alias match, or a score
  at or above `auto_threshold` (0.97), and only when the coded form is **strictly shorter** on air;
* **suggest** (shown to the user; the message is unchanged) for scores from `suggest_threshold` (0.75) up to
  `auto_threshold`, for a strong match that is not shorter, and for any non-identical match when
  `preserve_exact_wording` is set;
* **keep** below `suggest_threshold`; when two different candidates are within `ambiguity_margin` (0.04); inside
  quoted text, a callsign, or a number next to a unit (`73 W` is seventy-three watts, not best regards); and for an
  entry flagged as a common word unless the case matches exactly (`Mobile` the city, `mobile` the word).

Each decision carries the score and a reason (`exact`, `normalized`, `alias`, `fuzzy`, `fuzzy-high`, `ambiguous`,
`low-confidence`, `common-word`, `not-shorter`, `preserve-exact-wording`, `protected:<kind>`). Examples: `IC-7300` →
*Icom IC-7300* and `IC-730` → *Icom IC-730* (both exact, never each other); `Rohn 25` → suggestion *Rohn 25G* (0.92);
`Happy New Yaer` → suggestion *Happy New Year*.

## 31. Starter pack: templates, themes, blocks and template-by-reference (x chunk, ext id 67, capability bit 131072)

A QSL card is mostly the same few things (callsign banner, QSO table, signal report, map, station block) in a style the
operator likes. The **starter pack** is a set of ready-made *templates* (26 layouts: classic, minimal, contest, POTA,
SOTA, DX/IOTA, satellite, holiday, SWL report, digital-mode, eyeball), a separate layer of *themes* (14 looks: palette,
fonts, frame, ornaments, background, accent shape), and a library of drop-in *blocks* that the templates are built from.
Any template takes any theme, so 26 × 14 = **364** ready combinations, and any palette role can be overridden besides.
Everything is ordinary SCRIBE. A **filled-in** card is a plain `H` + `D` stream any v1 receiver draws; it needs nothing
from this section. **Template-by-reference** is an optional shortcut for receivers that hold the same pack: the sender
names the template and theme and sends only the slot values, about a quarter of the bytes (§31.8).

### 31.1 Layers

| layer | what it is | where it lives |
|---|---|---|
| theme | 12 palette roles (`bg paper ink muted accent accent2 head headink line panel hilite shade`), a font and weight per text style (`title head body mono script`), a frame style, an ornament set, a background treatment, a header accent shape | `scribe/themes.py`, manifest `themes` |
| template | a layout tree of blocks with named *slots*; draws nothing by itself | `scribe/templates.py`, manifest `templates` |
| block | one drop-in drawing (header, QSO table, map, ...) with a size, parameters and the slots it reads | `scribe/blocks.py`, manifest `blocks` |
| slot | a named, typed value (call, grid, UTC, ...) with a global id | `scribe/slots.py`, manifest `slots` |

A theme never changes a template's structure, only its look. A template never contains colours, only palette *roles*.
That is what makes the two orthogonal. Blocks available: `frame`, `panel`, `header`, `banner`, `to_radio`, `qso_table`, `signal_report`, `map_pin`, `equip_block`, `station_info`, `badge`, `qr`, `logo_placeholder`, `separator`, `icon`, `chart_stub`, `greeting`, `kv`, `text_line`.

### 31.2 Slots

Slot ids are global, append-only and never reused. A receiver that does not have a template can still decode every slot
it knows and list `label: value`. A keyed receiver skips unfamiliar fields by their wire class and continues with later fields.
A historical alpha list ends at the first unknown slot ID.

| id | name | type | label |
|---:|---|---|---|
| 1 | `call` | str | Call |
| 2 | `name` | str | Name |
| 3 | `qth` | str | QTH |
| 4 | `grid` | grid | Grid |
| 5 | `date` | date | Date |
| 6 | `utc` | utc | UTC |
| 7 | `band` | band | Band |
| 8 | `mode` | mode | Mode |
| 9 | `rst_s` | rst | RST sent |
| 10 | `rst_r` | rst | RST rcvd |
| 11 | `freq` | freq | Frequency MHz |
| 12 | `their_call` | str | To radio |
| 13 | `their_grid` | grid | Their grid |
| 14 | `their_name` | str | Their name |
| 15 | `park_ref` | str | Park |
| 16 | `summit_ref` | str | Summit |
| 17 | `iota_ref` | str | IOTA |
| 18 | `satellite` | str | Satellite |
| 19 | `power_w` | uint | Power W |
| 20 | `snr` | snr | SNR dB |
| 21 | `qsl_via` | str | QSL via |
| 22 | `greeting` | str | Greeting |
| 23 | `message` | str | Message |
| 24 | `event` | str | Event |
| 25 | `venue` | str | Venue |
| 26 | `contest` | str | Contest |
| 27 | `exch_s` | str | Exchange sent |
| 28 | `exch_r` | str | Exchange rcvd |
| 29 | `dxcc` | str | Country |
| 30 | `operator` | str | Operator |
| 31 | `year` | uint | Year |
| 32 | `rig_text` | str | Rig |
| 33 | `ant_text` | str | Antenna |
| 34 | `qsos` | qsos | QSOs |
| 35 | `max_el` | uint | Max elevation |
| 36 | `sat_mode` | str | Sat mode |
| 37 | `uplink` | freq | Uplink MHz |
| 38 | `downlink` | freq | Downlink MHz |
| 39 | `score` | uint | Score |
| 40 | `qso_num` | uint | QSO number |
| 41 | `url` | str | URL |
| 42 | `sota_pts` | uint | SOTA points |
| 43 | `elev_m` | uint | Elevation m |
| 44 | `qsl_req` | qslreq | QSL request |
| 45 | `tagline` | str | Tagline |
| 46 | `club` | str | Club |
| 47 | `heard` | str | Heard |
| 48 | `pass_utc` | utc | Pass UTC |

Keyed strings carry a byte count and raw UTF-8. A standard band or mode is one unsigned index. A custom enum label uses the class-3 escape described in ADR 0013 §3.1. The class-2 QSO list wraps its row count and positional row data in a byte length. Historical alpha strings use a tagged length and support STX1. The slot registry and the value encodings are specified in ADR 0013 §§3–4.

**Field formats.** A template draws text through *field formats*, evaluated by the receiver over the slots (these become
the `F` chunk's strings): `{name}` is the slot's display text, `{name|default}` falls back to the default when the
slot was not sent, and `{? text with {name} ?}` is an optional group, shown only when every slot inside it was sent. A
slot that is absent and has no default makes its field the empty string; the receiver never draws a placeholder.

### 31.3 Themes

| id | key | name | background / frame / ornament / header shape |
|---:|---|---|---|
| 1 | `parchment` | Classic parchment | fibers / double / flourish / ribbon |
| 2 | `modern` | Modern flat | flat / thin / none / tab |
| 3 | `dark` | Dark | gradient / rounded / ticks / bar |
| 4 | `contrast` | High contrast (accessible) | flat / thick / none / bar |
| 5 | `retro` | Retro 70s | dots / rounded / stripes / stripe |
| 6 | `tactical` | Military / tactical | hatch / corners / chevrons / slash |
| 7 | `nautical` | Nautical | waves / rope / anchor / ribbon |
| 8 | `christmas` | Holiday: Christmas | snow / lights / stars / ribbon |
| 9 | `winter` | Holiday: winter ice | snow / double / snow / bar |
| 10 | `mono` | Minimal mono | flat / none / none / underline |
| 11 | `print` | Print-friendly B&W | flat / single / none / outline |
| 12 | `blueprint` | Blueprint | grid / corners / ticks / bar |
| 13 | `sunset` | Sunset gradient | gradient / rounded / stars / slash |
| 14 | `park` | Park / field | contour / stitched / pines / tab |

Theme ids are append-only. Each theme supplies all 12 roles; the pack's checks hold ink on paper to a contrast ratio of at least
7:1, header text on header, accent on panel and muted on paper to at least 4.5:1, and the *High contrast* theme to 7:1
for every text pair. Overrides set single roles to any 24-bit colour (§31.5), which is how a sender adds its own accent
to any theme.

### 31.4 The pack and its manifest

The pack is two files and one hash, published at `spec/starter/` and meant to be fetched from GitHub the same way as the
other dictionaries:

* `starter-pack-v1.json`: the manifest. Fields: `pack_id` (1), `version`, `ext_id` 67, `capability_bit` 131072,
  `roles`, `slots`, `themes`, `templates` (id, key, label, family, orientation, size, default theme, example slots, the
  field formats, the layout tree and its resolved `boxes`), `blocks` (name, label, default size, parameters, slots read), and
  `sbtp` (`file`, `bytes`, `sha256`). The viewer or editor loads it as a palette: pick a template, a theme, fill the
  slots, drop blocks on a canvas.
* `starter-pack-v1.sbtp`: the compiled templates. `"SBTP"`, version byte 1, `u pack_id`, then a brotli stream of
  `u n` and per entry `u template_id, u theme_id, u length`, and a stream-form SCRIBE `T` chunk. One entry per
  template and theme (364 entries, about 17.8 KB together). A receiver that holds the pack needs this file and no other.
* `COSTS.md` and `costs.json`: byte tables, generated.

Updates are append-only: new templates, themes, blocks and slots take new ids, and nothing is renumbered or removed. A
receiver verifies `sha256` and refuses a pack that does not match its manifest. The reference build is
`tools/build_starter.py`; `--check` fails when the committed files differ from what the code builds. The pack is **dictionary id 7** (`starter`, §32.1): the dictionary manifest (`spec/dictionaries/manifest.json`, §32.3)
lists the JSON with its size, SHA-256 and URL and the `.sbtp` as a *companion* file of the same version, and the update
client fetches and verifies both; a receiver prefers the newest cached version over its bundled copy. The manifest keys are
documented in `spec/starter/README.md`.

**Compiled templates.** A `T` chunk is ordinary: palette ops, then drawing ops whose text is `FIELD` (and table cells
`("F", i)`), so the matching `F` chunk (SPEC §3.4) supplies the strings. Palette slots: 0..15 standard; **16..27 the 12
theme roles** (paint value = slot + 1); 28..47 gradients and shades a template needs; **48 and up** are left to the
sender's own chunks (below). A palette override replaces the RGB of one of the role slots; no other part of the `T`
chunk changes.

**Dynamic regions.** A map with a path, a QR code and an equipment list depend on data a template cannot hold. A
template reserves a *region* for each; the sender adds that content as ordinary chunks (a `D` chunk with `MAPVIEW`,
`GEOMARK`, `GEOPATH` or `QR`, an `x` chunk ext 65) after the reference, using palette slots from 48. A receiver without
the pack draws those chunks anyway, which is why they are part of the stream rather than of the pack. A future version
may let the receiver generate them from the slots (§31.9).

### 31.5 Template reference payload

One lower-case **`x` chunk**, extension id **67**, ancillary. Payload after the `u ext_id`:

```
TPLREF  = b flags  [u pack_id]  u template_id  [u theme_id]  [overrides]  slots
flags   = bit 0 theme id present (else the template's default theme)
          bit 1 palette overrides present
          bit 2 pack id present (else pack 1)
          bit 3 keyed slots (set on every new payload); bits 4–7 follow ADR 0013 §4
overrides = u n, n * ( b role, b r, b g, b b )          role = index into the 12 theme roles
slots   = keyed_count n, n * ( u key, value )                      key = slot_id << 2 | wire_class
          class 0 = u; class 1 = signed zigzag; class 2 = u len + bytes
          class 3 = u type_id + u len + (u sem_ver + payload)
          or: b (0x40 + n), n * ( b frozen_slot_id, value_by_tag ), n = 1..48
          historical bit 3 clear = u n, n * ( b slot_id, alpha value )
```

With bit 3 set, a first list octet of `0x41`–`0x70` selects short tags for the frozen slots 1–48. Keyed counts 65–112 use two octets, `(n | 0x80), 0x00`. Ordinary keys and length-delimited compact groups carry future fields. Writers encode each valid candidate and emit the smallest. Ties prefer plain keyed fields, then groups, then short tags. ADR 0013 §§4.4–4.5 defines the value layouts and grouping rules.

So a theme costs **1 byte** (its id) and **0 bytes** when the template's default theme is wanted; the first palette
override costs 5 bytes (`u n` + 4) and every further one 4. Slots are sent in any order; a slot sent twice keeps the last
value. Test vectors: `spec/starter/vectors.json`
(slot encodings, field formats and three complete payloads, e.g. template 1, theme 7 + accent override).

### 31.6 Capability bit and receiver behaviour (normative)

Capability bit **131072** (`tplref`, *ignorable*, bit index 17) is **advisory** (§3.1.1): the reference encoder leaves
it unset unless `doc.advisory_caps = True`. It is not a profile bit a decoder must support. **Coordination:** ext id 66
and bit 65536 are the lexicon (§30); 67 and 131072 are this section; ids and bits in the same ranges are assigned by
adding a row to `spec/registry.md`.

A receiver that knows ext 67 and holds pack `pack_id` with the template:

1. expands the reference: the compiled `T` chunk for (template, theme), the overrides applied to the role colours,
   and an `F` chunk whose strings are the template's field formats evaluated over the slots (`F` chunk `tcrc` is the
   template CRC of the result);
2. draws it as for any `T`/`F` pair, then the sender's other chunks (map, QR, equipment) on top;
3. draws the result **pixel-identically** to the filled-in card the sender would have sent with the same theme, slots
   and overrides (the reference implementation tests this for every template).

Otherwise (no ext 67, no such pack, no such template or theme, or a damaged payload) the receiver follows §19: it draws
what it has (`H` canvas, the map, QR and equipment chunks after the reference are normal chunks), lists the slot values it
could decode as `label: value` text, and says so in a notice: which template and pack the message uses and that the
starter pack should be installed or updated. A receiver that does not know ext 67 at all skips the chunk as any
unknown ancillary chunk and shows nothing for it. **A sender that cannot be sure the receiver holds the pack
sends the filled-in form; the filled-in form is always valid and always renders.**

A by-reference card is drawn at the template's nominal text sizes. The filled-in form may shrink text to fit a long
value; a by-reference receiver cannot, so the sender checks the fit (the reference sender warns) and falls back to
filled-in or shortens the text.

### 31.7 Filled-in cards

`scribe.templates.fill(name, theme=..., accent=..., **slots)` returns a normal document (`H`, `D`, and an `x` chunk of ext 65 for
the equipment list): no `T`/`F`, no ext 67, nothing that a v1 receiver lacks. `fill_ref` returns the by-reference
form. `scribe.blocks.place(builder, block, x, y, w, h, theme=..., **params)` draws one block into a builder. Python API summary: `templates.list()`,
`templates.fill(...)`, `templates.fill_ref(...)`, `templates.manifest()`, `templates.example(key)`, `blocks.list()`,
`blocks.place(...)`, `blocks.suggest_greeting(date, ...)` (a seasonal greeting from the lexicon's holiday table, §30.5).

### 31.8 Byte cost

File-form sizes for the fictional starter examples are generated from the shipped cards. See `spec/starter/COSTS.md` for the full tables.

| id | template | size | filled-in (B) | by reference (B) | slots only (B) |
|---:|---|---|---:|---:|---:|
| 1 | `classic-l` | 640×408 | 855 | 282 | 68 |
| 2 | `classic-p` | 408×640 | 975 | 282 | 68 |
| 3 | `classic-l-multi` | 640×408 | 958 | 342 | 128 |
| 4 | `classic-l-nomap` | 640×408 | 815 | 164 | 68 |
| 5 | `minimal-l` | 640×408 | 466 | 93 | 68 |
| 6 | `minimal-p` | 408×640 | 501 | 93 | 68 |
| 7 | `contest-l` | 640×408 | 838 | 281 | 184 |
| 8 | `contest-p` | 408×640 | 728 | 254 | 199 |
| 9 | `pota-l` | 640×408 | 1352 | 308 | 90 |
| 10 | `pota-p` | 408×640 | 1139 | 268 | 90 |
| 11 | `pota-l-multi` | 640×408 | 1455 | 369 | 151 |
| 12 | `sota-l` | 640×408 | 1389 | 300 | 83 |
| 13 | `sota-p` | 408×640 | 1179 | 261 | 83 |
| 14 | `dx-l` | 640×408 | 1422 | 281 | 90 |
| 15 | `dx-p` | 408×640 | 1201 | 242 | 90 |
| 16 | `dx-l-multi` | 640×408 | 1491 | 326 | 134 |
| 17 | `sat-l` | 640×408 | 979 | 188 | 92 |
| 18 | `sat-p` | 408×640 | 913 | 145 | 92 |
| 19 | `holiday-l` | 640×408 | 1045 | 117 | 92 |
| 20 | `holiday-p` | 408×640 | 1016 | 117 | 92 |
| 21 | `swl-l` | 640×408 | 603 | 168 | 72 |
| 22 | `swl-p` | 408×640 | 563 | 125 | 72 |
| 23 | `ft8-l` | 640×408 | 849 | 244 | 147 |
| 24 | `ft8-p` | 408×640 | 944 | 258 | 161 |
| 25 | `eyeball-l` | 640×408 | 875 | 191 | 123 |
| 26 | `eyeball-p` | 408×640 | 771 | 191 | 123 |

The 26 default-theme examples average **973 B filled-in and 226 B by reference**.
The reference file includes the canvas and any map, QR or equipment chunks. The slots-only column counts the extension-67 payload. A non-default theme adds its varint ID.
The filled-in examples average 672 B in Minimal mono and 1,307 B in Nautical.

### 31.9 Not in version 1

The receiver does not yet generate the map, QR or equipment regions from the slots, so those travel as chunks and
dominate the by-reference size; the `greeting` slot is plain text, not a lexicon token (§30) (a `phrase` slot type
would cut it to a couple of bytes); the map base is the built-in coarse `land` outline unless the sender asks for the
receiver-side `osm` tiles; the pack's updater shares its manifest shape with the other dictionaries but not yet code.
## 32. Dictionaries: registry, manifest and updates; places, forms, weather, phrase book (x chunk, ext id 68, capability bit 262144)

The equipment dictionary (§29) and the lexicon (§30) are two cases of one idea: a table the receiver already has, so a
message sends a small index instead of the text. This section makes that a **framework**: every table is an
independent **dictionary** with a `dict_id` and an append-only `version`; all of them are listed in one manifest that a
receiver can fetch, verify and cache; and four new dictionaries join: **places**, **forms**, **weather** and a
**phrase book**. Nothing in §29 or §30 changes on the wire. (§31 is reserved for the starter pack, ext 67, capability
bit 131072, in preparation.)

### 32.1 Registry

| dict_id | name | file | entries (v1) | used by |
|---:|---|---|---:|---|
| 0 | equipment | `spec/equipment/equipment-dict-v1.json` | 1,994 | ext 65 (`dict_id` field, default 0), lexicon subs 0–1 |
| 1 | terms | `spec/lexicon/lexicon-v1.json` | 807 | lexicon term segments |
| 2 | names | `spec/lexicon/lexicon-v1.json` | 13,897 | lexicon name segments |
| 3 | places | `spec/places/places-v1.json` | 21,106 | lexicon sub 3, form `place` values |
| 4 | forms | `spec/forms/forms-v1.json` | 10 forms, 137 fields | ext 68 form records, lexicon sub 6 |
| 5 | weather | `spec/weather/weather-v1.json` | 728 texts | lexicon sub 5, form enums |
| 6 | phrases | `spec/phrases/phrases-v1.json` | 220 | lexicon sub 4 |
| 7 | starter | `spec/starter/starter-pack-v1.json` (+ companion `.sbtp`) | 26 templates, 14 themes, 19 blocks | ext 67 template reference (§31) |

Rules for every dictionary: **(a)** an index is a wire code; version N+1 only appends (new entries at the end, new
fields with new ids), so a code sent against version N means the same with any later version; **(b)** a published
version file is frozen: its bytes, size and SHA-256 never change, and a new version is a new file (`…-v2.json`);
**(c)** a receiver keeps every version it has installed; **(d)** a code beyond the receiver's table is shown as a
placeholder (`[place #N]`) with *Upgrade recommended*, never guessed. Ids 1 and 2 share one file and one version.
Ext 65 already carried `dict_id` and `dict_version`, and ext 66 carries the lexicon and equipment versions (§30.3
flag bit 1): the registry names what those fields already meant. `scribe.dicts` is the reference registry and loader.

### 32.2 Dictionary versions in a payload

Ext 66 flag bit **3** (value 8, previously reserved) adds a version list after the existing versions field:
`u n`, then `n` × (`u dict_id`, `u version`). Ext 68 has the same list behind its flag bit 1. The list is optional:
without it a receiver assumes version 1. A receiver that has an older version than a listed one decodes what it can
and shows placeholders for the rest (32.1 d).

### 32.3 Manifest and update protocol

`spec/dictionaries/manifest.json` (built by `tools/build_manifest.py`, checked in CI) lists every dictionary file
with, for **every** version: `version`, `path`, `size`, `sha256` and the raw URL
`https://raw.githubusercontent.com/mattdrum/Scribe/main/<path>`, plus `dict_ids`, the extensions that use it, the
SPEC section and the licence. An optional detached signature `manifest.json.sig` holds the base64 Ed25519 signature
(64 bytes) over the exact bytes of `manifest.json` (`build_manifest.py --sign KEY.pem`; no private key is in the
repository).

A receiver updates as follows (reference: `scribe.dictupdate`, `python -m scribe.dictupdate`):

1. **Conditional fetch** of the manifest: `If-None-Match` with the cached `ETag` and `If-Modified-Since` with the cached
   `Last-Modified`. `304 Not Modified` means the cached manifest is current; nothing else is fetched.
2. **Signature** (when the receiver is configured with one or more trusted Ed25519 public keys): fetch
   `manifest.json.sig` and verify it; a manifest that does not verify is rejected and the cached one stays in use.
3. **Checksum**: fetch each version not yet cached and store it only if its size and SHA-256 match the manifest.
4. **Keep all versions**: `~/.cache/scribe/dictionaries/<file>/v<version>/<file>-v<version>.json`; nothing is deleted or
   overwritten. A loader prefers the newest cached version and falls back to the bundled copy.
5. **Offline**: with no network the cache, then the bundled files, are used; updating never blocks decoding.
6. **Transport security**: HTTPS with normal certificate checks; a client MUST NOT disable them.

**Viewer summary.** A viewer checks the manifest at start-up and then at most daily, with the conditional GET of
step 1 (normally a 304 of a few hundred bytes). It downloads only versions it does not have, verifies size and SHA-256
(and the signature, when it ships a trusted key), stores each version side by side and never deletes one. A message
whose codes are newer than the installed dictionary decodes with placeholders and an *Upgrade recommended* notice;
after the next update the same message shows in full. With no network nothing changes except that newer codes stay
placeholders.

### 32.4 New lexicon segments (ext 66 subs 3–6)

```
v & 3 == 3, sub = v >> 3, bit 2 = one space before:
  sub 3  place      u (index << 2 | form)    form 0 name, 1 code, 2 "name, qual"; 3 reserved
  sub 4  phrase     u (index << 1 | upper), then for each "{}" slot of the template: u nseg, nseg segments
                    (any kind except a phrase); upper = the template's literal text in upper case
  sub 5  weather    u index into the weather dictionary's texts
  sub 6  other      u dict_id, u index into that dictionary's texts (forms, dictionary 4)
```

A text that uses only subs 0–2 is byte-for-byte what §30 produced. The encoder's dynamic program (§30.6) simply has
more edges: `Washington County, TN` is one place token (form 2), `TORNADO WARNING` one weather token, and
`Am in Johnson City Medical Center hospital. Receiving excellent care and recovering fine.` one phrase (ARL THREE) with
a slot of name tokens. The free-text encoder codes a place's bare name only for countries, subdivisions, airports and
`… County` names; NWS zone names (`Central`, `Sullivan`) and FIPS numbers are coded only in their qualified or code
form, so a receiver's hints never attach a zone to an ordinary word. A phrase may contain protected spans (§30.8) only
inside its slots. Coding stays lossless whatever is matched.

### 32.5 Places (dictionary 3)

| category | entries | source | licence |
|---|---:|---|---|
| countries (ISO 3166-1 alpha-2) | 258 | Wikidata P297 with coordinates | CC0 |
| subdivisions (ISO 3166-2) | 4,156 | Wikidata P300 with coordinates | CC0 |
| airports | 9,343 | OurAirports large and medium worldwide (5,280) plus US public-use airports from FAA NASR (cycle 26 Nov 2026) | public domain |
| US counties (FIPS) | 3,269 | NWS counties shapefile `c_16ap26` | public domain (US Government) |
| NWS public forecast zones | 4,080 | NWS zones shapefile `z_16ap26` | public domain (US Government) |

Each entry: category, code (`US-TN`, `KTRI`, `47059`, `TNZ042`), name, qualifier (country, region or state), latitude and
longitude (five decimals) and source notes. **Not included:** POTA parks (§30.7), SOTA summits (General Rules 3.17:
"No documents or data may be copied or used for commercial or website use without permission"), IOTA islands
(the directory is offered "for your own personal non-commercial home use"). `spec/places/SOURCES.md`.

### 32.6 Forms (dictionary 4) and form records (ext 68)

The forms dictionary holds field schemas for **ICS 201, 205, 205A, 206, 211, 213, 214** (FEMA, block for block),
**ICS 309** (the ARES/RACES communications log; not a NIMS form), the **ARRL Radiogram** (FSD-218) and a **SKYWARN
spotter report** (NWS Spotter's Field Guide), with enumerations (precedence, HX codes, check-in locations, START
categories, hail sizes and SKYWARN events from dictionary 5, …) and three reference lists: the **NIMS resource typing
library** (612 RTLT entries: id, kind, name, discipline, core capability, status), **incident types** (28 OpenFEMA
values, plus NIMS complexity Types 1–5) and **START triage** categories (Immediate/red, Delayed/yellow, Minor/green,
Expectant/black). Field ids are per form and append-only.

A **form record** is one lower-case `x` chunk with extension id **68**, ancillary; capability bit **262144** (`forms`,
*ignorable*, bit index 18) is **advisory** (§3.1.1). Payload:

```
u8 version (1)   u8 flags (bit 0 box, bit 1 dictionary version list; bits 2-7 reserved = 0)
[u x, u y, u w, u h]   [u n, n x (u dict_id, u version)]
u form_id   u nfields   nfields x (u field_id, value)
value by the field's type:
  text      u v: v = 0 one literal str follows; else v >> 1 lexicon segments follow (§30.3, §32.4), names upper if v & 1;
            v = 1 reserved
  table     u nrows; each row: u presence mask (bit j = column j+1), then the present cells' values
  other     u tag; tag & 1: the value follows as text; else x = tag >> 1:
              date      days since 2020-01-01, shown YYYY-MM-DD
              time      minutes << 2 | zone (0 none, 1 L, 2 Z), shown HHMM + zone
              datetime  minutes since 2020-01-01 00:00 << 2 | zone, shown "YYYY-MM-DD HHMM" + zone
              int       the number          freq   hertz / 100, shown in MHz (3 decimals, 4 if needed)
              enum      index into the list place  index into dictionary 3, shown as the code
              latlon    x = 0, then s lat·1e5, s lon·1e5, shown "lat, lon" (5 decimals)
```

Only filled fields are sent (an empty ICS 213 is 4 bytes). A typed value is used **only** when it renders back to
exactly the characters typed; anything else (`5:10 pm`, `pea`, `TNZ999`) is sent as text, so a form record is
lossless. The receiver draws the form in the box from its schema (title band, labelled rows, wrapped long text, a grid
per table with only the columns that have values) and exposes the values as lines. A form, field or code newer than
the receiver's dictionary skips the record with a notice. A sender that cannot assume ext 68 sends the drawn form
(§30.6's rule applies: send whichever form the receivers can show).

### 32.7 Weather (dictionary 5)

WMO code table **4677** (present weather, ww 00–99), the ten **cloud genera** (WMO International Cloud Atlas) and the
spotter cloud features, NWS **VTEC** phenomenon codes (56) and significance codes (W, A, Y, S, F, O, N; NWSI 10-1703),
the **Beaufort** scale 0–12 (SPC), NWS hail-size objects and the **SKYWARN** report fields and events
(WHO/WHAT/WHEN/WHERE). Its `texts` list (lexicon sub 5) holds headline names in title and upper case, phenomenon names,
Beaufort and cloud names, hail phrases and the WMO 4677 texts. `spec/weather/SOURCES.md`.

### 32.8 Phrase book (dictionary 6)

220 templates with `{}` slots in six categories: the 48 **ARL** numbered radiogram texts (ARRL FSD-3; blanks become
slots), the **Red Cross Safe and Well** standard messages, 91 **logistics, status, welfare and emergency** phrases
written from ICS 213/214 and ARES net practice, and 73 **prowords** (USCG CGTTP 6-01.1A as compiled for FEMA SHARES;
the ACP 125(F) set). Greetings stay lexicon terms (§30.5); the phrase book lists them and adds the ARL greeting texts.

### 32.9 Measured (`spec/dictionaries/SAVINGS.md`)

| content | before | after |
|---|---:|---:|
| ICS 213 gallery sample, drawn → form record (whole file) | 709 | 258 |
| ICS 205, six channels | 541 | 298 |
| ICS 214, six log rows | 538 | 240 |
| `Everyone safe here. Please don't worry.` (§30 lexicon → §32) | 22 | 5 |
| welfare radiogram text, 181 characters | 80 | 29 |
| `TORNADO WARNING for Washington County, TN. …` (82 characters) | 49 | 35 |
| date / time / frequency field, as text → typed | 10 / 7 / 7 | 2 / 2 / 4 |

## 33. FM bulletin

The on-air framing for a VHF/UHF FM bulletin (acoustic coupling or a cable, Rattlegram waveform, five-byte header, optional Reed–Solomon parity, MCW identification) is specified in `spec/scribe-1.0.md` section 33. That text is the normative one. The Natural Earth basemap does not take a section number; it stays in §15.10.
