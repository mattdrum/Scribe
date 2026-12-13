; SCRIBE assembly (144 bytes)
.scribe {'version': 2, 'grammar': 2, 'caps': 33, 'libset': 1, 'form': 'file'}  ; caps: text records
.canvas 560 320 17
  COLOR 16, 255, 253, 248  ; #fffdf8
  COLOR 17, 29, 53, 87  ; #1d3557
  COLOR 18, 255, 210, 63  ; #ffd23f
  COLOR 19, 26, 26, 26  ; #1a1a1a
.chunk D {'pass_': 0}
FILL 17
STROKE 18
RECT (0, 0), 560, 320
FILL 18
STROKE 0
RECT (0, 0), 560, 28
WIDTH 4
FONT 1
TSIZE 13
TCOLOR 2
TEXT (10, 20), 'SNR VERSUS POWER'
WIDTH 2
TSIZE 9
TALIGN 2
TCOLOR 19
TEXT (552, 20), 'scatter'
TALIGN 0
TCOLOR 20
CHART (60, 60), 460, 210, 2, 18
.chunk r {}
DATASET 2, [('TITLE', 'dB'), ('XLABEL', 'watts step'), ('YEXP', 0), ('X0', 1), ('DX', 1)], [('snr', [-18, -14, -11, -8, -6, -4, -3, -2])]
