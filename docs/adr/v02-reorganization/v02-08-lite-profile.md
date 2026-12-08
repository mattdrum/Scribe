# 08. Lite profile (draft for Matthew's review)

Status: draft, not merged; no conversion. Numbers come from `lite/op_usage.py`, `lite/chunk_usage.py`, `lite/lite_classify.py` (outputs `op_usage.json`, `lite_classify.json`) over the 484 converted 0.2 cards in `migration-0.2/converted/` (the alpha backup incl. Matthew's 6 private cards).

## 1. What Lite is

- **Full** is the 0.2 format as drafted: every op, every chunk type, zstd per chunk (robust), optional dictionary.
- **Lite** is a strict subset of Full for ESP32-class receivers (about 320 to 520 KB RAM, a few MB flash, small displays, often no floating point). Lite adds **no new encoding**: a Lite card is an ordinary 0.2 card that only uses the Lite op set, the Lite chunk types and the Lite assets. A Full receiver reads every Lite card with no change.
- Rule: **Lite ⊂ Full.** Anything Lite can send, Full can read. A Full card that uses a non-Lite op is still a valid 0.2 card; a Lite receiver handles it as in §5.

## 2. The Lite flag: header byte 0, bit 7 (0x80)

Header byte 0 in 0.2: bits 0 to 3 grammar (2), bit 4 NOCRC (0x10), bit 5 LIBSET (0x20), bit 6 CANVAS (0x40). **Bit 7 (0x80) is free.** Proposal: **0x80 = LITE**, meaning "this card uses only Lite content". Zero extra bytes.

**Clash with one SPEC sentence.** The alpha SPEC says "a version byte is always < 0x80", because the file/stream auto-detection treats a first byte of `0x89` as the start of the file magic. The decoder already compares the **exact 8-byte magic** `89 53 43 52 42 0D 0A 1A`, so the rule only has to become: *file form = the exact 8-byte magic; any other first byte is a stream header.* Lite with grammar 2 gives 0x82 to 0xF2 but never 0x89 (that needs grammar nibble 9 with bit 4 set), so there is no collision. **0.2 can change this, because pre-1.0 may break.**

**Why not the `caps` field.** Every free ignorable caps bit is at 2^19 or higher (bits 0 to 13 assigned, 14 to 18 taken by the advisory bits 16384 to 262144). In the 484 converted cards, caps is one ULEB byte for 424 cards; putting LITE at 2^19 would add **904 bytes over 484 cards** (about 2 B per card). Byte 0 bit 7 costs 0.

Semantics: LITE is a promise by the sender, not a new capability. A Full receiver ignores it. A Lite receiver that sees LITE clear still tries the card and applies §5. The encoder sets LITE only after checking the Lite rules (§3, §4).

## 3. Lite content

**Ops in Lite** (from corpus use, `lite/op_usage.json`):

| family | Lite ops |
|---|---|
| control | NOP, END, REQLIB, LAYER |
| drawing state | FILL, STROKE, WIDTH, CAPJOIN, DASH, DASHOFF, MARKERS, FONT, TSIZE, TALIGN, TCOLOR, SHIFT, ALPHA, PINSIZE |
| paint | COLOR, COLORA (solid colours only) |
| shapes | MOVE, LINE, POLYLINE, POLYGON, RECT, RRECT, CIRCLE, ELLIPSE, ARC, PIE |
| paths | P_MOVE, P_LINE, P_LINES, P_QUAD, P_QUADS, P_TQUAD, P_TQUADS, P_CUBIC, P_CUBICS, P_CLOSE, P_END |
| groups | PUSH, POP, TRANSLATE, SCALE, ROTATE, MATRIX, REPEAT |
| symbols | USE, CLASS, USEG (Lite library subset, §4) |
| text | TEXT, TABLE, FIELD |
| codes | QR |
| maps | MAPVIEW, GEOPATH, GEOMARK (vector basemap from the receiver's own cache; no raster) |
| schematic | SCHEM (skippable; Lite schematic glyph subset) |
| records | META and the small text records (r chunk) if wanted; see §5 |
| fused | the 12 fused shortcuts E0 to EB (they expand to Lite base ops) |

**Excluded from Lite** (cards in corpus that use them, of 484):

| excluded | reason on ESP32 | cards using |
|---|---|---:|
| 3D and animation: OBJ, OBJ_END, TIMELINE, TRACK, all M3_*, CHART; A chunk | z-buffer/rasteriser memory, frame timing; **3D library: text fallback** (PM decision), 8-entry subset optional | 34 to 43 |
| audio: TEMPO … CHIRP, TUNE, TUNEX; u chunk | needs a sound path and timing | 13 |
| gradients and textures: LINGRAD, RADGRAD, HATCH, PATTERN, TEXTURE, CONIC, PFX | per-pixel interpolation; fallback: the first stop colour as a flat fill | 60 (linear), 37 (radial) |
| images: IMAGE | raster memory | 1 |
| symbol definitions in the stream: S chunk | a Lite receiver has the Lite library only | 4 |
| references, pages, critical extensions: p, G, X | multi-message state | 10, 5 |
| signatures: SIG | Ed25519 verify costs flash; a Lite receiver may skip verification and show "not verified" | 7 |

With 3D/animation, audio, gradients/textures, images and the S/p/G chunks excluded, **352 of 484 cards (73 %) are Lite-compatible as they stand**. Allowing gradients with a flat-colour fallback raises it to 393 (81 %).

## 4. Lite library (symbols) and assets

Symbol use in the corpus (`lite/lite_symbol_uses.json`): GEOMARK with the waypoint-table **Pin** 90 uses in 45 cards, then Tower (ham) 11, Globe 8, Tree 6, Arrow 4, then schematic freehand bodies (capacitor, ground, antenna, resistor, transistor, inductor, battery, 1 to 3 each). Many other symbols appear 1 to 3 times each, mostly in symbol-sheet cards.

Proposed **Lite library**, about 32 entries:
- map pins: the 49-entry waypoint table is tiny, keep all 49 (a few hundred bytes of code for simple shapes) or at least Pin, Flag, Dot, X, House, Car, Hospital, Shelter.
- standard symbols: Tower, Yagi, Dipole, Radio, Globe, Tree, House, Tent, Arrow, Check, Warning, Star.
- schematic: the 31 hot SCHEM types (one byte each in SCHEM v2), so schematics stay Lite.
- 3D object library: **not in Lite**; text fallback (PM decision). The 8-entry subset (998 B inline, 511 B zstd) is optional.

Flash estimates for assets (measured, approximate; strokes packed as int8 pairs):

| asset | size |
|---|---|
| one Hershey font (futural, 96 glyphs) | 2.4 KB raw, 1.3 KB deflate |
| all 20 Hershey fonts | about 100 KB raw |
| standard symbol library (16 symbols, ids 128 to 143) | 411 B encoded |
| zstd 4 KB dictionary | 4 KB (Full only) |
| STX1 text model | 190 KB (Full only) |

## 5. Non-Lite content on a Lite receiver

| case | Lite receiver behaviour |
|---|---|
| skippable op in 0xB0 to 0xDF that Lite does not implement (ANCHOR, LEAD, GAUGE, FLAG, LBOX, M3_USE3D, M3_PRIM, …) | skip by `len`; for M3_USE3D show the entry's text fallback if the library has one |
| fixed-grammar op that Lite does not implement (3D, animation) | the op cannot be skipped by length, so the Lite receiver **stops drawing that chunk** and shows what it drew so far plus a small notice "needs Full" |
| gradient / texture / pattern paint | flat colour of the first stop |
| A (animation), u (audio) chunks | ignore the chunk (lower-case = ancillary) |
| chunk compressed with zstd | see §6 |
| alpha (0.1) card | "old format (0.1)", same as Full |

## 6. Compression on Lite

zstd needs a window buffer (up to 1 MiB allowed per chunk in the reference; typical cards a few KB) and a larger decoder. Raw deflate (RFC 1951) needs a 32 KB window at most and a tiny inflate of about 2 to 3 KB of code.

Measured on the 256 Lite-compatible **content** cards (0.2, decoder-test fixtures left out; file magic included where present):

| form | total bytes | median card |
|---|---:|---:|
| 0.2 raw (no compression) | 92,698 | 242 |
| 0.2 stored (robust per chunk, zstd, the Full default) | 77,774 | 236 |
| 0.2 raw, whole card raw deflate | 77,045 | 229.5 |
| 0.2 whole-stream raw deflate (header plain, rest one blob, only when it saves) | 76,865 | 207 |

Reading: a Lite receiver that only understands uncompressed chunks gets cards about 19 % larger than the Full stored form (92.7 KB vs 77.8 KB over these cards). Adding raw deflate brings it back to the Full size, at the price of about 2 to 3 KB of inflate code and a window buffer.

**Recommendation:** Lite receivers must read uncompressed chunks. Lite senders may compress with **raw deflate** only when it saves (new `cmode` 3 in the compressed unit `u cmode ...`; today 1 = zstd, 2 = zstd + dictionary), and must send raw when the receiver is not known to inflate. Do not require zstd on Lite. (Decision L3 below.)

## 7. ESP32 estimates (order of magnitude, not measured on hardware)

| part | Lite estimate | Full estimate |
|---|---|---|
| decoder + renderer code (0.2 grammar, Lite op set, flat paints) | 60 to 100 KB flash | 250 to 400 KB flash (adds 3D, animation, audio, gradients, zstd) |
| fonts | 2.4 KB (one Hershey font) | about 100 KB (20 fonts) |
| symbols | about 1 to 2 KB (Lite library, §4) | catalog is large; subset by product |
| decompressor | 0 (raw only) or 2 to 3 KB (inflate) | zstd decoder about 20 to 30 KB + dictionary 4 KB |
| RAM while decoding | one chunk buffer + drawing state, a few KB; framebuffer depends on the display (e.g. 320×240 16-bit = 150 KB, often in PSRAM) | larger: zstd window |

These are estimates from code and asset sizes on the box, not from an ESP32 build. Treat them as a ranking.

## 8. Lite vectors (proposed)

| id | card | checks |
|---|---|---|
| LITE-1 | header byte 0 = 0x82 (grammar 2, LITE) | Full and Lite read it; file/stream detection unaffected |
| LITE-2 | Lite card with only Lite ops | Lite receiver draws it fully |
| LITE-3 | Full card with M3_USE3D (0xDC), LITE clear | Lite receiver shows the text fallback |
| LITE-4 | Full card with a fixed-grammar 3D op | Lite receiver draws up to it, shows "needs Full" |
| LITE-5 | gradient paint | Lite receiver uses the first stop colour |
| LITE-6 | chunk compressed with raw deflate | Lite receiver with inflate reads it; without inflate lists it undecodable |
| LITE-7 | chunk compressed with zstd | Lite receiver lists it undecodable, renders the rest |

## 9. Decisions for Matthew

- **L1. Where the Lite flag lives.** Byte 0 bit 7 (0 B) needs the SPEC sentence "version byte always < 0x80" reworded to "file form = exact 8-byte magic". *Recommend:* byte 0 bit 7.
- **L2. Lite op set.** Exclude 3D/animation, audio, gradients/textures, images, stream symbol definitions. Gradients fall back to a flat colour. *Recommend:* as listed in §3 (352 of 484 cards Lite-compatible as they stand).
- **L3. Compression on Lite.** Raw only, or raw deflate when it saves. *Recommend:* raw deflate when it saves; no zstd on Lite.
- **L4. Lite library.** About 32 symbols incl. the waypoint pins and 31 hot schematic types. *Recommend:* yes; 3D text fallback, 8-entry 3D subset optional (PM decision).
