"""Receiver-side lookup of verified, local ADR 0055 display copies."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from . import format as F, slots
from .art_template import FIELD, SLOT_NAMES, render_template
from .bandplan import band_for_mhz
from .compact_slots import _tagged_bytes
from .resources import RESOURCE_ROOT

LIBRARY = RESOURCE_ROOT / "spec/library/art-styles"


def fallback_alias(ref):
    if (ref.pack_id == 1 and ref.lib_version == 2 and ref.style is not None
            and 32 <= ref.style <= 111 and ref.template in (27, 40, 46, 51, 215)):
        return (1 if ref.template == 27 else 5) + ref.style % 2


def fallback_fields(ref, template, flat, placed):
    """Fill the resolved starter's display copy and record what it actually shows."""
    declared = template["slots"]
    if ("band" in declared and "freq" in flat and "band" not in flat
            and slots.KEYED_NAMES["band"]["id"] not in ref.unknown_slots):
        band = band_for_mhz(float(flat["freq"]))
        if band is not None:
            flat["band"] = band

    fields = template["fields"]
    values = [slots.expand_field(fmt, flat, placed=placed) for fmt in fields]
    # A missing name or QTH can blank a whole grid line. Prefer the footer
    # when available, and retain any line that already displays the grid.
    if "grid" in declared and "grid" in flat and "grid" not in placed:
        for i in reversed(range(len(fields))):
            if not values[i] and "{grid}" in fields[i]:
                values[i] = flat["grid"]
                placed.add("grid")
                break
    return values


def _read(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("oversized art library record")
    return data


@lru_cache(maxsize=1)
def _catalog(directory):
    try:
        catalog = json.loads(_read(directory / "catalog-v1.json", 512 * 1024))
        if catalog["lib_version"] == 2:
            return {(v["style_id"], v["template_id"], v["animated"], v["art_variant"]): (v, s["field_map"])
                    for s in catalog["styles"] for v in s["views"]}
    except (KeyError, OSError, ValueError, TypeError, RecursionError):
        pass
    return {}  # Cache the Lite or damaged installation too.


def _verified(directory, record, limit, fuel):
    size = record["bytes"]
    if not isinstance(size, int) or not 0 < size <= limit:
        raise ValueError("invalid art library record size")
    fuel.charge(size)
    path = Path(record["path"])
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("invalid art library path")
    data = _read(directory / path, size)
    if len(data) != size or hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise ValueError("art library digest mismatch")
    return data


def keyed_display(field, definition, fuel=None):
    """Additional registry types understood by the art display copy."""
    typ, value = definition.get("type"), field.value
    if field.wire_class == 0:
        if typ == "power":
            watts, tenth = divmod(value, 10)
            return f"{watts}.{tenth}" if tenth else str(watts)
        if typ == "serial" or (typ == "bool" and value <= 1) or (typ == "percent" and value <= 100):
            return str(value)
    if field.wire_class == 2 and typ in ("latlon", "potaref", "sotaref"):
        reader = F.R(value, fuel=fuel)
        try:
            if typ == "potaref":
                index = reader.u()
                prefix = f"#{index}" if index else _tagged_bytes(reader).decode("ascii")
                if not index and not (prefix.isalnum() and prefix == prefix.upper()):
                    return None
                packed = reader.u()
                number, wide = divmod(packed, 2)
                width = 4 + wide
                return f"{prefix}-{number:0{width}}" if not reader.more() and number < 10**width else None
            if typ == "sotaref":
                association, region, number = reader.u(), reader.u(), reader.u()
                if reader.more() or region >= 26**2 or number > 999:
                    return None
                a, b = divmod(region, 26)
                return f"{association}/{chr(65 + a)}{chr(65 + b)}-{number:03}"
            lat, lon = reader.s(), reader.s()
        except F.ReceiveWorkLimit:
            raise
        except ValueError:
            return None
        if not reader.more() and abs(lat) <= 9000000 and abs(lon) <= 18000000:
            return f"{lat / 1e5:.5f}, {lon / 1e5:.5f}"
    return None


def _display_slots(ref, fuel):
    values = dict(ref.slots)
    for field in ref.received_fields:
        fuel.charge(32)
        definition = slots.KEYED_SLOTS.get(field.slot_id, {})
        value = keyed_display(field, definition, fuel)
        if value is not None:
            values[definition["name"]] = value
    return values


def expand(ref, fuel):
    """Return a fresh drawing and its placed slot names, or None for plain layout."""
    if fallback_alias(ref) is None:
        return None
    try:
        catalog = _catalog(LIBRARY)
        switches = dict(ref.switches)
        anim, variant = switches.get(13) == 1, switches.get(14) == 1
        candidates = ((anim, variant), (anim, False), (False, variant), (False, False))
        for a, v in dict.fromkeys(candidates):
            entry = catalog.get((ref.style, ref.template, a, v))
            if entry:
                view, field_map = entry
                try:
                    data = _verified(LIBRARY, view, 64 * 1024, fuel)
                    break
                except FileNotFoundError:
                    continue
        else:
            return None
        mapping = json.loads(_verified(LIBRARY, field_map, 128 * 1024, fuel))
        if mapping["empty_rule"] != "omit":
            return None
        report = []
        doc = F.decode(data, report=report, _fuel=fuel)
        if fuel.exhausted:
            raise F.ReceiveWorkLimit(F.RECEIVE_WORK_NOTE)
        if doc.warnings or not report or any(status != "ok" for _, status in report):
            return None
        supplied = _display_slots(ref, fuel)
        placed = set()
        replacements = []
        for field in mapping["views"][view["name"]]:
            ci, oi = field["chunk_index"], field["op_index"]
            if ci < 0 or oi < 0:
                return None
            ops = doc[ci].ops
            op = ops[oi]
            if op[0] != "TEXT" or op[-1] != field["demo_text"]:
                return None
            replacements.append((ci, oi, field["template"]))
        omitted = set()
        for ci, oi, template in replacements:
            ops = doc[ci].ops
            values, keys = {}, {}
            for match in FIELD.finditer(template):
                name = match[1]
                key = next((k for k in SLOT_NAMES.get(name, (name,)) if k in supplied), None)
                if key is not None:
                    value = supplied[key]
                    # Account for scans and copies before formatting received strings.
                    fuel.charge(32 + (16 * len(value) if isinstance(value, str) else 0))
                    if name == "qrp":
                        values[name] = "QRP" if value == "1" else ""
                        placed.add(key)
                    else:
                        values[name] = slots.display(key, value)
                    keys[name] = key
            used = set()
            text = render_template(template, values, used=used)
            if text:
                ops[oi] = (*ops[oi][:-1], text)
                placed.update(keys[name] for name in used)
            else:
                omitted.add((ci, oi))
        for ci in {ci for ci, _ in omitted}:
            doc[ci].ops = [op for oi, op in enumerate(doc[ci].ops) if (ci, oi) not in omitted]
        return doc, placed
    except F.ReceiveWorkLimit:
        raise
    except (KeyError, IndexError, OSError, ValueError, TypeError, RecursionError):
        return None
