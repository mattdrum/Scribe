; SCRIBE assembly (250 bytes)
.scribe {'version': 2, 'caps': 97, 'libset': 1, 'grammar': 2, 'form': 'file'}  ; caps: text records geo
.canvas 640 460 17
  COLOR 16, 255, 253, 248  ; #fffdf8
  COLOR 17, 29, 53, 87  ; #1d3557
  COLOR 18, 255, 210, 63  ; #ffd23f
  COLOR 19, 26, 26, 26  ; #1a1a1a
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
TEXT (10, 20), 'ARES served agencies'
WIDTH 2
TSIZE 9
TALIGN 2
TCOLOR 19
TEXT (632, 20), 'FN42'
TALIGN 0
TCOLOR 20
MAPVIEW (16, 44), 608, 360, 3636000, -8290000, 3610000, -8245000, 1, 17
MOPT 1, 0, 1
MWPT 0, 1, 16
MLEGEND 0, [(3, 25, 'EOC'), (3, 16, 'Hospital'), (3, 22, 'Shelter'), (3, 18, 'Fire')]
MSCALE 0, 0
MNORTH 3, 26
MGRID 1, 2, 5
.chunk r {}
WPT 1, 3620000, -8272000, None, None, 25, 'EOC', ''
WPT 2, 3630000, -8255000, None, None, 16, 'hospital', ''
WPT 3, 3616000, -8255000, None, None, 22, 'shelter', ''
WPT 4, 3625000, -8280000, None, None, 18, 'fire', ''
