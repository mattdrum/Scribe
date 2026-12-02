"""Byte counts and airtime for the demo schematics."""
import sys, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "samples" / "schematic"
OUT.mkdir(parents=True, exist_ok=True)
import io, json
import brotli
from PIL import Image
from scribe.builder import Builder
from scribe import format as F
from scribe.render import render_png, surface_to_pil
from scribe.schematic import schem as SC
from scribe.schematic.expand import Expander
from scribe.schematic.svgout import schematic_svg
from scribe.schematic import spice
from scribe.schematic.examples import CIRCUITS
from render_demos import title_ops, note_ops

SCHEM_OP = "SCHEM"       # 0x6A, length-prefixed (code u len body)
LINKS = [("AX.25 1200", 57, 3), ("VARA HF 2300", 200, 12)]   # typical B/s, fixed overhead s (results.md 5a-2)


def stream(s, w, h, title, notes, nets, wires):
    b = Builder(w, h, bg="white")
    b.cur.ops += title_ops(title) + note_ops(s, notes)
    b.cur.add(SCHEM_OP, SC.encode(s, nets=nets, wires=wires))
    return b.build()


def baseline_ops(s):
    """What a sender would transmit without the SCHEM record: library USE + transforms,
    TEXT labels, POLYLINE wires, CIRCLE dots (same library 5 v2 at the receiver)."""
    e = Expander(s)
    e.ops()
    k = e.k
    ops = [("CAPJOIN", 5), ("WIDTH", max(1, round(2 * 0.11 * s.step / k)))]
    for p in s.parts:
        cx, cy = e.c(p.x, p.y)
        sc16 = round(16 * k)
        if p.param is not None and p.param != p.sym.param or s.style != "ieee":
            body = p.sym.build(s.style, p.param).ops
            ops += [("PUSH",), ("TRANSLATE", round(cx), round(cy))] + ([("ROTATE", 256 * p.rot)] if p.rot else []) + \
                   [("SCALE", (-1 if p.mirror else 1) * round(k * 256), round(k * 256))] + body + [("POP",)]
        elif p.rot or p.mirror:
            ops += [("PUSH",), ("TRANSLATE", round(cx), round(cy))] + ([("ROTATE", 256 * p.rot)] if p.rot else []) + \
                   ([("SCALE", -256, 256)] if p.mirror else []) + [("USE", p.sym.sid, (0, 0), sc16), ("POP",)]
        else:
            ops.append(("USE", p.sym.sid, (round(cx), round(cy)), sc16))
    ops.append(("WIDTH", max(1, round(2 * 0.11 * s.step))))
    for w in e.wires:
        pts = [tuple(map(round, e.c(*q))) for q in w]
        ops += [("MOVE", pts[0]), ("POLYLINE", pts[1:])]
    if e.dots:
        ops.append(("FILL", 1))
        for q in e.dots:
            ops.append(("CIRCLE", tuple(map(round, e.c(*q))), max(1, round(0.3 * s.step))))
        ops.append(("FILL", 0))
    ops.append(("WIDTH", max(1, round(2 * 0.09 * s.step))))
    cur = None
    texts = []
    for p in s.parts:
        texts += e.labels(p)[0]
        d = p.sym.build(s.style, p.param)
    for X, Y, t, al, size in texts:
        if cur != (al, size):
            ops += [("TALIGN", al), ("TSIZE", size)]; cur = (al, size)
        ops.append(("TEXT", (round(X), round(Y)), t))
    return ops


def zstd(b):
    return F._zstd_comp(b, None)


def png_bytes(doc, scale):
    surf = render_png(doc, None, scale=scale)
    im = surface_to_pil(surf).convert("L").quantize(16)
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True)
    return len(buf.getvalue()), im.size


def t(n, link):
    return n / link[1]


def main():
    rows, out = [], {}
    for name, fn in CIRCUITS.items():
        s, title, (w, h), notes = fn()
        sn = SC.to_netlist(s)
        # round trips
        for variant, nets, wires, src in (("wires", False, True, s), ("netlist", True, False, sn)):
            pl = SC.encode(src, nets=nets, wires=wires)
            back = SC.decode(pl)
            assert SC.encode(back, nets=nets, wires=wires) == pl, (name, variant)
        assert sorted(map(sorted, SC.nodes(SC.decode(SC.encode(s, nets=False))))) == sorted(map(sorted, SC.nodes(s)))
        res = {"parts": len(s.parts), "nets": len(sn.nets), "wires": len(s.wires)}
        variants = [("schem_wires", s, False, True), ("schem_netlist", sn, True, False)]
        if name == "tuner":
            hy = SC.hybrid(s, ["S1.B"])
            variants.append(("schem_hybrid", hy, True, True))
            from scribe.schematic.out import render_schem
            render_schem(hy, w, h, str(OUT / f"{name}_hybrid.png"), scale=2, extra_ops=title_ops(title + "  [hybrid]") + note_ops(s, notes))
        # connectivity check: decoded netlist and the receiver's autorouted wires == sender's wires
        ref_conn = sorted(sorted(g) for g in SC.nodes(s) if len(g) > 1)
        dn = SC.decode(SC.encode(sn, nets=True, wires=False))
        assert sorted(sorted(g) for g in SC.nodes(dn) if len(g) > 1) == ref_conn, name
        ex = Expander(dn); ex.ops()
        dn.nets = []
        assert sorted(sorted(g) for g in SC.nodes(dn, ex.wires) if len(g) > 1) == ref_conn, name + " autoroute"
        for variant, src, nets, wires in variants:
            doc = stream(src, w, h, title, notes, nets, wires)
            raw = F.encode(doc)
            res[variant] = {"payload": len(SC.encode(src, nets=nets, wires=wires)), "raw": len(raw), "zstd": len(zstd(raw)),
                            "robust": len(F.encode(doc, compress="robust"))}
            open(OUT / f"{name}_{variant}.sbrd", "wb").write(F.as_file(raw))
        b = Builder(w, h, bg="white")
        b.cur.ops += title_ops(title) + note_ops(s, notes) + baseline_ops(s)
        bdoc = b.build()
        raw = F.encode(bdoc)
        res["plain_ops"] = {"raw": len(raw), "zstd": len(zstd(raw))}
        e = Expander(s); e.ops()
        svg = schematic_svg(s, w, h, extra_texts=[(8, 18, title, 0, 10)] +
                            [(s.origin[0] + gx * s.step, s.origin[1] + gy * s.step, tt, 0, 6) for (gx, gy), tt in notes])
        open(str(OUT / f"{name}.svg"), "w").write(svg)
        res["svg"] = {"raw": len(svg.encode()), "brotli": len(brotli.compress(svg.encode(), quality=11))}
        sp = spice.export(s, title=title)
        open(str(OUT / f"{name}.cir"), "w").write(sp)
        res["spice"] = {"raw": len(sp.encode()), "brotli": len(brotli.compress(sp.encode(), quality=11))}
        # rendered PNG of the full stream (proves the stream renders) at 1x and 2x
        wdoc = Builder(w, h, bg="white")
        from scribe.schematic.expand import expand
        ops, _ = expand(s)
        wdoc.cur.ops += title_ops(title) + note_ops(s, notes) + ops
        wdoc = wdoc.build()
        res["png_1x"], size1 = png_bytes(wdoc, 1)
        res["png_2x"], size2 = png_bytes(wdoc, 2)
        res["png_sizes"] = [size1, size2]
        out[name] = res
    json.dump(out, open(str(OUT / "bench.json"), "w"), indent=1)
    return out


def table(out):
    L = []
    L.append("| circuit | parts / nets | SCHEM netlist raw / zstd | SCHEM wires raw / zstd | plain SCRIBE ops raw / zstd | SVG / +brotli | PNG 16-grey 1x / 2x | SPICE text / +brotli |")
    L.append("|---|---|---|---|---|---|---|---|")
    for n, r in out.items():
        L.append(f"| {n} | {r['parts']} / {r['nets']} | **{r['schem_netlist']['raw']}** / {r['schem_netlist']['zstd']} | "
                 f"{r['schem_wires']['raw']} / {r['schem_wires']['zstd']} | {r['plain_ops']['raw']} / {r['plain_ops']['zstd']} | "
                 f"{r['svg']['raw']} / {r['svg']['brotli']} | {r['png_1x']} / {r['png_2x']} | {r['spice']['raw']} / {r['spice']['brotli']} |")
    L.append("")
    L.append("Airtime, payload only + estimated fixed link overhead (AX.25 1200: 57 B/s + 3 s; VARA HF 2300: 200 B/s + 12 s; results.md 5a-2)")
    L.append("")
    L.append("| circuit | link | SCHEM netlist (best of raw/zstd) | SCHEM wires (best) | SVG+brotli | PNG 2x |")
    L.append("|---|---|---|---|---|---|")
    for n, r in out.items():
        for ln, bps, fix in LINKS:
            def f(b):
                x = b / bps
                return f"{x:.1f} s ({x + fix:.0f} s)"
            bn = min(r['schem_netlist']['raw'], r['schem_netlist']['zstd'])
            bw = min(r['schem_wires']['raw'], r['schem_wires']['zstd'])
            L.append(f"| {n} | {ln} | {f(bn)} | {f(bw)} | {f(r['svg']['brotli'])} | {f(r['png_2x'])} |")
    return "\n".join(L)


if __name__ == "__main__":
    o = main()
    txt = table(o)
    open(str(OUT / "bench.md"), "w").write(txt + "\n")
    print(txt)
    print("tuner hybrid", o["tuner"]["schem_hybrid"])
    for n, r in o.items():
        print(n, "payload netlist", r["schem_netlist"]["payload"], "wires", r["schem_wires"]["payload"], "robust", r["schem_netlist"]["robust"])
