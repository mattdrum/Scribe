; SCRIBE assembly (271 bytes)
.scribe {'version': 2, 'caps': 1025, 'libset': 1, 'grammar': 2, 'form': 'file'}  ; caps: text crypto
.canvas 520 200 17
  COLOR 16, 255, 253, 248  ; #fffdf8
  COLOR 17, 29, 53, 87  ; #1d3557
  COLOR 18, 255, 210, 63  ; #ffd23f
  COLOR 19, 26, 26, 26  ; #1a1a1a
.chunk D {'pass_': 0}
FILL 17
STROKE 18
RECT (0, 0), 520, 200
FILL 18
STROKE 0
RECT (0, 0), 520, 28
WIDTH 4
FONT 1
TSIZE 13
TCOLOR 2
TEXT (10, 20), 'SIGNED MESSAGE'
WIDTH 2
TSIZE 9
TALIGN 2
TCOLOR 19
TEXT (512, 20), 'Ed25519'
TALIGN 0
TCOLOR 20
TSIZE 13
TEXT (20, 80), 'The bytes before the signature record are signed.'
TEXT (20, 108), 'The picture stays readable. The signature is not encryption.'
WIDTH 4
TSIZE 22
TCOLOR 18
TEXT (20, 146), 'K2XYZ'
.chunk r {}
SIG 1, 'K2XYZ', hex'03a107bff3ce10be1d70dd18e74bc09967e4d6309ba50d5f1ddc8664125531b8', hex'c6552da516271cddb74e88f38f06a361dd6d1bb55d6365a3773b11fb0d6f61338917cea93bb84f775f97e079e9ec8949d959c5d2910f19ed11294e42e3bb7202'
