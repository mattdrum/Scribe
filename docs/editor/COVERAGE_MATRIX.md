# Coverage at the engine decision

The inventory contains all 149 registered opcodes, 13 chunk types, five assigned editor extensions and 19 named capability bits. The appendix code, name and grammar triples match the Python registry exactly, including the 16 private codes. Hex values in the capability rows are masks.

Each editor has four columns. **C** means create with a UI action, **E** edit an existing value or object, **P** preview its effect, and **H** explain it in the UI. A dash means the operation still needs a direct exercise. A dash does not count as a gap. The audit paused at the §3.1 engine decision. Family-wide gap counts would require completing the remaining exercises.

1. Run [selection.py](audit-scripts/selection.py). On Pages main draw the ellipse, make it a symbol, save it and reopen it in each editor. The same ellipse appears at the translated position. Its serialized definition, instance and enclosing H/S/D chunks are checked. The scope and transform ops are generated as a side effect. The header preview establishes size and background only.
2. On Pages select the reopened ellipse, enter 256 for rotation and 32 for symbol scale. Save and decode the D chunk. Both changed operands are asserted.
3. In each App select and drag the imported ellipse. Saving yields the original bytes. Then choose Icon, place a native instance at (440,344) and select it. The native tool places a predefined symbol and enables Delete. This is partial instance editing and placement. Selecting a custom definition or editing its scale was not established.
4. [layout.py](audit-scripts/layout.py) opens New in each App. [selection.py](audit-scripts/selection.py) places a native icon in the drawing. The App blank-document construction and encoder are in [editor.js](../../app/web/editor.js).

| Family | Rows | Rows with any observed result |
|---|---:|---:|
| Control | 6 | 0 |
| State and paints | 19 | 0 |
| Primitives and paths | 29 | 1 |
| Text, data and maps | 11 | 0 |
| Transforms and symbols | 9 | 6 |
| Animation | 4 | 0 |
| Audio | 13 | 0 |
| Records | 15 | 0 |
| Map drawing | 16 | 0 |
| 3D | 9 | 0 |
| Interactive and media | 2 | 0 |
| Private | 16 | 0 |
| Chunk | 13 | 3 |
| Extension | 5 | 0 |
| Capability | 19 | 0 |

| Family | Hex | Name | Fields | Pages main C | E | P | H | App main C | E | P | H | App #78 C | E | P | H |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Control | 0x00 | NOP | — | — | — | — | — | — | — | — | — | — | — | — | — |
| Control | 0x01 | END | — | — | — | — | — | — | — | — | — | — | — | — | — |
| Control | 0x03 | REQLIB | u u h4 | — | — | — | — | — | — | — | — | — | — | — | — |
| Control | 0x04 | LAYER | b b str | — | — | — | — | — | — | — | — | — | — | — | — |
| Control | 0x0E | XOP | u bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Control | 0x0F | XOPM | u bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x10 | FILL | u | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x11 | STROKE | u | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x12 | WIDTH | u | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x13 | FONT | u | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x14 | TSIZE | u | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x15 | TALIGN | b | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x16 | TCOLOR | u | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x17 | CAPJOIN | b | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x18 | DASH | ulist | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x19 | SHIFT | u | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x1A | ALPHA | b | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x1B | MARKERS | b b u | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x1C | DASHOFF | u | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x20 | COLOR | u b b b | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x21 | COLORA | u b b b b | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x22 | LINGRAD | u s s s s stops | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x23 | RADGRAD | u s s u stops | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x24 | HATCH | u b u u u u | — | — | — | — | — | — | — | — | — | — | — | — |
| State and paints | 0x25 | PATTERN | u u u ops | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x30 | MOVE | P | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x31 | LINE | P | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x32 | POLYLINE | L | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x33 | POLYGON | L | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x34 | RECT | P u u | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x35 | RRECT | P u u u | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x36 | CIRCLE | P u | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x37 | ELLIPSE | P u u | Y¹ | — | Y¹ | — | — | — | Y¹ | — | — | — | Y¹ | — |
| Primitives and paths | 0x38 | ARC | P u s s | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x39 | PIE | P u s s | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x3A | CLIP | b | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x3B | CLIPRECT | P u u | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x40 | P_MOVE | P | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x41 | P_LINE | P | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x42 | P_LINES | L | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x43 | P_CUBIC | C3 | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x44 | P_CUBICS | LC3 | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x45 | P_SCUBIC | S2 | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x46 | P_SCUBICS | LS2 | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x47 | P_QUAD | Q2 | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x48 | P_QUADS | LQ2 | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x49 | P_TQUAD | P | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x4A | P_TQUADS | L | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x4B | P_CATMULL | L | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x4C | P_CATMULL_CL | L | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x4D | P_BSPLINE | L | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x4E | P_BSPLINE_CL | L | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x4F | P_CLOSE | — | — | — | — | — | — | — | — | — | — | — | — | — |
| Primitives and paths | 0x50 | P_END | b | — | — | — | — | — | — | — | — | — | — | — | — |
| Text, data and maps | 0x60 | TEXT | P str | — | — | — | — | — | — | — | — | — | — | — | — |
| Text, data and maps | 0x61 | FIELD | P u | — | — | — | — | — | — | — | — | — | — | — | — |
| Text, data and maps | 0x62 | TABLE | P TBL | — | — | — | — | — | — | — | — | — | — | — | — |
| Text, data and maps | 0x63 | TEXTPATH | b s str | — | — | — | — | — | — | — | — | — | — | — | — |
| Text, data and maps | 0x64 | QR | P u b str | — | — | — | — | — | — | — | — | — | — | — | — |
| Text, data and maps | 0x65 | CHART | P u u u b | — | — | — | — | — | — | — | — | — | — | — | — |
| Text, data and maps | 0x66 | MAPVIEW | P u u s s s s b b | — | — | — | — | — | — | — | — | — | — | — | — |
| Text, data and maps | 0x67 | GEOPATH | b GL | — | — | — | — | — | — | — | — | — | — | — | — |
| Text, data and maps | 0x68 | GEOMARK | s s u str | — | — | — | — | — | — | — | — | — | — | — | — |
| Text, data and maps | 0x69 | GROUNDTRACK | u u u u | — | — | — | — | — | — | — | — | — | — | — | — |
| Text, data and maps | 0x6A | SCHEM | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Transforms and symbols | 0x70 | PUSH | — | partial¹ | — | — | — | — | — | — | — | — | — | — | — |
| Transforms and symbols | 0x71 | POP | — | partial¹ | — | — | — | — | — | — | — | — | — | — | — |
| Transforms and symbols | 0x72 | TRANSLATE | s s | partial¹ | — | — | — | — | — | — | — | — | — | — | — |
| Transforms and symbols | 0x73 | SCALE | s s | — | — | — | — | — | — | — | — | — | — | — | — |
| Transforms and symbols | 0x74 | ROTATE | s | partial¹ | Y² | — | — | — | — | — | — | — | — | — | — |
| Transforms and symbols | 0x75 | MATRIX | s s s s s s | — | — | — | — | — | — | — | — | — | — | — | — |
| Transforms and symbols | 0x78 | SYMDEF | u ops | Y¹ | — | Y¹ | — | — | — | Y¹ | — | — | — | Y¹ | — |
| Transforms and symbols | 0x79 | USE | u P u | Y¹ | Y² | Y¹ | — | partial³ | partial³ | Y¹ | — | partial³ | partial³ | Y¹ | — |
| Transforms and symbols | 0x7A | REPEAT | u s s s ops | — | — | — | — | — | — | — | — | — | — | — | — |
| Animation | 0x80 | OBJ | u P | — | — | — | — | — | — | — | — | — | — | — | — |
| Animation | 0x81 | OBJ_END | — | — | — | — | — | — | — | — | — | — | — | — | — |
| Animation | 0x82 | TIMELINE | u b b | — | — | — | — | — | — | — | — | — | — | — | — |
| Animation | 0x83 | TRACK | u b b keys | — | — | — | — | — | — | — | — | — | — | — | — |
| Audio | 0x90 | TEMPO | u | — | — | — | — | — | — | — | — | — | — | — | — |
| Audio | 0x91 | TPQ | u | — | — | — | — | — | — | — | — | — | — | — | — |
| Audio | 0x92 | PROGRAM | b u | — | — | — | — | — | — | — | — | — | — | — | — |
| Audio | 0x93 | NOTES | b NOTES | — | — | — | — | — | — | — | — | — | — | — | — |
| Audio | 0x94 | CW | u u u b str | — | — | — | — | — | — | — | — | — | — | — | — |
| Audio | 0x95 | TONE | u u u b b | — | — | — | — | — | — | — | — | — | — | — | — |
| Audio | 0x96 | CHIRP | u u u u b | — | — | — | — | — | — | — | — | — | — | — | — |
| Audio | 0x97 | WAIT | u | — | — | — | — | — | — | — | — | — | — | — | — |
| Audio | 0x98 | START | u | — | — | — | — | — | — | — | — | — | — | — | — |
| Audio | 0x99 | START_KEY | u b u | — | — | — | — | — | — | — | — | — | — | — | — |
| Audio | 0x9A | VOLUME | b | — | — | — | — | — | — | — | — | — | — | — | — |
| Audio | 0x9B | PATDEF | u b NOTES | — | — | — | — | — | — | — | — | — | — | — | — |
| Audio | 0x9C | PLAY | u u u u | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xA0 | META | kv | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xA1 | GEO | u s s kv | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xA2 | GRID | u b | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xA3 | APRS | s s b b kv | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xA4 | VCARD | kv | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xA5 | QSO | kv | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xA6 | SCHED | u u rows | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xA7 | DATASET | u kv SER | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xA8 | ORBIT | u u u u u u u u u u s s s s s u str str | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xA9 | HASH | b u bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xAA | SIG | b str bytes bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xAB | WPT | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xAC | ROUTE | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xAD | GTRACK | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Records | 0xAE | AREA | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xB0 | MOPT | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xB1 | MWPT | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xB2 | MROUTE | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xB3 | MTRACK | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xB4 | MAREA | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xB5 | MRINGS | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xB6 | MLINE | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xB7 | MRAY | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xB8 | MGRID | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xB9 | MSCALE | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xBA | MNORTH | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xBB | MLEGEND | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xBC | MCOORD | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xBD | MTEXT | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xBE | MDECL | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| Map drawing | 0xBF | MLAYER | ! | — | — | — | — | — | — | — | — | — | — | — | — |
| 3D | 0xC0 | M3_LATHE | u u b u PL | — | — | — | — | — | — | — | — | — | — | — | — |
| 3D | 0xC1 | M3_EXTRUDE | u u b u PL | — | — | — | — | — | — | — | — | — | — | — | — |
| 3D | 0xC2 | M3_MESH | u u P3L FL | — | — | — | — | — | — | — | — | — | — | — | — |
| 3D | 0xC3 | M3_WIRE | u u u P3LL | — | — | — | — | — | — | — | — | — | — | — | — |
| 3D | 0xC4 | M3_PLACE | u u s s s s s s u u u | — | — | — | — | — | — | — | — | — | — | — | — |
| 3D | 0xC5 | M3_REPEAT | u u u s s s s s s u | — | — | — | — | — | — | — | — | — | — | — | — |
| 3D | 0xC6 | M3_CAMERA | s s u b | — | — | — | — | — | — | — | — | — | — | — | — |
| 3D | 0xC7 | M3_LIGHT | s s b | — | — | — | — | — | — | — | — | — | — | — | — |
| 3D | 0xC8 | M3_DRAW | u P u b | — | — | — | — | — | — | — | — | — | — | — | — |
| Interactive and media | 0xD0 | LINK | P u u b str | — | — | — | — | — | — | — | — | — | — | — | — |
| Interactive and media | 0xD1 | IMAGE | P u u b bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xF0 | PRIV_F0 | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xF1 | PRIV_F1 | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xF2 | PRIV_F2 | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xF3 | PRIV_F3 | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xF4 | PRIV_F4 | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xF5 | PRIV_F5 | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xF6 | PRIV_F6 | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xF7 | PRIV_F7 | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xF8 | PRIV_F8 | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xF9 | PRIV_F9 | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xFA | PRIV_FA | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xFB | PRIV_FB | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xFC | PRIV_FC | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xFD | PRIV_FD | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xFE | PRIV_FE | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Private | 0xFF | PRIV_FF | bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Chunk | 0x48 | chunk H | `u W, u H, u bg_paint`, ops (palette ops only) | Y¹ | — | partial¹ | — | Y⁴ | — | partial¹ | — | Y⁴ | — | partial¹ | — |
| Chunk | 0x53 | chunk S | ops (`SYMDEF`) | Y¹ | — | Y¹ | — | — | — | Y¹ | — | — | — | Y¹ | — |
| Chunk | 0x44 | chunk D | `b pass`, ops | Y¹ | — | Y¹ | — | Y⁴ | — | Y¹ | — | Y⁴ | — | Y¹ | — |
| Chunk | 0x54 | chunk T | `u tid, u W, u H, u bg`, ops | — | — | — | — | — | — | — | — | — | — | — | — |
| Chunk | 0x46 | chunk F | `u tid, crc16 of T payload (2 B), u n, n × str` | — | — | — | — | — | — | — | — | — | — | — | — |
| Chunk | 0x41 | chunk A | ops (`TIMELINE`, `TRACK`) | — | — | — | — | — | — | — | — | — | — | — | — |
| Chunk | 0x47 | chunk G | `u page, str title` | — | — | — | — | — | — | — | — | — | — | — | — |
| Chunk | 0x58 | chunk X | `u ext_id`, bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Chunk | 0x75 | chunk u | ops (0x90-0x9C) | — | — | — | — | — | — | — | — | — | — | — | — |
| Chunk | 0x72 | chunk r | ops (0xA0-0xBF) | — | — | — | — | — | — | — | — | — | — | — | — |
| Chunk | 0x78 | chunk x | `u ext_id`, bytes | — | — | — | — | — | — | — | — | — | — | — | — |
| Chunk | 0x71 | chunk q | `u index (1-based), u total, u2 set id` | — | — | — | — | — | — | — | — | — | — | — | — |
| Chunk | 0x70 | chunk p | list of REF entries (§28.3) | — | — | — | — | — | — | — | — | — | — | — | — |
| Extension | 0x40 | ext 64 dimensions | XOP id + bytes (§13.1) | — | — | — | — | — | — | — | — | — | — | — | — |
| Extension | 0x41 | ext 65 equipment | x id + payload (§29) | — | — | — | — | — | — | — | — | — | — | — | — |
| Extension | 0x42 | ext 66 lexicon | x id + payload (§30) | — | — | — | — | — | — | — | — | — | — | — | — |
| Extension | 0x43 | ext 67 starter-pack reference | x id + payload (§31) | — | — | — | — | — | — | — | — | — | — | — | — |
| Extension | 0x44 | ext 68 forms | x id + payload (§32.6) | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x1 | cap text | caps mask, required | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x2 | cap template | caps mask, required | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x4 | cap anim | caps mask, required | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x8 | cap audio | caps mask, no | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x10 | cap 3d | caps mask, required | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x20 | cap records | caps mask, no | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x40 | cap geo | caps mask, required | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x80 | cap raster | caps mask, required | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x100 | cap interactive | caps mask, no | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x200 | cap pages | caps mask, required | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x400 | cap crypto | caps mask, no | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x800 | cap ext | caps mask, required | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x1000 | cap schematic | caps mask, no | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x2000 | cap dimensions | caps mask, no (advisory: not set by default) | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x4000 | cap refs | caps mask, no (advisory: not set by default) | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x8000 | cap equipment | caps mask, no (advisory: not set by default) | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x10000 | cap lexicon | caps mask, no (advisory: not set by default) | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x20000 | cap starter-pack reference | caps mask, no (advisory: not set by default) | — | — | — | — | — | — | — | — | — | — | — | — |
| Capability | 0x40000 | cap forms | caps mask, no (advisory: not set by default) | — | — | — | — | — | — | — | — | — | — | — | — |
