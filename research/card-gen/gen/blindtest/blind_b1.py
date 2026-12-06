"""b1: Morse practice card for K2XYZ - callsign as dots/dashes + animated keyer dot/dash.

PRE-FLIGHT (guide section 1):
- Subject -> motif: "a row of twelve dots and dashes spelling K-2-X-Y-Z, with a blinking
  keyer dot-and-dash pair below it."
- Canvas first: Builder(640, 520) - all layout math below uses exactly these numbers.
- Layout zones (>=8 px margins):
    title band   y 10..90   (title centered x=320)
    morse zone   y 110..270 (glyph row centered on y=185, letter labels at y=245)
    keyer zone   y 300..470 (keyer glyphs ~y=360, captions y=420/444)
- Techniques chosen (>=3, with byte budget from section 3 toolbox):
    1. gradient sky backdrop: lingrad vertical + full-canvas rect            ~35 B
    2. radial glow spotlight behind morse row: radgrad + circle              ~40 B
    3. animated element: obj(1) + timeline + opacity track (blinking keyer)  ~50 B
    4. audio ID: cw(t, "K2XYZ")                                              ~20-40 B
- Table plan: no table on this card (prompt asks for morse row + keyer only).
- State-reset plan: all motif shapes carry explicit fill/stroke="none" and never set width>2;
  still emit explicit b.style(width=1, ...) before every text block per section 2.
- Data check: K2XYZ is an allowed fictional X-suffix call. Nothing else real.
"""
import math
from scribe.builder import Builder

W, H = 640, 520


def build():
    b = Builder(W, H)

    # --- technique 1: gradient backdrop (full-bleed rect is edge-exempt per checks.py) ---
    sky = b.lingrad(0, 0, 0, H, [(0.0, "#1b2a48"), (0.55, "#111c33"), (1.0, "#0a1120")])
    b.rect(0, 0, W, H, fill=sky)

    # --- technique 2: soft radial spotlight behind the morse row (transparent edge blends into sky) ---
    glow = b.radgrad(320, 190, 175, [(0.0, "#4a64a0"), (0.55, "rgba(40,60,110,0.5)"), (1.0, "rgba(30,45,85,0)")])
    b.circle(320, 190, 175, fill=glow)

    # --- title band ---
    b.style(width=1, size=26, tcolor="#ffffff", align="c")
    b.text(320, 48, "MORSE PRACTICE")
    b.style(width=1, size=13, tcolor="#9fb0d0", align="c")
    b.text(320, 76, "K2XYZ - KEYER PRACTICE CARD")

    # --- morse row: K (-.-)  2 (..---)  X (-..-) ---
    cell = 36          # px per glyph cell
    lgap = 30          # extra gap between letters
    n_cells = 12       # 3 + 5 + 4
    total_w = n_cells * cell + 2 * lgap
    x0 = (W - total_w) // 2

    def glyph_x(i):
        """center x of glyph cell i (letter gaps after cells 2 and 7)."""
        extra = lgap * (1 if i >= 3 else 0) + lgap * (1 if i >= 8 else 0)
        return x0 + i * cell + cell // 2 + extra

    cy = 185
    gold = "#ffd75e"
    for i in range(n_cells):
        letter = "K" if i < 3 else ("2" if i < 8 else "X")
        seq = {"K": "-.-", "2": "..---", "X": "-..-"}[letter]
        gi = i - (0 if i < 3 else (3 if i < 8 else 8))
        x = glyph_x(i)
        if seq[gi] == ".":
            b.circle(x, cy, 8, fill=gold, stroke="none")
        else:
            b.rect(x - 15, cy - 7, 30, 14, r=4, fill=gold, stroke="none")

    # letter separators in the gaps (scoped alpha so it cannot leak)
    for gap_i in (2.5, 7.5):
        gx = x0 + int(gap_i * cell) + cell // 2 + lgap * (1 if gap_i > 3 else 0) + lgap // 2
        with b.group(alpha=140):
            b.line(gx, 150, gx, 220, stroke="#3a4a6b", width=1)

    # letter labels under each group (explicit state reset before text - section 2)
    b.style(width=1, size=16, tcolor="#8fa2c8", align="c")
    for k, (letter, first, count) in enumerate((("K", 0, 3), ("2", 3, 5), ("X", 8, 4))):
        cx = (glyph_x(first) + glyph_x(first + count - 1)) / 2
        b.text(cx, 248, letter)

    # --- keyer zone: animated dot/dash pair (technique 3) ---
    b.style(width=1, size=12, tcolor="#9fb0d0", align="l")
    b.text(76, 330, "KEYER - 18 WPM")

    b.timeline(1.0, fps=10, loop=True)
    with b.obj(1, (240, 368)):
        b.circle(150, 368, 9, fill="#ffd75e", stroke="none")   # dot
        b.rect(185, 361, 60, 14, r=4, fill="#ffd75e", stroke="none")  # dash
    b.track(1, "opacity", [(0.0, 1.0), (0.25, 0.12), (0.5, 1.0)])

    # captions (explicit resets before text)
    b.style(width=1, size=12, tcolor="#c8d4ee", align="l")
    b.text(76, 420, "dot = di   dash = dah")
    b.style(width=1, size=12, tcolor="#7f90b5", align="l")
    b.text(76, 444, "audio ID plays K2XYZ on tap (U chunk)")

    # --- technique 4: audio CW of the callsign ---
    a = b.audio()
    a.cw(0, "K2XYZ", wpm=18)
    a.start(0)

    return b.build()


if __name__ == "__main__":
    from common import run_card, report
    report([run_card("b1", build)])
