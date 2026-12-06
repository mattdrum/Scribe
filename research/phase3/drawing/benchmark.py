#!/usr/bin/env python3
"""Phase 3 drawing/compression lab. Never emits proposed encodings as SCRIBE."""
import argparse
import hashlib
import json
import platform
import statistics
import zlib
from copy import deepcopy
from pathlib import Path
from time import perf_counter_ns

from scribe import format as F
from scribe.builder import Builder

HERE = Path(__file__).resolve().parent
SHAPES = {"LINE", "RECT", "RRECT", "CIRCLE", "ELLIPSE", "ARC", "PIE"}
# Fixed before corpus construction. An experimental deflate preset; NOT STX1 or wire.
TEXT_PRESET = (b"station status link ready signal report time location direction "
               b"wind damage observed equipment message confirmed request "
               b"available local exercise check-in emergency operation field report ")


def corpus():
    scenes = []
    def scene(name, heading=None):
        b = Builder(480, 320, "#ffffff")
        if heading:
            b.text(14, 22, heading, size=12)
        scenes.append((name, b))
        return b
    b = scene("qsl", "SAMPLE QSL • SIM01")
    b.rect(10, 32, 450, 270, r=8)
    for i in range(12): b.circle(32 + i * 12, 66, 3)
    for i, label in enumerate(("Station: SIM02", "Time: 12:30 UTC", "Signal: 57", "Mode: SAMPLE")):
        b.text(28, 110 + i * 28, label, size=12)
    for name, fields in (
        ("net_checkin", ["Station", "Status", "Traffic", "Location"]),
        ("ics213_style", ["To", "From", "Subject", "Date", "Time", "Message", "Approved", "Reply"]),
        ("damage_assessment", ["Area", "Homes", "Roads", "Water", "Status", "Notes"]),
        ("skywarn_style", ["Hail", "Wind", "Measured or estimated", "Funnel", "Flooding", "Damage", "Location", "Time"]),
    ):
        b = scene(name, name.replace("_", " ").upper())
        for i in range(len(fields)): b.rect(205, 39 + i * 28, 224, 20)
        for i, label in enumerate(fields): b.text(15, 54 + i * 28, label, size=11)
    b = scene("wx_plot", "EXERCISE WIND OBSERVATIONS")
    for i in range(40): b.circle(18 + 11*i, 140 + (i*17 % 57), 2)
    b = scene("station_plot", "STATION ENVELOPE")
    for i in range(30): b.rect(19 + i*14, 240 - 4*(i%6), 5, 9 + i%5)
    b = scene("map", "FICTIONAL STATION GRID")
    for i in range(10): b.line(20, 42 + i*21, 440, 42 + i*21)
    for i in range(11): b.line(20 + 42*i, 42, 20 + 42*i, 231)
    for i in range(30): b.circle(32+(i%10)*42, 56+(i//10)*24, 4)
    b = scene("schematic", "CONTROL SCHEMATIC")
    for i in range(5):
        b.rect(20+i*86, 88, 42, 25)
        b.text(27+i*86, 105, str(i), size=10)
        if i != 4: b.line(62+i*86, 101, 106+i*86, 101)
    for i in range(20): b.circle(23+i*19, 154, 2)
    b = scene("chart", "WEEKLY EXERCISE COUNTS")
    for i, height in enumerate((14, 29, 47, 54, 28, 65, 78, 48, 33, 74, 55, 26)):
        b.rect(24 + i*34, 235-height, 22, height)
    b = scene("math", "MATH EXERCISE A")
    b.text(26, 88, "F = m * a", size=18)
    for i in range(18): b.ellipse(28+i*23, 126, 7, 4)
    b.text(26, 182, "sum i = n(n+1)/2", size=16)
    b = scene("diagram", "MESSAGE FLOW")
    for i in range(6): b.rect(70+i*58, 120, 42, 30, r=6)
    for i in range(6): b.text(77+i*58, 141, f"A{i}", size=11)
    for i in range(5): b.line(112+i*58, 135, 128+i*58, 135)
    b = scene("bulletin", "EXERCISE BULLETIN")
    prose = (
        "Station status report. The local exercise will use two observation periods.",
        "Confirm time and location before you send a report to the exercise controller.",
        "Record signal and equipment status. Report damage only within the scenario.",
        "Available stations may reply after the scheduled check-in.",
        "No response is needed outside the exercise.",
        "Message end. This test does not authorize an operation.",
    )
    for i, line in enumerate(prose): b.text(18, 52+i*25, line, size=9)
    trail = [(25+i*6, 100+(i%8 if i//8%2 == 0 else 7-i%8)*4) for i in range(64)]
    b = scene("connected_trail", "CONNECTED TRACK")
    b.cur.add("MOVE", trail[0])
    for p in trail[1:]: b.cur.add("LINE", p)
    b = scene("wide_delta_and_layers", "LAYERED GRAPH")
    for i in range(24): b.circle(28 if i%2 else 431, 48+i*9, 2+i%8)
    with b.layer(1):
        for i in range(24): b.circle(34+i*15, 53+(i*5)%133, 4)
    b = scene("path_curves", "CURVE EDGE CASE")
    p = b.path(30, 40, fill=0, stroke="#000000")
    p.cubic((40, 80), (90, 105), (140, 65))
    p.cubic((160, 45), (220, 81), (260, 130))
    p.end(stroke=True)
    with b.group(translate=(2, 2)):
        clip = b.path(28, 28)
        clip.lines([(160, 28), (160, 180), (28, 180)]).close().clip()
        for i in range(7): b.circle(45+i*15, 69, 9)
    return [(name, b.build()) for name, b in scenes]


def put(w, kind, value):
    {"u": w.u, "s": w.s, "b": w.u8}[kind](value)


def get(r, kind):
    return {"u": r.u, "s": r.s, "b": r.u8}[kind]()


def run_record(rows, pen, generic):
    """Lab record: placeholder/op-tag, op-index if generic, count, mask, base, delta rows.
    Placeholder is never an assigned opcode. Specific comparator implies common operands.
    """
    name = rows[0][0]
    code, fields = F.BY_NAME[name]
    assert name in SHAPES and fields[0] == "P" and set(fields[1:]) <= set("usb")
    shared = sum(1 << i for i in range(len(fields)-1)
                 if all(row[i+2] == rows[0][i+2] for row in rows))
    if not generic:
        shared = (1 << (len(fields)-1)) - 1 if name in {"CIRCLE", "ELLIPSE", "RECT", "RRECT"} else 0
        if any(any(row[i+2] != rows[0][i+2] for row in rows)
               for i in range(len(fields)-1) if (shared >> i) & 1):
            return None
    body = F.W()
    if generic: body.u8(code)
    body.u(len(rows))
    if generic: body.u(shared)
    for i, kind in enumerate(fields[1:]):
        if (shared >> i) & 1: put(body, kind, rows[0][i+2])
    px, py = pen
    for j, row in enumerate(rows):
        x, y = row[1]
        body.s(x-px); body.s(y-py)
        px, py = x, y
        for i, kind in enumerate(fields[1:]):
            if not ((shared >> i) & 1):
                if j: body.s(row[i+2]-rows[j-1][i+2])
                else: put(body, kind, row[i+2])
    # Charge one octet for the hypothetical encoding and explicit u body length.
    out = F.W()
    out.u8(0)  # lab placeholder, not protocol NOP here
    out.u(len(body.b))
    out.raw(bytes(body.b))
    return bytes(out.b)


def decode_lab(run, name, pen, generic):
    # Only called with generated lab inputs; no production import or dispatch.
    r = F.R(run)
    assert r.u8() == 0 and r.u() == len(run) - r.p
    code, fields = F.BY_NAME[name]
    if generic: assert r.u8() == code
    count = r.u()
    if generic: shared = r.u()
    else: shared = (1 << (len(fields)-1))-1 if name in {"CIRCLE", "ELLIPSE", "RECT", "RRECT"} else 0
    common = {i: get(r, kind) for i, kind in enumerate(fields[1:]) if (shared >> i) & 1}
    rows = []
    x, y = pen
    for j in range(count):
        x += r.s(); y += r.s()
        args = tuple(common[i] if i in common else rows[-1][i+2]+r.s() if j
                     else get(r, kind) for i, kind in enumerate(fields[1:]))
        rows.append((name, (x, y), *args))
    assert r.p == len(run)
    return rows


def partitions(chunks, mode, compress=False):
    """Instrument a dry-run framing size. No result is a SCRIBE object."""
    size, runs, eligible, damage = 0, 0, 0, 0
    verified = []
    for chunk_index, c in enumerate(chunks):
        if c.type != "D":
            size += len(F.pack_chunk(c, 'robust' if compress else None))
            continue
        out = bytearray([c.pass_])
        pen = F.Pen()
        i = 0
        while i < len(c.ops):
            name = c.ops[i][0]
            j = i+1
            while name in SHAPES and j < len(c.ops) and c.ops[j][0] == name:
                j += 1
            run = c.ops[i:j]
            start_pen = (pen.x, pen.y)
            stock = F.W()
            F.encode_ops(run, stock, pen)
            proposed = None if len(run) < 2 else run_record(run, start_pen, mode == "generic")
            eligible += len(run) if proposed is not None else 0
            if proposed is not None and len(proposed) < len(stock.b):
                recovered = decode_lab(proposed, name, start_pen, mode == "generic")
                assert recovered == run
                # Verify all (run, index) addresses are stable and the next op sees the same pen.
                assert all(run[k] == recovered[k] for k in range(len(run)))
                assert recovered[-1][1] == (pen.x, pen.y)
                verified.append((chunk_index, i, name, len(run), start_pen, proposed, len(stock.b)))
                runs += 1
                damage += len(run)
                out.extend(proposed)
            else:
                out.extend(stock.b)
            i = j
        raw = len(F._frame("D", bytes(out)))
        size += min(raw, len(F._frame("D", bytes(out), F.COMP_ZSTD))) if compress else raw
    return size, runs, eligible, damage, verified


def path_controls():
    """POLYLINE vs LINE for identical connected points, not guaranteed same stroke join."""
    rows = []
    for count, step in ((3, 4), (16, 4), (64, 4), (64, 80)):
        points = [(24 + i*step, 92+(i%5)*4) for i in range(count+1)]
        b = Builder(max(480, points[-1][0]+10), 320)
        b.polyline(points)
        poly = b.build()
        line = [F.Chunk("H", w=b.w, h=b.h, bg=0),
                F.Chunk("D", ops=[("MOVE", points[0]), *(("LINE", p) for p in points[1:])])]
        actual_line = F.encode(line, file=True)
        actual_poly = F.encode(poly, file=True)
        prefix = len(F.encode(line, file=True, header=True))-len(F.encode(line, header=False))
        proposed, runs, *_ = partitions(line, "generic")
        assert F.decode(actual_poly)[1].ops[1][1] == points[1:]
        rows.append(dict(segments=count, step=step, stock_line_file=len(actual_line),
                         stock_polyline_file=len(actual_poly),
                         lab_generic_equivalent_line_file=prefix+proposed, accepted_runs=runs))
    return rows


def multi_controls():
    """Stock P_LINES and P_CUBICS path-equivalent geometry; no reference aliasing claim."""
    results = []
    for n in (3, 16, 64):
        for family in ("lines", "cubics"):
            single = Builder(512, 256)
            multi = Builder(512, 256)
            a, b = single.path(8, 40), multi.path(8, 40)
            if family == "lines":
                segs = [(12+i*5, 38+(i%3)*4) for i in range(n)]
                for s in segs: a.line(*s)
                b.lines(segs)
            else:
                segs = [((10+i*6, 42), (12+i*6, 44), (14+i*6, 40)) for i in range(n)]
                for s in segs: a.cubic(*s)
                b.cubics(segs)
            a.end(stroke=True); b.end(stroke=True)
            src, pat = [F.encode(k.build(),file=True) for k in (single,multi)]
            copied = list(F.decode(pat)[1].ops[1][1])
            if family == "cubics": copied = [tuple(x) for x in copied]
            assert copied == segs
            results.append(dict(family=family, segments=n, single_file=len(src), multi_file=len(pat)))
    return results


def raw_text_file(doc):
    """Force only top-level draw TEXT payload strings to raw using the stock encoder."""
    doc = deepcopy(doc)
    for c in doc:
        if c.type == "D":
            c.ops = [(*op[:-1], F.RawStr(op[-1])) if op[0] == "TEXT" else op for op in c.ops]
    return F.encode(doc, file=True)


def crc_scope_vector(doc):
    """Benign verification: a wrong checksum drops that D and preserves next D."""
    assert [c.type for c in doc] == ["H", "D", "D"]
    stream = F.encode(doc, file=True)
    frame = F.frame_chunk(doc[1])
    prefix = len(stream)-sum(len(F.frame_chunk(c)) for c in doc)
    checksum = prefix+len(F.frame_chunk(doc[0]))+len(frame)-1
    changed = bytearray(stream)
    changed[checksum] ^= 1
    report = []
    survived = F.decode(bytes(changed), report=report)
    assert [c.type for c in survived] == ["H", "D"] and survived[-1].ops == doc[-1].ops
    assert ("D", "crc-fail") in report
    return dict(valid_file_hex=stream.hex(), bad_crc_offset=checksum,
                expected_types=["H","D"], expected_surviving_pass=doc[-1].pass_,
                expected_notice=["D","crc-fail"])


def entropy_blob(raw, preset=False):
    options = {"zdict": TEXT_PRESET} if preset else {}
    enc = zlib.compressobj(level=9, **options)
    payload = enc.compress(raw) + enc.flush()
    dec = zlib.decompressobj(**options)
    assert dec.decompress(payload) + dec.flush() == raw
    # Hypothetical tag + varint length + payload + CRC32; no tag allocated.
    w = F.W()
    w.u(len(payload))
    return 1+len(w.b)+len(payload)+4


def q95(values):
    return sorted(values)[max(0, (95*len(values)+99)//100-1)]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    import zstandard
    dict_bytes = F.standard_dicts()[1]
    results, vectors = [], {}
    modes = (None, "robust", "dict")
    for label, d in corpus():
        payloads = [F.encode(d, compress=m, file=True) for m in modes]
        raw, robust, dictionary = [len(blob) for blob in payloads]
        raw_text = raw_text_file(d)
        assert [c.ops for c in F.decode(raw_text)] == [c.ops for c in F.decode(payloads[0])]
        if label == "wide_delta_and_layers":
            vectors["_crc_scope"] = crc_scope_vector(d)
        assert dictionary <= robust <= raw
        semantic = [F.chunk_payload(c) for c in d]
        t = perf_counter_ns()
        for blob in payloads:
            decoded = F.decode(blob)
            assert [F.chunk_payload(c) for c in decoded] == semantic
        elapsed = perf_counter_ns() - t
        header = len(payloads[0])-len(F.encode(d, header=False))
        gen, gn, elig, affected, va = partitions(d, "generic")
        multi, mn, _, _, _ = partitions(d, "specific")
        compressed_gen = partitions(d, "generic", compress=True)[0]
        compressed_multi = partitions(d, "specific", compress=True)[0]
        assert header+gen <= raw and header+multi <= raw
        results.append(dict(case=label, raw_file=raw, stock_force_raw_draw_text_file=len(raw_text), stock_robust_file=robust,
                            stock_dict_file=dictionary, lab_generic_file=header+gen,
                            lab_specific_file=header+multi,
                            lab_generic_robust_file=header+compressed_gen,
                            lab_specific_robust_file=header+compressed_multi, generic_runs_used=gn,
                            specific_runs_used=mn, generic_eligible_items=elig,
                            generic_items_in_changed_crc_regions=affected,
                            lab_whole_deflate_file=entropy_blob(payloads[0]),
                            lab_whole_text_preset_file=entropy_blob(payloads[0], True)))
        if va:
            c, start, name, count, pen, rec, native_len = va[0]
            vectors[label] = dict(native_file_hex=payloads[0].hex(), native_sha256=hashlib.sha256(payloads[0]).hexdigest(),
                                  run_chunk=c, op_index=start, repeated_op=name, row_count=count, start_pen=pen,
                                  lab_record_hex=rec.hex(), native_run_bytes=native_len,
                                  expected_rows=d[c].ops[start:start+count])
        assert elapsed >= 0  # timings aren't golden and are omitted from checked-in JSON
    totals = {k:sum(r[k] for r in results) for k in results[0] if k != "case"}
    cold_standard = totals["stock_dict_file"]+len(dict_bytes)
    cold_preset = totals["lab_whole_text_preset_file"]+len(TEXT_PRESET)
    savings = [r["raw_file"]-r["lab_generic_file"] for r in results]
    data = dict(python=platform.python_version(), zstandard=zstandard.__version__, zlib=zlib.ZLIB_RUNTIME_VERSION,
                stock_dictionary_bytes=len(dict_bytes), stock_dictionary_sha256=hashlib.sha256(dict_bytes).hexdigest(),
                lab_preset_bytes=len(TEXT_PRESET), lab_preset_sha256=hashlib.sha256(TEXT_PRESET).hexdigest(),
                totals=totals, cold_once_stock_dictionary_lower_bound=cold_standard,
                cold_once_lab_preset_lower_bound=cold_preset, cases=results,
                generic_case_byte_savings_p50=statistics.median(savings),
                generic_case_byte_savings_p95=q95(savings), path_controls=path_controls(), multi_controls=multi_controls())
    if args.write:
        for name,obj in (("results.json",data),("vectors.json",vectors)):
            (HERE/name).write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")
    else:
        for name,obj in (("results.json",data),("vectors.json",vectors)):
            if (HERE/name).exists():
                expected = json.loads((HERE/name).read_text())
                # Toolchain strings are informational; exact bytes/outcomes are still compared.
                for key in ("python","zstandard","zlib"):
                    if key in obj: obj[key]=expected[key]
                assert json.loads(json.dumps(obj)) == expected, name
    print(json.dumps({k:v for k,v in data.items() if k!="cases"},indent=2,sort_keys=True))

if __name__ == "__main__":
    main()
