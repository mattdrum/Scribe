"""Contact sheet for compound library objects (LED flasher PCB, compound car, tower series) and glass / glow."""
from __future__ import annotations
import sys
sys.path.insert(0, "/workspace/scribe-02/import3d")
sys.path.insert(0, "/workspace/scribe-02/import3d/library")
from PIL import Image, ImageDraw
from library_sheet import font, apply_overrides
import scene as S, registry as RG
from paint3d import Paint


def comp(name, w, h, yaw=-145, pitch=-22, mode="textured"):
    pr = S.expand_compound(RG.compounds()[name])
    S.resolve_paints(pr, mode, plain=Paint((192, 192, 192)))
    apply_overrides(pr)
    return S.render(pr, w, h, yaw=yaw, pitch=pitch)


def tube(glow, w, h):
    e = RG.get_entry("tube-octal")
    pr = S.entry_parts(e)
    S.resolve_paints(pr, "textured")
    for p in pr:
        if p["group"] == "heater":
            p["paint_obj"] = Paint((255, 170, 40), glow=glow)
    return S.render(pr, w, h, yaw=-145, pitch=-22)


def led(glow, w, h, colour=(255, 40, 30)):
    e = RG.get_entry("led-5mm")
    pr = S.entry_parts(e)
    S.resolve_paints(pr, "textured")
    for p in pr:
        if p["group"] in ("lens", "rim"):
            p["paint_obj"] = Paint(colour, alpha=215, glow=glow)
    return S.render(pr, w, h, yaw=-145, pitch=-22)


def main(path):
    W = 1600
    out = Image.new("RGB", (W, 1210), (255, 255, 255))
    d = ImageDraw.Draw(out)
    d.text((16, 10), "Compound library objects and glass / glow paints (prototype)", fill=(0, 0, 0), font=font(28, True))
    d.text((16, 48), "Compounds store only placements of library parts and native primitives.  Prototype rasteriser (numpy/PIL) "
           "that honours COLORA alpha and the glow flag; not the SCRIBE renderer.", fill=(60, 60, 60), font=font(16))
    tiles = [
        (["led-flasher-board (showcase)", "pcb + IC + 2 LEDs + 4 resistors (colour bands)",
          "+ 2 caps + coin cell + switch"], comp("led-flasher-board", 520, 400, pitch=-40), 520),
        (["car-compound", "car-body + 4 x native wheel primitive", "+ car-windows (glass)"],
         comp("car-compound", 520, 400), 520),
        (["tower-4-sections"], comp("tower-4-sections", 250, 400), 250),
        (["tower-8-sections", "one shared", "tower-section part"], comp("tower-8-sections", 250, 400), 250),
    ]
    x = 10
    for lines, im, w in tiles:
        out.paste(im, (x, 90))
        for k, t in enumerate(lines):
            d.text((x + 6, 494 + 20 * k), t, fill=(0, 0, 0), font=font(15, k == 0))
        x += w + 10
    # glass / glow row
    y = 570
    d.text((16, y), "Glass (COLORA alpha, already works in the existing renderer) and glow (unshaded flag, proposed)",
           fill=(0, 0, 0), font=font(22, True))
    row = [("tube: heater shaded (Lambert)", tube(False, 380, 560)),
           ("tube: heater glow (unshaded)", tube(True, 380, 560)),
           ("LED: lens shaded", led(False, 380, 560)),
           ("LED: lens glow (unshaded)", led(True, 380, 560))]
    x = 10
    for title, im in row:
        out.paste(im, (x, y + 36))
        d.text((x + 6, y + 600), title, fill=(0, 0, 0), font=font(16, True))
        x += 395
    out.save(path)
    return path


if __name__ == "__main__":
    print(main("out/compound_glass_glow_sheet.png"))
