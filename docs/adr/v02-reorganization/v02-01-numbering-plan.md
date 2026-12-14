# 0.2 numbering plan

Plain-English guide to every number that changes. Machine-readable tables are in `data/`: `opcode-map-0.2.csv` (all 256 codes), `class-plan-0.2.csv`, `use-legacy-remap-0.2.json` (89 old symbol ids), `waypoint-table-0.2.json` (49 entries), `schem-wire-index-0.2.csv` (807 types), `fused-ops-0.2.json`.

## 1. Opcodes by family

Matthew chose a **full re-sort** of all opcodes (Q1, Dec 7 2026): every op sits in its family, families follow the drawing pipeline, and families start on a multiple of 8. The skippable block 0xB0 to 0xDF is `code u len body` for every op in it; 0xE0 to 0xEF are fused shortcuts; 0xF0 to 0xFF stay private. A fixed-grammar op cannot live in the skippable block, so all fixed-grammar families stay below 0xB0. Counts: 74 alpha codes keep their number (16 of them private), 75 move, 8 are new (CLASS, USEG, PINSIZE, ANCHOR, LEAD, GAUGE, FLAG, LBOX), 12 fused.

| family | range | kept | moved | new | reserved (drafts and growth) | fused | free (headroom) |
|---|---|---:|---:|---:|---:|---:|---:|
| control and structure | 0x00 to 0x0F | 2 | 4 | 0 | 1 | 0 | 9 |
| drawing state | 0x10 to 0x1F | 3 | 10 | 1 | 1 | 0 | 1 |
| paint | 0x20 to 0x2F | 6 | 0 | 0 | 2 | 0 | 8 |
| shapes and clipping | 0x30 to 0x3F | 12 | 0 | 0 | 0 | 0 | 4 |
| paths | 0x40 to 0x4F | 16 | 0 | 0 | 0 | 0 | 0 |
| path end, transforms and groups | 0x50 to 0x57 | 1 | 7 | 0 | 0 | 0 | 0 |
| symbols and classes | 0x58 to 0x5F | 0 | 2 | 2 | 0 | 0 | 4 |
| text and tables | 0x60 to 0x67 | 2 | 2 | 0 | 0 | 0 | 4 |
| images, links and codes | 0x68 to 0x6F | 0 | 3 | 0 | 0 | 0 | 5 |
| maps and geo | 0x70 to 0x77 | 0 | 4 | 0 | 0 | 0 | 4 |
| animation, 3D and charts | 0x78 to 0x87 | 0 | 14 | 0 | 0 | 0 | 2 |
| audio | 0x88 to 0x97 | 0 | 13 | 0 | 2 | 0 | 1 |
| records | 0x98 to 0xAF | 0 | 11 | 0 | 0 | 0 | 13 |
| skippable: map drawing | 0xB0 to 0xBF | 16 | 0 | 0 | 0 | 0 | 0 |
| skippable: map records | 0xC0 to 0xC7 | 0 | 4 | 0 | 4 | 0 | 0 |
| skippable: schematic and instruments | 0xC8 to 0xCF | 0 | 1 | 3 | 4 | 0 | 0 |
| skippable: media, labels and tunes | 0xD0 to 0xD7 | 0 | 0 | 2 | 6 | 0 | 0 |
| skippable: records and data | 0xD8 to 0xDF | 0 | 0 | 0 | 8 | 0 | 0 |
| fused shortcuts | 0xE0 to 0xEF | 0 | 0 | 0 | 4 | 12 | 0 |
| private use | 0xF0 to 0xFF | 16 | 0 | 0 | 0 | 0 | 0 |
| **all** | 0x00 to 0xFF | 74 | 75 | 8 | 32 | 12 | 55 |

Reading the table: the skippable block has 9 reserved growth slots, and the plain families have 55 free codes between them, so a new op never needs to move anything.

### Moved and new ops

| new | name | was | note |
|---|---|---|---|
| 0x02 | REQLIB | 0x03 | control and structure |
| 0x03 | LAYER | 0x04 | control and structure |
| 0x04 | XOP | 0x0E | control and structure |
| 0x05 | XOPM | 0x0F | control and structure |
| 0x13 | CAPJOIN | 0x17 | drawing state |
| 0x14 | DASH | 0x18 | drawing state |
| 0x15 | DASHOFF | 0x1C | drawing state |
| 0x16 | MARKERS | 0x1B | drawing state |
| 0x17 | FONT | 0x13 | drawing state |
| 0x18 | TSIZE | 0x14 | drawing state |
| 0x19 | TALIGN | 0x15 | drawing state |
| 0x1A | TCOLOR | 0x16 | drawing state |
| 0x1B | SHIFT | 0x19 | drawing state |
| 0x1C | ALPHA | 0x1A | drawing state |
| 0x1D | PINSIZE | new | u size: pin-size drawing state for GEOMARK (default 8 canvas units, kept until changed, scoped by PUSH/POP) |
| 0x51 | PUSH | 0x70 | path end, transforms and groups |
| 0x52 | POP | 0x71 | path end, transforms and groups |
| 0x53 | TRANSLATE | 0x72 | path end, transforms and groups |
| 0x54 | SCALE | 0x73 | path end, transforms and groups |
| 0x55 | ROTATE | 0x74 | path end, transforms and groups |
| 0x56 | MATRIX | 0x75 | path end, transforms and groups |
| 0x57 | REPEAT | 0x7A | path end, transforms and groups |
| 0x58 | SYMDEF | 0x78 | symbols and classes |
| 0x59 | USE | 0x79 | symbols and classes |
| 0x5A | CLASS | new | u page: sets the symbol page |
| 0x5B | USEG | new | USE with a global id |
| 0x62 | TEXTPATH | 0x63 | text and tables |
| 0x63 | TABLE | 0x62 | text and tables |
| 0x68 | IMAGE | 0xD1 | images, links and codes |
| 0x69 | LINK | 0xD0 | images, links and codes |
| 0x6A | QR | 0x64 | images, links and codes |
| 0x70 | MAPVIEW | 0x66 | maps and geo |
| 0x71 | GEOPATH | 0x67 | maps and geo |
| 0x72 | GEOMARK | 0x68 | maps and geo |
| 0x73 | GROUNDTRACK | 0x69 | maps and geo |
| 0x78 | OBJ | 0x80 | animation, 3D and charts |
| 0x79 | OBJ_END | 0x81 | animation, 3D and charts |
| 0x7A | TIMELINE | 0x82 | animation, 3D and charts |
| 0x7B | TRACK | 0x83 | animation, 3D and charts |
| 0x7C | M3_LATHE | 0xC0 | animation, 3D and charts |
| 0x7D | M3_EXTRUDE | 0xC1 | animation, 3D and charts |
| 0x7E | M3_MESH | 0xC2 | animation, 3D and charts |
| 0x7F | M3_WIRE | 0xC3 | animation, 3D and charts |
| 0x80 | M3_PLACE | 0xC4 | animation, 3D and charts |
| 0x81 | M3_REPEAT | 0xC5 | animation, 3D and charts |
| 0x82 | M3_CAMERA | 0xC6 | animation, 3D and charts |
| 0x83 | M3_LIGHT | 0xC7 | animation, 3D and charts |
| 0x84 | M3_DRAW | 0xC8 | animation, 3D and charts |
| 0x85 | CHART | 0x65 | animation, 3D and charts |
| 0x88 | TEMPO | 0x90 | audio |
| 0x89 | TPQ | 0x91 | audio |
| 0x8A | PROGRAM | 0x92 | audio |
| 0x8B | VOLUME | 0x9A | audio |
| 0x8C | NOTES | 0x93 | audio |
| 0x8D | PATDEF | 0x9B | audio |
| 0x8E | PLAY | 0x9C | audio |
| 0x8F | WAIT | 0x97 | audio |
| 0x90 | START | 0x98 | audio |
| 0x91 | START_KEY | 0x99 | audio |
| 0x92 | CW | 0x94 | audio |
| 0x93 | TONE | 0x95 | audio |
| 0x94 | CHIRP | 0x96 | audio |
| 0x98 | META | 0xA0 | records |
| 0x99 | GEO | 0xA1 | records |
| 0x9A | GRID | 0xA2 | records |
| 0x9B | APRS | 0xA3 | records |
| 0x9C | VCARD | 0xA4 | records |
| 0x9D | QSO | 0xA5 | records |
| 0x9E | SCHED | 0xA6 | records |
| 0x9F | DATASET | 0xA7 | records |
| 0xA0 | ORBIT | 0xA8 | records |
| 0xA1 | HASH | 0xA9 | records |
| 0xA2 | SIG | 0xAA | records |
| 0xC0 | WPT | 0xAB | skippable: map records |
| 0xC1 | ROUTE | 0xAC | skippable: map records |
| 0xC2 | GTRACK | 0xAD | skippable: map records |
| 0xC3 | AREA | 0xAE | skippable: map records |
| 0xC8 | SCHEM | 0x6A | skippable: schematic and instruments |
| 0xC9 | ANCHOR | new | binds the next positioned op to a pin, net or part |
| 0xCA | LEAD | new | probe or instrument lead between anchors |
| 0xCB | GAUGE | new | dial, bar or meter |
| 0xD0 | FLAG | new | FLAG op (PR 162): native code, promoted from XOP ext 71 (decided Q6) |
| 0xD1 | LBOX | new | label box (PR 160): native code, promoted from XOP ext 70 (decided Q6) |

### Reservations for pending drafts (codes are reservations only; each draft is rebased onto them before merge)

| code | draft |
|---|---|
| 0x06 | CDIV (ADR 0015 draft) |
| 0x1E | TFX (ADR 0017 draft) |
| 0x26 | TEXTURE (ADR 0017 draft) |
| 0x27 | CONIC: conic (sweep) gradient (textures ADR draft; paint family, fixed grammar: u slot, s cx cy, s start, stops) |
| 0xD3 | DIAGRAM (ADR 0017 draft, was 6E) |
| 0xD4 | CHARTX (ADR 0017 draft, was 6B) |
| 0xD5 | PRIM (ADR 0017 draft, was 6C) |
| 0xD6 | MATH (ADR 0017 draft, was 6D) |
| 0xD7 | ALT (ADR 0017 draft, was 6F) |
| 0xD8 | LOGREC (log ADR 0014 draft, was AB) |
| 0xD9 | LOGBATCH (log ADR 0014 draft, was AC) |
| 0xDA | PFX: per-paint pattern/hatch transform, offset/rotation/scale and object-anchor flag (textures ADR draft; skippable) |
| 0xDB | M3PAINT: 3D paint plan, mode/projection/smooth, base/group/facet paints (textures ADR draft; skippable); textured/plain/override mode lives only here; receivers that do not know the optional glow flags list ignore trailing bytes inside len |
| 0xDC | M3_USE3D: reference to a 3D object library entry, `u len, u entry_id, [u nparams, params...]` (import3d design record; skippable; 3D object library = library 15, tunes keep 14) |
| 0xDD | M3_PRIM: native parametric primitive (sphere, torus, box, cylinder, cone, capsule, wedge, pyramid, wheel) (import3d design record; skippable) |

PR 160 (label box) and PR 162 (FLAG) currently use XOP ext 70 and 71. Decided (Q6): both become native, FLAG 0xD0 and LBOX 0xD1 in the skippable media and labels block.


### Slot assignments made after the first draft

| code | name | family / grammar | source |
|---|---|---|---|
| 0x1D | PINSIZE | drawing state, fixed (`u size`) | map pin size (Matthew) |
| 0x27 | CONIC | paint, fixed (`u slot, s cx cy, s start, stops`) | textures ADR draft |
| 0xDA | PFX | skippable: records and data (`code u len body`) | textures ADR draft: per-paint pattern/hatch transform |
| 0xDB | M3PAINT | skippable: records and data (`code u len body`) | textures ADR draft: 3D paint plan |
| 0x95 | TUNE | audio, fixed (`u id`) | tunes ADR 0019 draft; Matthew decided Dec 7 |
| 0x96 | TUNEX | audio, fixed (`u len ...`, own len) | tunes ADR 0019 draft; Matthew decided Dec 7 |
| 0xD2 | (released) | skippable growth | was reserved for TUNE; given back Dec 7 |
| 0xDC | M3_USE3D | skippable: records and data (`code u len body`) | import3d design record; PM decided Dec 7 (not 0x86) |
| 0xDD | M3_PRIM | skippable: records and data (`code u len body`) | import3d design record; PM decided Dec 7 (not 0x87) |
| 0xDE | SSTYLE | skippable: records and data (`code u len body`) | line-style row (ADR v02-12) |
| 0xDF | LSTYLE | skippable: records and data (`code u len body`) | line-style selection (ADR v02-12) |

Slots 0x07 and 0x08 are free.

CONIC is fixed grammar, so it must sit below 0xB0; 0x27 is the next free paint code after 0x26 TEXTURE. PFX and M3PAINT are length-prefixed, so they can live in the skippable block where old readers skip them.


### TUNE

**Decided (Matthew, Dec 7 2026):** plain audio-family codes **0x95 TUNE** (`u id`) and **0x96 TUNEX** (`u len u id b flags fields...`), designed in `tunes/0019-tunes-and-music-library.md`. **0xD2 is released** back to the skippable growth pool. The audio family 0x88 to 0x97 now has one free code left (0x97). See also "Slot assignments made after the first draft".

### 3D: object library, primitives and paint (PM decisions, Dec 7 2026)

- **Library numbers:** the 3D object library is **library 15**; tunes keep **library 14**.
- **Codes:** the two new 3D ops go in the skippable block, **0xDC M3_USE3D** (library reference, `u len, u entry_id, [u nparams, params...]`, 4 to 7 B per reference) and **0xDD M3_PRIM** (native primitive), not at 0x86/0x87. 0x86 and 0x87 stay free for the 3D family. Both are length-prefixed, so receivers that do not know them skip them.
- **Mode:** textured / plain / override lives **only in M3PAINT (0xDB)**. M3_USE3D carries no mode; a card that wants plain adds one M3PAINT (4 B).
- **M3PAINT trailing bytes:** a receiver that knows M3PAINT but not the optional **glow flags list** ignores any bytes left inside `len` after the paint plan and group map. This reserves room for the glow list without a head bit.
- **M3_PRIM canonical face order:** adopt the textures record's lathe / extrude rules (textures ADR draft §8.4) for every primitive that is a lathe or extrude: sphere UV, torus, cylinder, cone, capsule = lathe rule (profile segment order, ring steps k from +x towards +z, then bottom cap, then top cap); box and wedge = extrude rule (front cap, back cap, then sides in polygon edge order); sphere ico, pyramid = mesh face-list order; wheel = tyre (torus rule), hub (cylinder rule), then spokes. The prototype's wedge order is re-ordered to match.
- **Face-group ids:** 16 top, 17 bottom, 18 side, 19 surface, 20 tire, 21 hub, 22 spokes, 23 cap_top, 24 cap_bottom, 25 slope, 26 back (inside the textures record's 16 to 31 "reserved for common groups"). Model-local groups stay 32 to 127.
- **Primitive segment rule, integer only:** smallest s in {6, 8, 12, 16, 24, 32, 48, 64} with r·(1 − cos(π/s)) ≤ max(1, r/32). Normative form without floating point: for r < 32, take the smallest s with r ≤ T[s]; for r ≥ 32 take the smallest s ≥ 16 with r ≤ T[s], else 64 if none. T = {6: 7, 8: 13, 12: 29, 16: 52, 24: 116, 32: 207, 48: 467, 64: 830} (T[s] = floor(1/(1 − cos(π/s))), from exact arithmetic). A Q15 table lookup was tried and differs from the float prototype at r = 29, so the exact thresholds are used. Checked: identical to the float prototype for every integer r from 0 to 4095 (`import3d-02/seg_rule_int.py`).
- **Compact mesh encoding** (Edgebreaker CLERS, 60 to 70 % smaller on organic meshes): stays a **study** until a decoder and a round-trip test exist; not in 0.2.
- **Lite and 3D:** Lite receivers use each library entry's **text fallback**; the 8-entry Lite subset (about 0.5 KB compressed) is optional.

### Fused shortcuts (E0 to EB)

| code | expands to | uses in the corpus | cards |
|---|---|---:|---:|
| 0xE0 | COLOR + COLOR | 972 | 166 |
| 0xE1 | TCOLOR + TEXT | 883 | 157 |
| 0xE2 | FILL + STROKE | 1110 | 153 |
| 0xE3 | FONT + TSIZE | 566 | 135 |
| 0xE4 | TALIGN + TCOLOR + TEXT | 453 | 144 |
| 0xE5 | WIDTH + FONT + TSIZE | 436 | 134 |
| 0xE6 | FILL + STROKE + RECT | 270 | 147 |
| 0xE7 | WIDTH + TSIZE | 284 | 139 |
| 0xE8 | P_MOVE + P_LINE | 3823 | 11 |
| 0xE9 | COLOR + COLOR + COLOR | 92 | 82 |
| 0xEA | MOVE + LINE | 262 | 55 |
| 0xEB | FILL + STROKE + WIDTH | 292 | 73 |

EC to EF stay spare. A fused op may be written only where its parts are adjacent at the same nesting level; the general (unfused) spelling is always valid.

## 2. Symbol ids by class

Global id = 128 x page + offset. `CLASS u page` selects the page; `USE` then reads the offset; `USEG` always reads a global id. Page 0 means flat ids (user symbols 0 to 127 live there). A class's own page is its first page (where all of its Tier A symbols are); its further pages hold Tier B and C, so `CLASS first_page + 1` also gives 1-byte ids for them.

| class | class id | pages | first to last global id | symbols | tier A / B / C | legacy ids | free ids in its window |
|---|---:|---:|---|---:|---|---:|---:|
| equip | 1 | 6 | 128 to 895 | 371 | 119 / 149 / 103 | 3 | 397 |
| safety | 7 | 5 | 896 to 1535 | 302 | 97 / 121 / 84 | 0 | 338 |
| map | 12 | 5 | 1536 to 2175 | 265 | 124 / 24 / 117 | 31 | 375 |
| naut | 17 | 4 | 2176 to 2687 | 229 | 58 / 75 / 96 | 0 | 283 |
| test | 21 | 4 | 2688 to 3199 | 196 | 79 / 53 / 64 | 0 | 316 |
| ems | 25 | 4 | 3200 to 3711 | 195 | 72 / 33 / 90 | 14 | 317 |
| way | 29 | 4 | 3712 to 4223 | 193 | 83 / 42 / 68 | 0 | 319 |
| wx | 33 | 4 | 4224 to 4735 | 171 | 60 / 75 / 36 | 5 | 341 |
| astro | 37 | 3 | 4736 to 5119 | 132 | 59 / 3 / 70 | 1 | 252 |
| ham | 40 | 3 | 5120 to 5503 | 131 | 75 / 21 / 35 | 11 | 253 |
| avia | 43 | 3 | 5504 to 5887 | 115 | 36 / 30 / 49 | 0 | 269 |
| tech | 46 | 3 | 5888 to 6271 | 100 | 31 / 12 / 57 | 0 | 284 |
| care | 49 | 2 | 6272 to 6527 | 63 | 10 / 18 / 35 | 0 | 193 |
| rc | 51 | 2 | 6528 to 6783 | 57 | 12 / 11 / 34 | 0 | 199 |
| logo | 53 | 2 | 6784 to 7039 | 54 | 7 / 33 / 14 | 0 | 202 |
| elec | 55 | 2 | 7040 to 7295 | 29 | 28 / 1 / 0 | 24 | 227 |

- Pages used: 56 (ids 128 to 7295). **Pages 57 to 127 are free: 71 pages, 9,088 ids.** Two bytes reach id 16383 (page 127); ids from 16384 are never assigned (test ids for "unknown symbol").
- Headroom per class is the right-hand column: every class window has 193 to 397 unused ids inside its own pages, and a class can also take whole new pages from the free pool without touching any other class.
- Cost model: a CLASS costs 2 bytes. A run of k symbols from one class costs 2 + k bytes instead of 2k; it pays from k = 3. The sender picks switches with a small dynamic program, so it never costs more than the flat form (the flat form is `USE` with page 0).
- Existing alpha corpus: 207 USE ops, only 36 with an id of 128 or more, best total saving 16 bytes. The mechanism is for the catalog, not for today's samples.
- Legacy ids: library 2 (16), library 5 (24) and library 10 (49) symbols are spread over the classes ham, equip, elec, way, ems, map, wx and astro by the catalog. The old to new table is `data/use-legacy-remap-0.2.json`.
- Waypoints (WPT, MLEGEND kind 3): `sym` stays an index into the waypoint table, 0 to 48, in library-10 order, so a waypoint still costs one byte. The table is `data/waypoint-table-0.2.json`; new waypoint symbols are appended.

## 3. SCHEM type numbers (wire index)

807 catalog types. The wire index is separate from the catalog's own `schem_index` (the catalog index becomes a label that should be regenerated from the wire index; open item for the catalog owner).

| wire index | what | cost |
|---|---|---|
| 0 to 30 | the 31 hot types (ground, capacitor, resistor, rail_up, inductor, varcap, port, inductor_ferrite, npn, antenna, opamp, crystal, capacitor_pol, switch_spdt, conn_so239, ic, diode, block, key, led, cap_trim, inductor_var, speaker, reg_fixed, filter_bp, conn_bnc, triode, headphones, battery, heater, net_label) | packed head byte |
| 31 to 127 | next 97 library types, by corpus use then library order | ESC + 1 byte |
| 128 to 144 | the remaining 17 library types | ESC + 2 bytes |
| 145 to 806 | 662 new catalog types: tier A (291), then B (235), then C (136), each in catalog order | ESC + 2 bytes |
| 807 to 1023 | free (217) | |
| 1024 and up | custom symbols defined inside the payload | as today |

Note on tiers: the catalog marks 436 SCHEM types as Tier A, but only 128 one-byte wire slots exist. Packing is by corpus frequency (hot 31), not by tier. A SCHEM-local page mechanism was rejected: it would save at most one byte on the 8% of parts that are not hot.

Default value kinds for the 31 hot types are in `data/numbering-summary.json` and in the CSV (none, number, text, number+text); a packed part uses the default; any other kind forces ESC.

## 4. Other numbers

- Grammar version byte: 2 (bits 0 to 3) + flags NOCRC 0x10, LIBSET 0x20, CANVAS 0x40.
- New chunk letter: `L` (drawing pass 1 and up). `D` is pass 0 with no pass byte.
- New capability bit: 2^23 `instruments` (GAUGE, ANCHOR, LEAD), ignorable class. FLAG keeps the recommended 2^22 (PR 162); outline fonts 2^21 (PR 161).
- FLAG kind 10: historic political flags (revisioned).
- Library 13 `flags` v1, library 11/12 outline fonts: unchanged by this plan.
- Message id domain tag: `SCRIBE-ID2`.
- Dictionary: library 4 v2 (new, 4 KB trained on 0.2); library 4 v1 retired.
