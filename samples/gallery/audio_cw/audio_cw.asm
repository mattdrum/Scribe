; SCRIBE assembly (163 bytes)
.scribe {'version': 2, 'grammar': 2, 'caps': 13, 'libset': 1, 'form': 'file'}  ; caps: text anim audio
.canvas 480 160 17
  COLOR 16, 255, 253, 248  ; #fffdf8
  COLOR 17, 29, 53, 87  ; #1d3557
  COLOR 18, 255, 210, 63  ; #ffd23f
  COLOR 19, 26, 26, 26  ; #1a1a1a
.chunk D {'pass_': 0}
FILL 17
STROKE 18
RECT (0, 0), 480, 160
FILL 18
STROKE 0
RECT (0, 0), 480, 28
WIDTH 4
FONT 1
TSIZE 13
TCOLOR 2
TEXT (10, 20), 'CW IDENTIFICATION'
WIDTH 2
TSIZE 9
TALIGN 2
TCOLOR 19
TEXT (472, 20), '18 WPM'
TALIGN 0
TCOLOR 20
WIDTH 8
TSIZE 42
TCOLOR 18
TEXT (24, 80), 'K2XYZ'
WIDTH 2
TSIZE 12
TEXT (24, 120), 'The clip is the identification. Nothing but the text is sent.'
.chunk A {}
TIMELINE 400, 8, 0
.chunk u {}
CW 0, 18, 700, 180, 'K2XYZ'
