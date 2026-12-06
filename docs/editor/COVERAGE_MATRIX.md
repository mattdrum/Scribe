# Editor coverage at Checkpoint 0

The 186 rows comprise 149 registered opcodes, 13 chunks, five extensions and 19 capability masks. The four ratings in each editor column are **create / edit / preview / explain**, in that order. The editors are Pages main, App main and the exact #78 App build. The engine proof has its own results.

**Y** records an intentional UI action or a demonstrated receiver effect for the row. **Partial** records generated side effects, a subset of operands, feedback alone, or a one-line instruction. **No** means the exercised routes offered no evidence for that action. The counts are gaps against full coverage. An intentionally invisible private opcode or a capability declaration can correctly have a preview gap. The tests measure the three browser editors, including their integrated card and dictionary tools. Separate protocol utilities, the future shared engine and hand-written input do not earn create credit.

For each row, open the witness named in the first four columns, then the matched control with that one element removed or switched off. The **File** evidence is the source used by the witness builder. **Draw** names an action from a blank file and the downloaded file is decoded. **Field** names the Pages tree property changed before downloading and decoding the same opcode. **Drag** uses the App’s own exported object, reopens it, drags it, then compares its operands. **Help** reads the active tool hint. **Preview** names the browser signals that differed in Pages / App / #78 order. “pixels” means the independent WASM raster also changed. A changed notice, DOM-only change, missing paint, or a known failing variant earns at most partial. For HATCH and MLINE see the [stroke comparisons](STROKE_INVENTORY.md). Identical cells share the same reproduction. Header masks are toggled in isolation. No mask is credited with drawing the feature it merely declares.

[Browser file and control comparison](audit-scripts/browser-matrix.mjs) · [Witness construction](audit-scripts/witnesses.mjs) · [Blank-file workflows](audit-scripts/workflows.py) · [Secondary UI](audit-scripts/secondary.py) · [Receiver pixels](audit-scripts/strokes.mjs) · [Custom-symbol replay](audit-scripts/selection.py)

## Gaps by family

Each group of four numbers counts rows below Y for create / edit / preview / explain. A partial result counts as one gap in that column. Counts in different columns can refer to the same row.

| Family | Rows | Pages main C/E/P/H | App main C/E/P/H | App #78 C/E/P/H |
|---|---:|---|---|---|
| Control | 6 | 6 / 6 / 4 / 6 | 6 / 6 / 4 / 6 | 6 / 6 / 4 / 6 |
| State and paints | 19 | 19 / 11 / 3 / 19 | 19 / 19 / 3 / 19 | 19 / 19 / 3 / 19 |
| Primitives and paths | 29 | 24 / 29 / 0 / 29 | 24 / 29 / 0 / 29 | 24 / 29 / 0 / 29 |
| Text, data and maps | 11 | 5 / 11 / 0 / 11 | 6 / 11 / 0 / 11 | 6 / 11 / 0 / 11 |
| Transforms and symbols | 9 | 7 / 8 / 0 / 9 | 8 / 9 / 0 / 9 | 8 / 9 / 0 / 9 |
| Animation | 4 | 4 / 4 / 2 / 4 | 4 / 4 / 2 / 4 | 4 / 4 / 2 / 4 |
| Audio | 13 | 13 / 13 / 2 / 13 | 13 / 13 / 2 / 13 | 13 / 13 / 2 / 13 |
| Records | 15 | 15 / 15 / 8 / 15 | 15 / 15 / 8 / 15 | 15 / 15 / 8 / 15 |
| Map drawing | 16 | 16 / 16 / 3 / 16 | 16 / 16 / 3 / 16 | 16 / 16 / 3 / 16 |
| 3D | 9 | 9 / 9 / 1 / 9 | 9 / 9 / 1 / 9 | 9 / 9 / 1 / 9 |
| Interactive and media | 2 | 1 / 2 / 1 / 2 | 1 / 2 / 1 / 2 | 1 / 2 / 1 / 2 |
| Private | 16 | 16 / 16 / 16 / 16 | 16 / 16 / 16 / 16 | 16 / 16 / 16 / 16 |
| Chunk | 13 | 10 / 13 / 7 / 13 | 10 / 13 / 6 / 13 | 10 / 13 / 6 / 13 |
| Extension | 5 | 3 / 5 / 2 / 5 | 1 / 5 / 2 / 5 | 1 / 5 / 2 / 5 |
| Capability | 19 | 19 / 19 / 19 / 19 | 19 / 19 / 19 / 19 | 19 / 19 / 19 / 19 |
| **All** | 186 | 167 / 177 / 68 / 186 | 167 / 186 / 67 / 186 | 167 / 186 / 67 / 186 |

## Registry rows

| Family | Hex | Name | Operand grammar | Pages main C/E/P/H | App main C/E/P/H | App #78 C/E/P/H | Reproduction |
|---|---|---|---|---|---|---|---|
| Control | 0x00 | NOP | — | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Control | 0x01 | END | — | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Control | 0x03 | REQLIB | u u h4 | no / no / partial / no | no / no / partial / no | no / no / partial / no | File synthetic · Preview picture+warnings+pixels |
| Control | 0x04 | LAYER | b b str | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Preview picture+warnings+pixels |
| Control | 0x0E | XOP | u bytes | partial / no / Y / partial | partial / partial / Y / no | partial / partial / Y / no | File synthetic · Draw dim · Help dim · Drag dim · Preview picture+pixels |
| Control | 0x0F | XOPM | u bytes | no / no / partial / no | no / no / partial / no | no / no / partial / no | File synthetic · Preview picture+warnings+pixels |
| State and paints | 0x10 | FILL | u | partial / Y / Y / no | partial / no / Y / no | partial / no / Y / no | File synthetic · Draw line · Field FillRed · Preview picture+pixels |
| State and paints | 0x11 | STROKE | u | partial / Y / Y / no | partial / no / Y / no | partial / no / Y / no | File synthetic · Draw line · Field StrokeRed · Preview picture+pixels |
| State and paints | 0x12 | WIDTH | u | partial / Y / Y / no | partial / no / Y / no | partial / no / Y / no | File synthetic · Draw line · Field Stroke width · Preview picture+pixels |
| State and paints | 0x13 | FONT | u | no / Y / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field Font · Preview picture+pixels |
| State and paints | 0x14 | TSIZE | u | partial / Y / Y / no | partial / no / Y / no | partial / no / Y / no | File synthetic · Draw text · Field Text size · Preview picture+pixels |
| State and paints | 0x15 | TALIGN | b | partial / Y / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Draw text · Field Text alignment · Preview picture+pixels |
| State and paints | 0x16 | TCOLOR | u | partial / Y / Y / no | partial / no / Y / no | partial / no / Y / no | File synthetic · Draw text · Field Text colourRed · Preview picture+pixels |
| State and paints | 0x17 | CAPJOIN | b | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Preview picture+pixels |
| State and paints | 0x18 | DASH | ulist | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Preview picture+pixels |
| State and paints | 0x19 | SHIFT | u | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| State and paints | 0x1A | ALPHA | b | no / Y / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field Opacity (0–255) · Preview picture+pixels |
| State and paints | 0x1B | MARKERS | b b u | partial / partial / Y / partial | partial / no / Y / no | partial / no / Y / no | File synthetic · Draw arrow · Field Start marker · Help arrow · Preview picture+pixels |
| State and paints | 0x1C | DASHOFF | u | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Preview picture+pixels |
| State and paints | 0x20 | COLOR | u b b b | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic stroke · Field Palette slot · Preview picture+pixels |
| State and paints | 0x21 | COLORA | u b b b b | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic stroke · Field Palette slot · Preview picture+pixels |
| State and paints | 0x22 | LINGRAD | u s s s s stops | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic stroke · Preview picture+pixels |
| State and paints | 0x23 | RADGRAD | u s s u stops | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic stroke · Preview picture+pixels |
| State and paints | 0x24 | HATCH | u b u u u u | no / no / partial / no | no / no / partial / no | no / no / partial / no | File synthetic stroke · Preview picture+pixels |
| State and paints | 0x25 | PATTERN | u u u ops | no / no / partial / no | no / no / partial / no | no / no / partial / no | File synthetic stroke · Preview picture |
| Primitives and paths | 0x30 | MOVE | P | partial / partial / Y / no | partial / no / Y / no | partial / no / Y / no | File synthetic · Draw line · Field Start X · Preview picture+pixels |
| Primitives and paths | 0x31 | LINE | P | Y / partial / Y / partial | Y / partial / Y / no | Y / partial / Y / no | File synthetic · Draw line · Field End X · Help line · Drag line · Preview picture+pixels |
| Primitives and paths | 0x32 | POLYLINE | L | Y / partial / Y / partial | Y / partial / Y / no | Y / partial / Y / no | File synthetic · Draw polyline · Field 1 · X · Help polyline · Drag polyline · Preview picture+pixels |
| Primitives and paths | 0x33 | POLYGON | L | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field 1 · X · Preview picture+pixels |
| Primitives and paths | 0x34 | RECT | P u u | Y / partial / Y / partial | Y / partial / Y / no | Y / partial / Y / no | File synthetic · Draw rect · Field X · Help rect · Drag rect · Preview picture+pixels |
| Primitives and paths | 0x35 | RRECT | P u u u | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field X · Preview picture+pixels |
| Primitives and paths | 0x36 | CIRCLE | P u | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field X · Preview picture+pixels |
| Primitives and paths | 0x37 | ELLIPSE | P u u | Y / partial / Y / partial | Y / partial / Y / no | Y / partial / Y / no | File synthetic · Draw ellipse · Field X · Help ellipse · Drag ellipse · Preview picture+pixels |
| Primitives and paths | 0x38 | ARC | P u s s | Y / partial / Y / partial | Y / partial / Y / no | Y / partial / Y / no | File synthetic · Draw arc · Field X · Help arc · Drag arc · Preview picture+pixels |
| Primitives and paths | 0x39 | PIE | P u s s | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field X · Preview picture+pixels |
| Primitives and paths | 0x3A | CLIP | b | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Preview picture+pixels |
| Primitives and paths | 0x3B | CLIPRECT | P u u | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field X · Preview picture+pixels |
| Primitives and paths | 0x40 | P_MOVE | P | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field X · Preview picture+pixels |
| Primitives and paths | 0x41 | P_LINE | P | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field X · Preview picture+pixels |
| Primitives and paths | 0x42 | P_LINES | L | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field 1 · X · Preview picture+pixels |
| Primitives and paths | 0x43 | P_CUBIC | C3 | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field 1 · X · Preview picture+pixels |
| Primitives and paths | 0x44 | P_CUBICS | LC3 | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field 1 · 1 · X · Preview picture+pixels |
| Primitives and paths | 0x45 | P_SCUBIC | S2 | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field 1 · X · Preview picture+pixels |
| Primitives and paths | 0x46 | P_SCUBICS | LS2 | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field 1 · 1 · X · Preview picture+pixels |
| Primitives and paths | 0x47 | P_QUAD | Q2 | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field 1 · X · Preview picture+pixels |
| Primitives and paths | 0x48 | P_QUADS | LQ2 | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field 1 · 1 · X · Preview picture+pixels |
| Primitives and paths | 0x49 | P_TQUAD | P | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field X · Preview picture+pixels |
| Primitives and paths | 0x4A | P_TQUADS | L | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field 1 · X · Preview picture+pixels |
| Primitives and paths | 0x4B | P_CATMULL | L | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field 1 · X · Preview picture+pixels |
| Primitives and paths | 0x4C | P_CATMULL_CL | L | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field 1 · X · Preview picture+pixels |
| Primitives and paths | 0x4D | P_BSPLINE | L | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field 1 · X · Preview picture+pixels |
| Primitives and paths | 0x4E | P_BSPLINE_CL | L | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field 1 · X · Preview picture+pixels |
| Primitives and paths | 0x4F | P_CLOSE | — | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Preview picture+pixels |
| Primitives and paths | 0x50 | P_END | b | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Preview picture+pixels |
| Text, data and maps | 0x60 | TEXT | P str | Y / partial / Y / partial | Y / partial / Y / no | Y / partial / Y / no | File synthetic · Draw text · Field X · Help text · Drag text · Preview picture+pixels |
| Text, data and maps | 0x61 | FIELD | P u | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic filled template · Field X · Preview picture+pixels |
| Text, data and maps | 0x62 | TABLE | P TBL | no / no / Y / no | no / no / Y / no | no / no / Y / no | File spec/vectors/vectors.json#3 · Preview picture+pixels |
| Text, data and maps | 0x63 | TEXTPATH | b s str | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Preview picture+pixels |
| Text, data and maps | 0x64 | QR | P u b str | Y / partial / Y / partial | Y / partial / Y / no | Y / partial / Y / no | File synthetic · Draw qr · Field X · Help qr · Drag qr · Preview picture+pixels |
| Text, data and maps | 0x65 | CHART | P u u u b | Y / partial / Y / partial | Y / partial / Y / no | Y / partial / Y / no | File spec/vectors/vectors.json#5 · Draw chart · Field X · Help chart · Drag chart · Preview picture+pixels |
| Text, data and maps | 0x66 | MAPVIEW | P u u s s s s b b | partial / partial / Y / no | partial / no / Y / no | partial / no / Y / no | File synthetic map · Draw pin · Field X · Preview picture+warnings+pixels |
| Text, data and maps | 0x67 | GEOPATH | b GL | Y / no / Y / partial | Y / no / Y / no | Y / no / Y / no | File samples/starter/blocks/map_pin.sbrd · Draw path · Help path · Preview picture+pixels |
| Text, data and maps | 0x68 | GEOMARK | s s u str | Y / partial / Y / partial | Y / no / Y / no | Y / no / Y / no | File samples/gallery/pota_spot/pota_spot.sbrd · Draw pin · Field Latitude (1/100000°) · Help pin · Preview picture+pixels |
| Text, data and maps | 0x69 | GROUNDTRACK | u u u u | no / no / Y / no | no / no / Y / no | no / no / Y / no | File scribe/samples/p2/orbit.sbrd · Preview picture+pixels |
| Text, data and maps | 0x6A | SCHEM | u len, origin, step, flags, extent, extensions, parts, optional nets and wires (§16) | Y / partial / Y / no | no / no / Y / no | no / no / Y / no | File spec/vectors/vectors.json#7 · Draw circuit · Circuit → connect pins · Preview picture+pixels |
| Transforms and symbols | 0x70 | PUSH | — | partial / no / Y / no | no / no / Y / no | no / no / Y / no | File paired scope · Draw text · Preview picture+pixels |
| Transforms and symbols | 0x71 | POP | — | partial / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Draw text · Preview picture+pixels |
| Transforms and symbols | 0x72 | TRANSLATE | s s | partial / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Draw text · Field X · Preview picture+pixels |
| Transforms and symbols | 0x73 | SCALE | s s | no / partial / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Field Horizontal scale (256 = 1×) · Preview picture+pixels |
| Transforms and symbols | 0x74 | ROTATE | s | partial / Y / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Draw text · Field Rotation (1/1024 turn) · Preview picture+pixels |
| Transforms and symbols | 0x75 | MATRIX | s s s s s s | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Preview picture+pixels |
| Transforms and symbols | 0x78 | SYMDEF | u ops | Y / no / Y / no | no / no / Y / no | no / no / Y / no | File 75-byte ellipse · Draw Make symbol · Preview picture+pixels |
| Transforms and symbols | 0x79 | USE | u P u | Y / partial / Y / partial | Y / partial / Y / no | Y / partial / Y / no | File 75-byte ellipse · Draw icon · Field X · Help icon · Drag icon · Preview picture+pixels |
| Transforms and symbols | 0x7A | REPEAT | u s s s ops | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Preview picture+pixels |
| Animation | 0x80 | OBJ | u P | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Animation | 0x81 | OBJ_END | — | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Animation | 0x82 | TIMELINE | u b b | no / no / Y / no | no / no / Y / no | no / no / Y / no | File app/web/examples/anim_radar/anim_radar.sbrd · Preview motion+picture |
| Animation | 0x83 | TRACK | u b b keys | no / no / Y / no | no / no / Y / no | no / no / Y / no | File app/web/examples/anim_radar/anim_radar.sbrd · Preview motion+picture |
| Audio | 0x90 | TEMPO | u | no / no / Y / no | no / no / Y / no | no / no / Y / no | File app/web/examples/audio_jingle/audio_jingle.sbrd · Preview audio |
| Audio | 0x91 | TPQ | u | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic local sound · Preview audio |
| Audio | 0x92 | PROGRAM | b u | no / no / no / no | no / no / no / no | no / no / no / no | File app/web/examples/song_sync/song_sync.sbrd · Preview none |
| Audio | 0x93 | NOTES | b NOTES | no / no / Y / no | no / no / Y / no | no / no / Y / no | File app/web/examples/song_sync/song_sync.sbrd · Preview audio |
| Audio | 0x94 | CW | u u u b str | no / no / Y / no | no / no / Y / no | no / no / Y / no | File spec/vectors/vectors.json#6 · Preview audio |
| Audio | 0x95 | TONE | u u u b b | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic local sound · Preview audio |
| Audio | 0x96 | CHIRP | u u u u b | no / no / Y / no | no / no / Y / no | no / no / Y / no | File app/web/examples/audio_jingle/audio_jingle.sbrd · Preview audio |
| Audio | 0x97 | WAIT | u | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic local sound · Preview audio |
| Audio | 0x98 | START | u | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic local sound · Preview audio |
| Audio | 0x99 | START_KEY | u b u | no / no / no / no | no / no / no / no | no / no / no / no | File app/web/examples/song_sync/song_sync.sbrd · Preview none |
| Audio | 0x9A | VOLUME | b | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic local sound · Preview audio |
| Audio | 0x9B | PATDEF | u b NOTES | no / no / Y / no | no / no / Y / no | no / no / Y / no | File app/web/examples/audio_jingle/audio_jingle.sbrd · Preview audio |
| Audio | 0x9C | PLAY | u u u u | no / no / Y / no | no / no / Y / no | no / no / Y / no | File app/web/examples/audio_jingle/audio_jingle.sbrd · Preview audio |
| Records | 0xA0 | META | kv | partial / no / no / no | no / no / no / no | no / no / no / no | File samples/gallery/ics213_form/ics213_form.sbrd · Draw text · Preview none |
| Records | 0xA1 | GEO | u s s kv | no / no / no / no | no / no / no / no | no / no / no / no | File scribe/samples/p2/chart.sbrd · Preview none |
| Records | 0xA2 | GRID | u b | no / no / no / no | no / no / no / no | no / no / no / no | File spec/vectors/vectors.json#4 · Preview none |
| Records | 0xA3 | APRS | s s b b kv | no / no / no / no | no / no / no / no | no / no / no / no | File app/web/examples/aprs_card/aprs_card.sbrd · Preview none |
| Records | 0xA4 | VCARD | kv | no / no / no / no | no / no / no / no | no / no / no / no | File app/web/examples/vcard_card/vcard_card.sbrd · Preview none |
| Records | 0xA5 | QSO | kv | no / no / no / no | no / no / no / no | no / no / no / no | File scribe/samples/p2/chart.sbrd · Preview none |
| Records | 0xA6 | SCHED | u u rows | no / no / no / no | no / no / no / no | no / no / no / no | File app/web/examples/schedule_card/schedule_card.sbrd · Preview none |
| Records | 0xA7 | DATASET | u kv SER | partial / no / Y / no | partial / no / Y / no | partial / no / Y / no | File spec/vectors/vectors.json#5 · Draw chart · Preview picture+pixels |
| Records | 0xA8 | ORBIT | u u u u u u u u u u s s s s s u str str | no / no / Y / no | no / no / Y / no | no / no / Y / no | File scribe/samples/p2/orbit.sbrd · Preview picture+pixels |
| Records | 0xA9 | HASH | b u bytes | no / no / no / no | no / no / no / no | no / no / no / no | File illustrative digest record · Preview none |
| Records | 0xAA | SIG | b str bytes bytes | no / no / Y / no | no / no / Y / no | no / no / Y / no | File spec/vectors/vectors.json#12 · Preview picture+signature+pixels / picture+pixels / picture+pixels |
| Records | 0xAB | WPT | u len, u id, b flags, s lat, s lon, [s ele], [s time], u sym, str name, [str comment] | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Records | 0xAC | ROUTE | u len, u id, str name, b flags, u n, n × item | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Records | 0xAD | GTRACK | u len, u id, str name, b flags, [u dt], u nseg, nseg × segment | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Records | 0xAE | AREA | u len, u id, str name, b flags, u nrings, rings | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xB0 | MOPT | u len, b flags, b units, b coordfmt, optional extension byte and options (§15) | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic map · Preview none |
| Map drawing | 0xB1 | MWPT | u len, u id (0 = all), b flags, u size | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xB2 | MROUTE | u len, u id, b flags | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xB3 | MTRACK | u len, u id, b flags | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xB4 | MAREA | u len, u id, b flags, u rows, u cols | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xB5 | MRINGS | u len, s lat, s lon, u step, u count, b unit, b flags | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xB6 | MLINE | u len, s lat1, s lon1, s lat2, s lon2, b flags, str label, [prec] | no / no / partial / no | no / no / partial / no | no / no / partial / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xB7 | MRAY | u len, s lat, s lon, u bearing (1/10°), u length (0 = to the frame edge), b unit, b flags, str label, [prec] | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xB8 | MGRID | u len, b kind, u step, b flags | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xB9 | MSCALE | u len, b corner, b flags | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xBA | MNORTH | u len, b corner, u size | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xBB | MLEGEND | u len, b corner, u n, n × (b kind, u arg, str text) | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xBC | MCOORD | u len, s lat, s lon, b fmt, b flags, str label | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xBD | MTEXT | u len, s lat, s lon, b flags, str text | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xBE | MDECL | u len, b corner, u size, b flags, [u days] | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic map · Preview picture+pixels |
| Map drawing | 0xBF | MLAYER | u len, b layer, b flags, u param, [area] | no / no / partial / no | no / no / partial / no | no / no / partial / no | File synthetic map · Preview picture+warnings+pixels |
| 3D | 0xC0 | M3_LATHE | u u b u PL | no / no / Y / no | no / no / Y / no | no / no / Y / no | File app/web/examples/model_satellite/model_satellite.sbrd · Preview picture+pixels |
| 3D | 0xC1 | M3_EXTRUDE | u u b u PL | no / no / Y / no | no / no / Y / no | no / no / Y / no | File app/web/examples/model_house/model_house.sbrd · Preview picture+pixels |
| 3D | 0xC2 | M3_MESH | u u P3L FL | no / no / partial / no | no / no / partial / no | no / no / partial / no | File synthetic · Preview picture+warnings+pixels |
| 3D | 0xC3 | M3_WIRE | u u u P3LL | no / no / Y / no | no / no / Y / no | no / no / Y / no | File spec/vectors/vectors.json#13 · Preview picture+pixels |
| 3D | 0xC4 | M3_PLACE | u u s s s s s s u u u | no / no / Y / no | no / no / Y / no | no / no / Y / no | File spec/vectors/vectors.json#13 · Preview picture+pixels |
| 3D | 0xC5 | M3_REPEAT | u u u s s s s s s u | no / no / Y / no | no / no / Y / no | no / no / Y / no | File scribe/samples/p2/tower3d.sbrd · Preview picture+pixels |
| 3D | 0xC6 | M3_CAMERA | s s u b | no / no / Y / no | no / no / Y / no | no / no / Y / no | File spec/vectors/vectors.json#13 · Preview picture+pixels |
| 3D | 0xC7 | M3_LIGHT | s s b | no / no / Y / no | no / no / Y / no | no / no / Y / no | File app/web/examples/model_house/model_house.sbrd · Preview picture+pixels |
| 3D | 0xC8 | M3_DRAW | u P u b | no / no / Y / no | no / no / Y / no | no / no / Y / no | File spec/vectors/vectors.json#13 · Preview picture+pixels |
| Interactive and media | 0xD0 | LINK | P u u b str | no / no / Y / no | no / no / Y / no | no / no / Y / no | File synthetic · Preview pages |
| Interactive and media | 0xD1 | IMAGE | P u u b bytes | Y / partial / partial / partial | Y / partial / partial / no | Y / partial / partial / no | File scribe/samples/p2/features.sbrd · Draw image · Field X · Help image · Drag image · Preview picture |
| Private | 0xF0 | PRIV_F0 | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xF1 | PRIV_F1 | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xF2 | PRIV_F2 | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xF3 | PRIV_F3 | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xF4 | PRIV_F4 | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xF5 | PRIV_F5 | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xF6 | PRIV_F6 | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xF7 | PRIV_F7 | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xF8 | PRIV_F8 | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xF9 | PRIV_F9 | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xFA | PRIV_FA | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xFB | PRIV_FB | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xFC | PRIV_FC | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xFD | PRIV_FD | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xFE | PRIV_FE | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Private | 0xFF | PRIV_FF | bytes | no / no / no / no | no / no / no / no | no / no / no / no | File synthetic · Preview none |
| Chunk | 0x48 | chunk H | `u W, u H, u bg_paint`, ops (palette ops only) | Y / no / Y / no | Y / no / Y / no | Y / no / Y / no | File synthetic map · Draw New · Preview picture+pixels |
| Chunk | 0x53 | chunk S | ops (`SYMDEF`) | Y / no / Y / no | no / no / Y / no | no / no / Y / no | File 75-byte ellipse · Draw Make symbol · Preview picture+pixels |
| Chunk | 0x44 | chunk D | `b pass`, ops | Y / partial / Y / no | Y / partial / Y / no | Y / partial / Y / no | File synthetic map · Edit drawing child · Draw New · Preview picture+warnings+pixels |
| Chunk | 0x54 | chunk T | `u tid, u W, u H, u bg`, ops | no / no / partial / no | no / no / partial / no | no / no / partial / no | File synthetic filled template · Preview picture+warnings+pixels |
| Chunk | 0x46 | chunk F | `u tid, crc16 of T payload (2 B), u n, n × str` | no / no / partial / no | no / no / partial / no | no / no / partial / no | File synthetic filled template · Preview picture+pixels |
| Chunk | 0x41 | chunk A | ops (`TIMELINE`, `TRACK`) | no / no / Y / no | no / no / Y / no | no / no / Y / no | File app/web/examples/anim_radar/anim_radar.sbrd · Preview motion+picture |
| Chunk | 0x47 | chunk G | `u page, str title` | no / no / Y / no | no / no / Y / no | no / no / Y / no | File app/web/examples/newsletter/newsletter.sbrd · Preview pages+picture+pixels |
| Chunk | 0x58 | chunk X | `u ext_id`, bytes | no / no / partial / no | no / no / partial / no | no / no / partial / no | File unrecognized mandatory extension · Preview picture+warnings+pixels |
| Chunk | 0x75 | chunk u | ops (0x90-0x9C) | no / no / Y / no | no / no / Y / no | no / no / Y / no | File spec/vectors/vectors.json#6 · Preview audio |
| Chunk | 0x72 | chunk r | ops (0xA0-0xBF) | partial / no / partial / no | partial / no / partial / no | partial / no / partial / no | File synthetic map · Draw text · Draw chart · Preview picture+pixels |
| Chunk | 0x78 | chunk x | `u ext_id`, bytes | partial / no / partial / no | partial / no / partial / no | partial / no / partial / no | File registered starter reference · Draw compact · Preview picture+pixels |
| Chunk | 0x71 | chunk q | `u index (1-based), u total, u2 set id` | no / no / no / no | no / no / no / no | no / no / no / no | File spec/vectors/vectors.json#10 · Preview none |
| Chunk | 0x70 | chunk p | list of REF entries (§28.3) | no / no / partial / no | Y / no / Y / no | Y / no / Y / no | File spec/vectors/vectors.json#20 · Draw Reply · Preview warnings / transport+warnings / transport+warnings |
| Extension | 0x40 | ext 64 dimensions | XOP id + bytes (§13.1) | Y / no / Y / partial | Y / partial / Y / no | Y / partial / Y / no | File spec/vectors/vectors.json#13 · Draw dim · Help dim · Drag dim · Preview picture+pixels |
| Extension | 0x41 | ext 65 equipment | x id + payload (§29) | no / no / no / no | Y / no / partial / no | Y / no / partial / no | File spec/equipment/vectors.json#0.payload_hex · Draw dictionary equipment · Preview none / picture / picture |
| Extension | 0x42 | ext 66 lexicon | x id + payload (§30) | no / no / no / no | Y / no / partial / no | Y / no / partial / no | File spec/vectors/vectors.json#24 · Draw dictionary term · Preview none / picture / picture |
| Extension | 0x43 | ext 67 starter-pack reference | x id + payload (§31) | Y / partial / Y / no | Y / no / Y / no | Y / no / Y / no | File registered starter reference · Draw card reference · Edit card callsign · Preview picture+pixels |
| Extension | 0x44 | ext 68 forms | x id + payload (§32.6) | no / no / Y / no | no / no / Y / no | no / no / Y / no | File spec/vectors/vectors.json#25 · Preview picture+pixels |
| Capability | 0x1 | cap text | caps mask, required | partial / no / no / no | partial / no / no / no | partial / no / no / no | File isolated header mask 1 · Draw text · Preview none |
| Capability | 0x2 | cap template | caps mask, required | no / no / no / no | no / no / no / no | no / no / no / no | File isolated header mask 2 · Preview none |
| Capability | 0x4 | cap anim | caps mask, required | no / no / no / no | no / no / no / no | no / no / no / no | File isolated header mask 4 · Preview none |
| Capability | 0x8 | cap audio | caps mask, no | no / no / no / no | no / no / no / no | no / no / no / no | File isolated header mask 8 · Preview none |
| Capability | 0x10 | cap 3d | caps mask, required | no / no / no / no | no / no / no / no | no / no / no / no | File isolated header mask 16 · Preview none |
| Capability | 0x20 | cap records | caps mask, no | partial / no / no / no | partial / no / no / no | partial / no / no / no | File isolated header mask 32 · Draw chart · Preview none |
| Capability | 0x40 | cap geo | caps mask, required | partial / no / no / no | partial / no / no / no | partial / no / no / no | File isolated header mask 64 · Draw pin · Preview none |
| Capability | 0x80 | cap raster | caps mask, required | partial / no / no / no | partial / no / no / no | partial / no / no / no | File isolated header mask 128 · Draw image · Preview none |
| Capability | 0x100 | cap interactive | caps mask, no | no / no / no / no | no / no / no / no | no / no / no / no | File isolated header mask 256 · Preview none |
| Capability | 0x200 | cap pages | caps mask, required | no / no / no / no | no / no / no / no | no / no / no / no | File isolated header mask 512 · Preview none |
| Capability | 0x400 | cap crypto | caps mask, no | no / no / no / no | no / no / no / no | no / no / no / no | File isolated header mask 1024 · Preview none |
| Capability | 0x800 | cap ext | caps mask, required | no / no / no / no | no / no / no / no | no / no / no / no | File isolated header mask 2048 · Preview none |
| Capability | 0x1000 | cap schematic | caps mask, no | partial / no / no / no | no / no / no / no | no / no / no / no | File isolated header mask 4096 · Draw circuit · Preview none |
| Capability | 0x2000 | cap dimensions | caps mask, no (advisory: not set by default) | no / no / no / no | no / no / no / no | no / no / no / no | File isolated header mask 8192 · Preview none |
| Capability | 0x4000 | cap refs | caps mask, no (advisory: not set by default) | no / no / no / no | no / no / no / no | no / no / no / no | File isolated header mask 16384 · Preview none |
| Capability | 0x8000 | cap equipment | caps mask, no (advisory: not set by default) | no / no / partial / no | no / no / partial / no | no / no / partial / no | File isolated header mask 32768 · Preview picture+warnings+pixels |
| Capability | 0x10000 | cap lexicon | caps mask, no (advisory: not set by default) | no / no / partial / no | no / no / partial / no | no / no / partial / no | File isolated header mask 65536 · Preview picture+warnings+pixels |
| Capability | 0x20000 | cap starter-pack reference | caps mask, no (advisory: not set by default) | no / no / partial / no | no / no / partial / no | no / no / partial / no | File isolated header mask 131072 · Preview picture+warnings+pixels |
| Capability | 0x40000 | cap forms | caps mask, no (advisory: not set by default) | no / no / partial / no | no / no / partial / no | no / no / partial / no | File isolated header mask 262144 · Preview picture+warnings+pixels |
