"""Round 2 — 12 completely new SCRIBE cards (fresh subjects/layouts/motifs).

Rules: fictional X-suffix calls only (W1AW, K2XYZ, WA4XAB, KA0XTT, W1QTH);
location Newington CT / FN31pr; no other real places or grids; no bitmaps —
every motif is draw commands. No tidal/station/tide-chart themes.

Run: .venv-scribe/bin/python research/card-gen/gen/round2_cards.py
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, ".")
from scribe.builder import Builder                      # noqa: E402
from scribe.format import encode, as_file, decode       # noqa: E402
from scribe.render import render_png                    # noqa: E402

BASE = os.path.join(os.path.dirname(__file__), "out")
os.makedirs(BASE, exist_ok=True)


def _pt(cx, cy, r, deg):
    a = math.radians(deg)
    return (cx + r * math.cos(a), cy + r * math.sin(a))


def _arrowhead(b, x1, y1, x2, y2, size=9, color="#ffffff"):
    """Manual arrowhead polygon at the end of a line (no markers API needed)."""
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1.0
    ux, uy = dx / n, dy / n
    px, py = -uy, ux
    b.polygon([(x2, y2), (x2 - size * ux + size * 0.55 * px, y2 - size * uy + size * 0.55 * py),
               (x2 - size * ux - size * 0.55 * px, y2 - size * uy - size * 0.55 * py)],
              fill=color, stroke="none")


# ---------------------------------------------------------------- n1 POTA roundel
def n1():
    b = Builder(640, 520, bg="#f7f3e8")
    cx, cy = 190, 265
    for k in range(24):                                  # sunburst rays
        a = k * 15
        p1, p2 = _pt(cx, cy, 100, a), _pt(cx, cy, 158, a)
        b.line(p1[0], p1[1], p2[0], p2[1], stroke="#d9a441", width=3)
    b.circle(cx, cy, 96, fill="#2e7d4f")
    b.circle(cx, cy, 82, fill="none", stroke="#f7f3e8", width=2)
    b.text(cx, cy - 18, "POTA", size=24, align="c", tcolor="#ffffff")
    b.text(cx, cy + 8, "Fictional State Park", size=10, align="c", tcolor="#e9f5ec")
    b.text(cx, cy + 26, "FN31pr · Newington CT", size=9, align="c", tcolor="#cfe8d8")
    b.style(fill="none", stroke="#9a8f6f", width=1, tcolor="#3d3524")
    b.table(420, 100, [70, 130], 30,
            [["Field", "Value"], ["Operator", "W1AW"], ["Grid", "FN31pr"],
             ["Location", "Newington CT"], ["Date", "2026-10-17"],
             ["Time", "1400–1600Z"], ["Bands", "2m FM, 20m SSB"]], size=9)
    b.text(320, 38, "POTA Activation — Fictional State Park", size=14, align="c")
    b.text(320, 496, "First contact of the hike: a very opinionated squirrel.",
           size=9, align="c", tcolor="#7a6f57")
    return b.build()


# ------------------------------------------------------------ n2 satellite pass
def n2():
    rnd = random.Random(7)
    b = Builder(640, 520, bg="#0b1026")
    for _ in range(70):                                  # starfield
        x, y = rnd.randint(15, 625), rnd.randint(60, 500)
        c = ["#3a4a8f", "#8fa3ff", "#ffffff"][rnd.randint(0, 2)]
        b.circle(x, y, rnd.choice([1, 1, 2]), fill=c)
    b.ellipse(320, 250, 262, 92, fill="none", stroke="#4d7cfe", width=2)   # orbit
    s = _pt(320, 250, 262, -35)                          # satellite + heading arrow
    e = _pt(320, 250, 262, -28)
    b.line(s[0], s[1], e[0], e[1], stroke="#ffd166", width=2)
    _arrowhead(b, s[0], s[1], e[0], e[1], color="#ffd166")
    b.circle(s[0], s[1], 5, fill="#ffd166")
    pts = []                                            # elevation curve (below orbit)
    for i in range(49):
        t = i / 48.0
        el = 72 * math.sin(math.pi * t)
        pts.append((80 + t * 480, 470 - el * 0.83))
    b.polyline(pts, stroke="#6fe3c1", width=2)
    b.text(80, 486, "AOS 21:43Z", size=9, tcolor="#6fe3c1")
    b.text(560, 486, "LOS 22:07Z", size=9, align="r", tcolor="#6fe3c1")
    b.text(320, 400, "max el 72°", size=10, align="c", tcolor="#6fe3c1")
    b.style(fill="#1c2b52", stroke="#4d7cfe", width=1, tcolor="#eaf0ff")
    b.table(40, 70, [85, 100, 95, 75], 26,
            [["Pass", "AOS", "Max El", "LOS"], ["FOO-42", "21:43Z", "72°", "22:07Z"],
             ["FOO-42", "+1d 09:51Z", "68°", "10:15Z"]], size=9)
    b.text(320, 36, "Satellite pass — K2XYZ home (Newington CT, FN31pr)",
           size=13, align="c", tcolor="#ffffff")
    return b.build()


# ------------------------------------------------------------- n3 SDR waterfall
def n3():
    b = Builder(640, 520, bg="#101418")
    b.rect(40, 70, 340, 330, fill="#0a0e14", stroke="#2c3540", width=1)
    ramp = ["#0a1630", "#123a6b", "#1f6f8b", "#7fb069", "#ffd166", "#fff3c4"]

    def noise(i):
        v = math.sin(i * 12.9898) * 43758.5453
        return abs(v - int(v))

    for i in range(66):                                  # waterfall rows (params, not pixels)
        v = noise(i) * 0.5 + 0.12 + 0.3 * max(0.0, math.sin(i * 0.21))
        b.rect(41, 71 + i * 5, 338, 5, fill=ramp[min(5, int(v * 6))])
    for bx in (120, 235, 330):                           # signal blips
        b.line(bx, 90, bx, 230, stroke="#ffef9f", width=2)
    for k in range(8):                                   # frequency axis
        x = 41 + k * (338 / 7.0)
        b.line(x, 400, x, 406, stroke="#5c6b7a", width=1)
    b.text(41, 412, "146.0 MHz", size=8, tcolor="#5c6b7a")
    b.text(379, 412, "146.7 MHz", size=8, align="r", tcolor="#5c6b7a")
    b.style(fill="#1f6f8b", stroke="#4a5a6a", width=1, tcolor="#dfe7ee")
    b.table(400, 90, [95, 115], 28,
            [["Setting", "Value"], ["Receiver", "Fictional RX"], ["Gain", "Auto"],
             ["BW", "2.4 kHz"], ["Mode", "FM / WFM"]], size=9)
    b.text(230, 46, "WA4XAB SDR morning scan — 146 MHz", size=13, align="c", tcolor="#ffffff")
    b.text(512, 250, "Signal of the day:", size=9, tcolor="#ffd166")
    b.text(512, 268, "espresso machine,", size=9, tcolor="#ffd166")
    b.text(512, 286, "−120 dBm.", size=9, tcolor="#ffd166")
    return b.build()


# ---------------------------------------------------------- n4 astro session
def n4():
    rnd = random.Random(21)
    b = Builder(640, 520, bg="#0d0a1f")
    for _ in range(50):
        b.circle(rnd.randint(15, 625), rnd.randint(15, 505), rnd.choice([1, 1, 2]),
                 fill=["#4b3f72", "#8d7bc0"][rnd.randint(0, 1)])
    star = [(90, 120), (160, 90), (230, 130), (200, 200), (280, 240),   # "The Pretzel"
            (250, 310), (170, 330), (140, 250)]
    for i in range(len(star) - 1):
        b.line(*star[i], *star[i + 1], stroke="#b39ddb", width=1)
    for (x, y) in star:
        b.circle(x, y, rnd.choice([2, 3, 4]), fill="#ffffff")
    b.text(185, 360, "The Pretzel (fictional asterism)", size=9, align="c", tcolor="#b39ddb")
    b.style(fill="#2a2350", stroke="#6a5f9e", width=1, tcolor="#e8e2ff")
    b.table(340, 100, [110, 180], 28,
            [["Item", "Detail"], ["Target", "Pretzel Nebula (fictional)"],
             ["Coords", "10h 22m / +47°"], ["Exposure", "6 × 300 s @ ISO 800"],
             ["Scope", "Fictional 8-inch f/5.9"]], size=9)
    b.text(320, 36, "Astro imaging session — K2XYZ dark-sky night", size=13, align="c",
           tcolor="#ffd166")
    b.text(320, 498, "Seeing: 4/5 · moon: none · coffee: 3 cups.", size=9, align="c",
           tcolor="#8d7bc0")
    return b.build()


# ------------------------------------------------------------- n5 RC race day
def n5():
    b = Builder(640, 520, bg="#fff8e1")
    b.rect(60, 90, 300, 300, r=70, fill="none", stroke="#d62828", width=14)   # track loop
    for k in range(6):                                   # start/finish checker strip
        b.rect(150 + (k % 3) * 22, 78 + (k // 3) * 12, 22, 12,
               fill="#111111" if k % 2 == 0 else "#ffffff")
    for r in range(3):                                   # checkered flag motif
        for c in range(5):
            b.rect(470 + c * 16, 80 + r * 16, 16, 16,
                   fill="#111111" if (r + c) % 2 == 0 else "#ffffff")
    b.line(466, 76, 466, 150, stroke="#8d5524", width=3)
    b.style(fill="none", stroke="#c9b98a", width=1, tcolor="#4a3d22")
    b.table(388, 190, [88, 54, 100], 28,
            [["Driver", "Car", "Lap"], ["K2XYZ", "#7", "0:42.8"],
             ["WA4XAB", "#21", "0:43.5"], ["KA0XTT", "#99", "0:44.1"]], size=9)
    b.text(320, 46, "RC Club Race Day — Newington Common (FN31pr)", size=13, align="c")
    b.text(320, 470, "Fastest pit stop: W1AW — 4 seconds and a soggy towel.",
           size=9, align="c", tcolor="#8a6d3b")
    return b.build()


# ------------------------------------------------------ n6 Valentine's QSL heart
def n6():
    b = Builder(640, 520, bg="#fff0f3")
    b.circle(170, 235, 58, fill="#e63956")               # heart: two circles + triangle
    b.circle(282, 235, 58, fill="#e63956")
    b.polygon([(114, 262), (338, 262), (226, 402)], fill="#e63956", stroke="none")
    for i, s in enumerate((0.45, 0.3, 0.4)):            # tiny hearts top-right
        hx, hy = 470 + i * 80, 110
        k = s / 0.45
        b.circle(hx - 9 * k, hy, 12 * k, fill="#f4a3b6")
        b.circle(hx + 9 * k, hy, 12 * k, fill="#f4a3b6")
        b.polygon([(hx - 18 * k, hy + 8), (hx + 18 * k, hy + 8), (hx, hy + 34 * k)],
                  fill="#f4a3b6", stroke="none")
    b.text(226, 440, "RST 599 — love at first contact.", size=14, align="c", tcolor="#a4133c")
    b.style(fill="none", stroke="#e0a8b4", width=1, tcolor="#7a2536")
    b.table(440, 200, [70, 105], 28,
            [["Field", "Value"], ["From", "W1AW"], ["To", "K2XYZ"],
             ["Date", "2027-02-14"], ["Time", "18:14Z"], ["Band", "40 m SSB"]], size=9)
    b.text(320, 46, "Valentine's QSL — a contact worth keeping", size=14, align="c")
    b.text(320, 496, "QSY to the kitchen for cocoa.", size=9, align="c", tcolor="#b76e79")
    return b.build()


# ----------------------------------------------------- n7 St. Patrick's green band
def n7():
    b = Builder(640, 520, bg="#f0fff4")
    for a in (90, 210, 330):                             # shamrock: three circles + stem
        px, py = _pt(185, 225, 42, a)
        b.circle(px, py, 46, fill="#2e8b57")
    b.line(185, 235, 185, 330, stroke="#256d45", width=12)
    b.text(185, 360, "luck is a function of band choice", size=9, align="c", tcolor="#2e8b57")
    b.style(fill="none", stroke="#9ecfae", width=1, tcolor="#1f5c3d")
    b.table(350, 110, [85, 120, 75], 28,
            [["QSO", "Mode", "RST"], ["WA4XAB", "7.130 phone", "59/59"],
             ["K2XYZ", "7.074 USB", "57/57"], ["W1AW", "7.185 LSB", "59/59"]], size=9)
    b.text(320, 46, "St. Patrick's Day — the greenest band is 40 m", size=13, align="c")
    b.text(320, 496, "Clover count in the shack: 0 (the cat disagrees).",
           size=9, align="c", tcolor="#5a8f6e")
    return b.build()


# -------------------------------------------------------- n8 Halloween pumpkin POTA
def n8():
    b = Builder(640, 520, bg="#1a1026")
    rnd = random.Random(31)
    for _ in range(40):
        b.circle(rnd.randint(15, 625), rnd.randint(15, 505), 1, fill="#4a3b63")
    b.ellipse(130, 300, 58, 70, fill="#e85d04")          # pumpkin lobes (outer first)
    b.ellipse(270, 300, 58, 70, fill="#e85d04")
    b.ellipse(200, 300, 62, 74, fill="#f77f00")
    b.line(200, 226, 192, 200, stroke="#3a5a40", width=8)   # stem
    b.polygon([(165, 285), (185, 285), (175, 305)], fill="#1a1026")     # eyes
    b.polygon([(215, 285), (235, 285), (225, 305)], fill="#1a1026")
    for i in range(4):                                   # zigzag mouth
        x = 160 + i * 20
        b.polygon([(x, 330), (x + 20, 330), (x + 10, 348)], fill="#1a1026")
    b.style(fill="#33204a", stroke="#6b5a8a", width=1, tcolor="#efe6f7")
    b.table(350, 120, [80, 65, 134], 28,
            [["Call", "Time", "Note"], ["K2XYZ", "23:59Z", "said “boo” on 20 m"],
             ["WA4XAB", "22:14Z", "costume: foil tape"],
             ["W1AW", "21:02Z", "glow sticks"]], size=9)
    b.text(320, 46, "Halloween POTA — Fictional Old Orchard (FN31pr)", size=13, align="c",
           tcolor="#ffd166")
    b.text(320, 498, "No ghosts were QSO'd.", size=9, align="c", tcolor="#b5838d")
    return b.build()


# --------------------------------------------------------------- n9 coffee break
def n9():
    b = Builder(640, 520, bg="#f3ead8")
    b.rect(120, 230, 130, 110, r=12, fill="#6f4e37")     # mug body
    b.arc(258, 285, 34, -75, 150, stroke="#6f4e37", width=12)      # handle
    for sx in (150, 185):                                # steam wisps
        p = b.path(sx, 215, stroke="#b7a99a", width=3)
        p.cubic((sx - 12, 195), (sx + 12, 180), (sx - 6, 158))
        p.end()
    b.style(fill="none", stroke="#cbb79a", width=1, tcolor="#5a4632")
    b.table(80, 370, [60, 60, 58, 140], 28,
            [["Time", "Dose", "Yield", "QRM"], ["07:05", "18 g", "36 g", "−inf dB (quiet)"],
             ["12:30", "20 g", "40 g", "espresso machine"]], size=9)
    b.text(320, 46, "Shack coffee log — WA4XAB", size=13, align="c")
    b.text(320, 495, "The espresso machine is the loudest transmitter in the shack.",
           size=9, align="c", tcolor="#8a6d5b")
    return b.build()


# ----------------------------------------------------------------- n10 kite day
def n10():
    b = Builder(640, 520, bg="#cdeffd")
    b.circle(560, 90, 34, fill="#ffd166")                # sun
    b.line(40, 470, 600, 470, stroke="#7fb069", width=3)  # ground
    b.polygon([(300, 150), (372, 235), (300, 320), (228, 235)],      # kite diamond
              fill="#ef476f", stroke="#ffffff", width=2)
    b.line(300, 150, 300, 320, stroke="#ffffff", width=1)
    b.line(228, 235, 372, 235, stroke="#ffffff", width=1)
    p = b.path(300, 320, stroke="#ef476f", width=2)      # wavy tail
    for i in range(4):
        p.quad((300 + (18 if i % 2 else -18), 320 + i * 26 + 13), (300, 320 + (i + 1) * 26))
    p.end()
    for i in range(3):                                   # bows on the tail
        bx = 300 + (10 if i % 2 else -10)
        b.polygon([(bx, 352 + i * 52), (bx + 9, 348 + i * 52), (bx + 9, 356 + i * 52)],
                  fill=["#ffd166", "#06d6a0", "#118ab2"][i], stroke="none")
    b.line(70, 140, 162, 140, stroke="#33415c", width=3)   # wind arrow
    _arrowhead(b, 70, 140, 178, 140, color="#33415c")
    b.text(70, 126, "wind 12 kt NW", size=9, tcolor="#33415c")
    b.style(fill="none", stroke="#8fb8d8", width=1, tcolor="#274b63")
    b.table(366, 200, [78, 100, 88], 28,
            [["Flyer", "Kite", "Alt"], ["K2XYZ", "Diamond red", "45 m"],
             ["WA4XAB", "Box blue", "38 m"], ["W1AW", "Delta yellow", "51 m"]], size=9)
    b.text(320, 46, "Kite day at Newington Common (FN31pr)", size=13, align="c")
    return b.build()


# -------------------------------------------------------- n11 birthday on the air
def n11():
    rnd = random.Random(55)
    b = Builder(640, 520, bg="#fff9e6")
    conf = ["#ef476f", "#ffd166", "#06d6a0", "#118ab2", "#9b5de5"]
    for _ in range(26):                                  # confetti (drawn, not pixels)
        x, y = rnd.randint(30, 610), rnd.randint(70, 200)
        if rnd.random() < 0.5:
            b.circle(x, y, 3, fill=rnd.choice(conf))
        else:
            b.rect(x - 3, y - 3, 6, 6, fill=rnd.choice(conf))
    b.rect(170, 300, 220, 84, r=8, fill="#f4a261")       # cake tiers
    b.rect(210, 240, 140, 60, r=8, fill="#e9c46a")
    for k in range(5):                                   # frosting drips
        b.circle(222 + k * 32, 240, 7, fill="#fff1d6")
    for i, cx in enumerate((240, 280, 320)):             # candles + flames
        b.rect(cx - 3, 204, 6, 36, fill=conf[i])
        b.ellipse(cx, 197, 5, 9, fill="#ffca3a")
        b.ellipse(cx, 199, 2.5, 5, fill="#ff9f1c")
    b.style(fill="none", stroke="#e0c98f", width=1, tcolor="#5a4a1f")
    b.table(410, 160, [118, 90], 28,
            [["Milestone", "QSOs"], ["Year 40 on air", "12,847"],
             ["Best band", "80 m"], ["Favorite mode", "FT8"]], size=9)
    b.text(320, 46, "K2XYZ turns 40 on the air — happy birthday!", size=14, align="c")
    b.text(320, 470, "Make a wish before the next QSO.", size=9, align="c", tcolor="#8a6d3b")
    return b.build()


# ---------------------------------------------------------- n12 NYE countdown card
def n12():
    b = Builder(640, 520, bg="#0d1b3d")
    rnd = random.Random(99)
    for _ in range(45):
        b.circle(rnd.randint(15, 625), rnd.randint(15, 505), 1, fill="#27407a")
    cx, cy = 165, 265                                    # clock face
    b.circle(cx, cy, 92, fill="none", stroke="#ffd166", width=4)
    for k in range(12):                                  # tick marks
        p1, p2 = _pt(cx, cy, 80, k * 30), _pt(cx, cy, 88, k * 30)
        b.line(p1[0], p1[1], p2[0], p2[1], stroke="#ffd166", width=2)
    h1 = _pt(cx, cy, 45, -75)                            # hands at ~11:59
    b.line(cx, cy, h1[0], h1[1], stroke="#ffffff", width=5)
    b.line(cx, cy, cx, cy - 78, stroke="#ffffff", width=4)
    b.circle(cx, cy, 5, fill="#ffd166")
    for bx, by, col in ((430, 130, "#ef233c"), (540, 250, "#ffd166"), (450, 360, "#06d6a0")):
        for k in range(16):                              # firework bursts
            p1, p2 = _pt(bx, by, 8, k * 22.5), _pt(bx, by, 42 + (k % 3) * 8, k * 22.5)
            b.line(p1[0], p1[1], p2[0], p2[1], stroke=col, width=2)
        b.circle(bx, by, 3, fill="#ffffff")
    b.style(fill="#1c2b52", stroke="#4d7cfe", width=1, tcolor="#eaf0ff")
    b.table(370, 428, [135, 80], 26,
            [["Event", "UTC"], ["Last QSO · W1AW", "23:59Z"],
             ["First QSO · KA0XTT", "00:01Z"]], size=9)
    b.text(320, 46, "Midnight on the air — 73 for 2027", size=14, align="c", tcolor="#ffd166")
    return b.build()


CARDS = {f"n{i}": globals()[f"n{i}"] for i in range(1, 13)}

if __name__ == "__main__":
    results = []
    for pid, fn in sorted(CARDS.items()):
        try:
            doc = fn()
            data = as_file(encode(doc))
            d2 = decode(data)
            info = {}
            render_png(d2, info=info)
            ok = not info.get("incomplete") and not info.get("warnings")
            with open(os.path.join(BASE, pid + ".sbrd"), "wb") as f:
                f.write(data)
            results.append({"id": pid, "valid": True, "bytes": len(data),
                            "render_clean": ok, "inc": info.get("incomplete"),
                            "warn": info.get("warnings")})
        except Exception as e:  # noqa: BLE001
            results.append({"id": pid, "valid": False, "err": f"{type(e).__name__}: {e}"})
    for r in results:
        print(json.dumps(r))
