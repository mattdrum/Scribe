# SCRIBE

**Symbolic Compact Radio Instruction-Based Exchange**, draft 1.0.

Like stage 0 for the Starship: most of the complexity is on the ground. The receiver already holds the fonts, the symbols, the dictionary, the renderer and the synthesizer. The payload is the instructions.

A receiver that lacks a library, a dictionary, a map layer or a newer grammar still draws what it can, says what it could not, and suggests an upgrade.

- [[Getting-Started]]
- [[File-Format]]
- [[Opcodes]]
- [[Records]]
- [[Maps]]
- [[Schematics]]
- [[Audio]]
- [[Animation]]
- [[3D]]
- [[Libraries]]
- [[Equipment-Dictionary]]
- [[Lexicon]]
- [[Starter-Pack]]
- [[Transport]]
- [[References-and-Threads]]
- [[QUILL-HF]]
- [[QUILL-V]]
- [[FM-Bulletin]]
- [[Information-Requests]]
- [[Mismatch-Policy]]
- [[Security]]
- [[Registry]]
- [[Samples-Gallery]]
- [[FAQ]]
- [[Glossary]]

The normative text is the SCRIBE 1.0 draft in the code repository (`spec/`). These pages are that text, split up. QUILL is a design and feasibility study, not an on-air mode.

![SCRIBE hero: a QSL card with a schematic, an imagery-and-contour map, splines, a chart and a table](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/hero/hero.png)

*This image is **1,011 bytes** of SCRIBE ([`hero.sbrd`](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/hero/hero.sbrd), 1,003 bytes on the air). PNG render at 1600×960: 1,153 KB, **1,141× smaller**. A schematic, a contour map, splines, text, symbols, a chart and a table, all drawn by the receiver.*

*The aerial imagery under the map and the contour lines come from the receiver's own basemap and elevation data, not from those bytes (imagery: USDA, USGS The National Map, public domain; contours: SRTM, public domain). A receiver without them still draws every vector and says so. See Imagery credits below.*

<details><summary>The actual 1,011 bytes (hex dump of <code>hero.sbrd</code>)</summary>

```text
0000  89 53 43 52 42 0d 0a 1a 01 e1 20 01 48 93 01 a0  .SCRB..... .H...
0010  06 e0 03 00 20 10 07 1a 4a 20 11 3b 2a 7a 20 12  .... ...J .;*z .
0020  7a 2f 7f 22 13 00 00 c0 0c c0 07 03 00 11 8c 12  z/."............
0030  ff 13 21 14 ff ff ff 44 21 15 ff ff ff 00 23 16  ..!....D!.....#.
0040  f8 0a 78 84 02 02 00 15 ff 16 20 17 ff d2 3f 20  ..x....... ...? 
0050  18 ff 6b 35 22 19 00 3c 00 c8 01 02 00 18 ff 19  ..k5"..<........
0060  20 1a 3e c1 d3 21 1b 3e c1 d3 88 21 1c ff d2 3f   .>..!.>...!...?
0070  66 21 1d 00 00 00 66 21 1e ff ff ff ee 20 1f ff  f!....f!..... ..
0080  3b 30 20 20 ff fd f8 20 21 1a 1a 1a 20 22 1d 35  ;0  ... !... ".5
0090  57 20 23 d6 28 28 21 24 1d 35 57 cc 21 25 ff ff  W #.((!$.5W.!%..
00a0  ff aa 0c c5 44 f3 04 00 10 14 11 00 34 00 00 a0  ....D.......4...
00b0  06 e0 03 10 17 36 f8 0a 78 84 02 10 00 11 1b 12  .....6..x.......
00c0  06 40 f7 0a 50 4b 0c dc 01 2b f0 01 50 84 02 3f  .@..PK...+..P..?
00d0  98 02 3c ac 02 43 ac 02 30 50 02 11 1c 12 04 40  ..<..C..0P.....@
00e0  bf 0c 10 4b 0c dc 01 2f f0 01 48 84 02 45 98 02  ...K.../..H..E..
00f0  42 ac 02 43 ac 02 30 50 02 11 1d 40 bf 0c 13 4b  B..C..0P...@...K
0100  0c dc 01 33 f0 01 40 84 02 4b 98 02 48 ac 02 43  ...3..@..K..H..C
0110  ac 02 30 50 02 79 8c 01 5f 5f 16 79 80 01 24 74  ..0P.y..__.y..$t
0120  0b 12 10 13 01 14 30 16 1e 60 d7 0b 3f 0a 4b 34  ......0..`..?.K4
0130  4d 42 44 12 0c 16 1a 60 05 05 0a 4b 34 4d 42 44  MBD....`...K4MBD
0140  12 04 14 0e 16 02 60 da 03 49 0b 5c 43 8e 55 40  ......`..I.\C.U@
0150  60 00 2c 33 50 4e ef a0 b9 7d 12 26 ec 2c 5c ad  `.,3PN...}.&.,\.
0160  14 0c 34 9c 9e 25 b7 2c b1 89 4a c4 80 12 02 14  ..4..%.,..J.....
0170  0b 16 18 60 00 28 37 43 74 c9 54 a3 36 d1 d6 72  ...`.(7Ct.T.6..r
0180  55 2b ad 64 9c d1 8b 65 30 78 ac ca 0c 12 f7 e4  U+.d...e0x......
0190  86 48 10 1f 11 00 35 e5 03 4a 8e 03 b2 02 06 70  .H....5..J.....p
01a0  66 06 06 88 03 ac 02 d8 9d ba 03 af e7 f1 07 96  f...............
01b0  dd b9 03 ef fe f0 07 01 01 b0 03 00 00 01 bf 04  ................
01c0  05 00 c8 01 10 00 11 20 12 06 14 08 16 02 b2 02  ....... ........
01d0  01 05 11 18 12 02 18 02 05 04 b5 0c c4 e5 b9 03  ................
01e0  df c2 f1 07 14 02 00 01 14 09 18 00 b1 03 00 01  ................
01f0  0e b9 02 00 00 ba 02 03 1a 71 10 21 11 00 35 b0  .........q.!..5.
0200  06 00 e8 02 7a 06 10 00 11 22 16 22 6a 59 dc 06  ....z...."."jY..
0210  94 02 06 86 39 11 09 09 00 08 08 01 08 14 00 45  ....9..........E
0220  03 09 14 08 8a 0b 14 09 10 00 c3 b6 01 08 00 0f  ................
0230  0c 08 00 10 00 04 10 14 13 1c 90 01 00 18 00 08  ................
0240  00 00 0c 08 00 02 08 10 0c 07 06 02 0c 06 03 10  ................
0250  06 05 0c 00 01 1b 10 00 01 10 00 00 02 1c 0f 08  ................
0260  01 00 02 00 04 08 06 16 23 60 14 20 13 3c f7 09  ........#`. .<..
0270  cb bf 6e 06 36 0c 10 21 11 00 35 13 e8 01 e8 02  ..n.6..!..5.....
0280  5c 06 11 24 14 07 16 22 65 44 28 b6 02 2e 01 10  \..$..."eD(.....
0290  10 25 11 02 14 08 16 02 62 43 a4 01 01 06 02 16  .%......bC......
02a0  44 5a 28 3a 2c 24 10 54 4f 20 52 41 44 49 4f 08  DZ(:,$.TO RADIO.
02b0  44 41 54 45 06 55 54 43 06 4d 48 7a 08 4d 4f 44  DATE.UTC.MHz.MOD
02c0  45 06 52 53 54 08 57 31 41 57 14 32 30 32 36 2d  E.RST.W1AW.2026-
02d0  31 32 2d 30 32 08 31 34 33 32 0c 31 34 2e 30 37  12-02.1432.14.07
02e0  34 06 46 54 38 06 2d 30 36 12 04 13 09 14 12 15  4.FT8.-06.......
02f0  01 16 18 60 2f d4 01 21 61 71 64 a0 86 d2 3d e9  ...`/..!aqd...=.
0300  2f e1 c6 ec 5f 8c 03 a0 12 02 14 08 15 02 16 26  /..._..........&
0310  60 8c 06 1c 0b 5c 43 8e 55 40 59 76 72 d2 01 ab  `....\C.U@Yvr...
0320  10 01 00 c4 e5 b9 03 df c2 f1 07 06 08 45 4d 38  .............EM8
0330  36 ab 10 02 00 f0 94 ba 03 df a9 f1 07 01 09 d2  6...............
0340  fd dd 60 ab 0f 03 00 b8 fd b9 03 ff 96 f1 07 15  ..`.............
0350  07 83 fe 74 ac 0b 01 08 68 69 6b 65 00 03 03 05  ...t....hike....
0360  07 a7 01 07 01 21 2c 04 d2 f7 71 f9 5b 66 aa 1f  .....!,...q.[f..
0370  3f 1a a9 1e 0c 5a 03 0b 66 bb f3 53 90 05 05 4f  ?....Z..f..S...O
0380  40 06 00 08 04 0a 00 0d 05 4f 40 01 06 4d 55 46  @........O@..MUF
0390  18 12 01 00 04 08 08 06 02 05 05 05 03 a0 07 01  ................
03a0  2b 5c 43 8e 33 63 0e 25 65 b0 34 73 d0 18 1a 89  +\C.3c.%e.4s....
03b0  1c 80 ed 72 0c e0 03 0a 4b 34 4d 42 44 04 c0 fd  ...r....K4MBD...
03c0  85 1c 09 06 43 43 30 0b 04 65 6e 0d 11 d6 36 eb  ....CC0..en...6.
03d0  46 3d 8b 3a 80 07 35 5d 6e b8 9e 4a 34 f3 5c 84  F=.:..5]n..J4.\.
03e0  46 f8 10 c1 03 64 39 69 7b df 27 5a 70 83 9e 94  F....d9i{.'Zp...
03f0  85 2c ec                                         .,.
```

[Disassembly](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/hero/hero.asm) of the same bytes.

</details>

## Imagery credits

The aerial imagery under the hero map and in the gallery maps comes from the receiver's own basemap, not from the SCRIBE bytes
(USDA, USGS The National Map, public domain). Full credits are on the [[Maps]] page.
