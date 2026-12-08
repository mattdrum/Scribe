"""b3: Winter solstice sunrise card for Newington CT - layered mountain silhouettes, first light,
     plus a small table of December sunrise times.

PRE-FLIGHT (guide section 1):
- Subject -> motif: "a low sun with warm glow breaking over three stepped ridge layers at dawn."
- Canvas first: Builder(720, 540) - all layout math below uses exactly these numbers.
- Layout zones (>=8 px margins):
    title band   y 12..90
    main zone    y 95..400  (sun center (250,330), glow r=85 -> bbox y 245..415; ridges to y=400)
    table zone   y 420..528 (panel + table only; no other shape enters: glow bottom 415 < 420)
- Techniques chosen (>=3, byte budget from section 3):
    1. gradient sky backdrop: lingrad vertical dawn stops + full-canvas rect   ~35 B
    2. radial glow sun: radgrad circle r=85 + disk                             ~45 B
    3. layered silhouettes: 3 polygon ridges back-to-front, stepping fills     ~40 B
- Table plan (measured widths at size=11 via hershey.place - see common.text_w):
    cols ["Date","Sunrise"], rows: header + Dec 1 / Dec 21 (solstice) / Dec 31.
    colw = measured max cell width + 8 px; explicit size=11 on the call; style reset immediately
    before it (fill/stroke/width/size/tcolor all set explicitly).
- State-reset plan: ridge polygons use fill only (no width change); glow/sun are filled circles;
  explicit b.style(width=1,...) emitted before title, captions and the table per section 2.
- Data check: Newington CT is an allowed location reference; sunrise times are approximate sample
  values for that latitude - no real callsigns used anywhere.
"""
from scribe.builder import Builder

W, H = 720, 540


def build():
    b = Builder(W, H)
    from common import text_w

    # --- technique 1: dawn gradient sky (full-bleed rect is edge-exempt per checks.py) ---
    sky = b.lingrad(0, 0, 0, H, [
        (0.0, "#28395f"), (0.45, "#5d4a7c"), (0.62, "#e08a4e"), (1.0, "#1c2438")])
    b.rect(0, 0, W, H, fill=sky)

    # --- title band ---
    b.style(width=1, size=23, tcolor="#fff5e6", align="c")
    b.text(360, 46, "WINTER SOLSTICE SUNRISE")
    b.style(width=1, size=12, tcolor="#f0d9bd", align="c")
    b.text(360, 72, "Newington CT - December (approx times)")

    # --- technique 2: first-light sun with glow (drawn before ridges so they overlap it) ---
    glow = b.radgrad(250, 330, 85, [(0.0, "#fff0c0"), (0.4, "rgba(255,196,120,0.55)"), (1.0, "rgba(255,170,80,0)")])
    b.circle(250, 330, 85, fill=glow)
    b.circle(250, 330, 36, fill="#ffe9b0", stroke="none")

    # --- technique 3: three layered ridge silhouettes (back to front, stepping value) ---
    far = [(0, 300), (60, 270), (140, 295), (230, 258), (320, 290), (420, 250),
           (520, 285), (620, 255), (720, 288)]
    mid = [(0, 330), (90, 300), (180, 325), (280, 285), (370, 318), (470, 282),
           (560, 315), (660, 290), (720, 308)]
    near = [(0, 368), (100, 340), (210, 362), (330, 330), (450, 358), (570, 332),
            (680, 356), (720, 348)]

    with b.group(alpha=215):                      # far ridge: atmospheric fade, scoped alpha
        b.polygon(far + [(720, 400), (0, 400)], fill="#7b74a8", stroke="none")
    b.polygon(mid + [(720, 400), (0, 400)], fill="#514f80", stroke="none")
    b.polygon(near + [(720, 400), (0, 400)], fill="#33325c", stroke="none")

    # --- table zone: December sunrise times ---
    size = 11
    rows = [["Date", "Sunrise"],
            ["Dec 1", "7:06 am"],
            ["Dec 21 (solstice)", "7:15 am"],
            ["Dec 31", "7:14 am"]]
    colw = [max(text_w(r[0], size) for r in rows) + 8,
            max(text_w(r[1], size) for r in rows) + 8]
    rowh = 24
    tw, th = sum(colw), rowh * len(rows)
    tx = (W - tw) // 2
    ty = 422

    # panel behind table: must fully contain the table bbox (checks.py overlap rule);
    # panel bottom edge = ty-12+th+24 = 526 -> 14 px from canvas bottom (>=8 margin)
    b.rect(tx - 16, ty - 12, tw + 32, th + 24, r=10, fill="#232c47", stroke="none")

    # explicit state reset immediately before the table (section 2): width<=2, explicit size
    b.style(width=1, fill="#3b4a75", stroke="#5a6a92", size=size, tcolor="#e8ecf5")
    b.table(tx, ty, colw, rowh, rows)

    return b.build()


if __name__ == "__main__":
    from common import run_card, report
    report([run_card("b3", build)])
