; SCRIBE assembly (254 bytes)
.scribe {'version': 1, 'caps': 257, 'libset': 1, 'form': 'file'}  ; caps: text interactive
.chunk H {'w': 520, 'h': 280, 'bg': 17}
COLOR 16, 255, 253, 248  ; #fffdf8
COLOR 17, 29, 53, 87  ; #1d3557
COLOR 18, 26, 26, 26  ; #1a1a1a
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
TEXT (10, 20), 'LINKS'
TCOLOR 19
WIDTH 2
TSIZE 16
TEXT (24, 70), 'QRZ page for this station'
QR (24, 90), 4, 1, 'https://example.org/station/K2XYZ'
LINK (24, 90), 140, 140, 0, 'https://example.org/station/K2XYZ'
LINK (180, 70), 300, 24, 0, 'https://example.org/station/K2XYZ'
TSIZE 12
TEXT (180, 120), 'The QR opcode asks the receiver'
TEXT (180, 140), 'to draw the symbol. The LINK'
TEXT (180, 160), 'opcode is a hot region.'
