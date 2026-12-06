"""TPLREF slot-list candidates and decoders (ADR 0013 §§4.4–4.5).

All candidates share the same TPLREF header.
"""
from . import keyed_slots as wire, slots
from .format import R, W, ReceiveWorkLimit, DecodeTextLimit, DecodeTextArithmetic

# Only the original immutable slot/type bindings participate. Future registry entries
# always travel under their own keys. Leave the station call accessible to keyed-only readers.
LAYOUT = {sid: slots.TYPES[row[1]]["wire_class"] for sid, row in slots.SLOTS.items() if 2 <= sid <= 48}
BLOCK = 0


def read_fields(block, *, fuel=None):
    r = R(block, fuel=fuel)
    fields = wire.decode(r)
    if r.more():
        raise ValueError("trailing keyed slots")
    return fields


def packed_run(run):
    body = W()
    body.u(sum(1 << (field.slot_id - 1) for field in run))
    for field in run:
        if field.wire_class == 0:
            body.u(field.value)
        elif field.wire_class == 1:
            body.s(field.value)
        elif field.slot_id == 34:  # QSO table, kept opaque
            body.u(len(field.value))
            body.raw(field.value)
        else:
            body.str(field.value.decode("utf-8"), coding=True)
    return wire.Field(BLOCK, 2, bytes(body.b))


def pack(fields):
    """Build the grouped candidate, preserving field order and duplicate precedence."""
    out, run = [], []

    def flush():
        if run:
            block = packed_run(run)
            if len(wire.encode([block])) < len(wire.encode(run)):
                out.append(block)
            else:
                out.extend(run)
            run.clear()

    for field in fields:
        if field.slot_id == BLOCK:
            raise ValueError("slot 0 is reserved for a compact block")
        if LAYOUT.get(field.slot_id) != field.wire_class or (run and field.slot_id <= run[-1].slot_id):
            flush()
            out.append(field)
        else:
            run.append(field)
    flush()
    return wire.encode(out)


def unpack(block, *, fuel=None):
    fields = []
    for field in read_fields(block, fuel=fuel):
        if (field.slot_id, field.wire_class) != (BLOCK, 2):
            fields.append(field)
            continue
        fields.extend(group_fields(R(field.value, fuel=fuel)))
    return fields


def _text_value(r, recover):
    header = r.u()
    raw = r.raw(header >> 1)
    try:
        return r.string_body(header, raw).encode("utf-8")
    except (ReceiveWorkLimit, DecodeTextLimit, DecodeTextArithmetic):
        raise
    except ValueError:
        if recover:
            return None
        raise


def group_fields(r, *, recover=False):
    mask = r.u()
    if not mask or mask & 1 or mask >> 48:
        raise ValueError("invalid compact-v1 presence map")
    for sid, wc in LAYOUT.items():
        if not mask & (1 << (sid - 1)):
            continue
        if wc == 0:
            value = r.u()
        elif wc == 1:
            value = r.s()
        elif sid == 34:
            size = r.u()
            if size > r.end - r.p:
                raise ValueError("short QSO block")
            value = r.raw(size)
        else:
            value = _text_value(r, recover)
        yield wire.Field(sid, wc, value)
    if r.more():
        raise ValueError("trailing compact data")



# One count octet covers all 48 distinct alpha slots. Ordinary field counts
# colliding with these selectors retain their numeric value in two-octet ULEB.
SHORT_BASE = 0x40
SHORT_LAST = SHORT_BASE + 48
ENUM_OTHER = {7: (5, 23), 8: (6, 0)}  # frozen slot: (type ID, other index)


def _copy_row_text(r, w, to_short):
    if to_short:
        w.str(wire._blob(r).decode("utf-8"), coding=True)
    else:
        w.rawstr(r.str())


def _qso_rows(r, w, to_short):
    """Copy positional QSO values, changing only the strings' representation."""
    count = wire._read_uint(r)
    w.u(count)
    for _ in range(count):
        _copy_row_text(r, w, to_short)
        w.u(wire._read_uint(r))  # UTC
        for slot_id in (7, 8):  # band, then mode
            _, other = ENUM_OTHER[slot_id]
            index = wire._read_uint(r)
            w.u(index)
            if index == other:
                _copy_row_text(r, w, to_short)
        w.u(wire._read_uint(r))  # reports sent and received
        w.u(wire._read_uint(r))


def short_tags(fields):
    """Return a short-list candidate when every field has a frozen short tag."""
    if not 1 <= len(fields) <= 48:
        return None
    w = W()
    w.u8(SHORT_BASE + len(fields))
    for f in fields:
        if not 1 <= f.slot_id <= 48:
            return None
        w.u8(f.slot_id)
        wc = 2 if f.slot_id == 1 else LAYOUT[f.slot_id]
        v = f.value
        if f.wire_class != wc:
            enum = ENUM_OTHER.get(f.slot_id)
            if not (enum and isinstance(v, wire.TypedValue) and (v.type_id, v.version) == (enum[0], 0)):
                return None
            w.u(enum[1])
            w.str(v.payload.decode("utf-8"), coding=True)
        elif wc == 0:
            if f.slot_id in ENUM_OTHER and v == ENUM_OTHER[f.slot_id][1]:
                return None  # this index requires a literal label
            w.u(v)
        elif wc == 1:
            w.s(v)
        elif f.slot_id == 34:
            r = R(v)
            _qso_rows(r, w, to_short=True)
            if r.more():
                raise ValueError("trailing keyed QSO data")
        else:
            w.str(v.decode("utf-8"), coding=True)
    return bytes(w.b)


def _keyed_count(block):
    count = block[0]
    if SHORT_BASE < count <= SHORT_LAST:
        return bytes((count | 0x80, 0)) + block[1:]
    return block


def candidates(fields):
    # The entire header before the list is identical across the candidates.
    forms = {"plain": _keyed_count(wire.encode(fields)), "group": _keyed_count(pack(fields))}
    short = short_tags(fields)
    if short is not None:
        forms["short"] = short
    return forms


def smallest(fields):
    return min(candidates(fields).values(), key=len)


def _read_short(r, count):
    fields = []
    for _ in range(count):
        sid = r.u8()
        fields.append(short_field(r, sid))
    if r.more():
        raise ValueError("trailing short-tag data")
    return fields


def short_field(r, sid, *, recover=False):
    if not 1 <= sid <= 48:
        raise ValueError("undefined short slot tag")
    wc = 2 if sid == 1 else LAYOUT[sid]
    if wc == 0:
        v = wire._read_uint(r)
        if sid in ENUM_OTHER and v == ENUM_OTHER[sid][1]:
            wc = 3
            label = _text_value(r, recover)
            v = None if label is None else wire.TypedValue(ENUM_OTHER[sid][0], 0, label)
    elif wc == 1:
        n = wire._read_uint(r)
        v = (n >> 1) ^ -(n & 1)
    elif sid == 34:
        body = W()
        _qso_rows(r, body, to_short=False)
        v = bytes(body.b)
    else:
        v = _text_value(r, recover)
    return wire.Field(sid, wc, v)


def decode_list(block, *, fuel=None):
    r = R(block, fuel=fuel)
    lead = r.u8()
    if SHORT_BASE < lead <= SHORT_LAST:
        return _read_short(r, lead - SHORT_BASE)
    return unpack(block, fuel=fuel)
