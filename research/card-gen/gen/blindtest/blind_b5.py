"""b5: Perseid meteor shower watch card - night-sky starfield, radiant point, moon phase,
     best-window table.

PRE-FLIGHT (guide section 1):
- Subject -> motif: "a dense dot starfield with a glowing radiant in the upper left and three
  arrow streaks fanning out from it; crescent moon lower right."
- Canvas first: Builder(720, 480) - all layout math below uses exactly these numbers.
- Layout zones (>=8 px margins):
    title band   y 12..90
    sky zone     x 20..705, y 95..360 (starfield grid A: x 40..670 / y 95..355; radiant (185,165);
                 moon (585,300) r=26 -> bbox 559..611 / 274..326)
    table zone   y 360..456 (panel + table only; moon label bottom ~359 clears panel top 360)
- Techniques chosen (>=3, byte budget from section 3):
    1. starfield: symbol defs x2 + nested repeat grids (~70 stars for ~70 B)     ~80 B
    2. radial glow at the radiant point                                          ~35 B
    3. two-circle crescent moon construction (bright disk + offset shadow disk)  ~25 B
    4. markers: arrow-ended meteor streaks x3                                    ~30 B
- Table plan (measured widths at size=10 via common.text_w):
    cols ["WINDOW","TIME (EDT)","NOTE"], header + 3 rows, rowh=20, explicit size=10;
    style reset immediately before the call.
- State-reset plan: streak marker state scoped in a group(); all glows/moon are filled shapes with
  stroke="none"; explicit b.style(width=1,...) before every text block per section 2.
- Data check: no callsigns; dates/times are sample values for the shower window. Nothing real.
"""
from scribe.builder import Builder

W, H = 720, 480


def build():
    b = Builder(W, H)
    from common import text_w

    # --- gradient night sky (full-bleed rect is edge-exempt per checks.py) ---
    sky = b.lingrad(0, 0, 0, H, [(0.0, "#101a3d"), (0.6, "#0a1230"), (1.0, "#060b1e")])
    b.rect(0, 0, W, H, fill=sky)

    # --- title band ---
    b.style(width=1, size=23, tcolor="#ffffff", align="c")
    b.text(360, 46, "PERSEID METEOR SHOWER")
    b.style(width=1, size=12, tcolor="#a8b4d8", align="c")
    b.text(360, 72, "peak Aug 12-13 - face NE after midnight (sample window)")

    # --- technique 1: starfield = symbol defs + nested repeat grids + manual jitters ---
    s_small = b.symbol(1)
    s_small.style(fill="#cdd8f5", stroke="none")
    s_small.circle(0, 0, 1.3)
    s_big = b.symbol(2)
    s_big.style(fill="#ffffff", stroke="none")
    s_big.circle(0, 0, 2.0)

    with b.repeat(6, dy=52):            # grid A: 6 rows x 10 cols of small stars
        with b.repeat(10, dx=70):
            b.use(1, 40, 95)
    with b.repeat(3, dy=95):            # grid B: sparser bright stars on a different phase
        with b.repeat(4, dx=151):
            b.use(2, 120, 130)
    for jx, jy in ((85, 210), (262, 120), (371, 300), (455, 175), (540, 240),
                   (655, 130), (95, 330), (610, 345)):   # manual jitters break the grid
        b.use(1 if (jx + jy) % 3 else 2, jx, jy)

    # --- technique 2: radiant point with glow ---
    glow = b.radgrad(185, 165, 55, [(0.0, "#cfe4ff"), (0.4, "rgba(120,170,255,0.35)"), (1.0, "rgba(90,140,255,0)")])
    b.circle(185, 165, 55, fill=glow)
    with b.group(alpha=200):            # crosshair, scoped alpha
        b.line(173, 165, 197, 165, stroke="#9fc0ff", width=1)
        b.line(185, 153, 185, 177, stroke="#9fc0ff", width=1)
    b.style(width=1, size=10, tcolor="#cfe4ff", align="c")
    b.text(185, 236, "RADIANT (PERSEUS)")

    # --- technique 4: meteor streaks fanning from the radiant (markers scoped) ---
    with b.group():
        b.markers(end="arrow", size=7)
        for x1, y1, x2, y2, al in ((215, 190, 330, 262, 210), (205, 140, 300, 95, 150),
                                   (172, 198, 238, 298, 110)):
            with b.group(alpha=al):
                b.line(x1, y1, x2, y2, stroke="#dceaff", width=1)

    # --- technique 3: crescent moon (bright disk + offset shadow disk) ---
    b.circle(585, 300, 26, fill="#e8ecf5", stroke="none")
    b.circle(585 - 16, 300, 26, fill="#0b1233", stroke="none")   # thin waxing crescent on right
    b.style(width=1, size=10, tcolor="#a8b4d8", align="c")
    b.text(585, 344, "MOON: THIN CRESCENT")
    b.style(width=1, size=9, tcolor="#7f8db0", align="c")
    b.text(585, 358, "(good dark hours)")

    # --- table zone: best viewing windows ---
    size = 10
    rows = [["WINDOW", "TIME (EDT)", "NOTE"],
            ["Aug 12", "9 pm - 1 am", "building"],
            ["Aug 13", "midnight peak", "best - ZHR ~100"],
            ["Aug 14", "1 - 5 am", "fading"]]
    colw = [max(text_w(r[c], size) for r in rows) + 8 for c in range(3)]
    rowh = 20
    tw, th = sum(colw), rowh * len(rows)
    tx = (W - tw) // 2
    ty = 372

    # panel fully contains the table bbox; bottom edge = 360+96 = 456 -> margin 24 px
    b.rect(tx - 14, ty - 12, tw + 28, th + 24, r=8, fill="#141d3f", stroke="none")

    # explicit state reset immediately before the table (section 2)
    b.style(width=1, fill="#2a3763", stroke="#46558c", size=size, tcolor="#dbe4ff")
    b.table(tx, ty, colw, rowh, rows)

    return b.build()


if __name__ == "__main__":
    from common import run_card, report
    report([run_card("b5", build)])
