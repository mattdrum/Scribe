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
    Chunk, Doc, as_stream, decode, encode, frame_chunk,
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
    b.text(4, 20, "CQ CQ DE N0SIM", size=10, tcolor="black", width=1)
    return b.build()


def _table():
    b = Builder(120, 60, bg="white")
    b.table(2, 2, [40, 40], 16, [["A", "B"], ["N0SIM", "FN42"]], header=True,
            fill="white", stroke="black", tcolor="black", size=8)
    return b.build()


def _grid():
    b = Builder(40, 20, bg="white")
    b.record("GRID", *RC.grid_pack("FN42"))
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
    m.waypoint(42.0625, -71.9583, "Redford", sym="pin")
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
    signed = blob + frame_chunk(Chunk("r", ops=[RC.sign_stream(blob, priv, "N0SIM", full_key=True)]))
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


def _ref_parent():
    return encode(_rect(), file=False)


def _ref_reply():
    from scribe import refs as RF
    return _file(RF.with_refs(_text(), [RF.make_ref(_ref_parent(), "reply", 4)]))


def _ref_annotate():
    from scribe import refs as RF
    sel = RF.sel_bbox(36.19, -82.71, 36.2, -82.69)
    b = Builder(32, 24)
    b.circle(12, 10, 6, stroke="red", fill=None, width=2)
    return _file(RF.with_refs(b.build(), [RF.make_ref(_ref_parent(), "annotate", 6, origin="N0SIM", target=sel)]))


def _ref_supersede():
    from scribe import refs as RF
    d = Doc()
    t = Builder(20, 20)
    tp = t.template(3)
    tp.field(0, 10, 0)
    d.append(t.fields_chunk(3, ["17"]))
    return _file(RF.with_refs(d, [RF.make_ref(_ref_parent(), "supersede", 4, target=RF.sel_fields(3, 1))]))


def _ref_multi():
    from scribe import refs as RF
    p = _ref_parent()
    return _file(RF.with_refs(_text(), [
        RF.Ref("reply", RF.message_id(p, 4), origin=RF.callsign_hash("N0SIM")),
        RF.Ref("root", RF.message_id(p, 8), same_origin=True),
        RF.Ref(9, bytes(range(5)), target=RF.sel_ops(2, 3))]))


def _ref_ack():
    from scribe import refs as RF
    return encode(RF.with_refs(Doc(), [RF.make_ref(_ref_parent(), "ack", 4)]), file=False)


def _caps_advisory():
    d = _text()
    d.advisory_caps = True
    d.caps = 1 | 8192 | 16384
    return _file(d)


def _caps_unknown_optional():
    d = _text()
    d.caps = 1 | (1 << 20)
    return _file(d)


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


def _equip():
    from scribe import equip as E
    d = E.load()
    b = Builder(120, 48, bg="white")
    b.text(4, 12, "N0SIM", size=10, tcolor="black", width=1)
    doc = b.build()
    eq = E.Equip([E.ref("rig", d.find("rig", "Icom IC-7300"), {"power_w": 100, "role": 0}),
                  E.ref("antenna", d.find("antenna", "Yagi-Uda"), {"elements": 3, "height_dm": 120}),
                  E.ref("feedline", d.find("feedline", "LMR-400"), {"length_dm": 300})],
                 box=(4, 20, 112, 24))
    doc.append(E.chunk(eq))
    return doc


def _lexicon():
    from scribe import lexicon as LX
    doc = Builder(160, 40, bg="white").build()
    doc.append(LX.chunk(LX.code_text("CQ POTA DE N0SIM US-2942 73 John Smith", box=(4, 4, 152, 32))))
    return doc


def _form():
    from scribe import forms as FM
    doc = Builder(320, 160, bg="white").build()
    doc.append(FM.chunk(FM.Record(1, {"to": "Net Control", "from": "Shelter 3", "subject": "Generator fuel",
                                      "date": "2026-12-02", "time": "1515L",
                                      "message": "Everyone safe here. Please don't worry. Request 50 gal diesel at Shelter 3 by 2100."},
                                  box=(0, 0, 320, 160))))
    return doc


def build():
    add("rect", _file(_rect()), "File magic, header, one filled rectangle.")
    add("nibble_polyline", _file(_nibble()), "A short polyline. Deltas that fit in -8..7 are nibble-packed.")
    add("text", _file(_text()), "One TEXT operator. The string uses whichever of raw UTF-8 and STX1 is shorter.")
    add("table", _file(_table()), "A two-by-two table. Cell text is raw UTF-8, not STX1.")
    add("grid_fn42", _file(_grid()), "GRID record for Maidenhead FN42.")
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
    from scribe import refs as RF
    par = _ref_parent()
    pid = RF.message_id(par, 8).hex()
    add("id_kat", par,
        "Message-ID known answer (SPEC 28.2). Stream form of the `rect` message. Canonical form (caps and CRCs removed): `"
        + RF.canonical(par).hex() + "`. SHA-256(`SCRIBE-ID1` + canonical) truncated: id8 = `" + pid + "`, id4 = `" + pid[:8] + "`. "
        "The same ID results from the file form, from a stream with another `caps` value, and from a stream without CRCs.")
    add("ref_reply", _ref_reply(), "REF chunk `p`, relation reply, 4-byte parent id `" + pid[:8] + "`, no origin. The chunk is 9 bytes with its frame: "
        "`70 05 00 <id4> <crc16>`. Decoders that do not know `p` skip it (it is lower case).")
    add("ref_annotate", _ref_annotate(), "Annotation: relation 2, 6-byte id `" + pid[:12] + "`, origin `N0SIM`, and a geo bbox selector (kind 2, unit 1e-4 deg). "
        "The overlay inherits the parent's MAPVIEW; it is drawn here without one, so a receiver that holds the parent is needed to place it.")
    add("ref_supersede_fields", _ref_supersede(), "Correction of one template field: relation 3, selector `fields[3:4]`. The F chunk carries only the replacement value `17`.")
    add("ref_multi", _ref_multi(), "Three entries: a reply with a 16-bit origin hash (`N0SIM` = 0x" + format(RF.callsign_hash("N0SIM"), "04x")
        + "), a thread root with an 8-byte id that inherits the origin, and an unknown relation 9 with an ops selector that a receiver shows as `rel9`.")
    add("ref_ack", _ref_ack(), "An acknowledgement and nothing else: header (3 bytes) plus one 9-byte REF chunk = 12 bytes on air. Stream form, no file magic.", roundtrip=True)
    add("caps_advisory", _caps_advisory(), "Capability bits 8192 (dimensions) and 16384 (refs) set on purpose (`advisory_caps`). A receiver that follows SPEC 3.1.1 accepts it; "
        "the default encoder leaves both out. `scribe.format.set_caps` removes them.")
    add("caps_unknown_optional", _caps_unknown_optional(), "Capability bit 20 (not assigned). Under SPEC 3.1.1 it is in the ignorable class: the decoder renders and notes it, even under policy reject.")
    add("equipment_list", _file(_equip()),
        "Equipment dictionary list (SPEC section 29): an ignorable x chunk with ext id 65 after the drawing, three items with a layout box. "
        "The chunk is not in caps unless advisory caps are requested. Expected lines: `Icom IC-7300, 100 W, main`, "
        "`Yagi-Uda, 3-el, 12 m high`, `LMR-400, 30 m`. A receiver without the extension skips the chunk and draws the picture.")
    add("lexicon_text", _file(_lexicon()),
        "Lexicon-coded text (SPEC section 30): an ignorable x chunk with ext id 66 holding term, name and park-reference "
        "segments in a box. Expected text: `CQ POTA DE N0SIM US-2942 73 John Smith`. Lexicon v1 indexes are wire codes.")
    add("form_ics213", _file(_form()),
        "Form record (SPEC section 32.6): an ignorable x chunk with ext id 68, form 1 (ICS 213), six fields in a box. "
        "Date and time are typed (`2026-12-02`, `1515L`); the message is two phrase-book entries (ARL ONE and "
        "`Request {} gal diesel at {} by {}.`) with slots. Expected values: To `Net Control`, From `Shelter 3`, Subject "
        "`Generator fuel`, Message `Everyone safe here. Please don't worry. Request 50 gal diesel at Shelter 3 by 2100.`")
    add("lbox_pill", _file(_lbox_pill()),
        "LBOX label box (XOP 70, advisory bit 2^20; 0.2 native 0xD1): modal pill with auto ink, payload `13`. "
        "W1AW is drawn in white inside a navy pill. A receiver without LBOX skips the XOP and draws plain text.")
    add("lbox_callout", _file(_lbox_callout()),
        "LBOX one-shot group of 2 label ops (payload `62 07 02 77 50`) with an elbow leader to (-60, 40) "
        "from the first text point: one rounded box around W1AW / Newington CT.")
    add("morph_rect", _file(_morph_rect()),
        "Chunk A MORPH (0x84) with two rectangle targets and a morph track. Static receivers draw the 20×12 base rectangle.")
    add("morph_paints", _file(_morph_paints()),
        "Chunk A PMORPH (0x85) between two matching LINGRADs, plus scale_x and dash-phase tracks.")
    add("lbox_malformed", _file(_lbox_malformed()),
        "LBOX malformed payloads: `42 18` is truncated and ignored whole (K2XYZ plain); `13 ff` has a trailing unknown "
        "byte that is ignored (WA4XAB in a navy pill). Neither makes the stream invalid.")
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


def _lbox_pill():
    b = Builder(200, 80, bg="white")
    b.style(fill="navy", stroke=None, tcolor="black", size=24)
    b.lbox(ink=True)
    b.text(100, 40, "W1AW", align="c-mid")
    return b.build()


def _lbox_callout():
    b = Builder(240, 120, bg="white")
    b.style(fill="yellow", stroke="black", width=1, tcolor="black", size=16)
    b.lbox("rounded", once=2, pointer="elbow", target=(-60, 40))
    b.text(140, 40, "W1AW", align="c")
    b.text(140, 62, "Newington CT", align="c")
    return b.build()


def _morph_rect():
    b = Builder(64, 48, bg="white")
    with b.obj(1, (20, 20)):
        b.rect(10, 10, 20, 12, fill="red", stroke=None)
    b.morph(1, [(10, 10, 28, 12), (10, 10, 20, 20)])
    b.timeline(1.0, fps=10, loop=False)
    b.track(1, "morph", [(0, 0), (1, 1), (2, 2)])
    return b.build()


def _morph_paints():
    b = Builder(64, 48, bg="white")
    fill_a = b.lingrad(8, 8, 40, 8, [(0, "red"), (1, "blue")])
    fill_b = b.lingrad(8, 8, 40, 24, [(0, "yellow"), (1, "navy")])
    with b.obj(1, (24, 20)):
        b.rect(8, 8, 32, 24, fill=fill_a, stroke=None)
    b.pmorph(1, [fill_b], channel="fill")
    b.timeline(1.0, fps=10, loop=False)
    b.track(1, "fill_morph", [(0, 0), (1, 1)])
    b.track(1, "scale_x", [(0, 1), (1, 1.5)])
    b.track(1, "dash_phase", [(0, 0), (1, 8)])
    return b.build()


def _lbox_malformed():
    b = Builder(200, 80, bg="white")
    b.style(fill="navy", stroke=None, tcolor="black", size=24)
    b.cur.add("XOP", 70, bytes.fromhex("4218"))          # truncated: radius announced, missing
    b.text(40, 40, "K2XYZ")
    b.cur.add("XOP", 70, bytes.fromhex("13ff"))          # trailing unknown byte: ignored
    b.text(140, 40, "WA4XAB")
    return b.build()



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
