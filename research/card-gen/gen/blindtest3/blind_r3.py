"""r3 — Shack event board (ANIMATED + FORMAL/STRUCTURED LAYOUT).

PRE-FLIGHT CHECKLIST (guide section 1)
--------------------------------------
Subject -> motif silhouette phrase: "dark split-flap departure-board panel: three-column ruled grid of
six dark cells per row with hinge seams, header band DATE/EVENT/STATUS, amber highlight bar sweeping down".
Canvas: Builder(640, 520). All layout math below uses exactly these numbers.
Zones (>=8 px from every edge):
  - title band   y 12..56  (title y=30 tsize 17; subtitle y=48 tsize 9)
  - board frame  rect(20, 66, 600, 400) -> x 20..620, y 66..466
  - header row   cells y 78..102: DATE x32 w120 | EVENT x160 w310 | STATUS x478 w130 (gutter 8)
  - event rows   6 rows h=44 gutter 6, tops at y = 112 + i*50 -> last bottom 406
  - footer line  text y=430 centered
Techniques chosen (>=3 non-trivial):
  1. repeat context x6          — all 18 row cells + 18 hinge seams in one loop   ~250 B saved
  2. animation                  — timeline(12s) + obj/track: amber highlight bar
                                   stepped down the rows (near-instant jumps)    ~90 B
  3. layered panel structure    — frame rect + header band + cell grid            ~60 B
Byte budget estimate: ~1.5 KB total.
Table plan: no TABLE op; board is hand-drawn cells (form-style layout per prompt).
State-reset plan: no dash/markers/gradient state used at all; strokes width<=2; every text op passes
size/font/tcolor/align explicitly (no talign inheritance — lesson from r2); highlight alpha via 8-digit hex.
Data check: fictional schedule, X-suffix calls only where present (none needed), FN31pr location ref.

Animation design: obj(1, pivot=(320,134)); bar rect(28,112,584,44) in absolute coords;
ty keys hold each row ~2 s then jump 50 px (duplicate-key pattern works with any easing).
"""

FRAMES = (0.0, 6.0, 12.0)


def build_doc():
    from scribe.builder import Builder
    b = Builder(640, 520, bg="#17191d")

    # ---- palette -------------------------------------------------------------
    title_c, sub_c = "#e8e4da", "#9a958a"
    frame_e, cell_f, cell_e, seam_c = "#3a3d44", "#1e2126", "#3a3d44", "#0c0e11"
    head_f, head_t = "#23262c", "#b8b2a4"
    txt_c = "#d8d4c8"
    st_colors = {"CONFIRMED": "#9fd4a8", "TENTATIVE": "#e0c36a", "PLANNED": "#9fb8d4"}
    hl_fill, hl_edge = "#f2c14e4d", "#f2c14e"

    # ---- title band -------------------------------------------------------------
    b.style(width=1)
    b.text(320, 30, "SHACK EVENT BOARD", size=17, font=3, tcolor=title_c, align="c")
    b.text(320, 48, "NEWINGTON CT · FN31pr · SEASON SCHEDULE", size=9, font=0,
           tcolor=sub_c, align="c")

    # ---- board frame -----------------------------------------------------------------
    b.rect(20, 66, 600, 400, fill="#101216", stroke=frame_e, width=2)

    # ---- header band (section headers — form-style) -------------------------------------
    for hx, hw, lab in ((32, 120, "DATE"), (160, 310, "EVENT"), (478, 130, "STATUS")):
        b.rect(hx, 78, hw, 24, fill=head_f, stroke=cell_e, width=1)
    b.text(92, 94, "DATE", size=10, font=3, tcolor=head_t, align="c")
    b.text(315, 94, "EVENT", size=10, font=3, tcolor=head_t, align="c")
    b.text(543, 94, "STATUS", size=10, font=3, tcolor=head_t, align="c")

    # ---- six rows of split-flap cells: one repeat loop draws all rects + seams --------------
    with b.group(translate=(32, 112)):
        with b.repeat(6, dy=50):
            for cx, cw in ((0, 120), (128, 310), (446, 130)):
                b.rect(cx, 0, cw, 44, fill=cell_f, stroke=cell_e, width=1)
                b.line(cx + 2, 22, cx + cw - 2, 22, stroke=seam_c, width=1)   # hinge seam

    # ---- row text (explicit align on every op — no talign inheritance) ----------------------
    rows = [
        ("MAR 07", "TOWER INSPECTION DAY",     "CONFIRMED"),
        ("MAR 14", "QRP COFFEE CLUB - 5W NET", "CONFIRMED"),
        ("MAR 21", "REPEATER CHECK-IN NIGHT",  "TENTATIVE"),
        ("APR 04", "SUMMIT ACTIVATION FN31pr", "PLANNED"),
        ("APR 18", "HAMFEST TABLE SETUP",      "PLANNED"),
        ("MAY 02", "ANNUAL SHACK OPEN HOUSE",  "CONFIRMED"),
    ]
    for i, (d, ev, st) in enumerate(rows):
        top = 112 + i * 50
        b.text(92, top + 27, d, size=11, font=3, tcolor=txt_c, align="c")
        b.text(170, top + 27, ev, size=11, font=0, tcolor=txt_c, align="l")
        b.text(543, top + 27, st, size=11, font=0, tcolor=st_colors[st], align="c")

    # ---- footer line ------------------------------------------------------------------------------
    b.text(320, 436, "ALL TIMES LOCAL · SIMULATED SCHEDULE", size=8, font=0,
           tcolor="#6f6a60", align="c")

    # ---- animated highlight bar (stepped sweep down the rows) -----------------------------------------
    with b.obj(1, (320, 134)):
        b.rect(28, 112, 584, 44, fill=hl_fill, stroke=hl_edge, width=1)

    # ---- animation timeline ---------------------------------------------------------------------------------
    b.timeline(12.0, fps=10, loop=True)
    # strictly increasing times: hold each row ~1.9 s, jump over the 0.05 s before next slot
    keys = [(0.0, 0)]
    for i in range(6):
        keys.append((i * 2 + 1.9, i * 50))
        if i < 5:
            keys.append((i * 2 + 1.95, (i + 1) * 50))
    b.track(1, "ty", keys, ease="linear")

    return b.build()


if __name__ == "__main__":
    from common import verify
    verify(build_doc, "r3", frames=FRAMES)
