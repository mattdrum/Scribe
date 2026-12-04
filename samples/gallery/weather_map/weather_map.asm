; SCRIBE assembly (351 bytes)
.scribe {'version': 1, 'caps': 97, 'libset': 1, 'form': 'file'}  ; caps: text records geo
.chunk H {'w': 640, 'h': 420, 'bg': 17}
COLOR 16, 255, 253, 248  ; #fffdf8
COLOR 17, 29, 53, 87  ; #1d3557
COLOR 18, 255, 210, 63  ; #ffd23f
COLOR 19, 26, 26, 26  ; #1a1a1a
COLOR 20, 29, 78, 137  ; #1d4e89
.chunk D {'pass_': 0}
FILL 17
STROKE 18
RECT (0, 0), 640, 420
FILL 18
STROKE 0
RECT (0, 0), 640, 28
WIDTH 4
FONT 1
TSIZE 13
TCOLOR 2
TEXT (10, 20), 'SE US SURFACE  2026-12-02 18Z'
WIDTH 2
TSIZE 9
TALIGN 2
TCOLOR 19
TEXT (632, 20), 'sketch'
TALIGN 0
TCOLOR 20
PUSH
MAPVIEW (16, 44), 440, 340, 4200000, -9200000, 2800000, -7500000, 1, 17
MOPT 0, 1, 0
STROKE 21
WIDTH 5
GEOPATH 0, (2, [(4050000, -8800000), (3820000, -8650000), (3600000, -8400000), (3420000, -8150000), (3250000, -7950000)])
MTEXT 3720000, -8520000, 0, 'COLD FRONT'
MWPT 0, 1, 16
MSCALE 0, 0
MNORTH 3, 28
POP
WIDTH 2
TSIZE 12
TCOLOR 18
TEXT (470, 70), 'Illustration only.'
TSIZE 9
TEXT (470, 96), 'Front and the EM86'
TEXT (470, 112), 'marker are authored'
TEXT (470, 128), 'points, not a model.'
.chunk r {}
WPT 1, 3619000, -8270000, None, None, 31, 'EM86', ''
APRS 3619000, -8265000, 47, 95, [('TEMP', 46), ('WIND_DIR', 310), ('WIND', 12), ('GUST', 20), ('BARO', 10092), ('HUM', 78), ('COMMENT', 'Riverbend'), ('SRC', 'K4XYZ')]
