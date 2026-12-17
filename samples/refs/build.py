#!/usr/bin/env python3
"""Build samples/refs: references, threads, corrections, orphans and the store-and-forward simulation.

    python samples/refs/build.py            # needs the map-tile cache, or network, for the SAR map
    SCRIBE_TILES=offline python samples/refs/build.py

All messages are real SCRIBE streams made by the reference encoder. Byte counts are on-air (stream form,
no file magic); the .sbrd files are file form (+8 bytes). Originators come from the transport (the store
is told who sent each message); no META is carried unless noted.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "scribe"), str(ROOT / "samples" / "gallery"), str(ROOT / "tools")]

from PIL import Image, ImageDraw  # noqa: E402

from scribe import refs as RF  # noqa: E402
from scribe import threadview as TV  # noqa: E402
from scribe import tiles  # noqa: E402
from scribe.asm import disassemble  # noqa: E402
from scribe.builder import Builder  # noqa: E402
from scribe.format import Doc, as_file, decode, frame_chunk  # noqa: E402
from trim_samples import encode_sample
from scribe.maps import MapBuilder  # noqa: E402
from scribe.transport import wire  # noqa: E402

tiles.configure(online=os.environ.get("SCRIBE_TILES", "").lower() != "offline", source="usgs-topo")
import build as GB  # noqa: E402  (samples/gallery/build.py: the SAR map factory)

K4, KN = "K2XYZ", "WA4XAB"
BYTES: dict = {}


def stream(doc) -> bytes:
    return encode_sample(doc, file=False)


def save(folder: Path, name: str, doc_or_raw, note: str = ""):
    raw = doc_or_raw if isinstance(doc_or_raw, (bytes, bytearray)) else stream(doc_or_raw)
    raw = bytes(raw)
    folder.mkdir(parents=True, exist_ok=True)
    f = as_file(raw)
    (folder / f"{name}.sbrd").write_bytes(f)
    (folder / f"{name}.asm").write_text(disassemble(f))
    BYTES[f"{folder.name}/{name}"] = dict(on_air=len(raw), file=len(f), id=RF.message_id(raw, 8).hex(), note=note)
    return raw


def ref_chunk_bytes(doc) -> int:
    return sum(len(frame_chunk(c)) for c in doc if c.type == RF.CHUNK)


def caption(img: Image.Image, lines, color=(29, 53, 87)) -> Image.Image:
    f = TV._font(14)
    lh = 21
    out = Image.new("RGB", (img.width, img.height + lh * len(lines) + 10), color)
    d = ImageDraw.Draw(out)
    for i, t in enumerate(lines):
        d.text((10, 6 + i * lh), t, fill=(255, 255, 255), font=f)
    out.paste(img, (0, lh * len(lines) + 10))
    return out


def side_by_side(panels, gap=14, bg=(236, 240, 244)):
    h = max(p.height for p in panels)
    out = Image.new("RGB", (sum(p.width for p in panels) + gap * (len(panels) + 1), h + 2 * gap), bg)
    x = gap
    for p in panels:
        out.paste(p, (x, gap))
        x += p.width + gap
    return out


# ------------------------------------------------------------------ 1. SAR map marked up in the field
def sar_markup():
    out = HERE / "sar_markup"
    GB.tiles.configure(source="usgs-topo")
    pb = GB.map_sar()
    parent_doc = pb.build()
    parent = save(out, "parent", parent_doc, "the SAR map the incident command sent (gallery map_sar)")
    # the team marks it up: circle, note with a leader, new waypoint
    b = Builder(640, 460)                        # H carries the canvas size and the palette; no background
    m = MapBuilder(b)
    b.style(stroke="#d00000", width=2.5, fill=None)
    m.rings(36.2050, -82.6600, 0.5, 1, unit="km", labels=False)
    b.style(stroke="#7a0000", width=1.2, tcolor="#7a0000")
    m.line((36.2310, -82.7000), (36.2090, -82.6640), mode="straight", arrow=True)
    m.text(36.2330, -82.7300, "boot prints, 2 persons, heading NE")
    cache = m.waypoint(36.1992, -82.6563, "cache", sym="x_mark", wid=4)
    m.draw_waypoints(wid=cache, name=True, size=14)
    ann_doc = RF.with_refs(b.build(), [RF.make_ref(parent, "annotate", origin=K4)])
    ann = save(out, "annotation", ann_doc, "WA4XAB's mark-up: a circle, a note with a leader, a new waypoint")
    # what the team would have to send without references: the whole map again, plus the marks
    full = GB.map_sar()
    full.style(stroke="#d00000", width=2.5, fill=None)
    fm = MapBuilder(full)
    fm.rings(36.2050, -82.6600, 0.5, 1, unit="km", labels=False)
    full.style(stroke="#7a0000", width=1.2, tcolor="#7a0000")
    fm.line((36.2310, -82.7000), (36.2090, -82.6640), mode="straight", arrow=True)
    fm.text(36.2330, -82.7300, "boot prints, 2 persons, heading NE")
    fid = fm.waypoint(36.1992, -82.6563, "cache", sym="x_mark", wid=4)
    fm.draw_waypoints(wid=fid, name=True, size=14)
    resend = save(out, "resend_whole_map", full.build(), "the same picture sent again as one message, no reference")
    BYTES["sar_markup/summary"] = dict(
        parent=len(parent), annotation=len(ann), resend=len(resend), ref_chunk=ref_chunk_bytes(ann_doc),
        saving=f"{1 - len(ann) / len(resend):.0%}", ratio=round(len(resend) / len(ann), 2))
    # renders
    st = RF.Store()
    pm = st.add(parent, origin=K4)
    am = st.add(ann, origin=KN)
    v = TV.render_message(st, am, scale=1.0)
    v.image.save(out / "annotation_overlay.png")
    parent_img = TV.render_message(st, pm).image
    parent_img.save(out / "parent.png")
    st2 = RF.Store()
    am2 = st2.add(ann, origin=KN)
    v2 = TV.render_message(st2, am2)
    v2.image.save(out / "annotation_orphan.png")
    s = BYTES["sar_markup/summary"]
    a = caption(parent_img, [f"1. K2XYZ sends the map: {s['parent']} bytes"])
    c = caption(v.image, [f"2. WA4XAB marks it up and sends {s['annotation']} bytes",
                          f"    (REF chunk {s['ref_chunk']} B; resending the whole map: {s['resend']} B, {s['saving']} less)"], (13, 110, 130))
    side_by_side([a, c]).save(out / "sar_markup.png")
    return ann, parent


# ------------------------------------------------------------------ 2. a three-message reply thread
def card(title, lines, color="#1d3557"):
    b = Builder(320, 44 + 18 * len(lines), bg="#fffdf8")
    b.rect(0, 0, 320, 24, fill=color, stroke=None)
    b.text(8, 17, title, size=11, font=1, tcolor="white", width=2)
    for i, t in enumerate(lines):
        b.text(10, 46 + 18 * i, t, size=10, tcolor="#1a1a1a", width=1)
    return b.build()


def thread3():
    out = HERE / "thread3"
    m1 = save(out, "msg1", card("K2XYZ NET", ["Newington shelter needs a 2 m portable", "radio by 1800Z. Who can bring one?"]), "root")
    d2 = RF.with_refs(card("WA4XAB", ["I can bring an HT and a mag-mount", "antenna. ETA 1730Z."], "#0d6e82"),
                      [RF.make_ref(m1, "reply", 4, origin=K4)])
    m2 = save(out, "msg2", d2, "reply to msg1 (4-byte id, callsign origin)")
    d3 = RF.with_refs(card("K2XYZ NET", ["Copy WA4XAB. Park at the north door", "and ask for Dana. Thanks!"]),
                      [RF.make_ref(m2, "reply", 4, origin=RF.callsign_hash(KN)), RF.make_ref(m1, "root", 4)])
    m3 = save(out, "msg3", d3, "reply to msg2 (16-bit origin hash) with the thread root named")
    plain = [len(stream(card("x", ["a"] * 2)))]
    st = RF.Store()
    for t, (raw, who) in enumerate(((m1, K4), (m2, KN), (m3, K4))):
        st.add(raw, origin=who, arrived=t)
    root = st.msgs[RF.full_digest(m1)]
    img = TV.render_thread(st, root, width=330)
    img.save(out / "thread.png")
    BYTES["thread3/summary"] = dict(msg1=len(m1), msg2=len(m2), msg3=len(m3), ref2=ref_chunk_bytes(d2), ref3=ref_chunk_bytes(d3))
    # the same thread seen from a receiver that missed message 1 and 2: only msg3
    st3 = RF.Store()
    mm = st3.add(m3, origin=K4)
    TV.render_message(st3, mm).image.save(out / "msg3_alone.png")
    return m1, m2, m3


# ------------------------------------------------------------------ 3. a correction of a typo'd net report
def net_report_parts():
    b = Builder(360, 230, bg="white")
    t = b.template(5)
    t.rect(0, 0, 360, 230, fill="white", stroke="#1d3557", width=2)
    t.rect(0, 0, 360, 32, fill="#1d3557", stroke=None)
    t.text(10, 22, "NET REPORT", size=14, font=1, tcolor="white", width=2)
    for i, lab in enumerate(["NET", "CONTROL", "DATE", "CHECK-INS", "TRAFFIC", "REMARKS"]):
        y = 56 + i * 28
        t.text(10, y, lab, size=10, font=1, tcolor="#7a2e0e", width=1)
        t.field(110, y, i, size=11, tcolor="#1a1a1a", width=1)
    tmpl = b.build(include=("H", "T"))
    return b, tmpl


def fields_v2(b, tid, values):
    """The fields chunk bound to the grammar-2 receipt (checksum) of its template chunk."""
    c = b.fields_chunk(tid, values)
    c.tcrc = decode(stream(Doc([b.template_chunk(tid)])))[0].received_tcrc
    return c


def correction():
    out = HERE / "correction"
    b, tmpl = net_report_parts()
    tchunk = next(c for c in tmpl if c.type == "T")
    templates = {tchunk.tid: tchunk}
    save(out, "template", tmpl, "the cached form; sent once, or built into the receiver")
    vals = ["Newington 2 m net", "K2XYZ", "2026-12-02", "71", "2 relays", "Closed 2100Z. 73"]      # 71: should be 17
    rep_doc = Doc(); rep_doc.append(fields_v2(b, 5, vals))
    report = save(out, "report", rep_doc, "net report with a typo: 71 check-ins")
    fix = Doc(); fix.append(fields_v2(b, 5, ["17"]))
    fix_doc = RF.with_refs(fix, [RF.make_ref(report, "supersede", 4, target=RF.sel_fields(3, 1))])
    corr = save(out, "correction", fix_doc, "replaces field 3 only")
    full = Doc(); full.append(fields_v2(b, 5, ["Newington 2 m net", "K2XYZ", "2026-12-02", "17", "2 relays", "Closed 2100Z. 73"]))
    resend = save(out, "resend_whole_report", full, "the report sent again, corrected, with no reference")
    BYTES["correction/summary"] = dict(report=len(report), correction=len(corr), resend=len(resend),
                                       ref_chunk=ref_chunk_bytes(fix_doc), saving=f"{1 - len(corr) / len(resend):.0%}")
    st = RF.Store()
    pm = st.add(report, origin=K4)
    cm = st.add(corr, origin=K4)
    vo = TV.render_message(st, pm, templates)           # the old one, now stamped
    vn = TV.render_message(st, cm, templates)           # the corrected one
    vo.image.save(out / "report_superseded.png")
    vn.image.save(out / "corrected.png")
    st0 = RF.Store()
    first = st0.add(report, origin=K4)
    v0 = TV.render_message(st0, first, templates)
    v0.image.save(out / "report_as_first_received.png")
    s = BYTES["correction/summary"]
    a = caption(v0.image, [f"1. report as first received ({s['report']} B), typo: 71"], (29, 53, 87))
    b2 = caption(vo.image, ["2. old report, once the fix arrives"], (170, 30, 30))
    c = caption(vn.image, [f"3. correction: {s['correction']} B on air (REF {s['ref_chunk']} B)",
                           f"    resending the report: {s['resend']} B"], (30, 120, 60))
    side_by_side([a, b2, c]).save(out / "correction.png")
    # a correction from someone else is not applied
    st2 = RF.Store()
    st2.add(report, origin=K4)
    forged = st2.add(corr, origin="W9XYZ")
    vf = TV.render_message(st2, forged, templates)
    vf.image.save(out / "correction_from_stranger.png")
    BYTES["correction/stranger"] = dict(status=vf.status, banner=vf.banner)
    return report, corr


# ------------------------------------------------------------------ 4. orphans
def orphans(ann, m3, corr):
    out = HERE / "orphan"
    out.mkdir(exist_ok=True)
    st = RF.Store()
    am = st.add(ann, origin=KN)
    v = TV.render_message(st, am)
    v.image.save(out / "annotation_orphan.png")
    st3 = RF.Store()
    mm = st3.add(m3, origin=K4)
    v3 = TV.render_message(st3, mm)
    v3.image.save(out / "reply_orphan.png")
    _b, tmpl = net_report_parts()
    tchunk = next(c for c in tmpl if c.type == "T")
    stc = RF.Store()
    cm = stc.add(corr, origin=K4)
    vc = TV.render_message(stc, cm, {tchunk.tid: tchunk})
    vc.image.save(out / "correction_orphan.png")
    fetch = wire.encode_fetch(wire.Fetch(tuple(r.id for r in v.missing), origin=K4))
    fetch2 = wire.encode_fetch(wire.Fetch(tuple(r.id for r in v3.missing[:2]), src=7))
    (out / "fetch_request.hex").write_text(
        "FETCH for the SAR map (4-byte id, origin K2XYZ): %s  (%d bytes)\n"
        "FETCH for msg3's parent (4-byte id, src byte 7): %s  (%d bytes)\n" % (fetch.hex(), len(fetch), fetch2.hex(), len(fetch2)))
    BYTES["orphan/summary"] = dict(fetch_one=len(fetch), fetch_with_src=len(fetch2), fetch_hex=fetch.hex(),
                                   missing=[str(r) for r in v.missing])
    a = caption(v.image, ["annotation received without its map: drawn on its own, items listed"], (180, 100, 0))
    b = caption(v3.image, ["reply received without its parent"], (180, 100, 0))
    side_by_side([a, b]).save(out / "orphans.png")


# ------------------------------------------------------------------ 5. store and forward simulation
def sfsim_run():
    from scribe.transport import sfsim
    out = HERE / "sfsim"
    sys.argv = ["sfsim", "--out", str(out), "--seeds", "8"]
    sfsim.main()


def main():
    global HERE
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE)
    parser.add_argument("--no-sim", action="store_true")
    args = parser.parse_args()
    HERE = args.out
    ann, parent = sar_markup()
    m1, m2, m3 = thread3()
    report, corr = correction()
    orphans(ann, m3, corr)
    if not args.no_sim:
        sfsim_run()
    (HERE / "bytes.json").write_text(json.dumps(BYTES, indent=1, default=str))
    print(json.dumps({k: v for k, v in BYTES.items() if k.endswith("summary") or "stranger" in k}, indent=1, default=str))


if __name__ == "__main__":
    main()
