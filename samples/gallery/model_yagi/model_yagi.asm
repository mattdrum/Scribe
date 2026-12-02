; SCRIBE assembly (177 bytes)
.scribe {'version': 1, 'caps': 21, 'libset': 1, 'form': 'file'}  ; caps: text anim 3d
.chunk H {'w': 360, 'h': 260, 'bg': 17}
COLOR 16, 15, 23, 42  ; #0f172a
COLOR 17, 226, 232, 240  ; #e2e8f0
COLOR 18, 248, 250, 252  ; #f8fafc
.chunk D {'pass_': 0}
M3_WIRE 1, 18, 3, [[(-40, 0, 0), (40, 0, 0)], [(-24, 0, -28), (24, 0, -28)], [(-22, 0, -10), (22, 0, -10)], [(-20, 0, 6), (20, 0, 6)], [(-19, 0, 20), (19, 0, 20)], [(-17, 0, 34), (17, 0, 34)]]
M3_PLACE 2, 1, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_CAMERA 80, 51, 180, 0
M3_LIGHT -57, 114, 102
PUSH
OBJ 1, (180, 140)
M3_DRAW 2, (180, 150), 38, 1
OBJ_END
POP
TSIZE 12
TCOLOR 19
TEXT (12, 20), '5-element yagi'
.chunk A {}
TRACK 1, 7, 128, [(0, -85), (400, 939)]
TIMELINE 400, 8, 1
