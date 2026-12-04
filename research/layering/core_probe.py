"""Research-only Core fallback/typing model. No SCRIBE wire values are assigned.

Object envelope for the measurement: feature ULEB128, body-length ULEB128,
then body. Body starts with a mode octet and row-count ULEB128. Values are
the same bytes under all three usable shapes (plus an opaque control). Unit
IDs in this file are a miniature fictional probe registry, not assignments.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import IntEnum
from html import escape


class Kind(IntEnum):
    NUMBER = 0
    TEXT = 1
    TIME = 2
    POSITION = 3
    IDENT = 4
    ENUM = 5
    TABLE = 6
    REFERENCE = 7
    DURATION = 8


UNITS = {0: "", 1: "°C", 2: "Pa", 3: "m/s", 4: "V", 5: "m"}
TAGS, LOCAL_SCHEMA, STREAM_SCHEMA, NONE = range(4)
BOUND = 65536
MAX_FIELDS = 64
MAX_ROWS = 128


class Invalid(ValueError):
    pass


def u(value):
    if not 0 <= value < 2**63:
        raise Invalid("integer out of probe range")
    out = bytearray()
    while value >= 128:
        out.append(128 | (value & 127))
        value >>= 7
    out.append(value)
    return bytes(out)


def s(value):
    return u(2 * value if value >= 0 else -2 * value - 1)


def sized(data):
    return u(len(data)) + data


class Reader:
    def __init__(self, data):
        if len(data) > BOUND:
            raise Invalid("object too large")
        self.data = data
        self.pos = 0

    def raw(self, n):
        if not 0 <= n <= len(self.data) - self.pos:
            raise Invalid("short boundary")
        a = self.pos
        self.pos += n
        return self.data[a:self.pos]

    def u(self):
        n = 0
        for i in range(9):
            v = self.raw(1)[0]
            n |= (v & 127) << (7 * i)
            if v < 128:
                return n
        raise Invalid("varint width")

    def s(self):
        v = self.u()
        return -(v // 2 + 1) if v & 1 else v // 2

    def text(self):
        n = self.u()
        if n > 1024:
            raise Invalid("text limit")
        try:
            result = self.raw(n).decode("utf-8", "strict")
        except UnicodeError as exc:
            raise Invalid("invalid UTF-8") from exc
        if any(not c.isprintable() for c in result):
            raise Invalid("non-display character")
        return result

    def finish(self):
        if self.pos != len(self.data):
            raise Invalid("remaining bytes")


def decimal(n, exp):
    if not -9 <= exp <= 9:
        raise Invalid("scale limit")
    if exp >= 0:
        return str(n * 10**exp)
    whole, frac = divmod(abs(n), 10**(-exp))
    return ("-" if n < 0 else "") + f"{whole}.{frac:0{-exp}d}"


def kind(value):
    try:
        return Kind(value)
    except ValueError as exc:
        raise Invalid("unknown Core encoding") from exc


def encode_row(row, tagged):
    if len(row) > MAX_FIELDS:
        raise Invalid("field count")
    return b"".join((bytes([k]) if tagged else b"") + encode_value(k, v) for k, v in row)


def encode_value(k, v):
    if k == Kind.NUMBER:
        n, exp, unit = v
        return s(n) + s(exp) + u(unit)
    if k in (Kind.TEXT, Kind.IDENT):
        return sized(v.encode())
    if k in (Kind.TIME, Kind.DURATION):
        return s(v)
    if k == Kind.POSITION:
        return s(v[0]) + s(v[1])
    if k == Kind.ENUM:
        return u(v)
    if k == Kind.REFERENCE:
        if len(v) not in (4, 8, 32):
            raise Invalid("reference length")
        return sized(v)
    if k == Kind.TABLE:
        return u(len(v)) + b"".join(u(len(row)) + encode_row(row, True) for row in v)
    raise Invalid("unknown type")


def decode_value(r, k, depth=0):
    if k == Kind.NUMBER:
        n, exp, unit = r.s(), r.s(), r.u()
        return (decimal(n, exp) + " " + UNITS.get(unit, f"[unit {unit}]")).rstrip()
    if k in (Kind.TEXT, Kind.IDENT):
        return r.text()
    if k == Kind.TIME:
        try:
            return (datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=r.s())).isoformat()
        except OverflowError as exc:
            raise Invalid("time out of range") from exc
    if k == Kind.DURATION:
        return f"{r.s()} s"
    if k == Kind.POSITION:
        a, b = r.s(), r.s()
        if abs(a) > 9_000_000 or abs(b) > 18_000_000:
            raise Invalid("coordinate range")
        return f"{decimal(a,-5)}°, {decimal(b,-5)}°"
    if k == Kind.ENUM:
        return f"enum code {r.u()}"
    if k == Kind.REFERENCE:
        n = r.u()
        if n not in (4, 8, 32):
            raise Invalid("reference length")
        return "ref " + r.raw(n).hex()
    if k == Kind.TABLE:
        n = r.u()
        if n > 16 or depth >= 2:
            raise Invalid("table limit")
        return " ; ".join(", ".join(row) for row in (decode_row(r, None, depth+1) for _ in range(n)))
    raise Invalid("unknown Core encoding")


def decode_row(r, types, depth=0):
    if types is not None:
        return tuple(decode_value(r, k, depth) for k in types)
    n = r.u()
    if n > MAX_FIELDS:
        raise Invalid("field count")
    return tuple(decode_value(r, kind(r.raw(1)[0]), depth) for _ in range(n))


def signature(rows):
    k = tuple(t for t, _ in rows[0]) if rows else ()
    if any(tuple(t for t, _ in row) != k for row in rows):
        raise Invalid("schema requires stable row types")
    return k


def pack_types(types):
    if len(types) > MAX_FIELDS:
        raise Invalid("type count")
    tags = tuple(int(k) for k in types)
    return u(len(tags)) + bytes(tags[i] | ((tags[i+1] if i+1 < len(tags) else 0) << 4)
                                for i in range(0, len(tags), 2))


def unpack_types(r):
    n = r.u()
    if n > MAX_FIELDS:
        raise Invalid("type count")
    packed = r.raw((n+1)//2)
    return tuple(kind((packed[i//2] >> (4 * (i%2))) & 15) for i in range(n))


def make_stream_schema(schema_id, rows):
    return u(schema_id) + pack_types(signature(rows))


def read_stream_schema(raw):
    r = Reader(raw)
    schema_id = r.u()
    types = unpack_types(r)
    r.finish()
    return {schema_id: types}


def encode(feature, rows, mode, schema_id=0):
    if len(rows) > MAX_ROWS:
        raise Invalid("too many rows")
    head = bytes([mode]) + u(len(rows))
    if mode == TAGS:
        body = head + b"".join(u(len(row)) + encode_row(row, True) for row in rows)
    elif mode == LOCAL_SCHEMA:
        body = head + pack_types(signature(rows)) + b"".join(encode_row(row, False) for row in rows)
    elif mode == STREAM_SCHEMA:
        signature(rows)
        body = head + u(schema_id) + b"".join(encode_row(row, False) for row in rows)
    elif mode == NONE:
        body = head + b"".join(encode_row(row, False) for row in rows)
    else:
        raise Invalid("unknown encoder mode")
    return u(feature) + sized(body)


@dataclass(frozen=True)
class Card:
    rung: int
    title: str
    lines: tuple[str, ...] = ()
    incomplete: bool = False


def inspect_old_core(blob, schemas=None):
    """New research envelope understood by Core, feature itself unknown."""
    r = Reader(blob)
    feature = r.u()
    body = Reader(r.raw(r.u()))
    r.finish()
    notice = f"Unknown object {feature}"
    try:
        mode = body.raw(1)[0]
        n = body.u()
        if n > MAX_ROWS:
            raise Invalid("row count")
        if mode == LOCAL_SCHEMA:
            types = unpack_types(body)
        elif mode == STREAM_SCHEMA:
            types = (schemas or {}).get(body.u())
            if types is None:
                raise Invalid("schema not available")
        elif mode == TAGS:
            types = None
        else:
            raise Invalid("no Core types available")
        lines = tuple(f"Row {i}, field {j}: {value}"
                      for i in range(1, n+1)
                      for j, value in enumerate(decode_row(body, types), 1))
        body.finish()
    except Invalid:
        return Card(6, notice, incomplete=True)
    if not lines:
        return Card(6, notice, incomplete=True)
    return Card(3, notice, lines, True)


def svg(card):
    """Standalone text-only L1 presentation. No network/fonts from the object."""
    lines = (f"Rung {card.rung}: {card.title}", *card.lines)
    height = 18 * (len(lines) + 1)
    text = "\n".join(f'<text x="8" y="{18 * i}">{escape(line)}</text>'
                     for i, line in enumerate(lines, 1))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="{height}" '
            f'viewBox="0 0 880 {height}">\n'
            '<rect width="100%" height="100%" fill="white"/>\n'
            f'<g font-family="monospace" font-size="13">\n{text}\n</g>\n</svg>\n')


WX = [(Kind.NUMBER, (213,-1,1)), (Kind.NUMBER, (101220,0,2)),
      (Kind.NUMBER, (37,-1,3)), (Kind.TIME, 1_800_000_000),
      (Kind.IDENT, "N0SIM"), (Kind.ENUM, 14)]
HAB = [(Kind.POSITION, (123456, -234567)), (Kind.NUMBER, (10050,0,5)),
       (Kind.NUMBER, (369,-2,4)), (Kind.NUMBER, (4,0,0)),
       (Kind.ENUM, 2), (Kind.TIME, 1_800_000_000), (Kind.IDENT, "N0SIM")]
STATUS = [(Kind.TEXT, "Invented net status"), (Kind.DURATION, 120),
          (Kind.TABLE, [[(Kind.ENUM, 6), (Kind.TEXT, "Open")]]),
          (Kind.REFERENCE, bytes.fromhex("0188aabbcc33ee77"))]
SMALL = [(Kind.ENUM, 6)]


def benchmark():
    out = []
    for name, rows in (("one enum", [SMALL]), ("weather", [WX]), ("balloon", [HAB]),
                       ("status", [STATUS]), ("12 weather rows in one object", [WX]*12)):
        schema_wire = make_stream_schema(0, rows)
        schemas = read_stream_schema(schema_wire)
        values = tuple(encode(200, rows, mode) for mode in range(4))
        cards = tuple(inspect_old_core(blob, schemas) for blob in values)
        assert cards[0] == cards[1] == cards[2] and cards[0].rung == 3
        assert cards[3].rung == 6 and inspect_old_core(values[2]).rung == 6
        t, o, stream, n = map(len, values)
        out.append((name, n, t, o, stream + len(schema_wire), len(schema_wire),
                    t-n, o-n, stream+len(schema_wire)-n))
    rows = [WX]
    values = [len(encode(200, rows, mode))*12 for mode in range(4)]
    t,o,stream,n = values
    schema_bytes = len(make_stream_schema(0, rows))
    out.append(("12 weather objects in one stream", n,t,o,stream+schema_bytes,schema_bytes,
                t-n,o-n,stream+schema_bytes-n))
    return out


if __name__ == "__main__":
    print("case | no types | per-field tags | object schema | stream schema | stream prelude | deltas tags/local/stream")
    for row in benchmark():
        print(" | ".join(map(str, row)))
