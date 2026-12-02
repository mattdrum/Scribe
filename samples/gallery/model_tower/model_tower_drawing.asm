; SCRIBE assembly (814 bytes)
.scribe {'version': 1, 'caps': 8209, 'libset': 1, 'form': 'file'}  ; caps: text 3d dimensions
.chunk H {'w': 760, 'h': 640, 'bg': 17}
COLOR 16, 251, 251, 247  ; #fbfbf7
COLOR 17, 27, 27, 27  ; #1b1b1b
COLOR 18, 85, 85, 85  ; #555555
.chunk D {'pass_': 0}
M3_LATHE 10, 8, 3, 18, [(10, 0), (10, 1920)]
M3_LATHE 11, 8, 3, 18, [(10, 0), (10, 1920)]
M3_LATHE 12, 8, 3, 18, [(10, 0), (10, 1920)]
M3_WIRE 20, 18, 2, [[(-90, 0, 52), (90, 320, 52), (-90, 640, 52), (90, 960, 52), (-90, 1280, 52), (90, 1600, 52), (-90, 1920, 52)], [(90, 0, 52), (0, 320, -104), (90, 640, 52), (0, 960, -104), (90, 1280, 52), (0, 1600, -104), (90, 1920, 52)], [(0, 0, -104), (-90, 320, 52), (0, 640, -104), (-90, 960, 52), (0, 1280, -104), (-90, 1600, 52), (0, 1920, -104)]]
M3_PLACE 30, 10, -90, 0, 52, 0, 0, 0, 256, 0, 0
M3_PLACE 30, 11, 90, 0, 52, 0, 0, 0, 256, 0, 0
M3_PLACE 30, 12, 0, 0, -104, 0, 0, 0, 256, 0, 0
M3_PLACE 30, 20, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_REPEAT 31, 30, 4, 0, 1920, 0, 0, 0, 0, 0
M3_LATHE 40, 10, 3, 18, [(18, 7680), (18, 7968)]
M3_PLACE 31, 40, 0, 0, 0, 0, 0, 0, 256, 0, 0
M3_LATHE 50, 12, 3, 18, [(10, 0), (10, 192)]
M3_PLACE 60, 50, -90, 0, 52, 0, 0, 0, 256, 0, 0
M3_LATHE 51, 12, 3, 18, [(10, 0), (10, 192)]
M3_PLACE 60, 51, 90, 0, 52, 0, 0, 0, 256, 0, 0
M3_LATHE 52, 12, 3, 18, [(10, 0), (10, 192)]
M3_PLACE 60, 52, 0, 0, -104, 0, 0, 0, 256, 0, 0
M3_WIRE 53, 18, 4, [[(-90, 0, 52), (90, 96, 52), (-90, 192, 52)], [(90, 0, 52), (0, 96, -104), (90, 192, 52)], [(0, 0, -104), (-90, 96, 52), (0, 192, -104)]]
M3_PLACE 60, 53, 0, 0, 0, 0, 0, 0, 256, 0, 0
PUSH
OBJ 1, (530, 330)
M3_CAMERA 0, 0, 0, 0
M3_DRAW 31, (330, 590), 1, 2
STROKE 18
TCOLOR 18
XOP 64, hex'102730ea3052b301006810c706801e801e801e801e16195a104fad390c93eba9982a710a0a0618040cc309080300096aafbba02531e9310f49888c571776223aea9a5fe161380007504c8c1b2bf1cb56d0e2bd978afc6d6c40921d5a104fad390c93d01cdc843105d4'  ; dims: SETUP; CHAIN y x4 +overall; PARAM 6 rows
M3_CAMERA 0, 256, 0, 0
M3_DRAW 60, (530, 330), 14, 2
XOP 64, hex'101f32ea3031b301800368e80200008402330000000a200559bf01738c018b011931441af2ebc4266d21ea3380'  ; dims: SETUP; LIN (-90, 192, 52)->(90, 192, 52) off ('z', 130); DIA r=10; NOTE
OBJ_END
POP
TSIZE 8
TCOLOR 18
TEXT (320, 40), 'DETAIL: plan view of one 10 ft section, leg centres 11.25 in'
STROKE 18
WIDTH 3
RECT (4, 4), 752, 632
FILL 2
WIDTH 2
RECT (468, 574), 284, 58
WIDTH 1
MOVE (468, 596)
LINE (752, 596)
WIDTH 2
TSIZE 9
TEXT (474, 589), 'ROHN 25G TOWER, 40 ft'
TSIZE 7
TEXT (474, 609), 'front elevation + plan detail, ft and in'
TEXT (474, 620), 'K4MBD  dimensions from the ROHN 25G data sheet'
TSIZE 6
TALIGN 2
TCOLOR 19
TEXT (746, 629), 'SCRIBE dimension annotations'
