"""r1 — Shack garden growth card (ANIMATED).

PRE-FLIGHT CHECKLIST (guide section 1)
--------------------------------------
Subject -> motif silhouette phrase: "three soil patches holding seed-mound, two-leaf sprout and a
bloomed stem with an eight-petal flower; arcing sun above; month strip below".
Canvas: Builder(640, 560). All layout math below uses exactly these numbers.
Zones (>=8 px from every edge):
  - title band      y 12..56   (title y=32 tsize 17, subtitle y=50 tsize 9)
  - sky/main zone   x 16..624, y 60..472 (sun arc, hills, plants)
  - timeline strip  x 16..624, y 496..536 (12 month cells, tick lines, labels)
Techniques chosen (>=3 non-trivial, guide section 3 recipes):
  1. gradient sky backdrop      — lingrad full-canvas rect           ~30 B
  2. radial glow sun            — radgrad + circle (+soft halo stop) ~45 B
  3. layered silhouettes        — back hill polygon + soil band      ~25 B
  4. symbol def + use           — 8-petal flower via repeat-in-symbol ~60 B
  5. animation                  — timeline(12s) + obj/track x3: sun rot,
                                   stage-glow tx, month-cursor tx     ~120 B
Byte budget estimate: ~1.4 KB total (colors ~140 B + geometry/text remainder).
Table plan: no TABLE op; month labels are TEXT ops centered per cell (50.67 px cells), size=9.
State-reset plan: stems drawn width=4 (stream 8); explicit style(width=1) after each thick-stroke
group and before every text op; every text/table call passes explicit size/font/tcolor/align.
Data check: no callsigns used; location reference "Newington CT" only in subtitle.

Animation design (verified against render.py OBJ handling):
  obj(1, pivot=(320,470)) sun drawn at (320,160); track rot -50 -> +50 deg over 12 s => arc across sky.
  obj(3, pivot=(320,402)) soft glow ellipse; tx keys hold -170 / 0 / +170 in thirds (stage highlight).
  obj(2, pivot=(41,487)) red cursor triangle above month strip; tx 0 -> 557 over 12 s.
"""

FRAMES = (0.0, 6.0, 12.0)


def build_doc():
    from scribe.builder import Builder
    b = Builder(640, 560)

    # ---- palette (define once, reuse) ------------------------------------
    sky_top, sky_mid, sky_low = "#3f87b5", "#9fd3e8", "#dcefd2"
    ink_dark, ink_soft = "#1d3b2a", "#55704f"
    hill_back, soil_front = "#9cc08b", "#5d8a4a"
    patch, mound, seed_f, seed_s = "#3e2f23", "#4a3826", "#d9b23c", "#6b5316"
    stem_c, leaf_f, leaf_s = "#2f6b2c", "#3f7d3a", "#2c5e29"
    petal, core_f, core_s = "#e26a9e", "#f2c14e", "#b98a1e"
    strip_f, strip_s, tick_c, label_c = "#eef3e2", "#7a8b6f", "#a8b394", "#44523c"
    cursor_c = "#c0392b"
    sun_core, sun_ring = "#ffcf3f", "#e8a912"

    # ---- sky: full-canvas gradient rect (exempt from edge audit) ----------
    g_sky = b.lingrad(0, 0, 640, 560, [(0.0, sky_top), (0.62, sky_mid), (1.0, sky_low)])
    b.rect(0, 0, 640, 560, fill=g_sky, stroke="none")

    # ---- title band --------------------------------------------------------
    b.style(width=1)
    b.text(320, 32, "SHACK GARDEN — SEED TO BLOOM", size=17, font=3, tcolor=ink_dark, align="c")
    b.text(320, 50, "GROWTH TIMELINE · NEWINGTON CT GARDEN PLOT 3", size=9, font=0,
           tcolor=ink_soft, align="c")

    # ---- sun (animated arc) -------------------------------------------------
    g_halo = b.radgrad(320, 160, 40, [(0.0, "#fff8dc"), (0.55, "#ffe9a0"), (1.0, "#ffd75e00")])
    with b.obj(1, (320, 470)):
        b.circle(320, 160, 34, fill=g_halo, stroke="none")
        b.style(width=1)
        b.circle(320, 160, 15, fill=sun_core, stroke=sun_ring, width=1)

    # ---- ground: back hill + front soil band (layered silhouettes) ----------
    b.polyline([(16, 404), (90, 382), (180, 372), (270, 388), (360, 378),
                (450, 368), (540, 384), (624, 376), (624, 472), (16, 472)],
               fill=hill_back, stroke="none")
    b.rect(16, 430, 608, 42, fill=soil_front, stroke="none")

    # ---- stage highlight glow (animated) — drawn behind the plants ----------
    g_glow = b.radgrad(320, 396, 72, [(0.0, "#eaf7bd"), (0.55, "#d9f2a6"), (1.0, "#d9f2a600")])
    with b.obj(3, (320, 402)):
        b.ellipse(320, 396, 58, 70, fill=g_glow, stroke="none")

    # ---- soil patches --------------------------------------------------------
    for px in (150, 320, 490):
        b.ellipse(px, 437, 48, 7, fill=patch, stroke="none")

    # ---- stage 1: seed mound (x=150) -----------------------------------------
    b.ellipse(150, 436, 18, 8, fill=mound, stroke="none")
    b.ellipse(150, 429, 5, 7, fill=seed_f, stroke=seed_s, width=1)

    # ---- stage 2: sprout (x=320) ----------------------------------------------
    p = b.path(320, 436, stroke=stem_c, width=4, fill="none")
    p.cubic((318, 424), (322, 410), (320, 400))
    p.end(stroke=True)
    b.style(width=1)   # reset after thick stem before leaf strokes/text
    for sx in (-1, 1):
        p = b.path(320 + 0 * sx, 412, fill=leaf_f, stroke=leaf_s, width=1)
        p.cubic((320 - 15 * sx, 410), (320 - 23 * sx, 400), (320 - 20 * sx, 390))
        p.cubic((320 - 10 * sx, 391), (320 - 2 * sx, 400), (320, 412))
        p.close()
        p.end(fill=True)

    # ---- stage 3: bloom (x=490) -------------------------------------------------
    p = b.path(490, 436, stroke=stem_c, width=4, fill="none")
    p.cubic((486, 414), (495, 392), (490, 370))
    p.cubic((487, 358), (490, 352), (490, 347))
    p.end(stroke=True)
    b.style(width=1)   # reset after thick stem
    for ly, s in ((406, 1.0), (378, 0.72)):          # two leaf pairs down the stem
        for sx in (-1, 1):
            p = b.path(490, ly, fill=leaf_f, stroke=leaf_s, width=1)
            p.cubic((490 - 15 * s * sx, ly - 2), (490 - 23 * s * sx, ly - 12),
                    (490 - 20 * s * sx, ly - 22))
            p.cubic((490 - 10 * s * sx, ly - 21), (490 - 2 * sx, ly - 12), (490, ly))
            p.close()
            p.end(fill=True)

    # flower head: symbol = 8 petals via repeat + center disc
    sym = b.symbol(2)   # sub-canvas; draw on it directly (no context manager)
    with sym.repeat(8, drot_deg=45):
        sym.ellipse(0, -12, 5, 9, fill=petal, stroke="none")
    sym.circle(0, 0, 6, fill=core_f, stroke=core_s, width=1)
    b.use(2, 490, 344)

    # ---- stage labels on the soil band -----------------------------------------
    # parent iter-3: solid chip behind each label — glow core drops focused-label
    # contrast to ~2.3:1 (measured at pixels, all 3 frames); chip keeps >=5:1 in every frame
    from scribe.hershey import advance_width
    b.style(width=1)
    for px, lab in ((150, "SEED"), (320, "SPROUT"), (490, "BLOOM")):
        w = int(advance_width(0, lab, 9))
        b.rect(px - w // 2 - 6, 448, w + 12, 17, r=3, fill="#46703a", stroke="none")
        b.text(px, 460, lab, size=9, font=0, tcolor="#f2f7ea", align="c")

    # ---- timeline strip -----------------------------------------------------------
    b.rect(16, 496, 608, 40, fill=strip_f, stroke=strip_s, width=1)
    cell = 608 / 12.0
    for i in range(1, 12):
        x = 16 + cell * i
        b.line(x, 496, x, 504, stroke=tick_c, width=1)
    months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
              "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    b.style(width=1)
    for i, m in enumerate(months):
        b.text(16 + cell * (i + 0.5), 524, m, size=9, font=0, tcolor=label_c, align="c")

    # ---- month cursor (animated) ----------------------------------------------------
    with b.obj(2, (41, 487)):
        b.polygon([(33, 481), (49, 481), (41, 493)], fill=cursor_c, stroke="none")

    # ---- animation timeline ---------------------------------------------------------
    b.timeline(12.0, fps=10, loop=True)
    b.track(1, "rot", [(0.0, -50.0), (12.0, 50.0)], ease="linear")
    b.track(3, "tx", [(0.0, -170), (4.0, -170), (5.0, 0), (8.0, 0), (9.0, 170), (12.0, 170)],
            ease="linear")
    b.track(2, "tx", [(0.0, 0), (12.0, 557)], ease="linear")

    return b.build()


if __name__ == "__main__":
    from common import verify
    verify(build_doc, "r1", frames=FRAMES)
