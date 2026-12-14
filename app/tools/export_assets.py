#!/usr/bin/env python3
"""Regenerate the canonical QSL samples and export receiver-side assets plus golden decodes.

Assets (fonts, symbols, schematic bodies, the bundled DEM crop) are what a SCRIBE receiver
is expected to already hold. Goldens are the reference decoder's op lists and Cairo PNGs.
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # repo root
SCRIBE = ROOT / "scribe"
sys.path.insert(0, str(SCRIBE))

sys.path.insert(0, str(ROOT / "tools"))
from trim_samples import encode_sample, signed_sample

import samples_gen as S  # noqa: E402
from scribe import format as F  # noqa: E402
from scribe.hershey import font as hershey_font  # noqa: E402
from scribe.render import render_png, surface_to_pil  # noqa: E402
from scribe.svgio import to_svg  # noqa: E402
from scribe.stdlib import STDLIB  # noqa: E402
from scribe.mapsyms import SYMBOLS as MAPSYMS  # noqa: E402
from scribe.schematic.symlib import REG  # noqa: E402
from scribe.maps import Prec  # noqa: E402

ASSETS = ROOT / "app" / "core" / "assets"
GOLD = ROOT / "app" / "conformance" / "goldens"
SAMPLES = SCRIBE / "samples"


def canon(o):
    if isinstance(o, (bytes, bytearray)):
        return {"$hex": bytes(o).hex()}
    if isinstance(o, str):
        return str(o)
    if isinstance(o, bool):
        return bool(o)
    if isinstance(o, int) and not isinstance(o, bool):
        return int(o)
    if isinstance(o, float):
        if o == int(o) and abs(o) < 2**53:
            return int(o)
        return o
    if o is None:
        return None
    if isinstance(o, Prec):
        return {"$prec": [o.coord, o.ele, o.time, o.datum]}
    if isinstance(o, (list, tuple)):
        return [canon(x) for x in o]
    if isinstance(o, dict):
        return {k: canon(v) for k, v in o.items()}
    raise TypeError(type(o))


def chunk_json(c: F.Chunk):
    d = {"type": c.type, "ops": canon(c.ops), "cmode": c.cmode}
    if c.type in ("H", "T"):
        d["w"], d["h"], d["bg"] = c.w, c.h, c.bg
    if c.type in ("T", "F"):
        d["tid"] = c.tid
    if c.type == "T":
        # Export the CRC of the received payload; re-encoding can change its bytes.
        d["tcrc"] = c.received_tcrc
    if c.type == "F":
        d["tcrc"] = c.tcrc
        d["values"] = canon(c.values)
    if c.type == "D":
        d["pass"] = c.pass_
    if c.type == "G":
        d["page"] = c.page
        d["title"] = c.title
    if c.type in ("X", "x") or c.data:
        d["ext_id"] = c.ext_id
        d["data"] = {"$hex": bytes(c.data).hex()}
    if c.dict_version:
        d["dict_version"] = c.dict_version
    return d


def doc_json(doc, reject):
    d = {
        "form": doc.form,
        "version": doc.version,
        "caps": doc.caps,
        "libset": doc.libset,
        "libs": canon(doc.libs),
        "warnings": list(doc.warnings),
        "undecodable": canon(doc.undecodable),
        "reject": reject,
        # Unknown lower-case chunks are skipped by the reference (SPEC 3.2); 0.2 keeps them as
        # placeholders, and the Rust comparison drops them, so they are left out of the golden.
        "chunks": [chunk_json(c) for c in doc
                   if not (c.type.islower() and c.type not in ("u", "r", "x", "p"))],
    }
    if getattr(doc, "grammar", None) == 2:
        # Grammar-2 documents carry the stream header fields the Rust decoder reports too.
        d["grammar"] = 2
        d["nocrc"] = bool(doc.nocrc)
        d["lite"] = bool(doc.lite)
        if getattr(doc, "canvas", None) is not None:
            d["canvas"] = canon(doc.canvas)
        if getattr(doc, "msg", None) is not None:
            d["msg"] = canon(doc.msg)
    return d


def regen_qsl():
    """Rewrite the canonical QSL card files from samples_gen.qsl()."""
    qb = S.qsl()
    doc = qb.build(include=("H", "S", "D", "A"))
    raw = encode_sample(doc)
    (SAMPLES / "qsl.sbrd").write_bytes(F.as_file(raw))
    (SAMPLES / "qsl.svg").write_text(to_svg(F.decode(raw)))
    surface_to_pil(render_png(F.decode(raw), size=(1280, 1024))).save(SAMPLES / "qsl.png")
    for sz in ((320, 256), (640, 496)):
        surface_to_pil(render_png(F.decode(raw), size=sz)).save(SAMPLES / f"qsl_{sz[0]}x{sz[1]}.png")
    tch = qb.template_chunk(1)
    fch = qb.fields_chunk(1, S.qsl_fields())
    template = encode_sample(F.Doc([tch]), file=True)
    tch = F.decode(template)[0]
    fch.tcrc = tch.received_tcrc
    (SAMPLES / "qsl_template.sbrd").write_bytes(template)
    (SAMPLES / "qsl_fields.sbrd").write_bytes(encode_sample(F.Doc([fch]), file=True))
    cache = {tch.tid: tch}
    surface_to_pil(render_png(F.decode(encode_sample(F.Doc([fch]))), size=(640, 512), templates=cache)).save(
        SAMPLES / "qsl_from_template.png")
    # progressive damage demos (same offsets as measure.py)
    pdoc = qb.build(max_chunk=160, include=("H", "S", "D"))
    stream = bytearray(F.encode(pdoc))
    framed = [F.frame_chunk(c) for c in pdoc]
    off = 3 + sum(len(x) for x in framed[:3]) + 10
    stream[off] ^= 0x5A
    surface_to_pil(render_png(F.decode(bytes(stream)), size=(640, 512))).save(SAMPLES / "qsl_one_chunk_lost.png")
    cut = bytes(F.encode(pdoc))[: int(len(F.encode(pdoc)) * 0.4)]
    surface_to_pil(render_png(F.decode(cut), size=(640, 512))).save(SAMPLES / "qsl_first_40pct.png")
    # signed card (demo key), assembly of the drawing
    from scribe import asm
    doc = F.to_grammar2(S.qsl().build(include=("H", "S", "D")))
    qsl = encode_sample(doc)
    signed = signed_sample(doc, "N1VEC", False)
    p2 = SAMPLES / "p2"
    (p2 / "qsl_signed.sbrd").write_bytes(F.as_file(signed))
    (p2 / "qsl.scribe-asm").write_text(asm.disassemble(qsl))
    print("regenerated QSL", len(raw), "stream bytes")


def export_hershey(path: Path):
    buf = bytearray()
    buf += b"HRS1"
    fonts = []
    for fid in range(len(F.FONTS)):
        h = hershey_font(fid)
        glyphs = []
        for ch, g in h.all_glyphs.items():
            if not isinstance(ch, str) or len(ch) != 1:
                continue
            code = ord(ch)
            if code > 0xFFFF:
                continue
            strokes = []
            # Use the reference layout to place strokes relative to the glyph's left bearing.
            for st in h.strokes_for_text(ch):
                strokes.append([(int(x), int(y) - 9) for x, y in st])
            glyphs.append((code, int(g.char_width), strokes))
        glyphs.sort()
        fonts.append(glyphs)
    buf += struct.pack("<H", len(fonts))
    for glyphs in fonts:
        buf += struct.pack("<H", len(glyphs))
        for code, width, strokes in glyphs:
            buf += struct.pack("<HhH", code, max(-32768, min(32767, width)), len(strokes))
            for st in strokes:
                buf += struct.pack("<H", len(st))
                for x, y in st:
                    buf += struct.pack("<hh", max(-32768, min(32767, x)), max(-32768, min(32767, y)))
    path.write_bytes(buf)
    print("hershey", path, len(buf))


def export_symbols(path: Path):
    syms = {}
    for sid, ops in {**STDLIB, **MAPSYMS}.items():
        syms[str(sid)] = canon(ops)
    path.write_text(json.dumps(syms, separators=(",", ":")))
    print("symbols", path, path.stat().st_size)


def export_schem(path: Path):
    out = []
    for info in REG:
        params = []
        base = info.param
        params.append(base)
        # parametric bodies the samples actually vary (gates, headers, ICs, switches)
        if info.name in ("and", "or", "nand", "nor", "xor", "xnor", "buffer", "inverter",
                         "header", "ic", "switch_rotary", "relay", "opamp", "transformer"):
            for p in range(0, 9):
                if p != base:
                    params.append(p)
        if info.name == "port":
            params.extend((1, 2))  # Output and bidirectional ports have the same indexed pin.
        styles = {}
        for style in ("ieee", "iec"):
            styles[style] = {}
            for p in params:
                try:
                    d = info.build(style, p)
                except Exception:
                    continue
                key = "null" if p is None else json.dumps(p)
                styles[style][key] = {
                    "ops": canon(d.ops),
                    "pins": canon(d.pins),
                    "box": canon(d.bbox()),
                    "utext": canon(d.utext),
                    "label": d.label_side,
                }
        out.append({
            "idx": info.idx,
            "name": info.name,
            "prefix": info.prefix or "",
            "unit": info.unit,
            "klass": info.klass,
            "category": info.cat,
            "label": info.label,
            "param": info.param,
            "styles": styles,
        })
    path.write_text(json.dumps(out, separators=(",", ":")))
    print("schem", path, path.stat().st_size, "symbols", len(out))


def export_dem(path: Path):
    import numpy as np
    zpath = SCRIBE / "layers" / "dem" / "srtm1_crop.npz"
    if not zpath.exists():
        print("no dem")
        return
    d = np.load(zpath, allow_pickle=False)
    z = d["z"].astype(np.int16)
    # header: magic, rows, cols, lat_n f64, lon_w f64, step f64
    hdr = struct.pack("<4sII", b"DEM1", z.shape[0], z.shape[1])
    hdr += struct.pack("<ddd", float(d["lat_n"]), float(d["lon_w"]), float(d["step"]))
    src = str(d["source"]).encode()[:200]
    hdr += struct.pack("<H", len(src)) + src
    path.write_bytes(hdr + z.tobytes())
    print("dem", path, path.stat().st_size, z.shape)


def export_goldens(*, pictures=True):
    GOLD.mkdir(parents=True, exist_ok=True)
    index = []
    for p in sorted(SAMPLES.rglob("*.sbrd")):
        rel = p.relative_to(SAMPLES).as_posix()
        data = p.read_bytes()
        reject = None
        try:
            F.decode(data, policy="reject")
        except F.ScribeReject as e:
            reject = str(e)
        except Exception as e:
            reject = f"error: {e}"
        doc = F.decode(data, policy="best-effort")
        stem = rel[:-5]  # drop .sbrd
        jpath = GOLD / (stem + ".json")
        jpath.parent.mkdir(parents=True, exist_ok=True)
        jpath.write_text(json.dumps(doc_json(doc, reject), indent=1))
        # one frame, page 0, t = 0. Scale 1 so the PNG is the grid itself.
        png = GOLD / (stem + ".png")
        try:
            if pictures:
                render_png(doc, str(png), scale=1.0, t=0.0, page=0)
        except Exception as e:
            print("png fail", rel, e)
            png = None
        index.append({"file": rel, "bytes": len(data), "chunks": len(doc),
                      "reject": reject, "png": png is not None and png.exists()})
        print("golden", rel, len(doc), "reject" if reject else "ok")
    (GOLD / "index.json").write_text(json.dumps(index, indent=1))


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    GOLD.mkdir(parents=True, exist_ok=True)
    if "--golden-decodes" in sys.argv:
        export_goldens(pictures=False)
        return
    regen_qsl()
    export_hershey(ASSETS / "hershey.bin")
    export_symbols(ASSETS / "symbols.json")
    export_schem(ASSETS / "schem.json")
    from scribe.schematic.values import PARTS, PINNAMES
    (ASSETS / "schematic-pin-names.txt").write_text("\n".join(PINNAMES) + "\n")
    (ASSETS / "schematic-part-names.txt").write_text("\n".join(PARTS) + "\n")
    export_dem(ASSETS / "dem_crop.bin")
    export_goldens()


if __name__ == "__main__":
    main()
