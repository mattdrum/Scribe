"""Review-only known answers. Existing V1 encoder/receivers see an opaque private XOP."""

import argparse
import csv
import json
import subprocess
import tempfile
from pathlib import Path

from scribe.builder import Builder

from scribe import format as F
from scribe import records, render

HERE = Path(__file__).resolve().parent
ROWS = json.loads((HERE / "registry.json").read_text())["glyphs"]
LAT, LON = 4180000, -7254000
EXT = (
    4096  # An experimental test envelope; this value is not requested for registration.
)


def draft_code(row):
    return int(row["draft_value"].removeprefix("D-"))


def ops_bytes(ops):
    w = F.W()
    F.encode_ops(ops, w)
    return bytes(w.b)


def positions(row_id=1):
    # Fictional survey points spaced by 0.00010 degrees; each coordinate costs four bytes.
    return LAT + 10 * (row_id - 1), LON + 10 * (row_id - 1)


def subject(r, kind, i, label="", time=None):
    lat, lon = positions(i)
    if kind == "geo":
        return ("GEOMARK", lat, lon, r["legacy_use"], label)
    return ("WPT", i, lat, lon, None, time, r["legacy_use"] - 512, label, "")


def extension(kind, entries, mask=0, first=1, hint=None):
    w = F.W()
    w.u8(1 | (64 if kind == "geo" else 0) | (128 if hint is not None else 0))
    if hint is not None:
        w.u8(hint)
    if kind == "wpt":
        w.u(first)
    w.u(len(entries) - 1)
    w.u(mask)
    for values in entries:
        for bit, write in enumerate((w.u, w.u, w.u8, w.u8, w.rawstr, w.u, w.u8, w.s)):
            if mask & (1 << bit):
                write(values[bit])
    return ("XOP", EXT, bytes(w.b))


def vector(
    name, kind, rows, entries, mask=0, hint=None, label="", time=None, override=None
):
    ext = extension(kind, entries, mask, hint=hint)
    if override is not None:
        ext = ("XOP", EXT, override)
    markers = [subject(r, kind, i, label, time) for i, r in enumerate(rows, 1)]
    draw = [("MWPT", 0, 1, 13)] if kind == "wpt" else []
    before = ops_bytes(markers + draw)
    after = ops_bytes(([ext] + markers) if kind == "geo" else markers + [ext] + draw)
    return (
        {
            "name": name,
            "carrier": kind,
            "count": len(rows),
            "fallback_use": [r["legacy_use"] for r in rows],
            "inputs": entries,
            "mask": mask,
            "hint": hint,
            "position_bytes": len(rows) * 8,
            "baseline_op_bytes": len(before),
            "proposal_op_bytes": len(after),
            "delta_to_baseline": len(after) - len(before),
            "overhead_vs_position": round((len(after) - 8 * len(rows)) / len(rows), 3),
            "private_xop_hex": ops_bytes([ext]).hex(),
            "baseline_ops_hex": before.hex(),
            "proposed_ops_hex": after.hex(),
        },
        markers,
        ext,
        draw,
    )


def fixture(kind, markers, ext, draw, *, record_ops=(), author=None, bounds=None):
    b = Builder(160, 160)
    b.mapview(
        0, 0, 160, 160, *(bounds or (41.82, -72.56, 41.78, -72.52)), basemap="none"
    )
    if author:
        b.record("META", records.kv(records.META, AUTHOR=author))
    for op in record_ops:
        b.record(*op)
    if kind == "wpt":
        for m in markers:
            b.record(*m)
    if ext:
        b.cur.add(*ext)
    for op in draw if kind == "wpt" else [*markers, *draw]:
        b.cur.add(*op)
    return F.encode(b.build())


def legacy_check(kind, markers, ext, draw, exe, temp, *, record_ops=()):
    bounds = None
    if markers and kind == "geo":
        lat, lon = (c / 100000 for c in markers[0][1:3])
        bounds = (lat + 0.02, lon - 0.02, lat - 0.02, lon + 0.02)
    geometry = next((op[4][0] for op in record_ops if op[0] in ("GTRACK", "AREA")), ())
    if len(geometry) > 1:
        lats = [p[0] / 100000 for p in geometry]
        lons = [p[1] / 100000 for p in geometry]
        margin = max(max(lats) - min(lats), max(lons) - min(lons), 0.0001) / 4
        bounds = (
            max(lats) + margin,
            min(lons) - margin,
            min(lats) - margin,
            max(lons) + margin,
        )
    pair = [
        fixture(kind, markers, e, draw, record_ops=record_ops, bounds=bounds)
        for e in (None, ext)
    ]
    # Compare to an empty frame too: two identical blank results would be a false pass.
    pair.append(fixture(kind, [], None, [], bounds=bounds))
    if len(geometry) > 1:
        pair.append(
            fixture(kind, markers, None, [], record_ops=record_ops, bounds=bounds)
        )
    inks = []
    native = []
    for i, data in enumerate(pair):
        buf = render.render_png(F.decode(data))
        inks.append(bytes(buf.get_data()))
        if exe:
            src = temp / f"{i}.sbrd"
            dst = temp / f"{i}.svg"
            src.write_bytes(data)
            subprocess.run([exe, src, dst], check=True, stdout=subprocess.DEVNULL)
            native.append(dst.read_bytes())
    assert inks[0] == inks[1] and inks[0] != inks[2]
    if len(geometry) > 1:
        assert inks[0] != inks[3], (
            "legacy path must remain visible beyond the counted anchor"
        )
        if exe:
            assert native[0] != native[3]
    if exe:
        assert native[0] == native[1] and native[0] != native[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--native", help="shipping render_cli executable")
    parser.add_argument(
        "--write", action="store_true", help="regenerate the review ledgers"
    )
    args = parser.parse_args()
    by = {r["scribe_key"]: r for r in ROWS}
    stock = ROWS[:49]
    new = by["incident.aad"]
    single = [{}]
    full = {
        0: draft_code(new),
        1: 3 + (5 << 4) + (1 << 8) + (1 << 9) + (2 << 11),
        2: 4,
        3: 64,
        4: "W1AW",
        5: 0,
        7: 120,
    }
    cases = [
        vector("geo-standard-49", "geo", stock, [{}] * 49),
        vector("wpt-standard-49", "wpt", stock, [{}] * 49),
        vector("geo-single-default", "geo", [stock[28]], single),
        vector("wpt-single-default", "wpt", [stock[28]], single),
        vector("geo-SAR-state", "geo", [new], [{0: draft_code(new), 2: 4}], 5),
        vector(
            "wpt-EmComm-label-time",
            "wpt",
            [by["ham.net-control"]],
            [{0: draft_code(by["ham.net-control"]), 4: "W1AW", 5: 1}],
            49,
            label="Post",
            time=1735689720,
        ),
        vector("geo-all-fields", "geo", [new], [full], 191, hint=2, label="Bay"),
        vector("geo-APRS-overlay", "geo", [by["aprs.a.26"]], [{5: 1, 6: ord("I")}], 96),
        vector(
            "unknown-version",
            "geo",
            [stock[29]],
            single,
            override=bytes.fromhex("42 00 00"),
        ),
        vector(
            "truncated-style",
            "geo",
            [stock[29]],
            single,
            override=bytes.fromhex("41 00 02 80"),
        ),
        vector("unknown-glyph", "geo", [stock[29]], [{0: 65000}], 1),
        vector(
            "oversize-count",
            "geo",
            [stock[29]],
            single,
            override=bytes.fromhex("41 80 02 00"),
        ),
    ]
    sample = [
        r
        for r in ROWS
        if r["draft_value"]
        and (r["source"] == "NAPSG" or r["scribe_key"].startswith("ham."))
    ]
    cases.append(
        vector(
            "geo-SAR-EmComm-run",
            "geo",
            sample,
            [{0: draft_code(r), 2: 2} for r in sample],
            5,
        )
    )
    with tempfile.TemporaryDirectory() as tmp:
        for v, m, e, d in cases:
            legacy_check(v["carrier"], m, e, d, args.native, Path(tmp))
    outputs = [
        dict(v, inputs=[{str(k): z for k, z in field.items()} for field in v["inputs"]])
        for v, *_ in cases
    ]
    for v in outputs:
        v["expected"] = {
            "unknown-version": "issued fallback for run",
            "truncated-style": "issued fallback for run",
            "oversize-count": "issued fallback for run",
            "unknown-glyph": "issued fallback for row",
        }.get(v["name"], "compose once per row")
    b = Builder(160, 160)
    b.mapview(0, 0, 160, 160, 41.82, -72.56, 41.78, -72.52, basemap="none")
    b.record(
        "APRS",
        LAT,
        LON,
        ord("I"),
        ord("&"),
        records.kv(records.APRSX, SRC="W1QTH", COURSE=90),
    )
    link = extension("geo", [{5: 1}], 32)
    b.cur.add(*link)
    b.cur.add("GEOMARK", LAT, LON, 538, "")
    data = F.encode(b.build())
    decoded = F.decode(data)
    record = next(op for c in decoded if c.type == "r" for op in c.ops)
    attrs = records.unkv(records.APRSX, record[5])
    assert (
        attrs["SRC"] == "W1QTH"
        and attrs["COURSE"] == 90
        and record[3:5] == (ord("I"), ord("&"))
    )
    linked = {
        "file_hex": data.hex(),
        "record_ordinal": 0,
        "source": attrs["SRC"],
        "true_course_degrees": attrs["COURSE"],
        "overlay": "I",
        "base": "alternate &",
        "fallback_use": 538,
        "source_symbol": "I&",
    }
    linked_path = HERE / "linked-aprs-vector.json"
    if args.write:
        linked_path.write_text(json.dumps(linked, indent=2) + "\n")
    else:
        assert json.loads(linked_path.read_text()) == linked
    path = HERE / "vectors.json"
    if args.write:
        path.write_text(json.dumps(outputs, indent=2) + "\n")
    else:
        assert json.loads(path.read_text()) == outputs
    # Isolated use per identity and incremental cost inside a homogeneous multi-marker run.
    budgets = []
    for r in ROWS:
        for kind in ("geo", "wpt"):
            mask = 0 if not r["draft_value"] or draft_code(r) < 49 else 1
            entry = {0: draft_code(r)} if mask else {}
            if r["presentation"] == "generic APRS" or r["source"] == "APRS":
                mask, entry = (
                    32,
                    {5: 1},
                )  # link to the existing APRS record (costed separately)
            elif r["presentation"] == "alias":
                target = by[r["canonical_key"]]
                mask = 1 if draft_code(target) >= 49 else 0
                entry = {0: draft_code(target)} if mask else {}
            v, *_ = vector("", kind, [r], [entry], mask)
            b = ops_bytes([subject(r, kind, 1)])
            budgets.append(
                [
                    r["scribe_key"],
                    kind,
                    8,
                    len(b),
                    v["proposal_op_bytes"],
                    len(b)
                    + (
                        v["proposal_op_bytes"]
                        - vector("", kind, [r], [{}])[0]["proposal_op_bytes"]
                    ),
                ]
            )
    from io import StringIO

    buf = StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(
        [
            "key",
            "carrier",
            "position",
            "carrier_record",
            "single_including_draw",
            "marginal_in_run",
        ]
    )
    w.writerows(budgets)
    path = HERE / "budgets.csv"
    if args.write:
        path.write_text(buf.getvalue())
    else:
        assert path.read_text() == buf.getvalue()
    print(f"{len(outputs)} legacy vectors; {len(budgets)} budget rows")
    for v in outputs:
        print(
            v["name"],
            v["position_bytes"],
            v["baseline_op_bytes"],
            v["proposal_op_bytes"],
            v["overhead_vs_position"],
        )


if __name__ == "__main__":
    main()
