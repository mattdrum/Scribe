; SCRIBE assembly (597 bytes)
.scribe {'version': 1, 'caps': 8209, 'libset': 1, 'form': 'file'}  ; caps: text 3d dimensions
.chunk H {'w': 860, 'h': 640, 'bg': 17}
COLOR 16, 251, 251, 247  ; #fbfbf7
COLOR 17, 27, 27, 27  ; #1b1b1b
COLOR 18, 85, 85, 85  ; #555555
.chunk D {'pass_': 0}
M3_LATHE 2, 8, 3, 18, [(3, -517), (3, 517)]
M3_LATHE 4, 8, 3, 18, [(3, -442), (3, 442)]
M3_LATHE 3, 8, 3, 18, [(3, -244), (3, 244)]
M3_EXTRUDE 1, 650, 0, 18, [(-10, -10), (10, -10), (10, 10), (-10, 10)]
M3_EXTRUDE 5, 12, 0, 18, [(-8, -5), (8, -5), (8, 5), (-8, 5)]
M3_LATHE 6, 10, 3, 18, [(16, -170), (16, -10)]
M3_EXTRUDE 7, 16, 0, 18, [(-18, -8), (18, -8), (18, 8), (-18, 8)]
M3_PLACE 10, 1, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_PLACE 10, 6, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_PLACE 10, 2, 0, 23, -300, 0, 0, 256, 256, 0, 0
M3_PLACE 10, 3, -250, 23, 50, 0, 0, 256, 256, 0, 0
M3_PLACE 10, 3, 250, 23, 50, 0, 0, 256, 256, 0, 0
M3_PLACE 10, 4, 0, 23, 300, 0, 0, 256, 256, 0, 0
M3_PLACE 10, 5, 0, 15, -300, 0, 0, 0, 256, 0, 0
M3_PLACE 10, 5, 0, 15, 300, 0, 0, 0, 256, 0, 0
M3_PLACE 10, 7, 0, 23, 50, 0, 0, 0, 256, 0, 0
M3_CAMERA 256, 256, 0, 0
M3_LIGHT -85, 114, 128
PUSH
OBJ 1, (450, 308)
M3_DRAW 10, (450, 308), 7, 2
STROKE 18
TCOLOR 18
XOP 64, hex'200030e8ec08b189082ed704941000008b010401b1e50f00bc05b80f0000ac020401b1cf0e00f403e80d00008c01040162fd0e00af090863bc05f403119e0800310000940ad60813e0060031030015f30600f303507b146665656420353020cea916232e5cb20fd27af6a6e319b86397c8733a800a0a0801e8ec08026404be0106f40307d80408001100920a444b375a42'  ; dims: SETUP; LIN (-517, 23, -300)->(517, 23, -300) off ('z', -70); LIN (-494, 23, 50)->(494, 23, 50) off ('z', 150); LIN (-442, 23, 300)->(442, 23, 300) off ('z', 70); CHAIN z x2 +overall; LIN (10, 23, -325)->(10, 23, 325) off ('x', 555); DIA r=3; NOTE; PARAM 8 rows
OBJ_END
POP
STROKE 18
WIDTH 3
RECT (4, 4), 852, 632
FILL 2
WIDTH 2
RECT (568, 574), 284, 58
WIDTH 1
MOVE (568, 596)
LINE (852, 596)
WIDTH 2
TSIZE 9
TCOLOR 18
TEXT (574, 589), '3-ELEMENT 2 m YAGI, 50 Ω'
TSIZE 7
TEXT (574, 609), 'DK7ZB design, 6 mm elements, plan view, mm'
TEXT (574, 620), 'K4MBD  elements insulated above the boom'
TSIZE 6
TALIGN 2
TCOLOR 19
TEXT (846, 629), 'SCRIBE dimension annotations'
