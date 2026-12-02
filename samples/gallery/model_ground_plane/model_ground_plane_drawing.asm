; SCRIBE assembly (539 bytes)
.scribe {'version': 1, 'caps': 8209, 'libset': 1, 'form': 'file'}  ; caps: text 3d dimensions
.chunk H {'w': 640, 'h': 480, 'bg': 17}
COLOR 16, 251, 251, 247  ; #fbfbf7
COLOR 17, 27, 27, 27  ; #1b1b1b
COLOR 18, 85, 85, 85  ; #555555
.chunk D {'pass_': 0}
M3_LATHE 1, 8, 3, 18, [(2, 0), (2, 478)]
M3_WIRE 10, 18, 5, [[(0, 0, 0), (355, -355, 0)]]
M3_WIRE 11, 18, 5, [[(0, 0, 0), (-355, -355, 0)]]
M3_WIRE 12, 18, 5, [[(0, 0, 0), (0, -355, 355)]]
M3_WIRE 13, 18, 5, [[(0, 0, 0), (0, -355, -355)]]
M3_LATHE 20, 10, 3, 18, [(14, -30), (14, 0)]
M3_LATHE 21, 10, 3, 18, [(16, -140), (16, -30)]
M3_PLACE 30, 1, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_PLACE 30, 10, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_PLACE 30, 11, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_PLACE 30, 12, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_PLACE 30, 13, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_PLACE 30, 20, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_PLACE 30, 21, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_CAMERA 0, 0, 0, 0
PUSH
OBJ 1, (320, 270)
M3_DRAW 30, (320, 270), 7, 2
STROKE 18
TCOLOR 18
XOP 64, hex'200030e8ec081100000000bc0700f0019100bb070000bc0700ef01030503c100bb0700c605c50500be01be010010143c3e202878312e30352904c505c6050096060000c605c5050096013300bc0700024016152be1c864ea3b4a3655c00a0a0901e8ec08034206860305800107900308000d011904921d3635c54e6365919ab284b6bf82c0'  ; dims: SETUP; LIN (0, 0, 0)->(0, 478, 0) off ('x', 120); LIN (0, 0, 0)->(0, 478, 0) off ('x', -120); LIN (0, 0, 0)->(355, -355, 0) off (95, 95, 0); ANG; DIA r=2; PARAM 9 rows
OBJ_END
POP
STROKE 18
WIDTH 3
RECT (4, 4), 632, 472
FILL 2
WIDTH 2
RECT (348, 414), 284, 58
WIDTH 1
MOVE (348, 436)
LINE (632, 436)
WIDTH 2
TSIZE 9
TCOLOR 18
TEXT (354, 429), '2 m GROUND-PLANE VERTICAL'
TSIZE 7
TEXT (354, 449), '145 MHz, 4 mm rods, 4 radials at 45°, mm'
TEXT (354, 460), 'K4MBD  front elevation'
TSIZE 6
TALIGN 2
TCOLOR 19
TEXT (626, 469), 'SCRIBE dimension annotations'
