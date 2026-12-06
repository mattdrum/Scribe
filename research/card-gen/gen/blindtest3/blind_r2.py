"""r2 — Storm tracking dashboard (ANIMATED).

PRE-FLIGHT CHECKLIST (guide section 1)
--------------------------------------
Subject -> motif silhouette phrase: "circular PPI radar scope with three range rings and a green/yellow/red
precipitation echo blob drifting across them; vertical rain-gauge tube with a sliding pointer; semicircle
barometer dial with needle".
Canvas: Builder(640, 520). All layout math below uses exactly these numbers.
Zones (>=8 px from every edge):
  - title band     y 12..56   (title y=30 tsize 17, subtitle y=48 tsize 9)
  - radar scope    center (205,285), r=170 -> x 35..375, y 115..455
  - right column   x 400..624: rain gauge tube x 428..458 y 110..330 + scale;
                   barometer dial center (540,180) r=52; legend block y 360..430
Techniques chosen (>=3 non-trivial):
  1. radial gradient scope glow   — radgrad dark-green scope disc          ~35 B
  2. repeat context x12           — degree ticks around scope center        ~35 B
  3. markers (arrow end) + dash   — dashed drift-vector with arrowhead      ~20 B
  4. animation                    — timeline(12s loop) + obj/track x5: echo
                                   tx+ty drift, sweep-beam rot (cycle),
                                   gauge water ty rise + pointer ty          ~160 B
Byte budget estimate: ~1.6 KB total.
Table plan: no TABLE op; scale labels and legend are TEXT ops with explicit size=.
State-reset plan: dash=(6,4) set for drift vector then reset dash=(); markers(end="arrow")
then reset b.markers() (defaults 0/0); all strokes width<=2 (stream <=4, under warn threshold);
every text op passes size/font/tcolor explicitly. Clip used only inside a group() so CLIPRECT
state pops automatically. No ALPHA state — translucency via 8-digit hex colors.
Data check: fictional "SIMULATED DATA" label; location Newington CT / FN31pr only.

Animation design (render.py OBJ semantics: tx/ty add to all points; rot about pivot):
  obj(4, pivot=(150,240)) echo blob drawn in absolute coords near (150,240);
      track tx 0->90, ty 0->60 over 12 s (drift SE across the rings).
  obj(5, pivot=(205,285)) sweep line from center to r=165; track rot 0->360 cycle=True.
  obj(6, pivot=(443,328)) water rect covering full tube interior + pointer marker at its top edge;
      clip_rect over the tube; track ty 139 -> 104 -> 64 (level 3.6mm -> 5.2mm -> 7.0mm).
"""

FRAMES = (0.0, 6.0, 12.0)

import math as _m   # dial tick trig


def build_doc():
    from scribe.builder import Builder
    b = Builder(640, 520, bg="#101820")

    # ---- palette -------------------------------------------------------------
    title_c, sub_c = "#e8f0f2", "#8fa5b0"
    scope_edge, ring_c, cross_c = "#2f5c49", "#24523e", "#1d3f30"
    tick_c, range_lbl = "#3f7a5f", "#4f7a63"
    echo_out, echo_mid, echo_core = "#2f9e5b", "#d8c23a", "#d84a3a"
    sweep_c = "#7fe0a8"
    vec_c = "#bfe8d0"
    tube_edge, water_c = "#8fa5b0", "#3f7fb5"
    dial_edge, tick_d, needle_c = "#3f6274", "#5f8ba1", "#e05a4a"
    ok_c = "#7fe0a8"

    # ---- title band -------------------------------------------------------------
    b.style(width=1)
    b.text(320, 30, "STORM TRACKING DASHBOARD", size=17, font=3, tcolor=title_c, align="c")
    b.text(320, 48, "DOPPLER PPI · NEWINGTON CT FN31pr · SIMULATED DATA", size=9,
           font=0, tcolor=sub_c, align="c")

    # ---- radar scope -----------------------------------------------------------------
    g_scope = b.radgrad(205, 285, 170, [(0.0, "#0e3123"), (0.75, "#0a2419"), (1.0, "#071a12")])
    b.circle(205, 285, 170, fill=g_scope, stroke=scope_edge, width=2)
    for rr in (55, 110, 165):
        b.circle(205, 285, rr, fill="none", stroke=ring_c, width=1)
    b.line(40, 285, 370, 285, stroke=cross_c, width=1)          # horizontal axis
    b.line(205, 285 - 165, 205, 285 + 165, stroke=cross_c, width=1)   # vertical axis

    # degree ticks every 30 deg: group to scope center so repeat-rotation works
    with b.group(translate=(205, 285)):
        with b.repeat(12, drot_deg=30):
            b.line(0, -169, 0, -160, stroke=tick_c, width=1)
    for rr, lab in ((55, "5"), (110, "10"), (165, "15")):
        b.text(209, 285 - rr + 10, lab, size=7, font=0, tcolor=range_lbl, align="l")

    # ---- precipitation echo (animated drift) ---------------------------------------------
    with b.obj(4, (150, 240)):
        p = b.path(fill=echo_out, stroke="#7fe0a8", width=1)
        p.move(108, 238)
        p.catmull([(118, 208), (146, 192), (178, 198), (196, 222), (190, 254),
                   (166, 272), (134, 268)], closed=True)
        p.end(fill=True)
        p = b.path(fill=echo_mid, stroke="none")
        p.move(128, 236)
        p.catmull([(136, 216), (158, 208), (176, 222), (172, 246), (152, 256)], closed=True)
        p.end(fill=True)
        b.circle(152, 232, 9, fill=echo_core, stroke="none")

    # ---- drift vector: dashed line + arrowhead (stateful ops — reset after) -----------------
    b.style(dash=(6, 4), width=1)
    b.markers(end="arrow", size=8)
    b.line(97, 198, 150, 240, stroke=vec_c, width=1)
    b.markers()          # reset marker state (persists until changed!)
    b.style(dash=())     # clear dash for everything after

    # ---- sweep beam (animated rotation, clipped by its own length < scope r) ------------------
    with b.obj(5, (205, 285)):
        b.line(205, 285, 205, 120, stroke=sweep_c, width=2)

    # ---- rain gauge ---------------------------------------------------------------------------
    b.text(443, 100, "RAIN GAUGE (MM)", size=9, font=0, tcolor=sub_c, align="c")
    b.rect(428, 110, 30, 220, fill="#0c141a", stroke=tube_edge, width=1)

    # water column + surface line inside a clip; group() pops the CLIPRECT state afterwards
    with b.group():
        b.clip_rect(430, 112, 26, 216)
        with b.obj(6, (443, 328)):
            b.rect(430, 112, 26, 216, fill=water_c, stroke="none")
            b.line(430, 112, 456, 112, stroke="#cfe8ff", width=2)   # water surface line
    # pointer marker: separate object (a clip would swallow it), identical ty track;
    # sits left of the tube, tip pointing at the wall so it never covers the scale
    with b.obj(7, (443, 328)):
        b.polygon([(419, 106), (419, 118), (427, 112)], fill="#cfe8ff", stroke="none")

    # scale: ticks + labels every mm / 2mm on the right of the tube
    for L in range(0, 11):
        y = 330 - 22 * L
        b.line(458, y, 463 if L % 2 else 466, y, stroke=tube_edge, width=1)
    for L in range(0, 11, 2):
        b.text(470, 330 - 22 * L + 3, str(L), size=7, font=0, tcolor=sub_c, align="l")

    # ---- barometer dial ---------------------------------------------------------------------------
    b.arc(540, 180, 52, start_deg=180, sweep_deg=180, stroke=dial_edge, width=2, fill="none")
    for ang in range(180, 361, 22):   # nine ticks across the upper semicircle
        a = _m.radians(ang)
        x1, y1 = 540 + 46 * _m.cos(a), 180 + 46 * _m.sin(a)
        x2, y2 = 540 + 52 * _m.cos(a), 180 + 52 * _m.sin(a)
        b.line(x1, y1, x2, y2, stroke=tick_d, width=1)
    b.text(540 - 62, 192, "980", size=7, font=0, tcolor=sub_c, align="r")
    b.text(540 + 62, 192, "1040", size=7, font=0, tcolor=sub_c, align="r")
    # needle at 1013 hPa: fraction (1013-980)/60 = 0.55 -> angle 180+0.55*180 = 279 deg
    a = _m.radians(279)
    b.line(540, 180, 540 + 40 * _m.cos(a), 180 + 40 * _m.sin(a), stroke=needle_c, width=2)
    b.circle(540, 180, 4, fill="#e8f0f2", stroke="none")
    b.text(540, 246, "BAROMETER", size=9, font=0, tcolor=sub_c, align="c")
    b.text(540, 262, "1013 hPa · STEADY", size=10, font=0, tcolor=ok_c, align="c")

    # ---- echo intensity legend -------------------------------------------------------------------------
    lx = 418
    for i, (col, lab) in enumerate(((echo_out, "LIGHT"), (echo_mid, "MOD"), (echo_core, "HEAVY"))):
        x = lx + i * 72
        b.rect(x, 360, 14, 14, fill=col, stroke="none")
        b.text(x + 20, 371, lab, size=8, font=0, tcolor=sub_c, align="l")

    # ---- animation timeline ---------------------------------------------------------------------------------
    b.timeline(12.0, fps=10, loop=True)
    b.track(4, "tx", [(0.0, 0), (12.0, 90)], ease="linear")
    b.track(4, "ty", [(0.0, 0), (12.0, 60)], ease="linear")
    b.track(5, "rot", [(0.0, 0.0), (12.0, 360.0)], ease="linear", cycle=True)
    b.track(6, "ty", [(0.0, 139), (6.0, 104), (12.0, 64)], ease="linear")
    b.track(7, "ty", [(0.0, 139), (6.0, 104), (12.0, 64)], ease="linear")

    return b.build()


if __name__ == "__main__":
    from common import verify
    verify(build_doc, "r2", frames=FRAMES)
