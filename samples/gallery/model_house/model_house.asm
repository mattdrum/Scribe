; SCRIBE assembly (195 bytes)
.scribe {'version': 2, 'caps': 21, 'libset': 1, 'grammar': 2, 'form': 'file'}  ; caps: text anim 3d
.canvas 320 260 0
  COLOR 16, 186, 230, 253  ; #bae6fd
  COLOR 17, 240, 249, 255  ; #f0f9ff
  LINGRAD 18, 0, 0, 0, 260, [(0, 17), (255, 18)]
  COLOR 19, 134, 239, 172  ; #86efac
  COLOR 20, 245, 230, 200  ; #f5e6c8
  COLOR 21, 159, 18, 57  ; #9f1239
  COLOR 22, 29, 53, 87  ; #1d3557
.chunk D {'pass_': 0}
FILL 19
STROKE 0
RECT (0, 0), 320, 260
FILL 20
RECT (0, 220), 320, 40
M3_EXTRUDE 1, 28, 0, 21, [(-22, 0), (22, 0), (22, 18), (-22, 18)]
M3_EXTRUDE 2, 32, 0, 22, [(-26, 16), (0, 30), (26, 16)]
M3_PLACE 3, 1, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_PLACE 3, 2, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_CAMERA 68, 40, 120, 0
M3_LIGHT -85, 114, 102
PUSH
OBJ 1, (160, 190)
M3_DRAW 3, (160, 190), 48, 3
OBJ_END
POP
TSIZE 12
TCOLOR 23
TEXT (12, 18), 'K2XYZ  shack'
.chunk A {}
TRACK 1, 7, 128, [(0, -57), (400, 967)]
TIMELINE 400, 8, 1
