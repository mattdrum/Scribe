"""Sample documents. Each generator takes a random.Random (for dictionary-training
variants) and returns a Builder. seed=None -> canonical sample."""
import math
import random
from scribe import Builder
from scribe.stdlib import STDLIB_IDS as SYM

CALLS = ["N1VEC", "K2QRP", "W3DX", "KD8ABC", "VE3XYZ", "G4ABC", "DL1XX", "JA1ZZ", "VK2AB",
         "KB1XYZ", "W9EM", "N7QQ", "AA4ZZ", "K0ABC", "WB6PDQ", "F5XYZ", "EA5HV", "PY2AA"]
MODES = ["SSB", "CW", "FT8", "VARA", "SSTV", "FM", "JS8", "RTTY", "PSK31"]
BANDS = ["3.573", "7.074", "14.230", "14.074", "21.340", "28.680", "50.313", "144.200", "10.136"]
PLACES = ["Boston, MA", "Denver, CO", "Austin, TX", "Ottawa, ON", "Leeds, UK", "Kyoto, JP",
          "Perth, WA", "Lyon, FR", "Seattle, WA"]
NAMES = ["Cameron", "Alice", "Bob", "Carol", "Dave", "Erin", "Frank", "Grace", "Heidi"]


def _r(rng):
    return rng or random.Random(1)


def qsl_fields(rng=None, canonical=True):
    if canonical:
        return ["K2QRP", "2026-12-02", "1432", "14.230", "SSTV", "59"]
    rng = _r(rng)
    return [rng.choice(CALLS), f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
            f"{rng.randint(0, 23):02d}{rng.randint(0, 59):02d}", rng.choice(BANDS),
            rng.choice(MODES), rng.choice(["59", "57", "599", "-12", "+03", "55", "449"])]


def draw_qsl(c, b, vals, use_fields=False, rng=None, call="N0SIM", name="Cameron",
             qth="Redford, TN  FN42", palette=None):
    """c: canvas (Builder or template); b: owning Builder (for gradients)."""
    rng = rng
    hue = palette or ("#0b1d51", "#5b2a86", "#ffd23f", "#ff6b35", "#3ec1d3")
    bg = b.lingrad(0, 0, 640, 512, [(0, hue[0]), (1, hue[1])])
    glow = b.radgrad(500, 110, 220, [(0, "#ffffff60"), (1, "#ffffff00")])
    callg = b.lingrad(0, 90, 0, 200, [(0, hue[2]), (1, hue[3])])
    c.rect(0, 0, 640, 512, fill=bg, stroke=None)
    c.circle(500, 110, 220, fill=glow, stroke=None)
    # aurora / wave flourish: smooth quadratic chain
    pts = [(x, 300) for x in range(80, 681, 40)]
    c.path(0, 300, stroke=hue[4], width=3, fill=None).quad((20, 270), (40, 300)).tquads(pts).end(fill=False)
    pts = [(x, 318) for x in range(80, 681, 40)]
    c.path(0, 318, stroke=hue[2], width=1.5).quad((20, 336), (40, 318)).tquads(pts).end(fill=False)
    # logo: tower + yagi + globe
    c.style(fill="#ffffff30", stroke="#ffffff", width=2.5)
    c.use(SYM["globe"], 592, 52, 1.3)
    c.style(fill=None, stroke=hue[2], width=3)
    c.use(SYM["tower"], 600, 395, 1.1)
    # callsign with shadow
    c.text(324, 196, call, size=100, align="c", font=1, tcolor="#00000080", width=14)
    c.text(320, 192, call, size=100, align="c", font=1, tcolor=callg, width=12)
    location = f"{name}  *  {qth}" if name else qth
    c.text(320, 240, location, size=20, align="c", font=0, tcolor="white", width=2.5)
    # info table
    hdr = ["TO RADIO", "DATE", "UTC", "MHz", "MODE", "RST"]
    row = [("F", i) for i in range(6)] if use_fields else vals
    c.table(50, 350, [100, 150, 60, 80, 70, 50], 34, [hdr, row], header=True,
            fill="#ffffffc0", stroke="white", width=1.5, tcolor="white", size=12)
    c.text(320, 470, "TNX FER QSO  -  73!", size=26, align="c", font=9, tcolor=hue[2], width=2.5)
    c.text(620, 500, "SCRIBE digital SSTV", size=9, align="r", font=0, tcolor="#ffffffa0", width=1)


def qsl(rng=None):
    if rng is None:
        b = Builder(640, 512)
        draw_qsl(b, b, qsl_fields())
        # template version for reuse experiments
        t = b.template(1)
        draw_qsl(t, b, None, use_fields=True)
        return b
    b = Builder(640, 512)
    hues = [("#0b1d51", "#5b2a86", "#ffd23f", "#ff6b35", "#3ec1d3"),
            ("#003d33", "#00796b", "#fff59d", "#ffb300", "#80deea"),
            ("#3e0000", "#b71c1c", "#ffffff", "#ffcc80", "#ffab91"),
            ("#102030", "#2050a0", "#e0f0ff", "#80c0ff", "#ffe080")]
    draw_qsl(b, b, qsl_fields(rng, False), call=rng.choice(CALLS), name=rng.choice(NAMES),
             qth=rng.choice(PLACES) + "  " + rng.choice(["FN42", "DM79", "EM10", "FN25", "IO93"]),
             palette=rng.choice(hues))
    return b


# --------------------------------------------------------------------- ICS-213
ICS_LABELS = ["TO (Name/Position)", "FROM (Name/Position)", "SUBJECT", "DATE", "TIME"]


def ics_values(rng=None, canonical=True):
    if canonical:
        return ["EOC Logistics / Section Chief", "Shelter 3 Manager / J. Ortiz",
                "Generator fuel and cots", "2026-12-02", "1515L",
                "Shelter 3 at Lincoln HS running on generator since 0900.",
                "Fuel remaining approx 6 hours. Request 50 gal diesel",
                "delivered before 2100. Also need 40 additional cots",
                "and 2 cases of bottled water. Current census 112,",
                "expected 150 by nightfall. Contact on 146.520 simplex",
                "or Winlink KD8ABC. All volunteers OK.",
                "J. Ortiz", "Shelter Manager", "Logistics accepts - ETA 1900", "M. Chen / Logistics"]
    rng = _r(rng)
    words = ("shelter fuel water cots generator request deliver ETA hours census road closed "
             "medical supplies volunteers net control relay status repeater power outage "
             "bridge flooding evacuate route north south crews staging area").split()

    def line():
        return " ".join(rng.choice(words) for _ in range(rng.randint(5, 9))).capitalize() + "."
    return ([f"{rng.choice(NAMES)} / {rng.choice(['EOC', 'Net Control', 'Logistics', 'Medical'])}",
             f"{rng.choice(NAMES)} / {rng.choice(['Shelter 1', 'Shelter 3', 'Field Team', 'Hospital'])}",
             " ".join(rng.choice(words) for _ in range(3)).title(),
             f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}", f"{rng.randint(0, 23):02d}{rng.randint(0, 59):02d}L"]
            + [line() for _ in range(6)]
            + [rng.choice(NAMES), rng.choice(["Manager", "Lead", "Coordinator"]),
               rng.choice(["Approved", "Copied - will advise", "Acknowledged"]), rng.choice(NAMES)])


def draw_ics(c, b, vals, use_fields=False):
    def V(i):
        return ("F", i) if use_fields else vals[i]

    def T(x, y, i, **st):
        if use_fields:
            c.field(x, y, i, **st)
        else:
            c.text(x, y, vals[i], **st)
    c.rect(0, 0, 640, 800, fill="white", stroke=None)
    c.rect(20, 20, 600, 54, fill="#1f3b73", stroke=None)
    c.text(320, 56, "GENERAL MESSAGE (ICS 213)", size=22, align="c", font=1, tcolor="white", width=2.5)
    c.table(20, 90, [200, 400], 34,
            [[ICS_LABELS[0], V(0)], [ICS_LABELS[1], V(1)], [ICS_LABELS[2], V(2)]],
            header=False, fill=None, stroke="black", width=1, tcolor="black", size=11)
    c.table(20, 202, [150, 150, 150, 150], 34,
            [["DATE", V(3), "TIME", V(4)]], header=False, size=11)
    c.rect(20, 252, 600, 300, fill=None, stroke="black", width=1)
    c.text(28, 272, "MESSAGE:", size=11, font=1, align="l", tcolor="black", width=1.5)
    c.style(dash=(2, 4), stroke="#9aa", width=1)
    for k in range(6):
        y = 310 + k * 36
        c.line(30, y + 6, 610, y + 6)
    c.style(dash=(), stroke="black")
    for k in range(6):
        T(34, 310 + k * 36, 5 + k, size=13, font=0, tcolor="#0a2a8a", width=1.5)
    c.table(20, 568, [200, 200, 200], 30,
            [["APPROVED BY", "POSITION/TITLE", "SIGNATURE"], [V(11), V(12), ""]],
            header=True, fill="#dde4f0", stroke="black", width=1, tcolor="black", size=11)
    c.text(20, 660, "REPLY:", size=11, font=1, width=1.5)
    T(90, 660, 13, size=13, font=0, tcolor="#0a2a8a", width=1.5)
    c.line(80, 668, 620, 668, stroke="black", width=1)
    c.text(20, 700, "REPLIED BY:", size=11, font=1, tcolor="black", width=1.5)
    T(130, 700, 14, size=13, font=9, tcolor="#0a2a8a", width=1.5)
    c.line(120, 708, 620, 708, stroke="black", width=1)
    c.style(fill=None, stroke="#1f3b73", width=3, capjoin=5)
    c.use(SYM["check"], 600, 760, 0.5)
    c.text(20, 770, "ICS 213  |  sent via SCRIBE", size=10, font=0, tcolor="#666", width=1)


def ics213(rng=None):
    b = Builder(640, 800)
    vals = ics_values(rng, canonical=rng is None)
    draw_ics(b, b, vals)
    if rng is None:
        t = b.template(2)
        draw_ics(t, b, None, use_fields=True)
    return b


# ---------------------------------------------------------------- map sketch
def blob(cx, cy, r, n, rng, jitter=0.25):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = r * (1 + rng.uniform(-jitter, jitter))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def mapsketch(rng=None):
    canonical = rng is None
    rng = _r(rng) if canonical else rng
    b = Builder(640, 512)
    sea = b.lingrad(0, 0, 0, 512, [(0, "#4fa3d9"), (1, "#1c5d99")])
    land = b.radgrad(300, 260, 330, [(0, "#d9e7b0"), (1, "#a9c98a")])
    with b.layer(0):
        b.rect(0, 0, 640, 512, fill=sea, stroke=None)
        # coastline: closed Catmull-Rom through hand-picked points
        coast = [(60, 120), (140, 60), (260, 70), (360, 40), (480, 80), (560, 150), (590, 260),
                 (540, 360), (580, 440), (470, 480), (340, 450), (240, 470), (120, 430),
                 (70, 330), (100, 240)]
        if not canonical:
            coast = [(x + rng.randint(-25, 25), y + rng.randint(-25, 25)) for x, y in coast]
        b.path(*coast[0], fill=land, stroke="#6d5d3a", width=2).catmull(coast[1:], closed=True).end()
        # lake: closed B-spline
        lake = blob(420, 210, 45, 8, rng)
        b.path(*lake[0], fill="#6fb7e6", stroke="#1c5d99", width=1.5).bspline(lake[1:], closed=True).end()
    with b.layer(1):
        # contour lines of a hill (closed B-splines)
        for k, r in enumerate((90, 62, 36)):
            pts = blob(230, 230, r, 9, rng, 0.18)
            b.path(*pts[0], fill=["#c8d99a", "#b9cd84", "#a6bf6c"][k], stroke="#7a6a40", width=1)\
                .bspline(pts[1:], closed=True).end()
        # river: open Catmull-Rom from lake to sea
        river = [(400, 240), (380, 290), (400, 330), (370, 380), (390, 420), (360, 470)]
        b.path(420, 225, stroke="#1c5d99", width=4, fill=None, capjoin=5).catmull(river).end(fill=False)
        # road: polyline, dashed route as spline
        b.polyline([(70, 330), (160, 340), (250, 330), (330, 350), (420, 340), (540, 360)],
                   stroke="#555", width=4, capjoin=5)
        b.path(160, 340, stroke="#d62828", width=2.5, dash=(8, 6), capjoin=5)\
            .catmull([(180, 300), (210, 280), (240, 230)]).end(fill=False)
        b.style(dash=())
        # waves in the sea: smooth quadratic chain (T) - only end points sent
        for y0 in (30, 495):
            pts = [(x, y0) for x in range(40, 641, 20)]
            b.path(0, y0, stroke="#ffffff90", width=1.5, fill=None).quad((10, y0 - 6), (20, y0))\
                .tquads(pts[1:]).end(fill=False)
    with b.layer(2):
        b.style(fill="#2d6a4f", stroke="#1b4332", width=1)
        for x, y in [(120, 200), (140, 230), (115, 260), (480, 300), (500, 330), (460, 410)]:
            b.use(SYM["tree"], x, y, 0.45)
        b.style(fill="#f4a261", stroke="#6d3a00", width=1.5)
        b.use(SYM["tent"], 240, 220, 0.6)
        b.style(fill=None, stroke="#b00", width=2)
        b.use(SYM["tower"], 270, 205, 0.6)
        b.text(240, 262, "FIELD DAY", size=12, align="c", font=1, tcolor="#5a0000", width=2)
        b.text(430, 214, "Lake Kawa", size=11, align="c", font=7, tcolor="#0b3d6b", width=1.5)
        b.text(395, 455, "Mill River", size=10, align="c", font=7, tcolor="#0b3d6b", width=1.2)
        b.text(80, 322, "Rt 9", size=10, font=0, tcolor="#333", width=1.5)
        # north arrow + scale bar
        b.style(fill="#222", stroke="#222", width=1)
        b.polygon([(600, 40), (612, 75), (600, 68), (588, 75)])
        b.text(600, 92, "N", size=14, align="c", font=1, tcolor="#fff", width=2)
        b.rect(30, 470, 50, 8, fill="#222", stroke="#222")
        b.rect(80, 470, 50, 8, fill="#fff", stroke="#222")
        b.text(30, 462, "0", size=9, tcolor="#fff", width=1)
        b.text(130, 462, "1 km", size=9, align="c", tcolor="#fff", width=1)
        # signature flourish (cursive B-spline)
        sig = [(470, 505), (480, 470), (492, 500), (500, 470), (512, 498), (530, 474), (520, 496),
               (545, 488), (560, 478), (575, 496), (600, 480)]
        b.path(460, 488, stroke="#ffe066", width=2, capjoin=5).bspline(sig).end(fill=False)
    return b


# ----------------------------------------------------------------- animation
def animation(rng=None):
    canonical = rng is None
    rng = _r(rng)
    b = Builder(320, 256)
    c1, c2, ring, pkt = ("#0b132b", "#3a506b", "#ffd166", "#ef476f")
    call, tx_x, rx_x, period = "N1VEC", 50, 270, 0.4
    if not canonical:
        c1, c2 = rng.choice([("#0b132b", "#3a506b"), ("#1a1a2e", "#16213e"), ("#002b36", "#586e75"),
                             ("#240046", "#5a189a")])
        ring = rng.choice(["#ffd166", "#ffffff", "#80ffdb", "#f72585"])
        pkt = rng.choice(["#ef476f", "#ff9f1c", "#2ec4b6"])
        call = rng.choice(CALLS)
        tx_x, rx_x = rng.randint(30, 80), rng.randint(240, 290)
        period = rng.choice([0.3, 0.4, 0.5])
    sky = b.lingrad(0, 0, 0, 256, [(0, c1), (1, c2)])
    b.rect(0, 0, 320, 256, fill=sky, stroke=None)
    # ionosphere arc
    b.path(0, 70, stroke="#5bc0be80", width=2).quad((160, 10), (320, 70)).end(fill=False)
    b.rect(0, 220, 320, 36, fill="#1c2541", stroke=None)
    b.style(fill=None, stroke=ring, width=1.5)
    b.use(SYM["tower"], tx_x, 190, 1.0)
    b.style(fill=None, stroke="#06d6a0", width=1.5)
    b.use(SYM["yagi"], rx_x, 195, 0.8)
    # expanding wavefronts: 3 objects
    for i in range(3):
        with b.obj(i + 1, (tx_x, 160)):
            b.circle(tx_x, 160, 20, fill=None, stroke=ring, width=2)
        b.track(i + 1, "scale", [(period * i, 0.2), (period * i + 1.6, 5.0)], "linear")
        b.track(i + 1, "opacity", [(period * i, 1.0), (period * i + 1.6, 0.0)], "linear")
    # a "packet" travelling up to the ionosphere and down to the yagi
    with b.obj(10, (tx_x, 160)):
        b.circle(tx_x, 160, 6, fill=pkt, stroke="white", width=1)
    d = rx_x - tx_x
    b.track(10, "tx", [(0, 0), (1.0, d // 2), (2.0, d)], "smooth")
    b.track(10, "ty", [(0, 0), (1.0, -120), (2.0, 15)], "smooth")
    b.track(10, "visible", [(0, 1), (2.0, 1), (2.01, 0)], "step")
    # blinking label sequence
    with b.obj(20, (160, 245)):
        b.text(160, 245, f"CQ CQ DE {call}", size=12, align="c", font=1, tcolor="#ffffff", width=1.5)
    b.track(20, "visible", [(0, 1), (0.5, 0), (1.0, 1), (1.5, 0), (2.0, 1)], "step")
    with b.obj(21, (rx_x, 130)):
        b.text(rx_x, 130, "QSL!", size=18, align="c", font=1, tcolor="#06d6a0", width=2.5)
    b.track(21, "visible", [(0, 0), (2.0, 1)], "step")
    b.track(21, "scale", [(2.0, 0.3), (2.4, 1.2), (2.6, 1.0)], "smooth")
    b.timeline(3.0, fps=10, loop=True)
    return b


# ---------------------------------------------------------- SVG-authored sample
DIAGRAM_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 512" width="640" height="512">
  <defs>
    <linearGradient id="box"><stop offset="0" stop-color="#e3f2fd"/><stop offset="1" stop-color="#90caf9"/></linearGradient>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fafafa"/><stop offset="1" stop-color="#e0e0e0"/></linearGradient>
  </defs>
  <rect x="0" y="0" width="640" height="512" fill="url(#bg)"/>
  <text x="320" y="40" font-family="sans-serif" font-size="26" font-weight="bold" text-anchor="middle" fill="#263238">STATION BLOCK DIAGRAM</text>
  <g stroke="#263238" stroke-width="2">
    <rect x="40" y="200" width="130" height="70" rx="10" fill="url(#box)"/>
    <rect x="255" y="200" width="130" height="70" rx="10" fill="url(#box)"/>
    <rect x="470" y="200" width="130" height="70" rx="10" fill="url(#box)"/>
    <rect x="255" y="380" width="130" height="60" rx="10" fill="#ffe0b2"/>
  </g>
  <g font-family="sans-serif" font-size="16" text-anchor="middle" fill="#0d47a1">
    <text x="105" y="242">HF RIG</text>
    <text x="320" y="234">SOUND</text>
    <text x="320" y="254">INTERFACE</text>
    <text x="535" y="242">PC / SCRIBE</text>
    <text x="320" y="415" fill="#e65100">13.8 V PSU</text>
  </g>
  <g stroke="#37474f" stroke-width="3" fill="none">
    <path d="M170 225 H245"/>
    <path d="M385 225 H460"/>
    <path d="M460 250 H385"/>
    <path d="M245 250 H170"/>
    <path d="M320 380 V280"/>
    <path d="M300 380 C 220 340, 140 330, 105 280"/>
  </g>
  <g fill="#37474f">
    <polygon points="245,219 257,225 245,231"/>
    <polygon points="460,219 472,225 460,231"/>
    <polygon points="397,244 385,250 397,256"/>
    <polygon points="182,244 170,250 182,256"/>
  </g>
  <path d="M105 200 V110 M80 110 H130 M70 95 L105 110 L140 95" stroke="#263238" stroke-width="3" fill="none"/>
  <path d="M150 90 A 40 40 0 0 1 150 130 M165 80 A 55 55 0 0 1 165 140" stroke="#ef6c00" stroke-width="2.5" fill="none"/>
  <text x="105" y="80" font-family="sans-serif" font-size="13" text-anchor="middle" fill="#263238">DIPOLE</text>
  <path d="M470 330 q 20 -30 40 0 t 40 0 t 40 0" stroke="#00897b" stroke-width="2.5" fill="none"/>
  <text x="530" y="365" font-family="sans-serif" font-size="12" text-anchor="middle" fill="#00897b">AUDIO 300-2700 Hz</text>
  <text x="200" y="215" font-family="sans-serif" font-size="11" fill="#455a64">TX</text>
  <text x="200" y="268" font-family="sans-serif" font-size="11" fill="#455a64">RX</text>
  <circle cx="600" cy="470" r="18" fill="#c8e6c9" stroke="#2e7d32" stroke-width="2"/>
  <text x="600" y="475" font-family="sans-serif" font-size="12" text-anchor="middle" fill="#2e7d32">OK</text>
</svg>"""

SAMPLES = {"qsl": qsl, "ics213": ics213, "map": mapsketch, "anim": animation}


# ------------------------------------------------------- Christmas tree + audio
JINGLE = [  # (midi note, length in 16th ticks) - "Jingle Bells" chorus, 8 bars
    (76, 4), (76, 4), (76, 8), (76, 4), (76, 4), (76, 8), (76, 4), (79, 4), (72, 6), (74, 2), (76, 16),
    (77, 4), (77, 4), (77, 6), (77, 2), (77, 4), (76, 4), (76, 4), (76, 2), (76, 2),
    (76, 4), (74, 4), (74, 4), (76, 4), (74, 8), (79, 8)]
BASS = [(48, 55), (48, 55), (48, 55), (48, 55), (53, 48), (48, 55), (43, 50), (43, 50)]  # root, fifth per bar
TEMPO = 160
TICK = 60 / (TEMPO * 4)


def xmas(rng=None):
    b = Builder(320, 256)
    sky = b.lingrad(0, 0, 0, 256, [(0, "#050a30"), (1, "#283c86")])
    b.rect(0, 0, 320, 256, fill=sky, stroke=None)
    b.circle(296, 26, 13, fill="#fffbe6", stroke=None)            # moon
    b.circle(302, 21, 11, fill="#0b1440", stroke=None)
    b.path(0, 215, fill="#f4f8ff", stroke=None).catmull([(80, 205), (170, 222), (250, 208), (320, 216)])\
        .line(320, 256).line(0, 256).close().end()
    music_t0 = 0.5
    beat = 4 * TICK
    total = 20.5
    # tree (object 1) rocks on every half-bar, pivot at its base
    with b.obj(1, (160, 228)):
        g = b.lingrad(120, 60, 200, 230, [(0, "#2d6a4f"), (1, "#0b3d20")])
        b.rect(152, 205, 16, 23, fill="#6b3e1d", stroke=None)
        for top, w, y1 in ((52, 40, 110), (80, 58, 160), (115, 78, 210)):
            b.polygon([(160, top), (160 + w, y1), (160 - w, y1)], fill=g, stroke="#1b4332", width=1)
        orn = [(150, 100), (172, 96), (140, 145), (180, 140), (160, 125), (130, 195), (190, 190), (160, 175)]
        cols = ["#ef476f", "#ffd166", "#06d6a0", "#118ab2", "#ff9f1c", "#e63946", "#f1fa8c", "#bde0fe"]
        for i, ((x, y), c) in enumerate(zip(orn, cols)):
            with b.obj(10 + i, (x, y)):
                b.circle(x, y, 5, fill=c, stroke="white", width=0.5)
            # blink on alternate beats once the music starts
            keys = [(music_t0 + k * beat, (k + i) % 2) for k in range(3)]
            b.track(10 + i, "visible", keys, "step", cycle=True)
        with b.obj(2, (160, 50)):                                  # star spins
            b.style(fill="#ffd60a", stroke="#fff3b0", width=1)
            b.use(SYM["star"], 160, 50, 0.45)
        b.track(2, "rot", [(music_t0, 0), (total, 720)], "linear")
    b.track(1, "rot", [(music_t0, 0), (music_t0 + 2 * beat, 6), (music_t0 + 6 * beat, -6),
                       (music_t0 + 8 * beat, 0)], "smooth", cycle=True)
    # snow
    r = random.Random(3)
    for i in range(14):
        x, y0 = r.randint(5, 315), r.randint(-250, 10)
        with b.obj(40 + i, (x, y0)):
            b.circle(x, y0, r.choice((1, 2, 2, 3)), fill="white", stroke=None)
        b.track(40 + i, "ty", [(0, 0), (total, r.randint(220, 300))], "linear")
        b.track(40 + i, "tx", [(0, 0), (total / 2, r.randint(-15, 15)), (total, 0)], "smooth")
    # greeting pops up when the CW starts
    cw_tick = 4 + 128 + 4
    cw_t = music_t0 + cw_tick * TICK
    with b.obj(60, (160, 30)):
        b.text(160, 30, "MERRY XMAS", size=20, align="c-mid", font=1, tcolor="#ffd166", width=3)
    b.track(60, "visible", [(0, 0), (cw_t, 1)], "step")
    b.track(60, "scale", [(cw_t, 0.2), (cw_t + 0.4, 1.15), (cw_t + 0.6, 1.0)], "smooth")
    b.text(160, 248, "DE N1VEC  73", size=9, align="c", font=0, tcolor="#9fb3ff", width=1)
    b.timeline(total, fps=20, loop=True)

    # ---------------------------------------------------------------- audio
    jingle(b.audio(), (1, "rot", 0))
    return b


def jingle(a, start_key=(1, "rot", 0), patterns=False):
    """Jingle Bells + chirp + CW. patterns=True uses PATDEF/PLAY loops for the
    repeating tambourine and bass bars (same sound, fewer bytes)."""
    cw_tick = 4 + 128 + 4
    a.tempo(TEMPO)
    a.start_key(*start_key)            # clip starts at the given animation key
    a.program(0, 9).program(1, 32)     # GM 9 glockenspiel, GM 32 acoustic bass; ch 9 = drums
    a.chirp(0, 300, 1500, 3, vol=90)   # intro "tuning" chirp
    t = 4
    for n, d in JINGLE:
        a.note(0, t, n, 110, max(1, d - 1)); t += d
    if patterns:
        a.pattern(1, 9, [(0, 54, 90, 1), (4, 54, 55, 1), (8, 54, 55, 1), (12, 54, 55, 1)])
        a.pattern(2, 1, [(0, 48, 90, 7), (8, 55, 80, 7)])
        a.play(4, 1, 8, 16)
        a.play(4, 2, 4, 16)
        for bar, (root, fifth) in enumerate(BASS):
            if bar >= 4:
                a.note(1, 4 + bar * 16, root, 90, 7)
                a.note(1, 4 + bar * 16 + 8, fifth, 80, 7)
    else:
        for bar, (root, fifth) in enumerate(BASS):
            a.note(1, 4 + bar * 16, root, 90, 7)
            a.note(1, 4 + bar * 16 + 8, fifth, 80, 7)
        for q in range(32):                # sleigh bells (GM 54 tambourine) on every beat
            a.note(9, 4 + q * 4, 54, 90 if q % 4 == 0 else 55, 1)
    a.cw(cw_tick, "MERRY XMAS 73", wpm=22, freq=700, vol=170)
    return a
