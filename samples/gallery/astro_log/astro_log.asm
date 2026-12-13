; SCRIBE assembly (355 bytes)
.scribe {'version': 2, 'grammar': 2, 'caps': 33, 'libset': 1, 'form': 'file'}  ; caps: text records
.msg {'from': 'K2XYZ', 'time': 29409120, 'subject': 'Observing log'}
.msg {'from': 'K2XYZ', 'time': 29409120, 'subject': 'Observing log'}
.canvas 560 300 17
  COLOR 16, 255, 253, 248  ; #fffdf8
  COLOR 17, 29, 53, 87  ; #1d3557
  COLOR 18, 255, 210, 63  ; #ffd23f
  COLOR 19, 26, 26, 26  ; #1a1a1a
  COLOR 20, 15, 23, 42  ; #0f172a
  COLOR 21, 51, 65, 85  ; #334155
  COLOR 22, 226, 232, 240  ; #e2e8f0
.chunk D {'pass_': 0}
FILL 17
STROKE 18
RECT (0, 0), 560, 300
FILL 18
STROKE 0
RECT (0, 0), 560, 28
WIDTH 4
FONT 1
TSIZE 13
TCOLOR 2
TEXT (10, 20), 'OBSERVING LOG'
WIDTH 2
TSIZE 9
TALIGN 2
TCOLOR 19
TEXT (552, 20), 'visual'
TALIGN 0
TCOLOR 20
FILL 21
STROKE 22
TSIZE 12
TCOLOR 23
TABLE (16, 48), (3, [70, 90, 80, 270], 32, [['UTC', 'Object', 'Inst.', 'Notes'], ['02:10', 'M42', '80 mm', 'trapezium resolved'], ['03:40', 'Jupiter', '80 mm', 'two bands, one moon'], ['05:05', 'Saturn', '80 mm', 'ring open, steady']])
.chunk r {}
DATASET 1, [('TITLE', 'seeing 1-5'), ('YEXP', 0), ('X0', 2), ('DX', 1)], [('see', [3, 4, 3])]
META [('LICENSE', 'CC0'), ('LANG', 'en'), ('SOFTWARE', 'scribe gallery'), ('DESC', 'Visual notes from Newington.')]
