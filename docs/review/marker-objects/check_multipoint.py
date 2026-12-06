"""Documentation fixtures for the aggregate proposal. Never registered with a receiver."""

import argparse
import csv
import io
import itertools
import json
import math
import tempfile

import pytest
from pathlib import Path

from check_vectors import (
    EXT,
    HERE,
    LAT,
    LON,
    extension,
    fixture,
    legacy_check,
    ops_bytes,
)

from scribe import format as F
from scribe import maps, records, refs


def sample(mode, n):
    if mode == "track":
        return [(LAT + 3 * i, LON + 2 * i + (i % 3)) for i in range(n)]
    if mode == "area":
        return [
            (
                LAT + round(900 * math.sin(i * math.tau / n)),
                LON + round(900 * math.cos(i * math.tau / n)),
            )
            for i in range(n)
        ]
    return [
        (
            LAT + (i * 8573 % 32001) - 16000 * (i > 0),
            LON + (i * 13259 % 40001) - 20000 * (i > 0),
        )
        for i in range(n)
    ]


def marker(p):
    return ("GEOMARK", *p, 541, "")


def offsets(points):
    for (a, b), (c, d) in itertools.pairwise(points):
        yield c - a, (d - b + 18000000) % 36000000 - 18000000


def pack(mode, points, *, grid=None, override=False, action=None):
    n = len(points)
    native = mode in ("track", "area")
    if mode == "area" and len(set(points)) < 3:
        raise ValueError("an AREA needs three distinct vertices")
    w = F.W()
    w.u8(0xE1)
    w.u8(1)  # Aggregate on a GEOMARK anchor; optional Incident hint.
    flags = (
        ("scatter", "track", "area").index(mode)
        | (8 if grid else 0)
        | (16 if override else 0)
        | (32 if action == "append" else 64 if action == "patch" else 0)
        | (128 if native else 0)
    )
    w.u8(flags)
    w.u(n - 1)
    mask = 20 | (32 if action else 0)
    w.u(mask)
    w.u8(2)
    w.rawstr("W1AW")
    if action:
        w.u(0)  # REF ordinal zero, even tag
    if grid:
        v, k = records.grid_pack(grid)
        w.u(v)
        w.u8(k)
    if action == "patch":
        w.u(1)
        w.u(1)
    if native:
        w.u(0)  # ordinal in r records, not a new record identity
    else:
        for dy, dx in offsets(list(reversed(points))):
            w.s(dy)
            w.s(dx)
    if override:
        w.u(1)
        w.u(n - 1)
        w.u(4)
        w.u8(5)  # one explicit priority at last point
    return ("XOP", EXT, bytes(w.b))


def legacy_geometry(mode, points, t0=1735689720):
    if mode == "track":
        t = t0
        fixes = []
        for i, (lat, lon) in enumerate(points):
            if i:
                t += 4 + i % 3
            fixes.append((lat, lon, None, t))
        return [("GTRACK", 1, "", 2, [fixes])], [("MTRACK", 1, 1)]
    return [("AREA", 1, "", 0, [points])], [("MAREA", 1, 0, 0, 0)]


def expected_deltas(ext, points):
    # Independent read of the fixture layout, including sparse and end-of-body checks.
    r = F.R(ext[2])
    assert r.u8() == 225 and r.u8() == 1
    flags = r.u8()
    mode = flags & 3
    n = r.u() + 1
    if (
        mode == 3
        or n > 256
        or (mode in (1, 2) and not flags & 128)
        or (mode == 2 and len(set(points)) < 3)
    ):
        raise ValueError("invalid geometry")
    mask = r.u()
    assert r.u8() == 2 and r.raw(r.u()) == b"W1AW"
    if mask & 32:
        assert r.u() == 0
    if flags & 8:
        v = r.u()
        k = r.u8()
        centre = maps.from_maidenhead(records.grid_unpack(v, k))[:2]
        assert points[-1] == tuple(round(x * 1e5) for x in centre)
    if flags & 64:
        assert (r.u(), r.u()) == (1, 1)
    if flags & 128:
        assert r.u() == 0
    else:
        out = [points[-1]]
        for i in range(1, n):
            y, x = out[-1]
            out.append((y + r.s(), (x + r.s() + 18000000) % 36000000 - 18000000))
        assert out == list(reversed(points))
    if flags & 16:
        assert [r.u(), r.u(), r.u(), r.u8()] == [1, n - 1, 4, 5]
    assert r.p == len(ext[2])


def separate(points, mode, batch=False):
    base = [marker(p) for p in points]
    vals = []
    t = 120
    for i, _ in enumerate(points):
        if i:
            t += 4 + i % 3
        vals.append({2: 2, 4: "W1AW", 7: t})
    mask = 20 | (128 if mode == "track" else 0)
    if batch:
        return ops_bytes([extension("geo", vals, mask, hint=1)] + base)
    return b"".join(
        ops_bytes([extension("geo", [v], mask, hint=1), m]) for v, m in zip(vals, base)
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--native")
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    ledger = []
    vectors = []

    def case(mode, n, name=None, points=None, **options):
        points = sample(mode, n) if points is None else points
        mark = ("GEOMARK", *points[-1], 541, f"+{n - 1}" if n > 1 else "")
        native = mode in ("track", "area")
        rec, draw = (
            legacy_geometry(
                mode,
                points,
                1735689750 if options.get("action") == "append" else 1735689720,
            )
            if native
            else ([], [])
        )
        ext = pack(mode, points, **options)
        expected_deltas(ext, points)
        raw = ops_bytes(rec + [ext, mark] + draw)
        vectors.append(
            dict(
                name=name or f"{mode}-{n}",
                mode=mode,
                n=n,
                anchor_e5=points[-1],
                label=mark[4],
                legacy_records_hex=ops_bytes(rec).hex(),
                draw_hex=ops_bytes([ext, mark] + draw).hex(),
                expected="compose",
            )
        )
        if not name:
            ledger.append(
                [
                    mode,
                    n,
                    len(raw),
                    len(separate(points, mode)),
                    len(separate(points, mode, True)),
                ]
            )
        return ext, mark, rec, draw

    with tempfile.TemporaryDirectory() as td:
        for mode in ("scatter", "track", "area"):
            for n in (1, 5, 20, 100):
                if mode == "area" and n == 1:
                    with pytest.raises(ValueError):
                        pack(mode, sample(mode, n))
                    continue
                e, m, rec, draw = case(mode, n)
                legacy_check("geo", [m], e, draw, args.native, Path(td), record_ops=rec)
    for mode in ("track", "area"):
        points = sample(mode, 5)
        op = pack(mode, points)
        body = bytearray(op[2])
        body[2] &= 0x7F
        with pytest.raises(ValueError):
            expected_deltas(("XOP", EXT, bytes(body)), points)
        vectors.append(
            dict(
                name="retired-inline-" + mode,
                private_body_hex=body.hex(),
                expected="reject binding without native geometry flag; draw V1 carrier",
            )
        )
    centre = tuple(round(x * 1e5) for x in maps.from_maidenhead("FN31rt")[:2])
    case(
        "scatter",
        2,
        "grid-6",
        points=[(centre[0] + 2, centre[1] + 3), centre],
        grid="FN31rt",
    )
    case("scatter", 2, "cross-antimeridian", points=[(100, 17999998), (101, -17999999)])
    case("scatter", 5, "shared-with-one-priority", override=True)
    pe, pm, pr, pd = case("track", 5, "parent")
    # Place META after GTRACK so the existing record ordinal remains zero.
    author = ("META", records.kv(records.META, AUTHOR="W1AW"))
    parent = fixture("geo", [pm], pe, pd, record_ops=[*pr, author])
    for action, rel in [("append", "annotate"), ("patch", "supersede")]:
        pts = sample("track", 7)[5:] if action == "append" else [(LAT + 4, LON + 5)]
        e, m, rec, draw = case("track", len(pts), action, points=pts)
        target = refs.make_ref(
            parent, rel, 8, origin="W1AW", target=refs.sel_records(0, 1)
        )
        child = F.encode(
            refs.with_refs(
                F.decode(fixture("geo", [m], e, draw, record_ops=[*rec, author])),
                [target],
            )
        )
        decoded = refs.refs_of(F.decode(child))[0]
        assert (
            decoded.id == refs.message_id(parent, 8)
            and decoded.rel_name == rel
            and decoded.target == refs.sel_records(0, 1)
        )
        vectors[-1].update(
            parent_stream_hex=parent.hex(),
            child_stream_hex=child.hex(),
            relation=rel,
            ref_entry_hex=refs.encode_entries([target]).hex(),
        )
    buf = io.StringIO()
    cw = csv.writer(buf, lineterminator="\n")
    cw.writerow(
        [
            "mode",
            "points",
            "aggregate_ops",
            "separate_objects",
            "batched_independent",
        ]
    )
    cw.writerows(ledger)
    for path, data in [
        (HERE / "multipoint-budgets.csv", buf.getvalue()),
        (HERE / "multipoint-vectors.json", json.dumps(vectors, indent=2) + "\n"),
    ]:
        if args.write:
            path.write_text(data)
        else:
            assert path.read_text() == data
    print(buf.getvalue())
    print(len(vectors), "aggregate vectors")


if __name__ == "__main__":
    main()
