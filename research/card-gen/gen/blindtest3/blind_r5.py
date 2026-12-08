"""r5 — Amateur radio operator certificate, K2XYZ (FORMAL/STRUCTURED LAYOUT, form-style).

PRE-FLIGHT CHECKLIST (guide section 1)
--------------------------------------
Subject -> motif silhouette phrase: "parchment certificate in a double-rule frame with corner brackets: centered
title block, three typed fields on dotted leaders (call sign / class / date), circular drawn seal with antenna
glyph at lower left, signature squiggle over a rule at lower right".
Canvas: Builder(640, 480). All layout math below uses exactly these numbers.
Zones (>=8 px from every edge):
  - frame        outer rect(16,16,608,448) w2 ink; inner rect(24,24,592,432) w1 bronze; corner brackets inset
  - title block  y 70..110 (title y=78 tsize 15; subtitle y=100 tsize 11; rule+diamond y=112)
  - body text    two centered lines y 136 / 150, size 8
  - fields       three rows: labels y=178/214/250 (centered), dotted leaders y=194/230/266 x 250..490;
                 values typed on the leaders (K2XYZ size 13 font 3)
  - seal         center (170, 352): outer r=48 w2 bronze, inner r=40 w1; antenna glyph + K2XYZ inside
  - signature    squiggle path y~368-376 x 380..540; rule y=384 x 360..560; label y=396
  - footer       cert no. left (40, 452); location line centered y=452
Techniques chosen (>=3 non-trivial):
  1. layered ornamental frame   — double rule + four corner brackets                       ~40 B
  2. drawn seal motif           — concentric circles + antenna glyph + typed call inside    ~45 B
  3. dash-pattern field leaders — dotted fill-in lines under each label (dash state, reset) ~15 B
  4. catmull signature squiggle — open smooth path as a handwritten signature              ~25 B
Byte budget estimate: ~1.5 KB total.
Table plan: no TABLE op; fields are form-style dotted leaders with typed values.
State-reset plan: dash=(2,3) set per leader and reset immediately after (three separate set/reset pairs);
strokes <=2; every text op explicit size/font/tcolor/align (r2 lesson). All strings pre-measured with
hershey.place() before first render — no width guesswork.
Data check: K2XYZ is an X-suffix fictional call per constraints; Newington CT / FN31pr location only.

Form-style requirements met: ornamental border, typed fields on ruled leaders, drawn seal, formal centered
typography hierarchy (title > subtitle > body > labels), restrained parchment/ink/bronze palette.
"""


def build_doc():
    from scribe.builder import Builder
    b = Builder(640, 480, bg="#f6efdd")

    # ---- palette -------------------------------------------------------------
    ink, bronze, faint = "#2a2a33", "#a3742c", "#d9cfb4"

    # ---- ornamental frame: double rule + corner brackets ------------------------------
    b.style(width=1)
    b.rect(16, 16, 608, 448, fill="none", stroke=ink, width=2)
    b.rect(24, 24, 592, 432, fill="none", stroke=bronze, width=1)
    for cx, cy in ((36, 36), (604, 36), (36, 444), (604, 444)):
        dx = 1 if cx < 320 else -1
        dy = 1 if cy < 240 else -1
        b.line(cx + dx * 18, cy, cx, cy, stroke=bronze, width=1)
        b.line(cx, cy, cx, cy + dy * 18, stroke=bronze, width=1)

    # ---- title block -------------------------------------------------------------------
    b.text(320, 78, "AMATEUR RADIO OPERATOR", size=15, font=3, tcolor=ink, align="c")
    b.text(320, 100, "CERTIFICATE OF LICENSE", size=11, font=0, tcolor="#4a4436", align="c")
    b.line(200, 112, 308, 112, stroke=bronze, width=1)
    b.polygon([(320, 107), (325, 112), (320, 117), (315, 112)], fill=bronze, stroke="none")
    b.line(332, 112, 440, 112, stroke=bronze, width=1)

    # ---- body text ------------------------------------------------------------------------
    b.text(320, 136, "THIS CERTIFIES THAT THE UNDERSIGNED HAS BEEN LICENSED AS AN", size=8, font=0,
           tcolor="#4a4436", align="c")
    b.text(320, 150, "AMATEUR RADIO OPERATOR UPON COMPLETION OF EXAMINATION ELEMENT 37", size=8, font=0,
           tcolor="#4a4436", align="c")

    # ---- typed fields on dotted leaders ------------------------------------------------------
    fields = [
        (178, "CALL SIGN",     "K2XYZ",          13, 3),
        (214, "LICENSE CLASS", "GENERAL",        10, 0),
        (250, "DATE OF ISSUE", "APRIL 04, 2026",  9, 0),
    ]
    for ly, lab, val, vsz, vfont in fields:
        b.text(320, ly, lab, size=8, font=3, tcolor="#4a4436", align="c")
        b.style(dash=(2, 3))
        b.line(250, ly + 18, 490, ly + 18, stroke=faint, width=1)
        b.style(dash=())
        b.text(320, ly + 17, val, size=vsz, font=vfont, tcolor=ink, align="c")

    # ---- drawn seal (lower left) -----------------------------------------------------------------
    b.circle(170, 352, 48, fill="none", stroke=bronze, width=2)
    b.circle(170, 352, 40, fill="none", stroke=bronze, width=1)
    # antenna glyph: vertical feedline crossed by horizontal element
    b.line(170, 326, 170, 368, stroke=ink, width=2)
    b.line(150, 344, 190, 344, stroke=ink, width=2)
    b.text(170, 382, "K2XYZ", size=9, font=3, tcolor=bronze, align="c")

    # ---- signature block (lower right) -----------------------------------------------------------------
    p = b.path(fill="none", stroke=ink, width=2)
    p.move(380, 374)
    p.catmull([(405, 362), (432, 378), (462, 360), (492, 376), (520, 364), (540, 370)])
    p.end()
    b.line(360, 384, 560, 384, stroke=ink, width=1)
    b.text(460, 396, "AUTHORIZED SIGNATORY", size=7, font=0, tcolor="#4a4436", align="c")

    # ---- footer ------------------------------------------------------------------------------------------
    b.text(40, 452, "CERT NO. X-2026-0418", size=7, font=0, tcolor="#8a8375", align="l")
    b.text(320, 452, "NEWINGTON CT - FN31pr", size=7, font=0, tcolor="#8a8375", align="c")

    return b.build()


if __name__ == "__main__":
    from common import verify
    verify(build_doc, "r5", frames=(0.0,))
