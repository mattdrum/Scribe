; SCRIBE assembly (282 bytes)
.scribe {'version': 2, 'caps': 97, 'libset': 1, 'grammar': 2, 'form': 'file'}  ; caps: text records geo
.canvas 640 400 17
  COLOR 16, 255, 253, 248  ; #fffdf8
  COLOR 17, 29, 53, 87  ; #1d3557
  COLOR 18, 255, 210, 63  ; #ffd23f
  COLOR 19, 26, 26, 26  ; #1a1a1a
  COLOR 20, 214, 40, 40  ; #d62828
.chunk D {'pass_': 0}
FILL 17
STROKE 18
RECT (0, 0), 640, 400
FILL 18
STROKE 0
RECT (0, 0), 640, 28
WIDTH 4
FONT 1
TSIZE 13
TCOLOR 2
TEXT (10, 20), 'ISS PASS  ground track from FN42'
WIDTH 2
TSIZE 9
TALIGN 2
TCOLOR 19
TEXT (632, 20), 'SGP4'
TALIGN 0
TCOLOR 20
MAPVIEW (16, 44), 608, 300, 7000000, -13000000, 1000000, -4000000, 0, 17
STROKE 21
WIDTH 3
GROUNDTRACK 25544, 29934918, 90, 60
MWPT 0, 1, 14
WIDTH 2
TSIZE 11
TEXT (16, 370), 'Track is computed at the receiver from the TLE record. The line is one 90-minute arc.'
.chunk r {}
ORBIT 25544, 26, 33551782528, 516416, 2474627, 6703, 1305360, 3250288, 1550377579, 48761, 16717, 0, 0, 30270, -3, 999, '98067A', 'ISS (ZARYA)'
WPT 1, 4206250, -7195830, None, None, 26, 'K2XYZ', ''
