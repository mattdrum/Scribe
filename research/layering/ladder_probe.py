"""Exercise bounded degradation on synthetic examples only.

This is a toy L0 validation envelope for policy tests, not a decoder of
SCRIBE wire. Framed op values E0/E8 are evaluated under the Phase 1b
hypothesis, without assigning codes or touching any production decoder.
"""
from binascii import crc_hqx
from pathlib import Path
from core_probe import (
    Card, Invalid, Reader, LOCAL_SCHEMA, NONE, STATUS, TAGS, STREAM_SCHEMA, WX,
    benchmark, encode, inspect_old_core, make_stream_schema, read_stream_schema, sized, svg, u,
)


def known_semantic(table_status, fallback_fields):
    if table_status == "match":
        return Card(1, "Synthetic forecast: 21.3 °C", ("Dry",))
    if table_status in ("missing", "mismatch"):
        return Card(2, f"Semantic table {table_status}", fallback_fields, True)
    raise ValueError("provide an explicit table status")


def opaque_media(codec=None, seconds=None, byte_count=None, alt=None):
    if codec is not None and seconds is not None and byte_count is not None:
        return Card(4, "Audio clip (codec unavailable)", (f"{seconds} s, {codec}, {byte_count} B",), True)
    if alt:
        return Card(5, "Text fallback", (alt,), True)
    return Card(6, "Unsupported opaque object", incomplete=True)


def frame(t, body):
    raw = bytes([t]) + sized(body)
    return raw + crc_hqx(raw, 0xffff).to_bytes(2, "big")


def read_frames(raw):
    r, scenes = Reader(raw), []
    while r.pos != len(raw):
        start = r.pos
        try:
            t = r.raw(1)[0]
            body = r.raw(r.u())
            stop = r.pos
            crc = int.from_bytes(r.raw(2), "big")
        except Invalid:
            scenes.append(Card(6, "Truncated object", incomplete=True))
            break
        if crc_hqx(raw[start:stop], 0xffff) != crc:
            scenes.append(Card(6, "Damaged object", incomplete=True))
        elif t == ord("T"):
            fields = Reader(body)
            scenes.append(Card(1, fields.text()))
            fields.finish()
        elif t == ord("O"):
            scenes.append(inspect_old_core(body))
        else:
            scenes.append(Card(6, "Unsupported object", incomplete=True))
    return scenes


def op(code, body=b""):
    return bytes([code]) + sized(body)


def draw_scope(ops, alt=None, approximation=None):
    """Unknown critical op suppresses the entire dependent object scope.

    The alt/approximation must be validated independently of the affected
    drawing bytes; an optional sibling cannot silently stand in for authority.
    """
    r = Reader(ops)
    queued = []
    for _ in range(256):
        if r.pos == len(ops):
            return Card(1, "Known L1 drawing", tuple(queued))
        code = r.raw(1)[0]
        body = r.raw(r.u())
        if 0xe0 <= code <= 0xe7:
            continue
        if 0xe8 <= code <= 0xef:
            if approximation:
                return Card(5, "L1 approximation (incomplete)", (approximation,), True)
            if alt:
                return Card(5, "Text fallback (incomplete)", (alt,), True)
            return Card(6, "Unsupported mandatory drawing operation", incomplete=True)
        if code != 1:
            return Card(6, "Unsupported drawing operation", incomplete=True)
        field = Reader(body)
        queued.append(field.text())
        field.finish()
    raise Invalid("too many drawing operations")


def cases():
    fields = ("21.3 °C", "enum code 14")
    known = known_semantic("match", fields)
    missing = known_semantic("missing", fields)
    mismatch = known_semantic("mismatch", fields)
    tags = encode(200, [WX], TAGS)
    schema = encode(200, [WX], LOCAL_SCHEMA)
    future = inspect_old_core(schema)
    # 5,000 is an unnamed enum code, not an unknown primitive encoding.
    unknown_field = inspect_old_core(encode(200, [WX + [(WX[-1][0], 5000)]], TAGS))
    # Unknown encoding: valid, bounded extension envelope, but no Core semantic to invent.
    unknown_kind = inspect_old_core(u(200) + sized(bytes([TAGS, 1, 1, 15, 0])))
    stream = encode(200, [WX], STREAM_SCHEMA)
    schema_cache = read_stream_schema(make_stream_schema(0, [WX]))
    opaque = opaque_media("Codec2 1200", "3.2", 480)
    alt = opaque_media(alt="Synthetic contact summary")
    no_types = inspect_old_core(encode(200, [STATUS], NONE))
    first, last = op(1, sized(b"known prefix")), op(1, sized(b"known suffix"))
    optional = draw_scope(first + op(0xe0, b"new annotation") + last)
    critical = draw_scope(first + op(0xe8, b"changes coordinates") + last, "Synthetic route available in text")
    approximation = draw_scope(first + op(0xef, b"future curve") + last, approximation="Approximation: polyline through 3 points")
    left, middle, right = frame(ord("T"), sized(b"left")), frame(ord("O"), tags), frame(ord("T"), sized(b"right"))
    damaged = middle[:-1] + bytes([middle[-1] ^ 1])
    recovered_damage = read_frames(left + damaged + right)
    recovered_trunc = read_frames(left + middle[:-1])
    assert known.rung == 1 and missing.rung == mismatch.rung == 2
    assert mismatch.lines == fields and missing.lines == fields and "Dry" not in mismatch.lines
    assert future.rung == unknown_field.rung == 3 and "enum code 5000" in unknown_field.lines[-1]
    assert inspect_old_core(tags) == future == inspect_old_core(stream, schema_cache)
    assert unknown_kind.rung == no_types.rung == 6 and not no_types.lines
    assert inspect_old_core(stream).rung == 6
    assert opaque.rung == 4 and alt.rung == 5
    assert optional.lines == ("known prefix", "known suffix")
    assert critical.rung == approximation.rung == 5 and "known suffix" not in critical.lines
    assert recovered_damage[0].title == "left" and recovered_damage[1].title == "Damaged object" and recovered_damage[2].title == "right"
    assert recovered_trunc[0].title == "left" and recovered_trunc[1].title == "Truncated object"
    assert len(recovered_trunc) == 2
    return {
        "01-known": known, "02-missing-table": missing, "03-mismatch-table": mismatch,
        "04-old-core-typed": future, "05-unnamed-field": unknown_field, "06-unknown-encoding": unknown_kind,
        "07-no-codec": opaque, "08-alt": alt, "09-no-types": no_types,
        "10-e0-optional": optional, "11-e8-mandatory": critical, "12-l1-approximation": approximation,
        "13-crc-damage": recovered_damage[1], "14-truncated": recovered_trunc[1],
    }


def approximation_svg():
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="280" height="105" viewBox="0 0 280 105">\n'
        '<rect width="280" height="105" fill="white"/>\n'
        '<polyline points="20,65 140,23 260,65" fill="none" stroke="black" stroke-width="2"/>\n'
        '<text x="20" y="94">Approximation only: future curve</text>\n</svg>\n'
    )


def main(out=None):
    results = cases()
    if out:
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        for key, card in results.items():
            (out / f"{key}.svg").write_text(approximation_svg() if key == "12-l1-approximation" else svg(card),
                                           encoding="utf-8")
    assert benchmark()
    print(f"{len(results)} synthetic degrade cases validated")


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else None)
