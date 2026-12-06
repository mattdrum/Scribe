"""Self-delimiting TPLREF fields, independent of the receiver's slot registry (ADR 0013 §4)."""
from dataclasses import dataclass

from .format import R, W, ReceiveWorkLimit


@dataclass(frozen=True)
class TypedValue:
    type_id: int
    version: int
    payload: bytes


@dataclass(frozen=True)
class Field:
    slot_id: int
    wire_class: int
    value: int | bytes | TypedValue


def _uint(w, value):
    if type(value) is not int or not 0 <= value < 1 << 64:
        raise ValueError("unsigned field integer out of range")
    w.u(value)


def _read_uint(r):
    start = r.p
    value = r.u()
    if r.p - start > 10 or value >= 1 << 64:
        raise ValueError("unsigned field integer out of range")
    return value


def _blob(r):
    size = _read_uint(r)
    if size > r.end - r.p:
        raise ValueError("short length-delimited field")
    return r.raw(size)


def encode(fields):
    """Write a slot block in the given order, including duplicate and unfamiliar keys."""
    w = W()
    w.u(len(fields))
    for field in fields:
        wc = field.wire_class
        if wc not in (0, 1, 2, 3):
            raise ValueError("invalid wire class")
        _uint(w, field.slot_id << 2 | wc)
        v = field.value
        if wc == 0:
            _uint(w, v)
        elif wc == 1:
            if type(v) is not int or not -(1 << 63) <= v < 1 << 63:
                raise ValueError("signed field integer out of range")
            w.s(v)
        else:
            if wc == 3:
                if not isinstance(v, TypedValue):
                    raise ValueError("expected a typed field")
                _uint(w, v.type_id)
                body = W()
                _uint(body, v.version)
                body.raw(v.payload)
                v = bytes(body.b)
            if not isinstance(v, bytes):
                raise ValueError("expected a byte string")
            w.u(len(v))
            w.raw(v)
    return bytes(w.b)


def read_value(r, key):
    """Read one envelope. None means its bounded typed header was malformed."""
    wc = key & 3
    if wc == 0:
        return _read_uint(r)
    if wc == 1:
        n = _read_uint(r)
        return (n >> 1) ^ -(n & 1)
    if wc == 2:
        return _blob(r)
    type_id = _read_uint(r)
    body = R(_blob(r), fuel=r.fuel)
    try:
        version = _read_uint(body)
    except ReceiveWorkLimit:
        raise
    except ValueError:
        return None
    return TypedValue(type_id, version, body.raw(body.end - body.p))


def decode(r):
    """Strict reader for callers that require a complete list."""
    fields = []
    for _ in range(_read_uint(r)):
        key = _read_uint(r)
        value = read_value(r, key)
        if value is None:
            raise ValueError("invalid typed field version")
        fields.append(Field(key >> 2, key & 3, value))
    return fields
