# Appendix A. Opcode grammar

Extracted from `scribe.scribe.format.OPS` and `register_ops`. Semantics are in
the core specification. A field of `!` is a length-prefixed body (`u len`, then
`len` bytes) registered by maps or schematics. `PRIV_xx` is always a `bytes` value
(`u n`, then `n` bytes) so any decoder can skip it.

| Code | Name | Fields |
|---|---|---|
| `0x00` | `NOP` | `—` |
| `0x01` | `END` | `—` |
| `0x03` | `REQLIB` | `u u h4` |
| `0x04` | `LAYER` | `b b str` |
| `0x0E` | `XOP` | `u bytes` |
| `0x0F` | `XOPM` | `u bytes` |
| `0x10` | `FILL` | `u` |
| `0x11` | `STROKE` | `u` |
| `0x12` | `WIDTH` | `u` |
| `0x13` | `FONT` | `u` |
| `0x14` | `TSIZE` | `u` |
| `0x15` | `TALIGN` | `b` |
| `0x16` | `TCOLOR` | `u` |
| `0x17` | `CAPJOIN` | `b` |
| `0x18` | `DASH` | `ulist` |
| `0x19` | `SHIFT` | `u` |
| `0x1A` | `ALPHA` | `b` |
| `0x1B` | `MARKERS` | `b b u` |
| `0x1C` | `DASHOFF` | `u` |
| `0x20` | `COLOR` | `u b b b` |
| `0x21` | `COLORA` | `u b b b b` |
| `0x22` | `LINGRAD` | `u s s s s stops` |
| `0x23` | `RADGRAD` | `u s s u stops` |
| `0x24` | `HATCH` | `u b u u u u` |
| `0x25` | `PATTERN` | `u u u ops` |
| `0x30` | `MOVE` | `P` |
| `0x31` | `LINE` | `P` |
| `0x32` | `POLYLINE` | `L` |
| `0x33` | `POLYGON` | `L` |
| `0x34` | `RECT` | `P u u` |
| `0x35` | `RRECT` | `P u u u` |
| `0x36` | `CIRCLE` | `P u` |
| `0x37` | `ELLIPSE` | `P u u` |
| `0x38` | `ARC` | `P u s s` |
| `0x39` | `PIE` | `P u s s` |
| `0x3A` | `CLIP` | `b` |
| `0x3B` | `CLIPRECT` | `P u u` |
| `0x40` | `P_MOVE` | `P` |
| `0x41` | `P_LINE` | `P` |
| `0x42` | `P_LINES` | `L` |
| `0x43` | `P_CUBIC` | `C3` |
| `0x44` | `P_CUBICS` | `LC3` |
| `0x45` | `P_SCUBIC` | `S2` |
| `0x46` | `P_SCUBICS` | `LS2` |
| `0x47` | `P_QUAD` | `Q2` |
| `0x48` | `P_QUADS` | `LQ2` |
| `0x49` | `P_TQUAD` | `P` |
| `0x4A` | `P_TQUADS` | `L` |
| `0x4B` | `P_CATMULL` | `L` |
| `0x4C` | `P_CATMULL_CL` | `L` |
| `0x4D` | `P_BSPLINE` | `L` |
| `0x4E` | `P_BSPLINE_CL` | `L` |
| `0x4F` | `P_CLOSE` | `—` |
| `0x50` | `P_END` | `b` |
| `0x60` | `TEXT` | `P str` |
| `0x61` | `FIELD` | `P u` |
| `0x62` | `TABLE` | `P TBL` |
| `0x63` | `TEXTPATH` | `b s str` |
| `0x64` | `QR` | `P u b str` |
| `0x65` | `CHART` | `P u u u b` |
| `0x66` | `MAPVIEW` | `P u u s s s s b b` |
| `0x67` | `GEOPATH` | `b GL` |
| `0x68` | `GEOMARK` | `s s u str` |
| `0x69` | `GROUNDTRACK` | `u u u u` |
| `0x70` | `PUSH` | `—` |
| `0x71` | `POP` | `—` |
| `0x72` | `TRANSLATE` | `s s` |
| `0x73` | `SCALE` | `s s` |
| `0x74` | `ROTATE` | `s` |
| `0x75` | `MATRIX` | `s s s s s s` |
| `0x78` | `SYMDEF` | `u ops` |
| `0x79` | `USE` | `u P u` |
| `0x7A` | `REPEAT` | `u s s s ops` |
| `0x80` | `OBJ` | `u P` |
| `0x81` | `OBJ_END` | `—` |
| `0x82` | `TIMELINE` | `u b b` |
| `0x83` | `TRACK` | `u b b keys` |
| `0x90` | `TEMPO` | `u` |
| `0x91` | `TPQ` | `u` |
| `0x92` | `PROGRAM` | `b u` |
| `0x93` | `NOTES` | `b NOTES` |
| `0x94` | `CW` | `u u u b str` |
| `0x95` | `TONE` | `u u u b b` |
| `0x96` | `CHIRP` | `u u u u b` |
| `0x97` | `WAIT` | `u` |
| `0x98` | `START` | `u` |
| `0x99` | `START_KEY` | `u b u` |
| `0x9A` | `VOLUME` | `b` |
| `0x9B` | `PATDEF` | `u b NOTES` |
| `0x9C` | `PLAY` | `u u u u` |
| `0xA0` | `META` | `kv` |
| `0xA1` | `GEO` | `u s s kv` |
| `0xA2` | `GRID` | `u b` |
| `0xA3` | `APRS` | `s s b b kv` |
| `0xA4` | `VCARD` | `kv` |
| `0xA5` | `QSO` | `kv` |
| `0xA6` | `SCHED` | `u u rows` |
| `0xA7` | `DATASET` | `u kv SER` |
| `0xA8` | `ORBIT` | `u u u u u u u u u u s s s s s u str str` |
| `0xA9` | `HASH` | `b u bytes` |
| `0xAA` | `SIG` | `b str bytes bytes` |
| `0xC0` | `M3_LATHE` | `u u b u PL` |
| `0xC1` | `M3_EXTRUDE` | `u u b u PL` |
| `0xC2` | `M3_MESH` | `u u P3L FL` |
| `0xC3` | `M3_WIRE` | `u u u P3LL` |
| `0xC4` | `M3_PLACE` | `u u s s s s s s u u u` |
| `0xC5` | `M3_REPEAT` | `u u u s s s s s s u` |
| `0xC6` | `M3_CAMERA` | `s s u b` |
| `0xC7` | `M3_LIGHT` | `s s b` |
| `0xC8` | `M3_DRAW` | `u P u b` |
| `0xD0` | `LINK` | `P u u b str` |
| `0xD1` | `IMAGE` | `P u u b bytes` |
| `0xF0` | `PRIV_F0` | `bytes` |
| `0xF1` | `PRIV_F1` | `bytes` |
| `0xF2` | `PRIV_F2` | `bytes` |
| `0xF3` | `PRIV_F3` | `bytes` |
| `0xF4` | `PRIV_F4` | `bytes` |
| `0xF5` | `PRIV_F5` | `bytes` |
| `0xF6` | `PRIV_F6` | `bytes` |
| `0xF7` | `PRIV_F7` | `bytes` |
| `0xF8` | `PRIV_F8` | `bytes` |
| `0xF9` | `PRIV_F9` | `bytes` |
| `0xFA` | `PRIV_FA` | `bytes` |
| `0xFB` | `PRIV_FB` | `bytes` |
| `0xFC` | `PRIV_FC` | `bytes` |
| `0xFD` | `PRIV_FD` | `bytes` |
| `0xFE` | `PRIV_FE` | `bytes` |
| `0xFF` | `PRIV_FF` | `bytes` |
| `0xAB` | `WPT` | `!` |
| `0xAC` | `ROUTE` | `!` |
| `0xAD` | `GTRACK` | `!` |
| `0xAE` | `AREA` | `!` |
| `0xB0` | `MOPT` | `!` |
| `0xB1` | `MWPT` | `!` |
| `0xB2` | `MROUTE` | `!` |
| `0xB3` | `MTRACK` | `!` |
| `0xB4` | `MAREA` | `!` |
| `0xB5` | `MRINGS` | `!` |
| `0xB6` | `MLINE` | `!` |
| `0xB7` | `MRAY` | `!` |
| `0xB8` | `MGRID` | `!` |
| `0xB9` | `MSCALE` | `!` |
| `0xBA` | `MNORTH` | `!` |
| `0xBB` | `MLEGEND` | `!` |
| `0xBC` | `MCOORD` | `!` |
| `0xBE` | `MDECL` | `!` |
| `0xBF` | `MLAYER` | `!` |
| `0xBD` | `MTEXT` | `!` |
| `0x6A` | `SCHEM` | `!` |
| `0x6B` | `CHARTX` | `!` |
| `0x6C` | `PRIM` | `!` |
| `0x1E` | `TFX` | `!` |
| `0x26` | `TEXTURE` | `!` |
| `0x6D` | `MATH` | `!` |
| `0x6E` | `DIAGRAM` | `!` |
| `0x6F` | `ALT` | `!` |

156 opcodes, including the 16 private codes `0xF0`–`0xFF`.
