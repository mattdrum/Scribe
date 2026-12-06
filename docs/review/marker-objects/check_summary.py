"""Compare one compiled object with byte-for-byte relay of twenty fictional V1 originals."""

import argparse
import json

from check_multipoint import marker, offsets, sample
from check_vectors import EXT, HERE, ops_bytes
from scribe.builder import Builder

from scribe import format as F
from scribe import records, refs

CALLS = ("K2XYZ", "WA4XAB", "KA0XTT", "W1QTH")
EPOCH = 1735689600


def card(author):
    b = Builder(160, 160)
    b.record("META", records.kv(records.META, AUTHOR=author))
    b.mapview(0, 0, 160, 160, 36.5, -83.1, 35.9, -82.3, basemap="none")
    return b


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    originals = []
    provenance = []
    fields = []
    points = sample("scatter", 20)
    for i, pt in enumerate(points):
        # Source-order grouping makes repeated REF origins cheap. Times reflect acquisition,
        # including a backwards jump after each group, rather than compiler arrival order.
        owner = CALLS[i // 5]
        at = 120 + 15 * (i % 5) + i // 5
        b = card(owner)
        b.record("WPT", 1, *pt, None, EPOCH + at, 29, "", "")
        b.cur.add("MWPT", 1, 0, 13)
        raw = F.encode(b.build())
        originals.append(raw)
        ref = refs.make_ref(raw, "forward", 4, origin=owner)
        if i % 5:
            ref = refs.Ref("forward", ref.id, same_origin=True)
        provenance.append(ref)
        fields.append((owner, at, pt))
    assert len({r.id for r in provenance}) == 20
    w = F.W()
    w.u8(0xE1)
    w.u8(1)
    w.u8(7)
    w.u(19)
    w.u(0)
    w.s(fields[0][1])
    deltas = list(offsets(points))
    for i, (owner, t, pt) in enumerate(fields):
        if i:
            w.s(deltas[i - 1][0])
            w.s(deltas[i - 1][1])
            w.s(t - fields[i - 1][1])
        w.u(i << 1)  # p-entry ordinal, no owner override
    ext = ("XOP", EXT, bytes(w.b))
    b = card("W1AW")
    b.cur.add(*ext)
    b.cur.add(*marker(points[0]))
    baseline = F.encode(b.build())
    summary = F.encode(refs.with_refs(b.build(), provenance))
    received = F.decode(summary)
    table = refs.refs_of(received)
    r = F.R(ext[2])
    assert (r.u8(), r.u8(), r.u8(), r.u(), r.u()) == (225, 1, 7, 19, 0)
    t = r.s()
    y, x = points[0]
    prev_origin = None
    actual = []
    for i in range(20):
        if i:
            y += r.s()
            x += r.s()
            t += r.s()
        word = r.u()
        entry = table[word >> 1]
        assert word % 2 == 0
        original = next(
            o for o in originals if refs.message_id(o, len(entry.id)) == entry.id
        )
        owner = entry.origin if entry.origin is not None else prev_origin
        prev_origin = owner
        assert entry.rel_name == "forward"
        recordops = [op for c in F.decode(original) if c.type == "r" for op in c.ops]
        original_owner = records.unkv(records.META, recordops[0][1])["AUTHOR"]
        wpt = recordops[1]
        assert (owner, t, (y, x)) == (original_owner, wpt[5] - EPOCH, tuple(wpt[2:4]))
        actual.append(
            {
                "ref_ordinal": word >> 1,
                "source_id": entry.id.hex(),
                "owner": owner,
                "time_since_epoch": t,
                "lat_e5": y,
                "lon_e5": x,
            }
        )
    assert r.p == len(ext[2])
    out = {
        "name": "compiled-20",
        "compiler": "W1AW",
        "original_streams_hex": [b.hex() for b in originals],
        "compiled_stream_hex": summary.hex(),
        "source_reference_entries_hex": refs.encode_entries(provenance).hex(),
        "points": actual,
        "original_stream_sizes": list(map(len, originals)),
        "relay_original_bytes": sum(map(len, originals)),
        "compiled_bytes": len(summary),
        "ref_chunk_including_framing": len(summary) - len(baseline),
        "point_extension_bytes": len(ops_bytes([ext])),
        "complete_digest": refs.message_id(summary, 8).hex(),
        "embedded_original_signatures": 0,
    }
    path = HERE / "compiled-vector.json"
    if args.write:
        path.write_text(json.dumps(out, indent=2) + "\n")
    else:
        assert out == json.loads(path.read_text())
    print(
        {
            k: out[k]
            for k in (
                "relay_original_bytes",
                "compiled_bytes",
                "ref_chunk_including_framing",
                "point_extension_bytes",
                "complete_digest",
            )
        }
    )


if __name__ == "__main__":
    main()
