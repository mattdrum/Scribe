"""Schematic support for SCRIBE (SPEC section 16).

* library 9 "schematic-std" v1: 145 IEEE 315 / ANSI Y32.2 symbols with IEC 60617 variants
  (symlib.py), named pins on an 8-unit grid, SI value packing (values.py);
* the SCHEM op (0x6A, length-prefixed `code u len body`): a placed-part list plus either a
  netlist (receiver autoroutes orthogonal wires, router.py) or explicit H/V wires (schem.py);
* receiver-side expansion into ordinary SCRIBE drawing ops (expand.py), SVG and SPICE export.

Importing this package registers the op, capability bit 4096 and library 9.
Library 5 (USE ids 256-279) is unchanged; SCHEM type indices 0-23 mirror its order.
"""
from __future__ import annotations
from .. import format as F
from .. import libs as _libs

OPCODE = 0x6A
CAP_SCHEMATIC = 4096
LIB_ID = 9
LIB_VERSION = 1


def _enc(w, a):
    body = a[0]
    if not isinstance(body, (bytes, bytearray)):
        from .schem import encode as _e
        body = _e(body)
    if w.version == F.hdr02.GRAMMAR:
        from .schem import convert_v02
        body = convert_v02(F.R(body), unpack=False)
    w.raw(bytes(body))


def _dec(r, *, table_work=None, v02=False):
    from .schem import admit, convert_v02
    try:
        if v02:
            return [convert_v02(r, unpack=True, table_work=table_work)]
        body = bytes(r.raw(r.end - r.p))
        admit(body, table_work=table_work, fuel=r.fuel)
    except F.ReceiveWorkLimit:
        raise
    except (ValueError, IndexError, ArithmeticError) as e:
        raise F.DecodeSchematicLimit(f"invalid schematic body: {e}") from e
    # Validation does not rewrite the received body, supply styles or autoroute.
    return [body]


F.register_ops([(OPCODE, "SCHEM", _enc, _dec, CAP_SCHEMATIC)])


def _hash():
    from .symlib import library_digest
    return library_digest()[:4]


_libs.REGISTRY[LIB_ID] = ("schematic-std", LIB_VERSION, "SCHEM type indices 0-1023",
                          "IEEE 315 / IEC 60617 schematic symbols with pin maps (SPEC 16)")
_libs.LIBSETS[1][LIB_ID] = LIB_VERSION
_libs.FALLBACK[LIB_ID] = "draw with the local symbol set; unknown part types draw a labelled placeholder box"
_libs.HASHERS[LIB_ID] = _hash


def placeholder_ops(payload):
    """Drawing ops for a receiver that lacks the schematic capability: a dashed, labelled box where
    the schematic would go. Needs only the fixed payload prefix (s ox, s oy, u step, b flags, u w, u h)."""
    from .. import format as F
    r = F.R(payload)
    ox, oy, step, _fl, ew, eh = r.s(), r.s(), r.u(), r.u8(), r.u(), r.u()
    w, h = max(1, ew * step), max(1, eh * step)
    cx, cy = ox + w // 2, oy + h // 2
    size = max(5, min(12, w // 28, h // 6))
    ops = [("PUSH",), ("COLOR", 251, 200, 80, 0), ("STROKE", 252), ("TCOLOR", 252), ("FILL", 0), ("WIDTH", 3),
           ("DASH", (6, 4)), ("RECT", (ox, oy), w, h), ("DASH", ()), ("WIDTH", 2), ("TALIGN", 1 | 4), ("TSIZE", size)]
    for i, t in enumerate(("SCHEMATIC", "needs SCRIBE schematic support", "upgrade this receiver")):
        ops.append(("TEXT", (cx, cy + round((i - 1) * size * 1.6)), t))
    ops.append(("POP",))
    return ops


def render_op(interp, st, payload):
    """Interpreter hook: expand a SCHEM payload into drawing ops and run them in state st.
    A receiver without the capability (doc.unsupported) draws the placeholder box instead."""
    if getattr(interp, "unsupported", 0) & CAP_SCHEMATIC:
        try:
            interp.exec_ops(placeholder_ops(payload), dict(st))
        except F.ReceiveWorkLimit:
            raise
        except Exception as e:
            interp.incomplete.append(f"SCHEM placeholder: {e}")
        return
    from .schem import decode
    from .expand import Expander
    try:
        s = decode(payload, fuel=interp.budget.fuel)
        ex = Expander(s, charge=interp.budget.fuel.charge)
        custom_slot_zero = interp.slots.get(0) != ("c", (*F.STD_PALETTE[0], 255))
        stroke = st["stroke"]
        ink = stroke if stroke > 1 or (stroke == 1 and custom_slot_zero) else st["tcolor"]
        # Slot IDs are unsigned on the wire. A negative key is renderer-local.
        use_theme = ink == 0 or (ink == 1 and not custom_slot_zero)
        if use_theme:
            ink = -1
        ops = ex.ops(ink)
    except F.ReceiveWorkLimit:
        raise
    except Exception as e:                      # malformed body: note it, draw nothing
        interp.incomplete.append(f"SCHEM: {e}")
        return
    interp.warnings.extend(f"SCHEM: {w}" for w in getattr(ex, "warnings", []))
    state = dict(st)
    if state["tcolor"] == 1 and not custom_slot_zero:
        state["tcolor"] = ink
    if not use_theme:
        interp.exec_ops(ops, state)
        return
    from .. import themes
    bg = getattr(interp, "bg_rgba", None) or (255, 255, 255, 255)
    paper = "#" + bytes(bg[:3]).hex()
    colors = [themes.get(name)["colors"]["ink"] for name in ("modern", "dark")]
    color = max(colors, key=lambda c: themes.contrast(c, paper))
    slot = ink - 1
    previous = interp.slots.get(slot)
    interp.slots[slot] = ("c", (*bytes.fromhex(color[1:]), 255))
    try:
        interp.exec_ops(ops, state)
    finally:
        if previous is None:
            interp.slots.pop(slot, None)
        else:
            interp.slots[slot] = previous


def schem_op(s, nets=True, wires=None):
    """('SCHEM', payload) op for a Schematic. Default: netlist only (receiver routes);
    wires=True sends the sender's wires (exact appearance); both for hybrid."""
    from .schem import encode
    if wires is None:
        wires = not nets
    return ("SCHEM", encode(s, nets=nets, wires=wires))
