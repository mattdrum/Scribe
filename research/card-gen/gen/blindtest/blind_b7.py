"""b7: QRP power chain schematic - battery -> regulator -> transceiver with current/voltage
     labels and flow arrows.

PRE-FLIGHT (guide section 1):
- Subject -> motif: "three labeled boxes in a row joined by an amber forward rail with arrowheads
  and a dashed return rail underneath."
- Canvas first: Builder(680, 420) - all layout math below uses exactly these numbers.
- Layout zones (>=8 px margins):
    title band   y 12..90
    chain zone   y 93..300 (boxes y=140..300; antenna tip reaches y=93)
    notes band   y 315..390 (per-box notes at y=322, footer at y=380)
- Techniques chosen (>=3, byte budget from section 3):
    1. markers: arrow-ended forward rails x2                                ~32 B
    2. dashed return rails (dash state + lines, scoped in a group)          ~25 B
    3. pattern tile: dot-grid schematic paper background (~4-5 B def + rect) ~10 B
    4. hatch fill: battery charge level                                     ~10 B
- Table plan: no table on this card (labels are plain text, widths measured with common.text_w).
- State-reset plan: marker state reset explicitly after the arrow lines; dash state scoped inside
  a group(); box strokes use width<=2; explicit b.style(width=1,...) before every text block per
  section 2.
- Data check: fictional rig specs only (5 W, 12 V); no callsigns or locations used.
"""
from scribe.builder import Builder

W, H = 680, 420


def build():
    b = Builder(W, H)

    # --- background + technique 3: dot-grid schematic paper (full-bleed rect is edge-exempt) ---
    b.set_bg("#101a26")
    grid = b.pal.pattern(24, 24, [("FILL", b.color("#1d2c3e")), ("CIRCLE", (3, 3), 1)])
    b.rect(0, 0, W, H, fill=grid)

    # --- title band ---
    b.style(width=1, size=23, tcolor="#ffffff", align="c")
    b.text(340, 46, "QRP POWER CHAIN")
    b.style(width=1, size=12, tcolor="#9fb0c8", align="c")
    b.text(340, 72, "5 W portable - 12 V LiFePO4 battery (sample rig)")

    # --- boxes: battery / regulator / transceiver ---
    box = dict(fill="#1b2a3d", stroke="#4f7ca8", width=2)
    b.rect(60, 140, 140, 160, r=8, **box)     # battery
    b.rect(300, 140, 140, 160, r=8, **box)    # regulator
    b.rect(520, 140, 140, 160, r=8, **box)    # transceiver

    # battery internals: body + nub + hatched charge level (technique 4)
    b.rect(85, 205, 70, 64, r=6, fill="none", stroke="#9fb0c8", width=1)
    b.rect(108, 197, 24, 8, r=2, fill="none", stroke="#9fb0c8", width=1)
    charge = b.pal.hatch("/", 5, 2, "#4f7ca8")
    b.rect(89, 235, 62, 28, r=4, fill=charge, stroke="none")
    # regulator internals: IC chip + pins
    b.rect(330, 215, 80, 50, fill="none", stroke="#9fb0c8", width=1)
    for yy in (227, 240, 253):
        b.line(322, yy, 330, yy, stroke="#9fb0c8", width=1)
        b.line(410, yy, 418, yy, stroke="#9fb0c8", width=1)
    # transceiver internals: display + knobs + antenna
    b.rect(545, 205, 90, 28, r=4, fill="#0d3b2e", stroke="#4f7ca8")
    for kx in (560, 600):
        b.circle(kx, 265, 8, fill="none", stroke="#9fb0c8", width=1)
    b.line(640, 140, 662, 96, stroke="#e8b84a", width=2)
    b.circle(662, 96, 3, fill="#e8b84a", stroke="none")

    # --- technique 1: forward rails with arrowheads (marker state reset after) ---
    with b.group():
        b.markers(end="arrow", size=8)
        b.line(200, 185, 300, 185, stroke="#e8b84a", width=2)
        b.line(440, 185, 520, 185, stroke="#e8b84a", width=2)
    # --- technique 2: dashed return rails (dash state scoped in the group) ---
    with b.group():
        b.markers(end="arrow", size=7)
        for x1, x2 in ((300, 200), (520, 440)):
            b.line(x1, 255, x2, 255, stroke="#8a9ab0", width=1, dash=[6, 4])

    # --- labels (explicit resets before text - section 2) ---
    b.style(width=1, size=13, tcolor="#ffffff", align="c")
    for x, lab in ((130, "BATTERY"), (370, "REGULATOR"), (590, "TRANSCEIVER")):
        b.text(x, 168, lab)
    b.style(width=1, size=11, tcolor="#e8b84a", align="c")
    b.text(250, 172, "12 V DC")
    # iter-2 fix (parent): measured width of "5 V / <=3 A" is 101 px at size 10 - spanned 430..530,
    # onto both box borders. "5V <=3A" measures 67.6 px -> spans 446..514, clear of border ink (439-441 / 519-521).
    b.style(width=1, size=10, tcolor="#e8b84a", align="c")
    b.text(480, 172, "5V <=3A")
    b.style(width=1, size=9, tcolor="#8a9ab0", align="c")
    b.text(250, 272, "return")
    b.text(480, 272, "return")
    b.style(width=1, size=11, tcolor="#c8d4ee", align="c")
    b.text(370, 292, "5 V / 3 A out")
    b.style(width=1, size=9, tcolor="#c8d4ee", align="c")
    b.text(590, 223, "5W CW")

    # --- notes band ---
    b.style(width=1, size=9, tcolor="#7f90b5", align="c")
    for x, lab in ((130, "LiFePO4 10 Ah"), (370, "buck converter"), (590, "4 W out max")):
        b.text(x, 322, lab)
    b.style(width=1, size=10, tcolor="#9fb0c8", align="c")
    b.text(340, 380, "keep fuse <= 5 A - check SWR before keying")

    return b.build()


if __name__ == "__main__":
    from common import run_card, report
    report([run_card("b7", build)])
