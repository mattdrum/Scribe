; SCRIBE assembly (279 bytes)
.scribe {'version': 1, 'caps': 97, 'libset': 1, 'form': 'file'}  ; caps: text records geo
.chunk H {'w': 640, 'h': 460, 'bg': 17}
COLOR 16, 255, 253, 248  ; #fffdf8
COLOR 17, 29, 53, 87  ; #1d3557
COLOR 18, 255, 210, 63  ; #ffd23f
COLOR 19, 26, 26, 26  ; #1a1a1a
COLOR 20, 214, 40, 40  ; #d62828
.chunk D {'pass_': 0}
FILL 17
STROKE 18
RECT (0, 0), 640, 460
FILL 18
STROKE 0
RECT (0, 0), 640, 28
WIDTH 4
FONT 1
TSIZE 13
TCOLOR 2
TEXT (10, 20), 'Rover route'
WIDTH 2
TSIZE 9
TALIGN 2
TCOLOR 19
TEXT (632, 20), 'FN42'
TALIGN 0
TCOLOR 20
MAPVIEW (16, 44), 608, 360, 4271250, -7375830, 4191250, -7175830, 1, 17
MOPT 1, 0, 1
FILL 0
STROKE 21
WIDTH 4
MROUTE 1, 45
MWPT 0, 1, 12
MSCALE 0, 0
MNORTH 3, 26
MGRID 1, 2, 5
.chunk r {}
WPT 1, 4205250, -7195830, None, None, 1, 'start', ''
WPT 2, 4216250, -7225830, None, None, 10, 'stop2', ''
WPT 3, 4241250, -7265830, None, None, 10, 'stop3', ''
WPT 4, 4256250, -7315830, None, None, 10, 'stop4', ''
WPT 5, 4226250, -7345830, None, None, 10, 'finish', ''
ROUTE 1, 'rover', 0, [('w', 1), ('w', 2), ('w', 3), ('w', 4), ('w', 5)]
