; SCRIBE assembly (347 bytes)
.scribe {'version': 2, 'grammar': 2, 'caps': 9, 'libset': 1, 'form': 'file'}  ; caps: text audio
.canvas 520 180 17
  COLOR 16, 255, 253, 248  ; #fffdf8
  COLOR 17, 29, 53, 87  ; #1d3557
  COLOR 18, 255, 210, 63  ; #ffd23f
  COLOR 19, 26, 26, 26  ; #1a1a1a
.chunk D {'pass_': 0}
FILL 17
STROKE 18
RECT (0, 0), 520, 180
FILL 18
STROKE 0
RECT (0, 0), 520, 28
WIDTH 4
FONT 1
TSIZE 13
TCOLOR 2
TEXT (10, 20), 'GM JINGLE'
WIDTH 2
TSIZE 9
TALIGN 2
TCOLOR 19
TEXT (512, 20), 'receiver synth'
TALIGN 0
TCOLOR 20
TSIZE 16
TEXT (20, 80), 'Jingle Bells, public domain.'
TSIZE 12
TEXT (20, 110), 'Glockenspiel, bass and tambourine are General MIDI numbers.'
TEXT (20, 136), 'The receiver synthesizes them. No samples are in the file.'
.chunk u {'cmode': 1}
TEMPO 160
PROGRAM 0, 9
PROGRAM 1, 32
NOTES 0, [(4, 76, 110, 3), (4, 76, 110, 3), (4, 76, 110, 7), (8, 76, 110, 3), (4, 76, 110, 3), (4, 76, 110, 7), (8, 76, 110, 3), (4, 79, 110, 3), (4, 72, 110, 5), (6, 74, 110, 1), (2, 76, 110, 15), (16, 77, 110, 3), (4, 77, 110, 3), (4, 77, 110, 5), (6, 77, 110, 1), (2, 77, 110, 3), (4, 76, 110, 3), (4, 76, 110, 3), (4, 76, 110, 1), (2, 76, 110, 1), (2, 76, 110, 3), (4, 74, 110, 3), (4, 74, 110, 3), (4, 76, 110, 3), (4, 74, 110, 7), (8, 79, 110, 7)]
NOTES 1, [(68, 53, 90, 7), (8, 48, 80, 7), (8, 48, 90, 7), (8, 55, 80, 7), (8, 43, 90, 7), (8, 50, 80, 7), (8, 43, 90, 7), (8, 50, 80, 7)]
PATDEF 1, 9, [(0, 54, 90, 1), (4, 54, 55, 1), (4, 54, 55, 1), (4, 54, 55, 1)]
PATDEF 2, 1, [(0, 48, 90, 7), (8, 55, 80, 7)]
CHIRP 0, 300, 1500, 3, 90
PLAY 4, 1, 8, 16
PLAY 0, 2, 4, 16
CW 132, 22, 700, 170, 'MERRY XMAS 73'
