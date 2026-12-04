"""Length-framed ADR 0017 records. Coordinates are local to the framed op."""
from ..format import register_ops

OPS = set()


def register(code, name, encode, decode):
    register_ops([(code, name, encode, decode, 0)])
    OPS.add(name)


def write(w, types, values):
    if len(types) == 1:
        values = (values,)
    if len(types) != len(values):
        raise ValueError(f"expected {len(types)} fields")
    for typ, value in zip(types, values):
        if typ == "t":
            w.rawstr(value)
        elif typ == "p":
            w.s(value[0])
            w.s(value[1])
        elif typ == "b":
            w.u8(value)
        else:
            getattr(w, typ)(value)


def read(r, types):
    values = []
    for typ in types:
        if typ == "t":
            n = r.u()
            if n > r.end - r.p:
                raise ValueError("truncated UTF-8")
            value = r.raw(n).decode()
        elif typ == "p":
            value = (r.s(), r.s())
        elif typ == "b":
            value = r.u8()
        else:
            value = getattr(r, typ)()
        values.append(value)
    return values[0] if len(values) == 1 else tuple(values)


class Mask:
    """Ordered schema for optional fields. High bits are reserved for appends."""
    def __init__(self, **schema):
        self.schema = schema

    def put(self, w, data):
        if data.keys() - self.schema.keys():
            raise ValueError("unknown optional field")
        w.u(sum(1 << i for i, k in enumerate(self.schema) if k in data))
        for k, fmt in self.schema.items():
            if k in data:
                if isinstance(fmt, str):
                    write(w, fmt, data[k])
                else:
                    fmt.put(w, data[k])

    def get(self, r):
        mask = r.u()
        return {k: read(r, fmt) if isinstance(fmt, str) else fmt.get(r)
                for i, (k, fmt) in enumerate(self.schema.items()) if mask & (1 << i)}


class Array:
    def __init__(self, fmt, limit, count="u"):
        self.fmt, self.limit, self.count = fmt, limit, count

    def put(self, w, values):
        if len(values) > self.limit:
            raise ValueError("array limit")
        write(w, self.count, len(values))
        for v in values:
            if isinstance(self.fmt, str):
                write(w, self.fmt, v)
            else:
                self.fmt.put(w, v)

    def get(self, r):
        n = read(r, self.count)
        if n > self.limit:
            raise ValueError("array limit")
        return [read(r, self.fmt) if isinstance(self.fmt, str) else self.fmt.get(r) for _ in range(n)]


def masked(code, name, prefix, fields):
    def encode(w, args):
        if len(args) != len(prefix) + 1:
            raise ValueError(f"invalid {name} arguments")
        for typ, v in zip(prefix, args):
            write(w, typ, v)
        fields.put(w, args[-1])

    def decode(r):
        return (*[read(r, typ) for typ in prefix], fields.get(r))

    register(code, name, encode, decode)
