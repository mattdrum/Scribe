# File Format

Part of the [[Home|SCRIBE 1.0 draft]]. [[Opcodes]] [[Records]] [[Transport]] [[References-and-Threads]] [[QUILL-HF]]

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

**`q` is not in the core chunk table.** `CHUNK_TYPES` does not list it. A core decoder therefore treats `q` as an unknown lower-case chunk and skips it, which is what section 17 relies on. The QR profile (`scribe/qr.py`) parses `u index`, `u total`, and a big-endian uint16 set id itself.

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
| opcode not defined in v1, including 0xE0–0xEF, in a **v1** stream | that chunk's parse stops. Chunks already accepted are kept. The reference decoder does not raise `ScribeReject` and does not record the "Skipped" notice (that notice is only for a newer core). A report list receives an error. A strict profile MAY fail the whole stream. |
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
| 10 | map symbols v1 | 512–639 (49 used, ids 512–560) | yes | as 2; an unknown id draws a labelled box. APRS primary-table codes and GPX symbol names are part of the library (§15.4) |
| 6 | STX1 text model | - | **core** | frozen with grammar v1, never versioned separately (strings must always decode) |

`libset = 1` names the whole 2026.1 set in a single byte. A stream that needs other versions
uses `libset = 0` with an explicit list, or adds `REQLIB` ops (with 4-byte hashes) in its H
chunk. Library hashes are the SHA-256 of the canonical library data (`scribe/libs.py`; for library 8 the stream-form bytes of `lib/ne110_land.sbrd`);
the 2-byte prefix in the header is enough to *detect* a mismatch, not to authenticate.
Symbol id ranges: 0–127 user (S chunk), 128–255 library 2, 256–511 library 5 (24 symbols defined, ids 256–279; 280–511 reserved), 512–639 library 10 (49 symbols defined, ids 512–560), 640–4095 future registered libraries, ≥4096 private.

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
