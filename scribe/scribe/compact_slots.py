"""Review prototype for the length-delimited compact block proposed in ADR 0013 §4.4.

Inputs and outputs are counted keyed slot lists. The enclosing TPLREF header stays intact.
"""
from . import keyed_slots as wire, slots
from .format import R, W

# Only the original immutable slot/type bindings participate. Future registry entries
# always travel under their own keys. Leave the station call accessible to keyed-only readers.
LAYOUT = {sid: slots.TYPES[row[1]]["wire_class"] for sid, row in slots.SLOTS.items() if 2 <= sid <= 48}
BLOCK = 0


def read_fields(block):
    r = R(block)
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
            body.str(field.value.decode("utf-8"))
    return wire.Field(BLOCK, 2, bytes(body.b))


def pack(fields):
    """Return the shorter representation. Preserve field order and duplicate precedence."""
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
    encoded = wire.encode(out)
    ordinary = wire.encode(fields)
    return encoded if len(encoded) < len(ordinary) else ordinary


def unpack(block):
    fields = []
    for field in read_fields(block):
        if (field.slot_id, field.wire_class) != (BLOCK, 2):
            fields.append(field)
            continue
        r = R(field.value)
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
                value = r.str().encode("utf-8")
            fields.append(wire.Field(sid, wc, value))
        if r.more():
            raise ValueError("trailing compact data")
    return fields
