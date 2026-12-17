; SCRIBE assembly (237 bytes)
.scribe {'version': 2, 'caps': 21, 'libset': 1, 'grammar': 2, 'form': 'file'}  ; caps: text anim 3d
.canvas 320 280 0
  COLOR 16, 5, 10, 48  ; #050a30
  COLOR 17, 40, 60, 134  ; #283c86
  LINGRAD 18, 0, 0, 0, 280, [(0, 17), (255, 18)]
  COLOR 19, 244, 248, 255  ; #f4f8ff
  COLOR 20, 107, 62, 29  ; #6b3e1d
  COLOR 21, 31, 107, 58  ; #1f6b3a
  COLOR 22, 38, 128, 74  ; #26804a
  COLOR 23, 47, 154, 88  ; #2f9a58
  COLOR 24, 255, 209, 102  ; #ffd166
.chunk D {'pass_': 0, 'cmode': 1}
FILL 19
STROKE 0
RECT (0, 0), 320, 280
FILL 20
ELLIPSE (160, 250), 150, 24
M3_LATHE 10, 10, 3, 21, [(0, 0), (7, 0), (7, 16), (0, 16)]
M3_LATHE 11, 12, 3, 22, [(0, 12), (46, 12), (0, 60)]
M3_LATHE 12, 12, 3, 23, [(0, 42), (36, 42), (0, 86)]
M3_LATHE 13, 12, 3, 24, [(0, 70), (25, 70), (0, 110)]
M3_PLACE 1, 10, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_PLACE 1, 11, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_PLACE 1, 12, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_PLACE 1, 13, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_CAMERA 51, 34, 380, 0
M3_LIGHT -114, 85, 89
PUSH
OBJ 1, (160, 230)
M3_DRAW 1, (160, 230), 24, 3
OBJ_END
POP
WIDTH 4
TSIZE 12
TALIGN 1
TCOLOR 25
TEXT (160, 24), 'K2XYZ  tree'
.chunk A {}
TRACK 1, 7, 128, [(0, 0), (300, 1024)]
TIMELINE 300, 8, 1
