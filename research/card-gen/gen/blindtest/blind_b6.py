"""b6: SWR meter dial card - analog gauge face with tick marks, needle at 1.2:1, small table of
     SWR by band.

PRE-FLIGHT (guide section 1):
- Subject -> motif: "a round analog gauge: arc scale from 1 to INF across the top, dense tick
  ring, red needle resting just past the '1' mark."
- Canvas first: Builder(640, 520) - all layout math below uses exactly these numbers.
- Layout zones (>=8 px margins):
    title band   y 12..90
    dial zone    x 50..350 (center (200,285), outer r=150 -> bbox 50..350 / 135..435)
                 + readout chip raw coords (115,458)-(285,492)
    table zone   x ~436..574, y 160..360 (panel fully contains the table bbox)
- Techniques chosen (>=3, byte budget from section 3):
    1. arc: scale sweep start=135 sweep=270 (canvas angles: 0=E, CW on screen - verified in
       render.py arc_segs)                                                      ~12 B
    2. repeat context: major ticks x9 + minor ticks x8 via group(translate)+repeat(drot)   ~60 B
    3. radial gradient dial face                                               ~30 B
    4. rotated element: group(translate, rotate=-2) readout chip               ~18 B
- Table plan (measured at size=11; header row renders bold x1.6 so its width is measured with a
  1.7x safety factor): cols ["BAND","SWR"], header + 5 band rows, rowh=26, explicit size=11;
  style reset immediately before the call.
- State-reset plan: face ring and needle use width=3 -> explicit b.style(width=1,...) emitted
  before every text block and the table per section 2 (the #1 past failure class).
- Data check: SWR values are sample data; no callsigns or locations used.
"""
import math
from scribe.builder import Builder

W, H = 640, 520
CX, CY, R_OUT = 200, 285, 150


def build():
    b = Builder(W, H)
    from common import text_w

    # --- background (flat light canvas; bg= in ctor costs +5 B and is worth it for contrast) ---
    b.set_bg("#efe9dc")

    # --- title band ---
    b.style(width=1, size=24, tcolor="#2c2620", align="c")
    b.text(320, 46, "SWR METER")
    b.style(width=1, size=12, tcolor="#6a5f50", align="c")
    b.text(320, 72, "antenna check - shack rig (sample readings)")

    # --- dial face: radial gradient + outer ring (width=3 -> must reset before text) ---
    face = b.radgrad(CX, CY, R_OUT, [(0.0, "#fdfaf2"), (0.8, "#f3ecdc"), (1.0, "#e6dcc4")])
    b.circle(CX, CY, R_OUT, fill=face, stroke="#8a7c64", width=3)

    # --- technique 1: scale arc from lower-left over the top to lower-right ---
    b.arc(CX, CY, 120, start_deg=135, sweep_deg=270, stroke="#2c2620", width=2)

    def ang(f):
        """canvas angle (deg) for scale fraction f in [0,1]; canvas: 0=E, CW positive on screen."""
        return math.radians(135 + 270 * f)

    # --- technique 2: tick ring via group(translate) + repeat(drot) around the dial center ---
    with b.group(translate=(CX, CY)):
        a = ang(0.0)
        with b.repeat(9, drot_deg=33.75):          # major ticks every 1/8 of the sweep
            b.line(104 * math.cos(a), 104 * math.sin(a),
                   122 * math.cos(a), 122 * math.sin(a), stroke="#2c2620", width=2)
        a = ang(0.5 / 8)
        with b.repeat(8, drot_deg=33.75):          # minor ticks between majors
            b.line(114 * math.cos(a), 114 * math.sin(a),
                   122 * math.cos(a), 122 * math.sin(a), stroke="#6a5f50", width=1)

    # tick labels (explicit reset before text - section 2; face ring used width=3 above)
    b.style(width=1, size=9, tcolor="#2c2620", align="c")
    for i, lab in enumerate(("1", "1.5", "2", "3", "4", "6", "8", "10", "INF")):
        a = ang(i / 8)
        b.text(CX + 90 * math.cos(a), CY + 90 * math.sin(a) + 3, lab)

    # --- needle at 1.2 : 1 (log-interpolated between the 1 and 1.5 ticks) ---
    f_needle = (math.log(1.2) / math.log(1.5)) / 8
    a = ang(f_needle)
    b.line(CX, CY, CX + 100 * math.cos(a), CY + 100 * math.sin(a), stroke="#c0392b", width=3)
    b.circle(CX, CY, 9, fill="#2c2620", stroke="none")

    # --- technique 4: rotated readout chip ---
    # NOTE: checks.py audits RAW op coordinates (it ignores group transforms), so local coords are
    # chosen to sit inside the canvas margins too; rendered position = translate + rotate(-2 deg).
    with b.group(translate=(105, 448), rotate=-2):
        b.rect(10, 10, 170, 34, r=6, fill="#fbf7ee", stroke="#c0392b")
        b.style(width=1, size=13, tcolor="#c0392b", align="c")
        b.text(95, 27, "READING 1.2 : 1")

    # --- table zone: SWR by band (panel fully contains the table bbox) ---
    size = 11
    rows = [["BAND", "SWR"], ["80 m", "1.9"], ["40 m", "1.4"],
            ["20 m", "1.2"], ["15 m", "1.3"], ["10 m", "1.6"]]
    colw = []
    for c in range(2):
        w_body = max(text_w(row[c], size) for row in rows[1:]) + 8
        w_hdr = text_w(rows[0][c], size) * 1.7   # header renders bold (width_mul=1.6)
        colw.append(max(w_body, w_hdr))
    rowh = 26
    tw, th = sum(colw), rowh * len(rows)
    tx = 505 - tw // 2          # centered in the right zone (x ~380..630)
    ty = 192

    b.rect(tx - 16, 160, tw + 32, th + 68, r=10, fill="#e4dbc8", stroke="none")
    b.style(width=1, size=12, tcolor="#2c2620", align="c")
    b.text(505, 178, "SWR BY BAND")

    # explicit state reset immediately before the table (section 2)
    b.style(width=1, fill="#d8cdb4", stroke="#a89878", size=size, tcolor="#3a3226")
    b.table(tx, ty, colw, rowh, rows)

    b.style(width=1, size=9, tcolor="#6a5f50", align="c")
    b.text(505, 378, "target under 2:1 on all bands")

    return b.build()


if __name__ == "__main__":
    from common import run_card, report
    report([run_card("b6", build)])
