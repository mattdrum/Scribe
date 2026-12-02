; SCRIBE assembly (253 bytes)
.scribe {'version': 1, 'caps': 21, 'libset': 1, 'form': 'file'}  ; caps: text anim 3d
.chunk H {'w': 320, 'h': 280, 'bg': 0}
COLOR 16, 142, 202, 230  ; #8ecae6
COLOR 17, 224, 242, 254  ; #e0f2fe
LINGRAD 18, 0, 0, 0, 280, [(0, 17), (255, 18)]
COLOR 19, 155, 194, 122  ; #9bc27a
COLOR 20, 108, 117, 125  ; #6c757d
COLOR 21, 73, 80, 87  ; #495057
COLOR 22, 29, 53, 87  ; #1d3557
.chunk D {'pass_': 0}
FILL 19
STROKE 0
RECT (0, 0), 320, 280
FILL 20
RECT (0, 248), 320, 32
M3_WIRE 40, 21, 2, [[(9, 0, 0), (9, 20, 0)], [(-4, 0, 8), (-4, 20, 8)], [(-5, 0, -8), (-5, 20, -8)], [(9, 0, 0), (-4, 10, 8), (9, 20, 0)], [(-4, 0, 8), (-5, 10, -8), (-4, 20, 8)], [(-5, 0, -8), (9, 10, 0), (-5, 20, -8)]]
M3_REPEAT 1, 40, 6, 0, 20, 0, 0, 0, 0, 0
M3_LATHE 42, 6, 3, 22, [(2, 118), (2, 150)]
M3_PLACE 1, 42, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_CAMERA 57, 46, 420, 0
M3_LIGHT -85, 114, 89
PUSH
OBJ 1, (160, 230)
M3_DRAW 1, (160, 240), 18, 3
OBJ_END
POP
TSIZE 11
TCOLOR 23
TEXT (12, 18), 'K4MBD  tower'
.chunk A {}
TRACK 1, 7, 128, [(0, 0), (400, 1024)]
TIMELINE 400, 8, 1
