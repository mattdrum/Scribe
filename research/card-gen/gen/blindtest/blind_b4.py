"""b4: V60 pour-over brewing guide for shack coffee - steps with timing marks + water temp notes.

PRE-FLIGHT (guide section 1):
- Subject -> motif: "a ribbed V60 cone pouring into a glass carafe at left, four numbered step
  chips on a vertical timeline at right."
- Canvas first: Builder(680, 560) - all layout math below uses exactly these numbers.
- Layout zones (>=8 px margins):
    title band   y 12..90
    rig zone     x 48..300, y 100..480 (kettle stream -> cone -> carafe)
    steps zone   x 330..650, y 120..400 (timeline spine at x=352, rows y=140/220/300/380)
    note band    y 470..545 (rotated temp chip + grind note; raw op coords kept inside margins
                 because checks.py audits local coordinates of group-transformed ops)
- Techniques chosen (>=3, byte budget from section 3):
    1. path catmull closed carafe outline + polygon cone (~50 B for the curves)
    2. markers: arrow-ended pour stream line                                ~16 B
    3. hatch fill: coffee in the carafe (diagonal texture)                  ~15 B
    4. rotated element: group(translate, rotate=-2) temperature chip        ~18 B
- Table plan: no table() call; steps are drawn rows with measured text widths (common.text_w).
- State-reset plan: dashed pour line and marker state are scoped inside a group(); cone/carafe
  strokes use width<=2; explicit b.style(width=1,...) before every text block per section 2.
- Data check: no callsigns or locations used at all - pure brewing recipe with sample timings.
"""
from scribe.builder import Builder

W, H = 680, 560


def build():
    b = Builder(W, H)
    from common import text_w

    # --- background (flat light canvas; bg= in ctor costs +5 B and is worth it for contrast) ---
    b.set_bg("#f7f1e6")

    # --- title band ---
    b.style(width=1, size=24, tcolor="#3a2c1e", align="c")
    b.text(340, 46, "V60 POUR-OVER")
    b.style(width=1, size=12, tcolor="#7a6a55", align="c")
    b.text(340, 72, "shack coffee - 1:16 ratio - 25 g dose")

    # --- rig zone: pour stream (technique 2: markers; dash scoped in a group) ---
    with b.group():
        b.markers(end="arrow", size=8)
        b.line(198, 116, 194, 164, stroke="#8a5a2b", width=2, dash=[5, 4])
    b.style(width=1, size=10, tcolor="#7a6a55", align="l")
    # iter-3 fix (parent): y=142 ran the label into step badge 1 (badge spans y 126..154);
    # above the pour-line start instead - clears subtitle (y<=75) and badge top (y>=126).
    b.text(196, 108, "pour in slow circles")

    # --- V60 cone (technique 1: composed curves) ---
    b.polygon([(130, 175), (250, 175), (195, 290), (185, 290)],
              fill="#fffdf7", stroke="#4a3826", width=2)
    for xr in (160, 190, 220):                       # ribs converging to the tip
        b.line(xr, 175, 190 + (xr - 190) * 0.12, 286, stroke="#c9b89e", width=1)
    b.polygon([(176, 258), (204, 258), (196, 288), (184, 288)], fill="#6f4e37", stroke="none")

    # --- carafe: closed catmull outline (technique 1) ---
    p = b.path(140, 308).catmull([(128, 380), (146, 455), (190, 472),
                                  (234, 455), (252, 380), (240, 308)], closed=True)
    b.style(width=2, stroke="#4a3826", fill="#efe6d4")
    p.end()

    # --- technique 3: hatched coffee in the carafe ---
    coffee = b.pal.hatch("/", 6, 2, "#5a3d28", "#6f4e37")
    b.rect(150, 398, 80, 50, r=14, fill=coffee, stroke="none")

    # --- steps zone: timeline spine + four numbered rows ---
    b.line(352, 140, 352, 380, stroke="#c9b89e", width=1)
    steps = [
        (140, "Bloom the grounds", "0:00 - 50 g water, swirl"),
        (220, "First pour, spiral out", "0:45 - pour to 250 g"),
        (300, "Second pour, top up", "1:30 - top up to 400 g"),
        (380, "Drawdown to flat bed", "2:45 - total time, remove V60"),
    ]
    for i, (y, main, sub) in enumerate(steps):
        b.circle(352, y, 14, fill="#8a5a2b", stroke="none")
        b.style(width=1, size=14, tcolor="#ffffff", align="c")
        b.text(352, y + 5, str(i + 1))
        b.style(width=1, size=13, tcolor="#3a2c1e", align="l")
        b.text(378, y - 2, main)
        b.style(width=1, size=11, tcolor="#7a6a55", align="l")
        b.text(378, y + 16, sub)

    # --- note band: rotated temperature chip (technique 4) ---
    # NOTE: checks.py audits RAW op coordinates (it ignores group transforms), so local coords are
    # chosen to sit inside the canvas margins too; rendered position = translate + rotate(-2 deg).
    # iter-3 fix (parent): left-aligned at x=48 ran the tail under the rotated chip's bottom-left
    # corner ("coarse" obscured). Right-aligned ending at x=632 sits below the chip's lowest point
    # (~y 527) with a full-width clear band - keeps the whole note.
    b.style(width=1, size=10, tcolor="#7a6a55", align="r")
    b.text(632, 540, "grind: medium - like coarse sand")   # before the group: keeps audit state sane

    with b.group(translate=(190, 483), rotate=-2):
        b.rect(10, 10, 300, 44, r=8, fill="#efe2cc", stroke="#8a5a2b")
        # size=10: at 12 the measured width (~324 px) would push raw coords past the left margin
        b.style(width=1, size=10, tcolor="#3a2c1e", align="c")
        b.text(160, 33, "WATER 92-96 C - just off the boil")

    return b.build()


if __name__ == "__main__":
    from common import run_card, report
    report([run_card("b4", build)])
