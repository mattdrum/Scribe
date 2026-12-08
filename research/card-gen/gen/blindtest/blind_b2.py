"""b2: Sunspot cycle forecast card - sun with corona glow + solar activity curve through 2035.

PRE-FLIGHT (guide section 1):
- Subject -> motif: "a glowing sun at left and a smooth activity curve dipping to a minimum in
  2030 then climbing toward the next maximum, plotted 2025-2035."
- Canvas first: Builder(720, 480) - all layout math below uses exactly these numbers.
- Layout zones (>=8 px margins):
    title band   y 12..90
    sun zone     x 60..290, cy=250 (halo r=110 stays inside: x 60..280, y 140..360)
    chart zone   x 390..705, y 100..415 (axes at x=400 / y=390; labels to y=412)
- Techniques chosen (>=3, byte budget from section 3):
    1. gradient sky backdrop: lingrad + full-canvas rect                    ~35 B
    2. radial glow sun + corona halo: radgrad x2 + circles                  ~60 B
    3. catmull curve path for the activity line (7 pts)                     ~28 B
    4. markers on trend line: data-point dots at each sample                ~70 B
- Table plan: no table on this card (curve carries the data).
- State-reset plan: axis/curve strokes use width<=2; explicit b.style(width=1,...) before every
  text block and before any table (none here) per section 2.
- Data check: forecast values are sample/fictional; no real calls or locations used.
"""
from scribe.builder import Builder

W, H = 720, 480


def build():
    b = Builder(W, H)

    # --- technique 1: gradient sky (full-bleed rect is edge-exempt per checks.py) ---
    sky = b.lingrad(0, 0, 0, H, [(0.0, "#233458"), (0.6, "#3a3160"), (1.0, "#4a3763")])
    b.rect(0, 0, W, H, fill=sky)

    # --- title band ---
    b.style(width=1, size=24, tcolor="#ffffff", align="c")
    b.text(360, 48, "SUNSPOT CYCLE FORECAST")
    b.style(width=1, size=12, tcolor="#b9c4e0", align="c")
    b.text(360, 74, "solar activity index - through 2035 (sample forecast)")

    # --- technique 2: sun with corona glow ---
    halo = b.radgrad(170, 250, 110, [(0.0, "#ffe9b0"), (0.45, "rgba(255,183,77,0.35)"), (1.0, "rgba(255,160,60,0)")])
    b.circle(170, 250, 110, fill=halo)
    disk = b.radgrad(170, 250, 52, [(0.0, "#fff3c4"), (0.7, "#ffcf6e"), (1.0, "#f5a83d")])
    b.circle(170, 250, 52, fill=disk)
    # a few sunspots on the disk
    for sx, sy, sr in ((158, 240, 3), (182, 262, 4), (172, 232, 2), (190, 244, 2)):
        b.circle(sx, sy, sr, fill="#c97a25", stroke="none")

    # --- chart zone: axes + grid ---
    axis = "#8fa0c8"
    x0y, y0x = 390, 400          # origin (px): value 0 at y=390, year 2025 at x=410
    b.line(400, 110, 400, 390, stroke=axis, width=1)   # y axis
    b.line(400, 390, 700, 390, stroke=axis, width=1)   # x axis

    def yr_x(yr):
        return 400 + (yr - 2025) * 28

    def val_y(v):
        return 390 - v * 14

    with b.group(alpha=150):     # dashed grid, scoped so dash state cannot leak
        for gv in (5, 10, 15, 20):
            b.line(400, val_y(gv), 700, val_y(gv), stroke="#5a6a92", width=1, dash=[4, 4])
    # y tick labels (explicit reset before text - section 2)
    b.style(width=1, size=9, tcolor="#8fa0c8", align="r")
    for gv in (5, 10, 15, 20):
        b.text(392, val_y(gv) + 3, str(gv))
    # x ticks + labels every other year
    b.line(400, 390, 700, 390, stroke=axis, width=1)
    for yr in range(2025, 2036):
        tx = yr_x(yr)
        b.line(tx, 390, tx, 396, stroke=axis, width=1)
    b.style(width=1, size=9, tcolor="#8fa0c8", align="c")
    for yr in range(2025, 2036, 2):
        b.text(yr_x(yr), 410, str(yr))

    # --- technique 3: activity curve (catmull through sample points) ---
    pts = [(yr_x(yr), val_y(v)) for yr, v in
           ((2025, 16), (2027, 10), (2029, 5.5), (2030, 4), (2032, 8), (2034, 15), (2035, 19))]
    p = b.path(*pts[0])
    p.catmull(pts[1:])
    b.style(width=2, stroke="#ffd75e")
    p.end(stroke=True)

    # --- technique 4: markers on the trend line (data-point dots) ---
    for px in pts:
        b.circle(px[0], px[1], 3, fill="#ffffff", stroke="none")

    # annotations (explicit resets before text)
    b.style(width=1, size=10, tcolor="#ffd75e", align="c")
    b.text(550, 358, "MIN 2030")
    b.style(width=1, size=9, tcolor="#b9c4e0", align="r")
    b.text(700, 106, "rising to next max ~2036")

    return b.build()


if __name__ == "__main__":
    from common import run_card, report
    report([run_card("b2", build)])
