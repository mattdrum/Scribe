"""r4 — Ham license exam study sheet (FORMAL/STRUCTURED LAYOUT, form-style).

PRE-FLIGHT CHECKLIST (guide section 1)
--------------------------------------
Subject -> motif silhouette phrase: "cream ledger page in a double-rule frame: numbered question grid with
dotted answer blanks under two section headers, ruled answer-key box bottom-left, right margin column with
double-bordered score box and ruled reference notes".
Canvas: Builder(640, 560). All layout math below uses exactly these numbers.
Zones (>=8 px from every edge):
  - title band   y 12..56 (title y=30 tsize 17; subtitle y=48 tsize 9)
  - doc frame    rect(20, 64, 600, 470) -> x 20..620, y 64..534
  - content col  x 32..462: Section A header y~92 + 4 question rows (tops 110+i*36);
                 Section B header y~268 + 3 rows (tops 286+j*36); answer-key box rect(32,404,430,52)
  - margin col   x 480..608: score box rect(484,84,120,76) double border; REF NOTES y~182 + 4 ruled items;
                 instructor-initials line y~340. Vertical divider at x=474 (y 76..522).
Techniques chosen (>=3 non-trivial):
  1. repeat context x4 / x3    — uniform per-row geometry (dotted blank + grid rule) for all 7 rows ~80 B saved
  2. dash pattern leaders      — dotted answer blanks + signature lines (dash state, reset after each use)
  3. layered document structure— paper bg + frame + section rules + double-bordered score box    ~60 B
Byte budget estimate: ~1.6 KB total.
Table plan: no TABLE op; the grid is hand-drawn form-style (ruled rows, aligned columns).
State-reset plan: dash=(2,3) set inside each repeat body and reset before leaving it; strokes <=2
(frame width 2 = stream 4, under warn); every text op explicit size/font/tcolor/align (r2 lesson — no
talign inheritance anywhere).
Data check: fictional practice-set questions with self-contained answers; FN31pr location ref only.

Form-style requirements met: ruled grid of Q&A rows, aligned number/text columns, section headers with rules,
restrained palette (cream paper + ink gray + one muted red accent), information-first layout.
"""


def build_doc():
    from scribe.builder import Builder
    b = Builder(640, 560, bg="#f7f4ec")

    # ---- palette -------------------------------------------------------------
    ink, rule, faint = "#2a2a33", "#b9b2a0", "#d8d2c2"
    head_c, note_c, accent = "#2a2a33", "#5c564a", "#8c2f2f"

    # ---- title band -------------------------------------------------------------
    b.style(width=1)
    b.text(320, 30, "HAM LICENSE EXAM STUDY SHEET", size=17, font=3, tcolor=ink, align="c")
    b.text(320, 48, "GENERAL CLASS - PRACTICE SET A - ELEMENT 37", size=9, font=0,
           tcolor="#6b6458", align="c")

    # ---- document frame + margin divider --------------------------------------------
    b.rect(20, 64, 600, 470, fill="none", stroke=ink, width=2)
    b.line(474, 76, 474, 522, stroke=rule, width=1)

    # ---- Section A ---------------------------------------------------------------------
    b.text(32, 92, "SECTION A - REGULATIONS & THEORY", size=10, font=3, tcolor=head_c, align="l")
    b.line(32, 100, 462, 100, stroke=ink, width=1)

    sec_a = [
        ("1.", "A feedline loses 2 dB; input 5 W. Power at antenna?"),
        ("2.", "Express 30 dBm in milliwatts of output power."),
        ("3.", "An SWR reading of 1:1 indicates the load is ..."),
        ("4.", "Half-wave dipole for 7 MHz: approx length in feet?"),
    ]
    for i, (num, txt) in enumerate(sec_a):
        top = 110 + i * 36
        b.text(36, top + 14, num, size=9, font=3, tcolor=ink, align="l")
        b.text(52, top + 14, txt, size=9, font=0, tcolor=ink, align="l")

    # uniform per-row geometry (dotted answer blank + bottom grid rule) via repeat
    with b.group(translate=(32, 110)):
        with b.repeat(4, dy=36):
            b.style(dash=(2, 3))
            b.line(308, 24, 430, 24, stroke=rule, width=1)
            b.style(dash=())
            b.line(0, 35, 430, 35, stroke=faint, width=1)

    # ---- Section B ---------------------------------------------------------------------
    b.text(32, 268, "SECTION B - OPERATING PRACTICE", size=10, font=3, tcolor=head_c, align="l")
    b.line(32, 276, 462, 276, stroke=ink, width=1)

    sec_b = [
        ("5.", "Approx occupied bandwidth of SSB voice?"),
        ("6.", "The typical VHF repeater offset is how many MHz?"),
        ("7.", "HF long-distance at night uses which propagation mode?"),
    ]
    for j, (num, txt) in enumerate(sec_b):
        top = 286 + j * 36
        b.text(36, top + 14, num, size=9, font=3, tcolor=ink, align="l")
        b.text(52, top + 14, txt, size=9, font=0, tcolor=ink, align="l")

    with b.group(translate=(32, 286)):
        with b.repeat(3, dy=36):
            b.style(dash=(2, 3))
            b.line(308, 24, 430, 24, stroke=rule, width=1)
            b.style(dash=())
            b.line(0, 35, 430, 35, stroke=faint, width=1)

    # ---- answer key box (formal ruled strip) ----------------------------------------------
    b.rect(32, 404, 430, 52, fill="#efe9da", stroke=rule, width=1)
    b.text(38, 416, "ANSWER KEY", size=8, font=3, tcolor=head_c, align="l")
    b.line(38, 422, 456, 422, stroke=faint, width=1)
    b.text(38, 434, "1 = 4 W     2 = 1000 mW     3 = MATCHED LOAD", size=7, font=0, tcolor=note_c, align="l")
    b.text(38, 446, "4 = ~65 FT   5 = ~3 kHz    6 = 0.6 MHz    7 = SKYWAVE", size=7, font=0, tcolor=note_c, align="l")

    # ---- footer: name / date fill-in lines --------------------------------------------------
    b.text(32, 486, "NAME", size=8, font=3, tcolor=head_c, align="l")
    b.style(dash=(2, 3))
    b.line(70, 486, 250, 486, stroke=rule, width=1)
    b.text(292, 486, "DATE", size=8, font=3, tcolor=head_c, align="l")
    b.line(326, 486, 458, 486, stroke=rule, width=1)
    b.style(dash=())
    b.text(247, 514, "PRACTICE SET A - FOR STUDY USE ONLY", size=7, font=0, tcolor="#8a8375", align="c")

    # ---- right margin column: score box (double border) ---------------------------------------
    b.rect(484, 84, 120, 76, fill="none", stroke=ink, width=2)
    b.rect(488, 88, 112, 68, fill="none", stroke=rule, width=1)
    b.text(544, 102, "SCORE", size=9, font=3, tcolor=head_c, align="c")
    b.style(dash=(2, 3))
    b.line(512, 128, 566, 128, stroke=ink, width=1)
    b.style(dash=())
    b.text(570, 128, "/ 7", size=9, font=0, tcolor=ink, align="l")
    b.text(544, 146, "PASS = 5 OF 7", size=7, font=0, tcolor=accent, align="c")

    # ---- reference margin notes (ruled items) ---------------------------------------------------
    b.text(484, 182, "REF NOTES", size=8, font=3, tcolor=head_c, align="l")
    b.line(484, 190, 604, 190, stroke=ink, width=1)
    notes = [
        (202, "GRID LOCATOR: FN31pr"),
        (228, "2M OFFSET: 0.6 MHz"),
        (254, "SSB BW: ~3 kHz"),  # parent iter-3: full label measured 130px > 120px column; shortened to fit (ends x=571)
        (280, "NEXT REVIEW: APR 04"),
    ]
    for y, lab in notes:
        b.text(484, y + 10, lab, size=7, font=0, tcolor=note_c, align="l")
        b.line(484, y + 16, 604, y + 16, stroke=faint, width=1)

    # ---- instructor initials line ------------------------------------------------------------------
    b.text(484, 322, "INSTRUCTOR INITIALS", size=7, font=3, tcolor=head_c, align="l")
    b.style(dash=(2, 3))
    b.line(484, 340, 604, 340, stroke=rule, width=1)
    b.style(dash=())

    return b.build()


if __name__ == "__main__":
    from common import verify
    verify(build_doc, "r4", frames=(0.0,))
