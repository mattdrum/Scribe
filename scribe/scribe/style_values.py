"""Meter the value work added by the composed template-style receiver."""
import re
from .format import R, W
from . import keyed_slots as wire
from .slots import (KEYED_SLOTS, TYPES, CUSTOM_ENUMS, BY_NAME, BANDS, MODES,
                    EQUIP_SLOT, display, norm, _dec_value)


def decode_fields(fields, *, fuel=None):
    out, unknown = {}, []
    for field in fields:
        if fuel is not None:
            value = field.value
            data = value.payload if isinstance(value, wire.TypedValue) else value
            fuel.charge(16 + (2 * len(data) if isinstance(data, bytes) else 0))
        slot = KEYED_SLOTS.get(field.slot_id)
        if not slot:
            unknown.append(field.slot_id)
            continue
        name, t = slot["name"], slot["type"]
        typ = TYPES[t]
        v = field.value
        if t in CUSTOM_ENUMS and isinstance(v, wire.TypedValue) and (v.type_id, v.version) == (typ["id"], 0):
            value = v.payload.decode("utf-8")
        elif field.wire_class != slot.get("wire_class", typ["wire_class"]):
            unknown.append(field.slot_id)
            continue
        elif t in ("str", "call"):
            value = norm(name, v.decode("utf-8"))
        elif t in ("section", "equip", "enum"):
            choices = slot.get("enum", [])
            value = choices[v - 1] if 0 < v <= len(choices) else v
        elif t in ("band", "mode"):
            choices = BANDS if t == "band" else MODES
            if v >= len(choices) or v == (len(BANDS) - 1 if t == "band" else 0):
                unknown.append(field.slot_id)
                continue
            value = choices[v]
        elif field.wire_class == 1:
            value = v
        elif t == "qsos":
            body = R(v, fuel=fuel)
            value = _dec_value(body, t, keyed=True)
            if body.p != body.end:
                raise ValueError("invalid QSO rows length")
        elif name in BY_NAME or t in {"grid", "date", "utc", "rst", "freq", "uint", "qslreq"}:
            w = W()
            w.u(v)
            value = _dec_value(R(w.b, fuel=fuel), t)
        else:
            unknown.append(field.slot_id)
            continue
        out[name] = value
    return out, unknown


def flat(slots: dict, *, fuel=None) -> dict:
    """slot name -> display text, plus the qsos rows as q1.call, q1.utc, ..."""
    out = {}
    for k, v in slots.items():
        if fuel is not None:
            fuel.charge(32 + len(k) + (len(v) if isinstance(v, str) else 0))
        if k == "qsos":
            for i, q in enumerate(v, 1):
                if fuel is not None:
                    fuel.charge(160)
                out[f"q{i}.call"] = q["call"]
                out[f"q{i}.utc"] = q["utc"]
                out[f"q{i}.band"] = q["band"]
                out[f"q{i}.mode"] = q["mode"]
                out[f"q{i}.rst"] = q["rst_s"]
                out[f"q{i}.rstr"] = q["rst_r"]
            out["qn"] = str(len(v))
        elif k != EQUIP_SLOT:
            out[k] = display(k, v)
    return out


_OPT = re.compile(r"\{\?(.*?)\?\}")
_FLD = re.compile(r"\{([a-z0-9_.]+)(?:\|([^{}]*))?\}")


def expand_field(fmt: str, flat_slots: dict, *, fuel=None) -> str:
    """Field-format evaluation (SPEC 31.4): ``{slot}``; ``{slot|default}`` (the default when the slot was not sent);
    ``{? optional {slot} text ?}`` (dropped when it names an absent slot). A field naming an absent slot, with no default,
    is the empty string."""
    def one(f):
        if fuel is not None:
            fuel.charge(4 * len(f))
        miss = False

        def rep(m):
            nonlocal miss
            n, d = m.group(1), m.group(2)
            if n in flat_slots:
                if fuel is not None:
                    fuel.charge(4 * len(flat_slots[n]))
                return flat_slots[n]
            if d is not None:
                return d
            miss = True
            return ""
        out = _FLD.sub(rep, f)
        return "" if miss else out
    return one(_OPT.sub(lambda m: one(m.group(1)), fmt))
