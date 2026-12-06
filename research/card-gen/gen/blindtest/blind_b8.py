"""b8: Moon phase wheel for the spring equinox in Newington CT - phases around a circle with
     dates and a curved title.

PRE-FLIGHT (guide section 1):
- Subject -> motif: "eight moon-phase disks arranged on a ring, crescents opening outward from a
  central hub, under an arched title."
- Canvas first: Builder(640, 560) - all layout math below uses exactly these numbers.
- Layout zones (>=8 px margins):
    title band   y 40..150 (arched title path M(90,112) C(200,55)(440,55)(550,112); sub at y=140)
    wheel zone   center (320,345), ring r=165 -> bbox 155..485 / 180..510; phase disks r=16 on
                 the ring; date labels inside at radius 118; hub + equinox text below it
    legend band  y 529..537 (single line, clears the bottom full-moon disk which ends at y=526)
- Techniques chosen (>=3, byte budget from section 3):
    1. curved title: cubic path + p.text(align="mid")                        ~29 B
    2. radial glow behind the full moon                                       ~28 B
    3. starfield: symbol def + nested repeat grid (~60 dots for ~45 B)        ~50 B
    4. rotated element: group(translate, rotate=45) diamond equinox marker    ~15 B
- Table plan: no table() call; dates are measured-width text labels (common.text_w).
- State-reset plan: all disks/ring use width<=2 or stroke="none"; explicit b.style(width=1,...)
  before every text block per section 2.
- Data check: Newington CT is an allowed location reference; phase dates are sample values around
  the equinox - no real callsigns used.
"""
import math
from scribe.builder import Builder

W, H = 640, 560
CX, CY, RING_R, PHASE_R = 320, 345, 165, 16
BG = "#131a30"


def build():
    b = Builder(W, H)
    from common import text_w

    # --- background + technique 3: sparse starfield (symbol + nested repeat grid, low alpha) ---
    b.set_bg(BG)
    s_star = b.symbol(1)
    s_star.style(fill="#cdd8f5", stroke="none")
    s_star.circle(0, 0, 1.2)
    with b.group(alpha=130):
        with b.repeat(7, dy=80):
            with b.repeat(9, dx=74):
                b.use(1, 36, 20)

    # --- technique 1: curved title on a cubic arch ---
    p = b.path(90, 112).cubic((200, 55), (440, 55), (550, 112))
    b.style(width=1, size=20, tcolor="#ffffff")
    p.text("MOON PHASE WHEEL", align="mid")

    # subtitle (explicit reset before text - section 2)
    b.style(width=1, size=12, tcolor="#a8b4d8", align="c")
    b.text(320, 140, "spring equinox - Newington CT (sample dates)")

    # --- wheel ring + hub ---
    b.circle(CX, CY, RING_R, fill="none", stroke="#3a466e", width=1)
    b.circle(CX, CY, 10, fill="#2a3763", stroke="#5a6a92")

    # --- eight phases around the ring (bright disk + offset shadow disk = crescent/gibbous) ---
    dates = ["MAR 14", "MAR 17", "MAR 21", "MAR 25", "MAR 28", "APR 01", "APR 04", "APR 08"]
    for i in range(8):
        f = i / 8.0                                   # illumination fraction: new -> full -> waning
        th = math.radians(-90 + 45 * i)               # canvas angle; i=0 top, clockwise on screen
        px, py = CX + RING_R * math.cos(th), CY + RING_R * math.sin(th)
        if f == 0.5:                                  # full moon at the bottom: add glow first
            glow = b.radgrad(px, py, 34, [(0.0, "rgba(233,237,248,0.5)"), (1.0, "rgba(233,237,248,0)")])
            b.circle(px, py, 34, fill=glow)
        b.circle(px, py, PHASE_R, fill="#e9edf8", stroke="none")
        if f != 0.5:
            if f <= 0.25 or (f > 0.5 and f < 1):      # shadow offset direction by waxing/waning
                d = 4 * PHASE_R * min(f, 1 - f)
                sx = px + (d if f > 0.5 else -d)
            else:
                d = 4 * PHASE_R * f
                sx = px - d
            b.circle(sx, py, PHASE_R, fill=BG, stroke="none")
        b.circle(px, py, PHASE_R, fill="none", stroke="#5a6a92", width=1)   # outline (new moon visible)

    # --- date labels inside the ring at radius 118 ---
    for i in range(8):
        th = math.radians(-90 + 45 * i)
        lx, ly = CX + 118 * math.cos(th), CY + 118 * math.sin(th)
        b.style(width=1, size=9, tcolor="#cdd8f5", align="c")
        b.text(lx, ly + 3, dates[i])

    # --- hub text: equinox ---
    b.style(width=1, size=9, tcolor="#ffd75e", align="c")
    b.text(CX, 372, "SPRING EQUINOX")
    b.style(width=1, size=8, tcolor="#a8b4d8", align="c")
    b.text(CX, 386, "MAR 20")

    # --- technique 4: diamond equinox marker on the ring (rotated square) ---
    th_eq = math.radians(-90 + 360 * 0.43)            # ~6 days after new moon in the sample cycle
    ex, ey = CX + RING_R * math.cos(th_eq), CY + RING_R * math.sin(th_eq)
    with b.group(translate=(ex, ey), rotate=45):
        b.rect(-4, -4, 8, 8, fill="#ffd75e", stroke="none")

    # --- legend line (clears the bottom full-moon disk at y<=526) ---
    b.style(width=1, size=9, tcolor="#7f8db0", align="c")
    b.text(320, 535, "new - first quarter - full - last quarter (waxing right)")

    return b.build()


if __name__ == "__main__":
    from common import run_card, report
    report([run_card("b8", build)])
