"""Grammar-2 line style rows (v02-12 §§3, 5, 7 and ADR 0016 §3.1).

SSTYLE operands are a row number and a dictionary of present fields. Compound
fields use wire order. Params are keyed by code, and markers by field name.
"""
MAX_ROWS = 63
MAX_DASH = 16
MAX_TONES = 8
MAX_STOPS = 16
MAX_MARKER_SIZE = 64
FIRST_CUSTOM = 16320

FIELDS = ("kind", "dash", "tones", "markers", "pattern", "motion", "params", "pathgrad",
          "valmap", "glow", "profile", "capjoin", "pattern2", "ac", "geometry", "closed")
PARAMS = ("PS", "PP", "GAP", "PH", "DU", "DA", "DP", "MC",
          "SD", "CY", "ST", "BT", "WD", "RT", "CM", "DS")
MARKER_PARTS = ("start_size", "end_size", "start_offset", "end_offset", "inset")
ROW_LIMIT_NOTE = "Line style row limit exceeded. Extra rows are ignored."


class StyleLimit(ValueError):
    """Ignore this length-framed row and continue with the next opcode."""


def row_number(kind):
    if FIRST_CUSTOM <= kind < FIRST_CUSTOM + MAX_ROWS:
        return kind - FIRST_CUSTOM + 1
    return None


# The plain centreline can still use the base dash specified in the catalogue.
_BASE_DASH = {
    1: (14, 6), 2: (7, 5), 3: (1, 6), 4: (14, 5, 1, 5), 5: (14, 5, 1, 5, 1, 5),
    10: (22, 4, 5, 4, 5, 4), 11: (4, 3), 12: (6, 6), 36: (13, 6), 38: (14, 5, 2, 5, 2, 5),
    49: (22, 4, 5, 4), 61: (18, 3, 3, 3, 3, 3), 65: (20, 3, 2, 3),
    77: (6, 5), 78: (16, 7), 90: (16, 10), 91: (18, 4, 4, 4), 92: (16, 8),
    95: (8, 4), 96: (10, 6), 98: (8, 4), 99: (12, 5),
}


def resolve(selection, rows):
    """Return (requires plain-stroke fallback, base dash) for a renderer."""
    row = row_number(selection)
    fields = rows.get(row, {}) if row is not None else {}
    kind = fields.get("kind", 0) if row is not None else selection
    plain = ((row is not None and row not in rows) or "unknown_mask" in fields
             or "unknown_pmask" in fields or not (0 <= kind <= 125 or 128 <= kind <= 197))
    return plain, fields.get("dash", _BASE_DASH.get(kind, ()))


def _mask(fields, names):
    unknown = fields.keys() - set(names)
    if unknown:
        raise ValueError(f"reserved line style fields: {sorted(unknown)}")
    return sum(1 << bit for bit, name in enumerate(names) if name in fields)


def _write_params(w, params):
    w.u(_mask(params, PARAMS))
    for name in PARAMS:
        if name not in params:
            continue
        value = params[name]
        if name == "CM":
            if value is not True:
                raise ValueError("CM is a presence flag")
        elif name == "BT":
            n, packed = value
            data = bytes.fromhex(packed)
            if len(data) != (n + 7) // 8:
                raise ValueError("BT bit count and byte length disagree")
            w.u(n)
            w.raw(data)
        elif name in ("DU", "DP"):
            w.u8(value)
        else:
            w.u(value)


def _read_params(r):
    mask = r.u()
    params = {}
    for bit, name in enumerate(PARAMS):
        if mask & (1 << bit):
            if name == "CM":
                value = True
            elif name == "BT":
                n = r.u()
                value = [n, r.raw((n + 7) // 8).hex()]
            else:
                value = r.u8() if name in ("DU", "DP") else r.u()
            params[name] = value
    return params, mask & ~0xffff


def _write_markers(w, markers):
    flags = markers["mflags"]
    present = {key for bit, key in enumerate(MARKER_PARTS) if flags & (1 << bit)}
    if flags & ~0x7f or markers.keys() != present | {"start_type", "end_type", "mflags"}:
        raise ValueError("marker fields disagree with mflags")
    w.u(markers["start_type"])
    w.u(markers["end_type"])
    w.u8(flags)
    for key in MARKER_PARTS:
        if key in present:
            (w.s if key.endswith("_offset") else w.u)(markers[key])


def _check_marker_size(size):
    if size > MAX_MARKER_SIZE:
        raise StyleLimit("Line style marker size exceeds 64 half units. Row ignored.")


def _read_markers(r):
    m = dict(start_type=r.u(), end_type=r.u(), mflags=r.u8())
    if m["mflags"] & 128:
        raise ValueError("reserved marker flags")
    for bit, key in enumerate(MARKER_PARTS):
        if m["mflags"] & (1 << bit):
            m[key] = r.s() if key.endswith("_offset") else r.u()
            if key.endswith("_size"):
                _check_marker_size(m[key])
    return m


def _write_stops(w, stops):
    w.u(len(stops))
    for offset, value in stops:
        w.u8(offset)
        w.u(value)


def _check_count(name, n, limit):
    if n > limit:
        raise StyleLimit(f"Line style {name} exceeds {limit} entries. Row ignored.")


def _read_array(r, name, limit, *, stops=False):
    n = r.u()
    _check_count(name, n, limit)
    if stops:
        return [[r.u8(), r.u()] for _ in range(n)]
    return [r.u() for _ in range(n)]


def _check_row_number(row):
    if not 1 <= row <= MAX_ROWS:
        raise StyleLimit("Line style row outside 1..63. Row ignored.")


def check_limits(row, fields):
    """Apply receive limits to authored IR used directly by a renderer or trim."""
    _check_row_number(row)
    for name, limit in (("dash", MAX_DASH), ("tones", MAX_TONES), ("pathgrad", MAX_STOPS),
                        ("profile", MAX_STOPS), ("valmap", MAX_STOPS)):
        if name in fields:
            values = fields[name][-1] if name == "valmap" else fields[name]
            _check_count(name, len(values), limit)
    markers = fields.get("markers", {})
    for key in ("start_size", "end_size"):
        _check_marker_size(markers.get(key, 0))


def _pattern_parts(unit, flags):
    return int(unit == 31) + int((flags & 24) == 24)


def encode_row(w, args):
    row, fields = args
    if not 1 <= row <= MAX_ROWS:
        raise ValueError("SSTYLE row must be 1..63")
    # A receiver can keep the understood prefix for inspection, but a writer
    # cannot publish reserved bits. Preserve the mandated base stroke on air.
    if "unknown_mask" in fields or "unknown_pmask" in fields:
        dash = fields.get("dash", _BASE_DASH.get(fields.get("kind"), ()))
        fields = {"dash": dash} if dash else {}
    mask = _mask(fields, FIELDS)
    start = len(w.b)
    w.u(row)
    w.u(mask)
    check_optional = False
    for bit, name in enumerate(FIELDS):
        if name not in fields:
            continue
        v = fields[name]
        if name in ("kind", "ac"):
            w.u(v)
        elif name == "motion":
            w.s(v)
        elif name == "capjoin":
            w.u8(v)
        elif name in ("dash", "tones"):
            w.u(len(v))
            for item in v:
                w.u(item)
        elif name == "params":
            _write_params(w, v)
        elif name == "markers":
            _write_markers(w, v)
        elif name in ("pathgrad", "profile"):
            _write_stops(w, v)
        elif name == "valmap":
            source, *series, stops = v
            w.u(source)
            if len(series) != int(source == 2):
                raise ValueError("only valmap source 2 has a series id")
            if series:
                w.u(series[0])
            _write_stops(w, stops)
        elif name in ("glow", "geometry"):
            if len(v) not in (1, 2):
                raise ValueError(f"{name} takes one or two operands")
            if len(v) == 1 and mask >> (bit + 1):
                check_optional = True
            for item in v:
                w.u(item)
        else:
            head, *tail = v
            w.u8(head)
            if name == "pattern":
                flags, *tail = tail
                w.u8(flags)
                count = _pattern_parts(head, flags)
            elif name == "pattern2":
                count = int(head == 31)
            else:  # closed
                count = int(bool(head & 4))
            if len(tail) != count:
                raise ValueError(f"invalid {name} operands")
            for item in tail:
                w.u(item)

    if check_optional:
        # Two different combinations of optional operands can spell the same
        # bytes. Verify that an omission before another field is unambiguous.
        from .format import R
        try:
            _, decoded = decode_row(R(w.b, start))
        except StyleLimit:
            return  # the receiver ignores this row with the usual notice
        for name in ("glow", "geometry"):
            if name in fields and len(decoded[name]) != len(fields[name]):
                raise ValueError(f"ambiguous omitted {name} operand before another field")


def decode_row(r):
    row = r.u()
    _check_row_number(row)
    return row, _read_fields(r, r.u(), 0)


def _read_fields(r, mask, start):
    fields = {}
    for bit in range(start, len(FIELDS)):
        name = FIELDS[bit]
        if not mask & (1 << bit):
            continue
        if name in ("kind", "ac"):
            value = r.u()
        elif name == "motion":
            value = r.s()
        elif name == "capjoin":
            value = r.u8()
        elif name in ("dash", "tones"):
            value = _read_array(r, name, MAX_DASH if name == "dash" else MAX_TONES)
        elif name == "markers":
            value = _read_markers(r)
        elif name == "params":
            value, unknown = _read_params(r)
            if unknown:
                fields.update(params=value, unknown_pmask=unknown)
                return fields
        elif name in ("pathgrad", "profile"):
            value = _read_array(r, name, MAX_STOPS, stops=True)
        elif name == "valmap":
            source = r.u()
            value = [source]
            if source == 2:
                value.append(r.u())
            value.append(_read_array(r, name, MAX_STOPS, stops=True))
        elif name in ("glow", "geometry"):
            value = [r.u()]
            if r.more() and mask >> (bit + 1):
                optional, suffix = _read_optional_tail(r, mask, bit + 1)
                fields[name] = value + optional
                fields.update(suffix)
                return fields
            if r.more():
                value.append(r.u())
        elif name == "pattern":
            unit, flags = r.u8(), r.u8()
            value = [unit, flags, *(r.u() for _ in range(_pattern_parts(unit, flags)))]
        elif name == "pattern2":
            unit = r.u8()
            value = [unit, r.u()] if unit == 31 else [unit]
        else:  # closed
            flags = r.u8()
            value = [flags, r.u()] if flags & 4 else [flags]
        fields[name] = value
    if mask >> len(FIELDS):
        fields["unknown_mask"] = mask & ~0xffff
    elif r.more():
        raise ValueError("trailing bytes in SSTYLE")
    return fields


def _read_optional_tail(r, mask, next_bit):
    # Neither paint nor pitch has a presence flag. Try the long form first.
    # At most two such fields can occur, so there are at most four suffixes.
    from .format import ReceiveWorkLimit
    pos = r.p
    try:
        tail = r.u()
        return [tail], _read_fields(r, mask, next_bit)
    except ReceiveWorkLimit:
        raise
    except ValueError as long_error:
        r.p = pos
        try:
            return [], _read_fields(r, mask, next_bit)
        except ReceiveWorkLimit:
            raise
        except StyleLimit:
            raise
        except ValueError:
            raise long_error


def encode_selection(w, args):
    kind, = args
    w.u(kind)


def decode_selection(r):
    kind = r.u()
    if r.more():
        raise ValueError("trailing bytes in LSTYLE")
    return (kind,)
