#!/usr/bin/env python3
"""Regenerate spec/vectors from the reference encoder.

    python spec/vectors/build_vectors.py
    python spec/vectors/build_vectors.py --check
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402

from scribe import records as RC  # noqa: E402
from scribe.asm import assemble, disassemble  # noqa: E402
from scribe.builder import Builder  # noqa: E402
from scribe.format import (  # noqa: E402
    Chunk, as_stream, decode, encode, frame_chunk,
)
from scribe.maps import MapBuilder  # noqa: E402
from scribe.schematic import schem_op  # noqa: E402
from scribe.schematic.schem import Schematic  # noqa: E402

HERE = Path(__file__).resolve().parent


def _file(doc, compress=None):
    return encode(doc, file=True, compress=compress)


def _rect():
    b = Builder(32, 24, bg="white")
    b.rect(1, 2, 10, 8, fill="black", stroke=None)
    return b.build()


def _nibble():
    b = Builder(40, 40, bg="white")
    b.polyline([(0, 0), (1, 0), (2, 1), (3, 1), (4, 0)], stroke="black", width=0.5)
    return b.build()


def _text():
    b = Builder(80, 40, bg="white")
    b.text(4, 20, "CQ CQ DE K4MBD", size=10, tcolor="black", width=1)
    return b.build()


def _table():
    b = Builder(120, 60, bg="white")
    b.table(2, 2, [40, 40], 16, [["A", "B"], ["K4MBD", "EM86"]], header=True,
            fill="white", stroke="black", tcolor="black", size=8)
    return b.build()


def _grid():
    b = Builder(40, 20, bg="white")
    b.record("GRID", *RC.grid_pack("EM86"))
    return b.build()


def _chart():
    b = Builder(80, 60, bg="white")
    b.record("DATASET", 1, RC.kv(RC.DATA, TITLE="n", YEXP=0, X0=0, DX=1), [("s", [1, 3, 2, 4])])
    b.chart(4, 4, 70, 40, 1, style="bar", grid=False)
    return b.build()


def _cw():
    b = Builder(40, 20, bg="white")
    b.audio().cw(0, "K", wpm=20, freq=700, vol=100)
    return b.build()


def _schem():
    b = Builder(160, 80, bg="white")
    s = Schematic(origin=(8, 8), step=6)
    s.add("resistor", 4, 4, "R1", value="1k")
    b.cur.ops.append(schem_op(s, nets=False, wires=False))
    return b.build()


def _wpt():
    b = Builder(80, 60, bg="white")
    m = MapBuilder(b)
    m.waypoint(36.1917, -82.7000, "Chuckey", sym="pin")
    return b.build()


def _q_chunk():
    """A file whose only extra chunk is an ancillary q the core decoder skips."""
    doc = _rect()
    raw = encode(doc, file=False)
    # q payload: index 1, total 1, set id 0x1234
    from scribe.format import W, _frame
    w = W()
    w.u(1)
    w.u(1)
    w.raw(b"\x12\x34")
    return b"\x89SCRB\r\n\x1a" + raw + _frame("q", bytes(w.b))


def _bad_crc():
    good = _file(_rect())
    # flip a payload bit inside the first chunk, leaving the CRC stale
    data = bytearray(good)
    data[20] ^= 0x01
    return bytes(data)


def _signed():
    doc = _rect()
    blob = encode(doc, file=False)
    priv = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    signed = blob + frame_chunk(Chunk("r", ops=[RC.sign_stream(blob, priv, "K4MBD", full_key=True)]))
    return b"\x89SCRB\r\n\x1a" + signed


def _dims_base():
    from scribe import dims as D
    b = Builder(120, 90, bg="white")
    b.wire(1, [[(-100, 0, 0), (100, 0, 0)], [(0, 0, 0), (0, 0, 50)]], "black", 1)
    b.place(2, 1)
    b.camera(0, 90, 0)
    b.draw3d(2, 60, 45, 0.25, shade=False)
    b.style(stroke="black", tcolor="black", width=1)
    return b, D


def _dims_linear():
    b, D = _dims_base()
    b.dims(D.setup(D.MM, D.MM, 0, 0, freq_khz=145000),
           D.lin((-100, 0, 0), (100, 0, 0), ("z", -30), tol=2),
           D.chain("z", (0, 0, 0), [20, 30], "x", 60, overall=True),
           D.lin((-100, 0, 0), (100, 0, 0), None, unit=D.LAM, prec=3))
    return b.build()


def _dims_all():
    b, D = _dims_base()
    b.dims(D.setup(D.MM, D.IN, 1),
           D.radius((0, 0, 25), 10, "y", 45, diameter=True),
           D.angle((0, 0, 0), (50, 0, 0), (35, 0, 35), 30),
           D.note((100, 0, 0), 10, -10, "end"),
           D.params([(1, 145000), (2, 50), (8, 0), ("Boom", "20 mm")], 2, 2, title="Antenna"))
    return b.build()


CASES = []


def add(name, blob, note, roundtrip=True):
    doc = decode(blob, policy="best-effort")
    text = disassemble(blob)
    if roundtrip:
        back = assemble(text)
        if as_stream(back) != as_stream(blob):
            raise SystemExit(f"{name}: assembly did not round-trip")
    CASES.append({
        "name": name,
        "note": note,
        "roundtrip": roundtrip,
        "hex": blob.hex(),
        "asm": text,
        "warnings": list(doc.warnings),
        "chunks": [c.type for c in doc],
    })


def build():
    add("rect", _file(_rect()), "File magic, header, one filled rectangle.")
    add("nibble_polyline", _file(_nibble()), "A short polyline. Deltas that fit in -8..7 are nibble-packed.")
    add("text", _file(_text()), "One TEXT operator. The string uses whichever of raw UTF-8 and STX1 is shorter.")
    add("table", _file(_table()), "A two-by-two table. Cell text is raw UTF-8, not STX1.")
    add("grid_em86", _file(_grid()), "GRID record for Maidenhead EM86.")
    add("chart_bar", _file(_chart()), "DATASET record and a bar CHART.")
    add("cw", _file(_cw()), "A one-letter CW clip in an ancillary u chunk.")
    add("schem_resistor", _file(_schem()), "One resistor as a SCHEM operator, no wires.")
    add("waypoint", _file(_wpt()), "One WPT record. No map frame, so nothing is drawn from it.")
    add("robust", _file(_text(), compress="robust"), "Per-chunk robust compression: raw or plain zstd, whichever is smaller.")
    add("qr_part_marker", _q_chunk(),
        "A q chunk (index 1 of 1). The core decoder skips it, so the assembly listing has no q line and will not reproduce the marker.",
        roundtrip=False)
    add("bad_crc", _bad_crc(), "The drawing chunk's CRC does not match, so the decoder keeps the header chunk only.", roundtrip=False)
    add("signed", _signed(), "Ed25519 over the stream prefix. Private key is the public demo key 00..1f. full_key=True.", roundtrip=True)
    add("dims_linear", _file(_dims_linear()),
        "XOP 64 dimension annotations (capability bit 8192): a SETUP with the design frequency, a linear dimension with an "
        "offset and a symmetric tolerance, a baseline chain with an overall dimension, and a length in wavelengths. "
        "Expected labels: `200 +-2 mm` (U+00B1), `20 mm`, `30 mm`, `50 mm` (overall), `0.097 \u03bb`.")
    add("dims_all", _file(_dims_all()),
        "XOP 64: SETUP in inches, a diameter dimension, an angle, a leader note and a parameter table. "
        "Expected labels: `\u2300 0.8 in`, `45\u00b0`, `end`.")
    return CASES


def render_md(cases):
    lines = [
        "# SCRIBE 1.0 test vectors",
        "",
        "Generated by `spec/vectors/build_vectors.py`. Bytes are the file form unless a note says otherwise.",
        "For a vector with `roundtrip: true`, `assemble` of the listing MUST reproduce the stream.",
        "For `bad_crc`, the listing is what remains after the damaged chunk is dropped, and it will not re-encode to the damaged bytes.",
        "",
    ]
    for c in cases:
        lines.append(f"## {c['name']}")
        lines.append("")
        lines.append(c["note"])
        lines.append("")
        lines.append(f"Chunks after decode: {', '.join(c['chunks']) or '(none)'}.")
        if c["warnings"]:
            lines.append("")
            lines.append("Warnings:")
            lines.append("")
            for w in c["warnings"]:
                lines.append(f"- {w}")
        lines.append("")
        lines.append("```")
        lines.append(c["asm"].rstrip())
        lines.append("```")
        lines.append("")
        lines.append(f"Hex ({len(bytes.fromhex(c['hex']))} bytes):")
        lines.append("")
        lines.append("```")
        h = c["hex"]
        lines.append("\n".join(h[i:i + 64] for i in range(0, len(h), 64)))
        lines.append("```")
        lines.append("")
    return "\n".join(lines) + "\n"


def main():
    cases = build()
    # q chunk: confirm the decoder dropped it
    q = next(c for c in cases if c["name"] == "qr_part_marker")
    if "q" in q["chunks"]:
        raise SystemExit("core decoder kept a q chunk; the vector's premise changed")
    blob = json.dumps(cases, indent=2) + "\n"
    md = render_md(cases)
    if "--check" in sys.argv:
        ok = (HERE / "vectors.json").read_text() == blob and (HERE / "VECTORS.md").read_text() == md
        if not ok:
            print("vectors drifted; re-run spec/vectors/build_vectors.py")
            sys.exit(1)
        print("vectors match")
        return
    (HERE / "vectors.json").write_text(blob)
    (HERE / "VECTORS.md").write_text(md)
    print(f"wrote {len(cases)} vectors")


if __name__ == "__main__":
    main()
