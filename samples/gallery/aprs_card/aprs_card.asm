; SCRIBE assembly (276 bytes)
.scribe {'version': 2, 'grammar': 2, 'caps': 33, 'libset': 1, 'form': 'file'}  ; caps: text records
.canvas 520 280 17
  COLOR 16, 255, 253, 248  ; #fffdf8
  COLOR 17, 29, 53, 87  ; #1d3557
  COLOR 18, 255, 210, 63  ; #ffd23f
  COLOR 19, 26, 26, 26  ; #1a1a1a
.chunk D {'pass_': 0}
FILL 17
STROKE 18
RECT (0, 0), 520, 280
FILL 18
STROKE 0
RECT (0, 0), 520, 28
WIDTH 4
FONT 1
TSIZE 13
TCOLOR 2
TEXT (10, 20), 'APRS POSITION'
WIDTH 2
TSIZE 9
TALIGN 2
TCOLOR 19
TEXT (512, 20), 'K2XYZ'
TALIGN 0
TCOLOR 20
WIDTH 6
TSIZE 36
TCOLOR 18
TEXT (24, 70), 'K2XYZ'
WIDTH 2
TSIZE 16
TEXT (24, 110), 'Michael    Newington, CT'
WIDTH 4
TEXT (24, 150), '36.1917 N    82.7000 W'
WIDTH 2
TSIZE 14
TEXT (24, 180), 'Grid FN42ab     symbol /_'
TSIZE 13
TEXT (24, 214), 'Course 45 deg   0 mph   comment: at the shack'
USE 131, (440, 150), 22
.chunk r {}
APRS 4206250, -7195830, 47, 45, [('COURSE', 45), ('SPEED', 0), ('ALT', 450), ('COMMENT', 'at the shack'), ('SRC', 'K2XYZ'), ('DST', 'APRS'), ('PATH', 'WIDE2-1')]
GRID 5956993, 6
