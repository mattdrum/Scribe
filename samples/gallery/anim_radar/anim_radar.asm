; SCRIBE assembly (149 bytes)
.scribe {'version': 2, 'grammar': 2, 'caps': 5, 'libset': 1, 'form': 'file'}  ; caps: text anim
.canvas 360 360 17
  COLOR 16, 2, 20, 12  ; #02140c
  COLOR 17, 5, 46, 22  ; #052e16
  COLOR 18, 34, 197, 94  ; #22c55e
  COLOR 19, 22, 101, 52  ; #166534
  COLORA 20, 34, 197, 94, 85
  COLOR 21, 187, 247, 208  ; #bbf7d0
.chunk D {'pass_': 0}
FILL 18
STROKE 19
WIDTH 4
CIRCLE (180, 180), 150
FILL 0
STROKE 20
WIDTH 2
CIRCLE (180, 180), 100
CIRCLE (180, 180), 50
MOVE (30, 180)
LINE (330, 180)
MOVE (180, 30)
LINE (180, 330)
PUSH
OBJ 1, (180, 180)
FILL 21
STROKE 0
PIE (180, 180), 148, -23, 46
OBJ_END
POP
FILL 22
STROKE 0
CIRCLE (220, 140), 4
TSIZE 12
TCOLOR 22
TEXT (16, 22), 'PPI sketch'
.chunk A {}
TRACK 1, 2, 128, [(0, 0), (250, 1024)]
TIMELINE 250, 8, 1
