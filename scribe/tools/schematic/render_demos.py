import sys, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "samples" / "schematic"
OUT.mkdir(parents=True, exist_ok=True)
from scribe.schematic.out import render_schem
from scribe.schematic.schem import nodes
from scribe.schematic.examples import CIRCUITS


def note_ops(s, notes):
    out = [("TALIGN", 0), ("TSIZE", 6), ("WIDTH", 1)]
    for (gx, gy), t in notes:
        out.append(("TEXT", (s.origin[0] + gx * s.step, s.origin[1] + gy * s.step), t))
    return out


def title_ops(t, x=8, y=18, size=10):
    return [("TALIGN", 0), ("TSIZE", size), ("WIDTH", 2), ("TEXT", (x, y), t)]


def netlist_png(n):
    from scribe.schematic.schem import to_netlist
    s, title, (w, h), notes = CIRCUITS[n]()
    t = to_netlist(s)
    e = render_schem(t, w, h, str(OUT / f"{n}_autoroute.png"), scale=2,
                     extra_ops=title_ops(title + "  [autorouted]") + note_ops(s, notes))
    print(n, "autoroute warnings:", e.warn)


if __name__ == "__main__":
    names = sys.argv[1:] or list(CIRCUITS)
    for n in names:
        s, title, (w, h), notes = CIRCUITS[n]()
        e = render_schem(s, w, h, str(OUT / f"{n}_wires.png"), scale=2, extra_ops=title_ops(title) + note_ops(s, notes))
        print(n, "warnings:", e.warn, "dots", len(e.dots))
        netlist_png(n)
