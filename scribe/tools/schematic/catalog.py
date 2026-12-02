import sys, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "samples" / "schematic"
OUT.mkdir(parents=True, exist_ok=True)
from scribe.schematic.symlib import REG
from scribe.schematic.schem import Schematic
from scribe.schematic.out import render_schem
from scribe import hershey

CATS = ["passive", "magnetic", "protection", "switch", "relay", "diode", "transistor", "tube", "analog",
        "logic", "ic", "power", "source", "meter", "indicator", "audio", "misc", "antenna", "connector",
        "rf", "block", "annotation"]


def sheet(style, path, only_diff=False):
    step = 6
    cols = 9
    cw, rh = 15, 15          # cell size in grid steps
    s = Schematic(origin=(0, 0), step=step, style=style, hide_ref=True, hide_val=True)
    extra = [("FONT", 0), ("TALIGN", 1), ("WIDTH", 1), ("TCOLOR", 1)]
    title = ("SCRIBE schematic library 9 (schematic-std v1) - " +
             ("IEEE 315 / ANSI Y32.2 style" if style == "ieee" else "IEC 60617 style"))
    gy = 3
    texts = [(4 * step, 2.2 * step, title, 0, 11)]
    syms = [x for x in REG]
    if only_diff:
        syms = [x for x in REG if x.build("ieee").ops != x.build("iec").ops]
    for cat in CATS:
        group = [x for x in syms if x.cat == cat]
        if not group:
            continue
        texts.append((2 * step, (gy + 1.6) * step, cat.upper() + "  (%d)" % len(group), 0, 8))
        gy += 2
        for i, x in enumerate(group):
            c, r = i % cols, i // cols
            cx = 2 + c * cw + cw // 2
            cy = gy + r * rh + 7
            kw = {}
            if x.klass in ("rail", "label") and x.name.startswith(("rail", "net", "port", "off")):
                kw["value"] = {"rail_up": "+12V", "rail_down": "-12V"}.get(x.name, "NET")
            if x.name == "ic":
                kw["pinnames"] = ["IN", "GND", "CLK", "EN", "VCC", "OUT", "Q", "/Q"]
            if x.name == "block":
                kw["value"] = "LPF"
            s.add(x.name, cx, cy, **kw)
            texts.append((cx * step, (cy + 7) * step, f"{x.idx} {x.name}", 1, 5))
        gy += ((len(group) + cols - 1) // cols) * rh + 1
    W = (4 + cols * cw) * step
    H = (gy + 1) * step
    ops = []
    ops.append(("STROKE", 1)); ops.append(("WIDTH", 1))
    cur = None
    for x, y, t, al, sz in texts:
        ops += [("TALIGN", al), ("TSIZE", sz)]
        if sz >= 8:
            ops.append(("WIDTH", 2))
        else:
            ops.append(("WIDTH", 1))
        ops.append(("TEXT", (round(x), round(y)), t))
    e = render_schem(s, W, H, path, scale=2.0, extra_ops=ops)
    return len(syms)


if __name__ == "__main__":
    n = sheet("ieee", str(OUT / "catalog_ieee.png"))
    m = sheet("iec", str(OUT / "catalog_iec_variants.png"), only_diff=True)
    print(n, "symbols;", m, "with IEC variants")
