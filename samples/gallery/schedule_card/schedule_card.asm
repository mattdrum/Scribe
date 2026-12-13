; SCRIBE assembly (287 bytes)
.scribe {'version': 2, 'caps': 33, 'libset': 1, 'grammar': 2, 'form': 'file'}  ; caps: text records
.canvas 640 280 17
  COLOR 16, 255, 253, 248  ; #fffdf8
  COLOR 17, 29, 53, 87  ; #1d3557
  COLOR 18, 255, 210, 63  ; #ffd23f
  COLOR 19, 26, 26, 26  ; #1a1a1a
  COLOR 20, 244, 241, 234  ; #f4f1ea
.chunk D {'pass_': 0}
FILL 17
STROKE 18
RECT (0, 0), 640, 280
FILL 18
STROKE 0
RECT (0, 0), 640, 28
WIDTH 4
FONT 1
TSIZE 13
TCOLOR 2
TEXT (10, 20), 'STATION SCHEDULE'
WIDTH 2
TSIZE 9
TALIGN 2
TCOLOR 19
TEXT (632, 20), 'local'
TALIGN 0
TCOLOR 20
FILL 21
STROKE 18
TSIZE 13
TABLE (16, 48), (1, [80, 70, 100, 80, 250], 32, [['Start', 'Min', 'kHz', 'Mode', 'Net'], ['+0', '60', '3925', 'LSB', 'ARES'], ['+90', '30', '146520', 'FM', 'simplex'], ['+180', '45', '14074', 'FT8', 'casual']])
.chunk r {}
SCHED 1, 29937300, [[('START', 0), ('DUR', 60), ('FREQ', 3925000), ('MODE', 3), ('LABEL', 'ARES'), ('NET', 'Greene'), ('EVERY', 10080)], [('START', 90), ('DUR', 30), ('FREQ', 146520000), ('MODE', 5), ('LABEL', 'simplex')], [('START', 180), ('DUR', 45), ('FREQ', 14074000), ('MODE', 8), ('LABEL', 'casual')]]
