"""Independent cost oracle for legacy-comparable template references (no alpha writer)."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe import slots, textcode
from scribe.format import W


def ulen(v):
    return max(1, (v.bit_length() + 6) // 7)


def alpha_text(value):
    raw = value.encode("utf-8")
    coded = textcode.encode(value) if value and textcode.codable(value) else raw
    n = min(len(coded), len(raw))
    return ulen((n << 1) | int(n < len(raw))), n


def value_size(typ, value):
    if typ == "str":
        return sum(alpha_text(value))
    if typ in ("mode", "band"):
        index = slots.mode_index(value) if typ == "mode" else slots.band_index(value)
        if typ == "mode" and index >= len(slots.STARTER_V1_MODES):
            index = 0  # later additions used the custom label in alpha
        other = 0 if typ == "mode" else len(slots.BANDS) - 1
        return ulen(index) + (sum(alpha_text(value)) if index == other else 0)
    if typ == "qsos":
        types = ("str", "utc", "band", "mode", "rst", "rst")
        columns = ("call", "utc", "band", "mode", "rst_s", "rst_r")
        return ulen(len(value)) + sum(value_size(t, row[k]) for row in value for t, k in zip(types, columns))
    # The scalar types are exactly one varint in both layouts.
    w = W()
    slots._enc_value(w, typ, value)
    return len(w.b)


def payload_budget(ref):
    """Size of the alpha payload for these exact fields, or None for a v1-only field."""
    fields = [(k, v) for k, v in ref.slots.items() if v is not None and k != "equip"]
    if any(name not in slots.BY_NAME for name, _ in fields):
        return None
    size = 1 + ulen(ref.template) + ulen(len(fields))
    if ref.pack_id != 1:
        size += ulen(ref.pack_id)
    if ref.theme is not None:
        size += ulen(ref.theme)
    if ref.overrides:
        size += ulen(len(ref.overrides)) + 4 * len(ref.overrides)
    for name, value in fields:
        size += 1 + value_size(slots.BY_NAME[name][1], slots.norm(name, value))
    return size
