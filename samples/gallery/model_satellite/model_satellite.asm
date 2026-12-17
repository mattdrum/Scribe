; SCRIBE assembly (195 bytes)
.scribe {'version': 2, 'caps': 21, 'libset': 1, 'grammar': 2, 'form': 'file'}  ; caps: text anim 3d
.canvas 320 280 0
  COLOR 16, 2, 6, 23  ; #020617
  COLOR 17, 30, 41, 59  ; #1e293b
  LINGRAD 18, 0, 0, 0, 280, [(0, 17), (255, 18)]
  COLOR 19, 203, 213, 225  ; #cbd5e1
  COLOR 20, 29, 78, 137  ; #1d4e89
  COLOR 21, 226, 232, 240  ; #e2e8f0
.chunk D {'pass_': 0}
FILL 19
STROKE 0
RECT (0, 0), 320, 280
M3_LATHE 1, 12, 3, 20, [(0, -10), (7, -8), (8, 0), (7, 8), (0, 10)]
M3_EXTRUDE 2, 1, 0, 21, [(-18, -4), (18, -4), (18, 4), (-18, 4)]
M3_PLACE 3, 1, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_PLACE 3, 2, 0, 0, 0, 0, 0, 256, 256, 0, 0
M3_CAMERA 85, 46, 80, 0
M3_LIGHT -142, 85, 64
PUSH
OBJ 1, (160, 150)
M3_DRAW 3, (160, 160), 51, 3
OBJ_END
POP
TSIZE 12
TALIGN 1
TCOLOR 22
TEXT (160, 28), 'satellite body'
.chunk A {}
TRACK 1, 7, 128, [(0, 0), (400, 1024)]
TRACK 1, 6, 0, [(0, -43), (400, -43)]
TIMELINE 400, 8, 1
