"""r6 — Aurora over the shack roofline at Newington CT (STATIC + table).

PRE-FLIGHT CHECKLIST (guide section 1)
--------------------------------------
Subject -> motif silhouette phrase: "night sky with three wavy aurora ribbons over a radial green glow and
sparkle-star field; layered house silhouettes behind a big gabled shack with two lit windows on the roofline;
ground strip; small ruled table of March viewing hours below".
Canvas: Builder(640, 520). All layout math below uses exactly these numbers.
Zones (>=8 px from every edge):
  - title band   y 12..56 (title y=30 tsize 17; subtitle y=48 tsize 9)
  - sky          rect(16, 64, 608, 316) -> y 64..380 (lingrad + radial aurora glow + stars + ribbons)
  - buildings    baseline y=380: back houses x 36/120/470/556; front shack body rect(180,300,190,80),
                 roof apex (275,246), chimney rect(330,258,16,30), lit windows y 320..342
  - ground strip rect(16, 380, 608, 36) -> y 380..416
  - table zone   header text y=430; TABLE at (50, 436), colw [110,170,260], rowh 18, 3 rows + header
                 -> bottom ~508 (>=8 px above canvas edge)
Techniques chosen (>=3 non-trivial):
  1. gradient sky + radial aurora glow   — lingrad backdrop + radgrad halo rect      ~45 B
  2. catmull ribbon strokes x3           — wide translucent wavy curtains             ~60 B
  3. symbol def+use starfield            — sparkle symbol instantiated 14x at scales  ~70 B
  4. layered building silhouettes        — back row + front shack with lit windows    ~50 B
  5. TABLE op (header=True)              — viewing-hours table, styled dark           ~90 B
Byte budget estimate: ~1.8 KB total.
Table plan: b.table(50, 436, [110,170,260], 18, cells, header=True, fill/stroke/tcolor/size/font explicit);
all cell strings pre-measured with hershey.place() at size 8 against column widths.
State-reset plan: ribbon strokes use width 9-16 -> b.style(width=1) immediately after the last ribbon;
no dash/markers state used; every text op explicit size/font/tcolor/align (r2 lesson).
Data check: fictional viewing schedule; Newington CT / FN31pr location only.
"""


def build_doc():
    from scribe.builder import Builder
    b = Builder(640, 520, bg="#0a1028")

    # ---- palette -------------------------------------------------------------
    title_c, sub_c = "#dfe8f2", "#8fa3c0"
    ground_c, back_h, shack_c = "#0d1526", "#1a2946", "#0a1220"
    win_c, door_c = "#ffd97a", "#1c2c48"

    # ---- title band -------------------------------------------------------------
    b.style(width=1)
    b.text(320, 30, "AURORA OVER THE SHACK", size=17, font=3, tcolor=title_c, align="c")
    b.text(320, 48, "NEWINGTON CT · FN31pr · MARCH VIEWING GUIDE", size=9, font=0,
           tcolor=sub_c, align="c")

    # ---- sky: linear gradient backdrop + radial aurora glow ---------------------------
    g_sky = b.lingrad(16, 64, 16, 380, [(0.0, "#0a1230"), (0.7, "#12234a"), (1.0, "#1b3a5c")])
    b.rect(16, 64, 608, 316, fill=g_sky, stroke="none")
    g_aur = b.radgrad(320, 200, 240, [(0.0, "#2f8f5f66"), (0.6, "#1d5c4a44"), (1.0, "#1d5c4a00")])
    b.rect(16, 64, 608, 316, fill=g_aur, stroke="none")

    # ---- starfield: sparkle symbol defined once, used 14 times --------------------------
    star = b.symbol(1)
    star.line(0, -4, 0, 4, stroke="#e8f0ff", width=1)
    star.line(-4, 0, 4, 0, stroke="#e8f0ff", width=1)
    for sx, sy, sc in ((60, 95, 0.8), (120, 130, 1.0), (200, 88, 0.7), (260, 120, 1.1),
                       (340, 95, 0.8), (420, 130, 0.9), (480, 90, 1.0), (540, 120, 0.7),
                       (590, 100, 0.9), (90, 200, 0.7), (160, 240, 0.8), (300, 262, 0.6),
                       (520, 250, 0.7), (580, 230, 0.9)):
        b.use(1, sx, sy, scale=sc)

    # ---- aurora ribbons: wide translucent catmull strokes -------------------------------
    p = b.path(fill="none", stroke="#3ddc9759", width=16)
    p.move(40, 235)
    p.catmull([(140, 170), (260, 205), (380, 140), (500, 185), (600, 150)])
    p.end()
    p = b.path(fill="none", stroke="#2aa87e4d", width=12)
    p.move(30, 270)
    p.catmull([(150, 215), (280, 245), (400, 180), (520, 225), (610, 190)])
    p.end()
    p = b.path(fill="none", stroke="#7fe8c03d", width=9)
    p.move(60, 150)
    p.catmull([(170, 110), (300, 140), (430, 95), (560, 130)])
    p.end()
    b.style(width=1)   # reset wide stroke state before everything else

    # ---- ground strip ---------------------------------------------------------------------
    b.rect(16, 380, 608, 36, fill=ground_c, stroke="none")

    # ---- back-row houses (baseline y=380) ------------------------------------------------------
    for hx, hw, hh, rh in ((36, 64, 34, 16), (120, 56, 28, 14), (470, 60, 32, 15), (556, 52, 26, 13)):
        b.rect(hx, 380 - hh, hw, hh, fill=back_h, stroke="none")
        b.polygon([(hx - 4, 380 - hh), (hx + hw / 2, 380 - hh - rh), (hx + hw + 4, 380 - hh)],
                  fill=back_h, stroke="none")

    # ---- front shack with lit windows -----------------------------------------------------------
    b.rect(180, 300, 190, 80, fill=shack_c, stroke="none")
    b.polygon([(172, 300), (275, 246), (378, 300)], fill=shack_c, stroke="none")
    b.rect(330, 258, 16, 30, fill=shack_c, stroke="none")          # chimney
    b.rect(210, 320, 26, 22, fill=win_c, stroke="none")            # lit windows
    b.rect(300, 320, 26, 22, fill=win_c, stroke="none")
    b.rect(262, 336, 24, 44, fill=door_c, stroke="none")           # door

    # ---- viewing-hours table -----------------------------------------------------------------------
    b.text(320, 430, "BEST VIEWING HOURS · MARCH", size=9, font=3, tcolor=title_c, align="c")
    cells = [
        ["MAR 07-09", "21:30 - 01:00", "KP5+ · CLEAR SKY"],
        ["MAR 14-16", "22:00 - 02:00", "KP4 · PARTLY CLOUDY"],
        ["MAR 28-30", "21:00 - 00:30", "KP5 · MOONSET 21:40"],
    ]
    b.table(50, 436, [110, 170, 260], 18, cells, header=True,
            fill="#101a30", stroke="#33456b", tcolor="#c9d6ea", size=8, font=0)

    return b.build()


if __name__ == "__main__":
    from common import verify
    verify(build_doc, "r6", frames=(0.0,))
