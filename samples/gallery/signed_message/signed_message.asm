; SCRIBE assembly (289 bytes)
.scribe {'version': 1, 'caps': 1025, 'libset': 1, 'form': 'file'}  ; caps: text crypto
.chunk H {'w': 520, 'h': 200, 'bg': 17}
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
TEXT (20, 146), 'K4XYZ'
.chunk r {}
SIG 1, 'K4XYZ', hex'03a107bff3ce10be1d70dd18e74bc09967e4d6309ba50d5f1ddc8664125531b8', hex'68fdba104de5ed24dab9f7458ac664cfd8234e7f6d648e50bfc95e6d6c4ce2792423d4177d5d16c228c91c8f685b7a1ae12fc03e8ec224e305abb9ec747c7d0a'
