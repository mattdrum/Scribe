"""Grammar-2 schematic flags and part placement. All part tails use the alpha layout."""
from functools import cache
import json

from .. import v02_tables as tables
from ..resources import RESOURCE_ROOT

COMPACT = 1 << 4
NOEXT = 1 << 5
ESC = 31
# Grammar-2 masks in alpha flag order (IEC, RKM, HOP, NOREF, NOVAL, EXT, NETS, WIRES).
FLAGS = (128, 4, 8, 256, 512, 64, 2, 1)


class LogicalBody(bytes):
    """Alpha-layout bytes from a grammar-2 stream (unsigned extents and fallback art)."""


@cache
def _library():
    # NOEXT and pin-anchored wires use the same published geometry as the core.
    return json.loads((RESOURCE_ROOT / "app/core/assets/schem.json").read_bytes())


def library_body(idx, style, param):
    symbol = _library()[idx]
    variants = symbol["styles"][style]
    key = param if param is not None else symbol["param"]
    return variants.get(str(key)) or variants.get("null")


def read_flags(r):
    flags = r.u()
    alpha = sum(1 << bit for bit, mask in enumerate(FLAGS) if flags & mask)
    return alpha, bool(flags & COMPACT), bool(flags & NOEXT)


def packed_flags(alpha):
    return COMPACT | sum(mask for bit, mask in enumerate(FLAGS) if alpha & (1 << bit))


def read_part(r, compact):
    if compact:
        head = r.u8()
        wire = head & 31
        if wire != ESC:
            o = ((head >> 5) & 1) | (head & 64) | (tables.SCHEM_HOT_DVK[wire] << 3)
            if head & 128:
                pair = r.u8()
                dx, dy = ((pair >> 4) ^ 8) - 8, ((pair & 15) ^ 8) - 8
            else:
                dx, dy = r.s(), r.s()
            return tables.SCHEM_LEGACY_OF_WIRE[wire], o, dx, dy
        if head != ESC:
            raise ValueError("reserved SCHEM ESC head bits")
    wire = r.u()
    return tables.SCHEM_LEGACY_OF_WIRE.get(wire, wire), r.u8(), r.s(), r.s()


def write_long(w, symbol, o, dx, dy):
    w.u(symbol)
    w.u8(o)
    w.s(dx)
    w.s(dy)


def write_part(w, symbol, o, dx, dy):
    wire = tables.SCHEM_WIRE_OF_LEGACY[symbol] if symbol < len(tables.SCHEM_WIRE_OF_LEGACY) else symbol
    if (wire < len(tables.SCHEM_HOT_DVK) and not o & (2 | 4 | 32 | 128)
            and (o >> 3) & 3 == tables.SCHEM_HOT_DVK[wire]):
        head = wire | ((o & 1) << 5) | (o & 64)
        if -8 <= dx <= 7 and -8 <= dy <= 7:
            w.u8(head | 128)
            w.u8(((dx & 15) << 4) | (dy & 15))
        else:
            w.u8(head)
            w.s(dx)
            w.s(dy)
    else:
        w.u8(ESC)
        write_long(w, wire, o, dx, dy)
