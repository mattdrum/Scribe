"""Measure ordered quotes and owner-only summaries against the same original streams."""

import argparse
import json

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from check_multipoint import offsets, sample
from check_vectors import EXT, HERE
from scribe import format as F, records, refs
from scribe.builder import Builder

CALLS = ("K2XYZ", "WA4XAB", "KA0XTT", "W1QTH")
EPOCH = 1735689600


def card(author):
    b = Builder(160, 160)
    b.record("META", records.kv(records.META, AUTHOR=author))
    b.mapview(0, 0, 160, 160, 42.1, -72.94, 41.5, -72.14, basemap="none")
    return b


def observations():
    rows = []
    for i, point in enumerate(sample("scatter", 20)):
        owner = CALLS[i // 5]
        time = 120 + 15 * (i % 5) + i // 5
        b = card(owner)
        b.record("WPT", 1, *point, None, EPOCH + time, 29, "", "")
        b.cur.add("MWPT", 1, 0, 13)
        rows.append((owner, time, point, F.encode(b.build())))
    # The compiler numbers this plot starting with the latest observation.
    # The receiver never sorts the source entries. Other rows need not be chronological.
    return list(reversed(rows))


def number_rows(rows):
    # Break a latest-time tie by arrival index. Preserve the other input rows in order.
    newest = max(range(len(rows)), key=lambda i: (rows[i][1], i))
    return [rows[newest], *rows[:newest], *rows[newest + 1 :]]


def encode_summary(rows, *, attributed=False):
    rows = number_rows(rows)
    n = len(rows)
    p = F.W()
    p.u8(0xE1)
    p.u8(1)
    p.u8(7 | (16 if attributed else 0))
    p.u(n - 1)
    p.u(0)
    p.s(rows[0][1])
    owners = list(dict.fromkeys(row[0] for row in rows))
    if attributed:
        p.u(len(owners))
        for owner in owners:
            p.rawstr(owner)
    quotes = []
    prev = None
    prev_time = rows[0][1]
    deltas = iter(offsets([row[2] for row in rows]))
    for i, (owner, time, _, original) in enumerate(rows):
        if i:
            dy, dx = next(deltas)
            p.s(dy)
            p.s(dx)
            p.s(time - prev_time)
        if attributed:
            p.u(owners.index(owner))
        else:
            quotes.append(
                refs.Ref(
                    "quote",
                    refs.message_id(original, 8),
                    origin=owner if owner != prev else None,
                    same_origin=owner == prev,
                )
            )
        prev, prev_time = owner, time
    b = card("W1AW")
    b.cur.add("XOP", EXT, bytes(p.b))
    b.cur.add("GEOMARK", *rows[0][2], 541, f"+{n - 1}" if n > 1 else "")
    return F.encode(refs.with_refs(b.build(), quotes) if quotes else b.build())


def verify(data, rows, attributed):
    rows = number_rows(rows)
    doc = F.decode(data)
    table = []
    for chunk in doc:
        if chunk.type == refs.CHUNK:
            entries, complete = refs.decode_entries(chunk.data)
            assert complete, "partial source list"
            table.extend(entry for entry in entries if entry.rel_name == "quote")
    ops = [op for c in doc if c.type == "D" for op in c.ops]
    mark = next(o for o in ops if o[0] == "GEOMARK")
    assert (
        mark[1:3] == rows[0][2]
        and rows[0][1] == max(v[1] for v in rows)
        and mark[4] == (f"+{len(rows) - 1}" if len(rows) > 1 else "")
    )
    r = F.R(next(o[2] for o in ops if o[0] == "XOP"))
    assert (r.u8(), r.u8(), r.u8()) == (225, 1, 23 if attributed else 7)
    n = r.u() + 1
    assert n == len(rows) and r.u() == 0
    t = r.s()
    y, x = mark[1:3]
    owners = [r.raw(r.u()).decode() for _ in range(r.u())] if attributed else []
    assert len(table) == (0 if attributed else n)
    for i, row in enumerate(rows):
        if i:
            y += r.s()
            x = (x + r.s() + 18000000) % 36000000 - 18000000
            t += r.s()
        if attributed:
            owner = owners[r.u()]
        else:
            entry = table[i]
            assert entry.rel_name == "quote" and entry.id == refs.message_id(row[3], 8)
            owner = entry.origin  # §28 resolves inheritance before relation filtering.
        obs = [op for c in F.decode(row[3]) if c.type == "r" for op in c.ops]
        assert (owner, t, (y, x)) == (
            records.unkv(records.META, obs[0][1])["AUTHOR"],
            obs[1][5] - EPOCH,
            obs[1][2:4],
        )
    assert r.p == r.end


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    rows = observations()
    summary = encode_summary(rows)
    attributed = encode_summary(rows, attributed=True)
    verify(summary, rows, False)
    verify(attributed, rows, True)
    # An intervening non-quote can provide origin scope without consuming a row.
    scoped = F.decode(summary)
    source_chunk = next(c for c in scoped if c.type == refs.CHUNK)
    entries, complete = refs.decode_entries(source_chunk.data)
    assert complete
    scope = refs.Ref("annotate", entries[0].id, origin=entries[0].origin)
    entries[0].origin = None
    entries[0].same_origin = True
    source_chunk.data = refs.encode_entries([scope, *entries])
    verify(F.encode(scoped), rows, False)
    # Public deterministic fixture key. Verify the compiler's signature over the entire unsigned prefix.
    key = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    sig = records.sign_stream(summary, key, "W1AW")
    signed = summary + F.frame_chunk(F.Chunk("r", ops=[sig]))
    assert records.verify_stream(
        signed, {sig[3]: key.public_key().public_bytes_raw()}
    ) == [("W1AW", True)]
    # Two reports from the same admitted object require two quotes, including a repeated ID.
    repeated = [rows[0], rows[0]]
    verify(encode_summary(repeated), repeated, False)
    for small in ([rows[0]], [rows[-1], rows[0], rows[1]]):
        for tier in (False, True):
            verify(encode_summary(small, attributed=tier), small, tier)
    raw = sum(len(r[3]) for r in rows)
    out = dict(
        compiler="W1AW",
        compiled_bytes=len(summary),
        signed_bytes=len(signed),
        attributed_bytes=len(attributed),
        relay_original_bytes=raw,
        wrapper_bytes_direct=sum(3 + len(r[0]) for r in rows),
        wrapper_bytes_one_relay=sum(3 + len(r[0]) + 5 for r in rows),
        originals_hex=[r[3].hex() for r in rows],
        compiled_hex=summary.hex(),
        signed_hex=signed.hex(),
        attributed_hex=attributed.hex(),
        points=[
            dict(
                row=i + 1,
                owner=o,
                time_since_epoch=t,
                lat_e5=pt[0],
                lon_e5=pt[1],
                source_id=refs.message_id(data, 8).hex(),
            )
            for i, (o, t, pt, data) in enumerate(rows)
        ],
    )
    file = HERE / "compiled-vector.json"
    if args.write:
        file.write_text(json.dumps(out, indent=2) + "\n")
    else:
        assert json.loads(file.read_text()) == out
    print(
        {k: v for k, v in out.items() if k.endswith("bytes") or k.startswith("wrapper")}
    )


if __name__ == "__main__":
    main()
