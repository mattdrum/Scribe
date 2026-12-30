"""Template-by-reference (SPEC section 31): an ``x`` chunk, registry ext id 67, advisory capability bit 131072.

The sender names a template and a theme from a *starter pack* the receiver also has, and sends only the slot values.
Wire format of the payload after the ``x`` chunk's ``u ext_id``::

    TPLREF = b flags  [u pack_id]  [u lib_version]  u template_id  [u style_id]  [u theme_id]
             [overrides]  [switches]  [header extensions]  slots
    flags  = bit0 theme id present (else the template's default theme), bit1 palette overrides present,
             bit2 pack id present (else pack 1); bit3 keyed slots; bits 4..7 style, switches, library version and header extensions
    overrides = u n, n * (b role, b r, b g, b b)           role 0..11 (themes.ROLES)
    slots  = counted keyed fields (including compact groups) or a short list, ADR 0013 §§4.4–4.5

A receiver that has the pack expands it (``Pack.expand``) into the pack's compiled ``T`` chunk (with any palette
overrides applied) and an ``F`` chunk whose strings are the template's field formats evaluated over the slots, then renders
exactly as for any T/F pair (SPEC 3.4). A receiver without the pack, or without ext 67, never loses the plain-data
fallback: the H chunk gives the canvas size, the slot list is self-describing (``label: value``), and a notice says which
pack to install. The map, QR and equipment list of a card travel as ordinary chunks after this one.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, replace
from pathlib import Path
from .resources import RESOURCE_ROOT

import brotli
from . import starter_bundle as bundle

from . import format as F
from . import art_styles, outline
from . import slots as SL
from . import compact_slots, keyed_slots as wire
from . import themes as TH
from .format import R, W

EXT_ID = 67
CAP_TPLREF = 131072
PACK_MAGIC = b"SBTP"
ROOT = RESOURCE_ROOT
PACK_DIR = ROOT / "spec" / "starter"
MANIFEST_NAME = "starter-pack-v1.json"
SBTP_NAME = "starter-pack-v1.sbtp"


@dataclass
class TplRef:
    template: int
    theme: int | None = None
    overrides: dict = field(default_factory=dict)        # role name -> '#rrggbb'
    slots: dict = field(default_factory=dict)
    pack_id: int = 1
    unknown_slots: list = field(default_factory=list)
    received_payload: bytes | None = field(default=None, repr=False, compare=False, kw_only=True)
    received_fields: tuple = field(default=(), repr=False, compare=False, kw_only=True)
    style: int | None = None
    switches: list[tuple[int, int]] = field(default_factory=list)
    lib_version: int | None = None
    header_ext: list[tuple[int, bytes]] = field(default_factory=list)


def encode_new(ref: TplRef) -> bytes:
    """Encode authoring inputs afresh, including for the encoder budget checks."""
    fields = compact_slots.read_fields(SL.encode_slots(ref.slots))
    if ref.switches and art_styles.fallback_alias(ref) is not None:
        last = {key: i for i, (key, _) in enumerate(ref.switches) if key in (13, 14)}
        ref = replace(ref, switches=[(key, value) for i, (key, value) in enumerate(ref.switches)
                                     if key not in last or (i == last[key] and value != 0)])
    return _write(ref, compact_slots.smallest(fields))


def encode(ref: TplRef) -> bytes:
    raw = ref.received_payload
    if not raw or not raw[0] & 8:
        return encode_new(ref)
    original = decode(raw)
    if ref == original:
        return raw
    # Keep opaque fields and receive order when editing a received keyed card.
    # The plain keyed form can carry bytes that a text-specific compact group cannot.
    if not ref.received_fields:
        return encode_new(ref)
    edited = {f.slot_id: f for f in compact_slots.read_fields(SL.encode_slots(ref.slots))}
    fields, seen = [], set()
    for f in reversed(ref.received_fields):
        known, _ = SL.decode_fields([f])
        if not known:
            fields.append(f)
        elif f.slot_id in edited:
            name = next(iter(known))
            changed = ref.slots[name] != original.slots[name] and f.slot_id not in seen
            fields.append(edited[f.slot_id] if changed else f)
            seen.add(f.slot_id)
    fields.reverse()
    fields.extend(f for sid, f in edited.items() if sid not in seen)
    return _write(ref, compact_slots._keyed_count(wire.encode(fields)))


def _write(ref, slot_block):
    w = W()
    flags = (1 if ref.theme is not None else 0) | (2 if ref.overrides else 0) | (4 if ref.pack_id != 1 else 0)
    flags |= (16 if ref.style is not None else 0) | (32 if ref.switches else 0)
    flags |= (64 if ref.lib_version is not None else 0) | (128 if ref.header_ext else 0)
    w.u8(flags | 8)
    if flags & 4:
        w.u(ref.pack_id)
    if flags & 64:
        if ref.lib_version == 0:
            raise ValueError("invalid library version zero")
        wire._uint(w, ref.lib_version)
    w.u(ref.template)
    if flags & 16:
        wire._uint(w, ref.style)
    if flags & 1:
        w.u(ref.theme)
    if flags & 2:
        items = sorted((TH.ROLES.index(k), v) for k, v in ref.overrides.items())
        w.u(len(items))
        for r, col in items:
            w.u8(r)
            for i in (1, 3, 5):
                w.u8(int(col[i:i + 2], 16))
    if flags & 32:
        w.u(len(ref.switches))
        for key, value in ref.switches:
            wire._uint(w, key)
            wire._uint(w, value)
    if flags & 128:
        w.u(len(ref.header_ext))
        for key, body in ref.header_ext:
            wire._uint(w, key)
            w.u(len(body))
            w.raw(body)
    w.raw(slot_block)
    return bytes(w.b)


def _header_count(r):
    count = r.u()
    if count > (r.end - r.p) // 2:
        raise ValueError("truncated TPLREF header list")
    r.charge(32 * count)  # retained keys, values and list entries
    return count


def header_calls(msg):
    """T1 binds the station and contact slots to From and the first callsign To."""
    if not msg:
        return {}
    contact = next((entry["call"] for entry in msg.get("to", ()) if "call" in entry), None)
    return {name: value for name, value in (("call", msg.get("from")), ("their_call", contact))
            if value is not None}


def bind_header_calls(ref, msg):
    calls = {name: value for name, value in header_calls(msg).items()
             if name not in ref.slots and SL.KEYED_NAMES[name]["id"] not in ref.unknown_slots}
    return replace(ref, slots={**ref.slots, **calls}) if calls else ref


def decode(data: bytes, *, fuel=None) -> TplRef:
    return _read_ref(data, fuel)[0]


def _read_ref(data, fuel=None, legacy_spans=None):
    data = F.receive_bytes(data)
    fuel = fuel if fuel is not None else F.ReceiveFuel()
    r = R(data, fuel=fuel)
    flags = r.u8()
    if flags & 0xf0 and not flags & 8:
        raise ValueError("reserved TPLREF flag bits set")
    pack_id = r.u() if flags & 4 else 1
    lib_version = r.u() if flags & 64 else None
    if lib_version == 0:
        raise ValueError("invalid library version zero")
    tid = r.u()
    style = r.u() if flags & 16 else None
    theme = r.u() if flags & 1 else None
    ov = {}
    if flags & 2:
        for _ in range(r.u()):
            role = r.u8()
            rgb = [r.u8() for _ in range(3)]
            if role < len(TH.ROLES):
                ov[TH.ROLES[role]] = "#%02x%02x%02x" % tuple(rgb)
    switches = [(r.u(), r.u()) for _ in range(_header_count(r))] if flags & 32 else []
    header_ext = [(r.u(), wire._blob(r)) for _ in range(_header_count(r))] if flags & 128 else []
    slots_at = r.p
    if flags & 8:
        fields = tuple(compact_slots.decode_list(r.raw(r.end - r.p), fuel=fuel))
        slots, unknown = SL.decode_fields(fields)
    else:
        fields = ()
        slots, unknown = SL.decode_alpha_slots(r, spans=legacy_spans)
    return TplRef(tid, theme, ov, slots, pack_id, unknown, style, switches, lib_version, header_ext,
                  received_fields=fields, received_payload=data), slots_at


def omit_header_calls(data, calls):
    """Remove bound values while retaining the received header and unrelated fields."""
    if not calls:
        return data
    spans = []
    try:
        ref, start = _read_ref(data, legacy_spans=spans)
    except (ValueError, IndexError, OverflowError):
        return data  # An opaque extension can still be forwarded.
    omit = {SL.KEYED_NAMES[name]["id"] for name, value in calls.items()
            if ref.slots.get(name) == value} - set(ref.unknown_slots)
    if not omit:
        return data
    if data[0] & 8:
        fields = [f for f in ref.received_fields if f.slot_id not in omit]
        try:
            block = compact_slots.smallest(fields)
        except (ValueError, IndexError, OverflowError):
            block = compact_slots._keyed_count(wire.encode(fields))
        return data[:start] + block
    # Legacy fields are positional. Copy the surviving spans, including any opaque suffix.
    removed = [(lo, hi) for sid, lo, hi in spans if sid in omit]
    reader = R(data, start)
    count = reader.u()
    out = W()
    out.raw(data[:start])
    out.u(count - len(removed))
    end = reader.p
    for lo, hi in removed:
        out.raw(data[end:lo])
        end = hi
    out.raw(data[end:])
    return bytes(out.b)


def chunk(ref: TplRef) -> F.Chunk:
    c = F.Chunk("x")
    c.ext_id = EXT_ID
    c.data = encode(ref)
    return c


def from_chunk(c, *, fuel=None):
    if c.type == "x" and getattr(c, "ext_id", None) == EXT_ID:
        try:
            return decode(c.data, fuel=fuel)
        except (F.ReceiveWorkLimit, F.DecodeTextLimit, F.DecodeTextArithmetic):
            raise
        except Exception:
            return None
    return None


def find(doc):
    return [r for r in (from_chunk(c) for c in doc) if r is not None]


# ------------------------------------------------------------------ the pack (receiver side)
def _apply_overrides(ops, overrides):
    if not overrides:
        return list(ops)
    out = []
    for op in ops:
        if op[0] in ("COLOR", "COLORA") and TH.ROLE_SLOT0 <= op[1] < TH.ROLE_SLOT0 + len(TH.ROLES):
            role = TH.ROLES[op[1] - TH.ROLE_SLOT0]
            if role in overrides:
                col = overrides[role]
                op = ("COLOR", op[1], int(col[1:3], 16), int(col[3:5], 16), int(col[5:7], 16))
        out.append(op)
    return out


def _blob_label(value):
    try:
        return value.decode("utf-8")
    except UnicodeDecodeError:
        pass
    return value.hex()


def _field_display(f):
    v = f.value
    if isinstance(v, wire.TypedValue):
        payload = v.payload
        typ = next((t for t in SL.TYPES.values() if t["id"] == v.type_id), None)
        if v.version:
            return f"newer variant of type {v.type_id} (v{v.version}): {_blob_label(payload)}"
        if typ:
            name = typ["name"]
            if name in SL.CUSTOM_ENUMS or name in ("str", "call"):
                return _blob_label(payload)
            reader = R(payload)
            try:
                if name in ("grid", "date", "utc", "rst", "freq", "qslreq"):
                    decoded = SL._dec_value(reader, name, keyed=True)
                elif typ["wire_class"] in (0, 1):
                    decoded = reader.s() if typ["wire_class"] == 1 else reader.u()
                else:
                    return _blob_label(payload)
                if not reader.more():
                    return str(decoded)
            except (ValueError, IndexError, OverflowError):
                pass
        return f"{_blob_label(payload)} (type {v.type_id})"
    return _blob_label(v) if isinstance(v, bytes) else str(v)


def extra_fields(ref, places=(), *, fuel=None):
    rows = []
    if not ref.received_fields:
        for name, value in ref.slots.items():
            if name not in places:
                definition = SL.KEYED_NAMES[name]
                sid = definition["id"]
                label = SL.BY_NAME[name][2] if name in SL.BY_NAME else name
                rows.append(dict(id=sid, label=label, value=SL.display(name, value)))
        for sid in ref.unknown_slots:
            rows.append(dict(id=sid, label=f"slot #{sid}", value="unknown legacy slot"))
        return rows
    art = art_styles.fallback_alias(ref) is not None
    # Last decodable occurrence wins in the display copy. Keep earlier inputs
    # and undecodable fields in their original receive order.
    suppressed = set()
    for f in reversed(ref.received_fields):
        if fuel is not None:
            raw = f.value.payload if isinstance(f.value, wire.TypedValue) else f.value
            fuel.charge(64 + (8 * len(raw) if isinstance(raw, bytes) else 0))
        values, _ = SL.decode_fields([f])
        definition = SL.KEYED_SLOTS.get(f.slot_id, {})
        name = definition.get("name")
        if art and not values:
            text = art_styles.keyed_display(f, definition, fuel)
            if text is not None:
                values[name] = text
        if values and name in places and (not art or name not in suppressed):
            suppressed.add(name)
            continue
        label = SL.SLOTS[f.slot_id][2] if f.slot_id in SL.SLOTS else name or f"slot #{f.slot_id}"
        if not values:
            if definition.get("type") == "image" and isinstance(f.value, bytes):
                value = "Unsupported image reference"
            elif art and definition.get("type") in ("latlon", "potaref", "sotaref", "power") and isinstance(f.value, bytes):
                value = f.value.hex()
            else:
                value = _field_display(f)
        elif name == "qsos":
            value = "\n".join(f"{q['call']} {q['utc']}Z {q['band']} {q['mode']} {q['rst_s']}/{q['rst_r']}" for q in values[name])
        else:
            value = SL.display(name, values[name])
        rows.append(dict(id=f.slot_id, label=label, value=value))
    rows.reverse()
    return rows


class Pack:
    """A starter pack: the manifest (templates, themes, slot registry) and the compiled T chunks."""

    def __init__(self, manifest: dict, compiled: dict):
        self.manifest = manifest
        layouts = json.loads((ROOT / "spec/library/starter-fallbacks.json").read_text())
        self.schemas = {int(k): row for k, row in layouts["schemas"].items()} if manifest["pack_id"] == 1 else {}
        self.style_sets = layouts["styles"]
        self.pack_id = manifest["pack_id"]
        self.compiled = compiled                                  # (template_id, theme_id) -> T chunk
        self.templates = {t["id"]: t for t in manifest["templates"]}
        self.themes = {t["id"]: t for t in manifest["themes"]}

    def has(self, template, theme) -> bool:
        return (template, theme) in self.compiled

    def resolve(self, ref, *, library_version=2):
        alias = art_styles.fallback_alias(ref) if library_version == 2 else None
        if alias is not None:
            default = self.templates[alias]["default_theme"]
            theme = ref.theme if self.has(alias, ref.theme) else default
            return alias, theme, self.templates[alias]["label"], "Shown with the default style."

        def hint(key):
            for k, blob in reversed(ref.header_ext):
                if key == k:
                    try:
                        r = R(blob)
                        value = r.u()
                        return value if not r.more() else None
                    except ValueError:
                        return None

        tid = ref.template
        def known(n):
            return n in self.templates or n in self.schemas

        fallback = not known(tid)
        style = ref.style
        if fallback:
            hinted = hint(1)
            if known(hinted):
                tid, style = hinted, hint(2)
            else:
                style = None
                tid = next((generic for generic, row in self.schemas.items()
                            if "family" in row and (generic <= tid <= row["last_v1_id"]
                                                   or tid >> 8 == row["family"])), None)
        row = self.schemas.get(tid) or next(
            (row for row in self.schemas.values() if tid in row.get("aliases", ())), {})
        alias = tid if tid in self.templates else row.get("default")
        styles = self.style_sets.get(row.get("set"), {})
        if style:
            alias = styles.get(str(style), alias)
        if alias in (1, 4):
            mode = dict(ref.switches).get(6)
            if mode in (1, 2):
                alias = 4 if mode == 1 else 1
        if tid is None and "their_call" in ref.slots:
            alias = 5  # global minimal QSL artwork
        default = self.templates.get(alias, {}).get("default_theme", 2)
        theme = ref.theme if ref.theme is not None else default
        note = []
        if style and str(style) not in styles:
            note.append("style")
        if theme not in self.themes:
            theme = default if default in self.themes else 2
            note.append("theme")
        notice = "Shown with the default " + " and ".join(note) + "." if note else None
        if fallback:
            version = ref.lib_version if ref.lib_version is not None else hint(6)
            library = "template library" if version is None else f"template library v{version}"
            notice = f"Sent with {library}; shown with a default layout. Update the template library to see it as designed."
        return alias, theme, row.get("name", "Extra fields"), notice

    def expand(self, ref: TplRef, resolved=None, *, placed=None):
        """-> (T chunk, F chunk) ready for the renderer. KeyError if the pack lacks the template or theme."""
        layout = resolved or self.resolve(ref)
        alias, theme, _, _ = layout
        tm = self.templates[alias]
        t0 = self.compiled[(alias, theme)]
        ops = _apply_overrides(t0.ops, ref.overrides)
        ops = outline.apply_type_style(ops, dict(ref.switches).get(4, 0))
        t = F.Chunk("T", ops=ops, tid=t0.tid, w=t0.w, h=t0.h, bg=t0.bg)
        flat = SL.flat(ref.slots)
        # Callers can explicitly resolve a v2 reference with a v1 library.
        if alias == art_styles.fallback_alias(ref) and (resolved is None or layout == self.resolve(ref)):
            if placed is None:
                placed = set()
            values = art_styles.fallback_fields(ref, tm, flat, placed)
        else:
            values = [SL.expand_field(f, flat, placed=placed) for f in tm["fields"]]
        return t, F.Chunk("F", tid=t.tid, tcrc=F.template_crc(t), values=values)


def save_sbtp(compiled: dict, path, pack_id=1) -> int:
    w = W()
    w.u(len(compiled))
    for (tid, thid), c in sorted(compiled.items()):
        raw = F.encode(_doc([c]), header=False)
        w.u(tid)
        w.u(thid)
        w.u(len(raw))
        w.b += raw
    body = brotli.compress(bytes(w.b), quality=11)
    out = PACK_MAGIC + bytes([1]) + _uv(pack_id) + body
    Path(path).write_bytes(out)
    return len(out)


def _uv(v):
    w = W()
    w.u(v)
    return bytes(w.b)


def _doc(chunks):
    d = F.Doc()
    for c in chunks:
        d.append(c)
    return d


MAX_PACK_BODY = 4 * 1024 * 1024
MAX_PACK_ENTRIES = 4096
BUNDLED_PACK_SHA256 = "d945863311d490ae0ab368ef3e4c2011076b561a211f709f5fa2b3df701901f1"


def _load_sbtp_bytes(raw: bytes) -> dict:
    if not raw.startswith(PACK_MAGIC + b"\x01"):
        raise ValueError("not a version-1 starter pack file")
    r = R(raw, 5)
    if r.u() != 1:
        raise ValueError("unexpected bundled starter pack id")
    decoder = brotli.Decompressor()
    try:
        body = decoder.process(memoryview(raw)[r.p:], MAX_PACK_BODY + 1)
    except TypeError as exc:
        # Older Brotli bindings may decode only the exact pinned bundled
        # bytes. Updated bundles require the bounded decoder.
        if hashlib.sha256(raw).hexdigest() != BUNDLED_PACK_SHA256:
            raise ValueError("bounded starter pack decompression unavailable") from exc
        body = brotli.decompress(raw[r.p:])
        finished = True
    except brotli.error as exc:
        raise ValueError("invalid compressed starter pack") from exc
    else:
        finished = decoder.is_finished()
    if len(body) > MAX_PACK_BODY or not finished:
        raise ValueError("incomplete or oversized starter pack")
    r = R(body)
    count = r.u()
    if not 0 < count <= MAX_PACK_ENTRIES:
        raise ValueError("starter entry count exceeds its receive limit")
    out = {}
    for _ in range(count):
        tid, thid, n = r.u(), r.u(), r.u()
        doc = F.decode(r.raw(n), header=False)
        if (len(doc) != 1 or doc[0].type != "T" or doc.undecodable
                or (tid, thid) in out):
            raise ValueError("invalid starter template entry")
        out[tid, thid] = doc[0]
    if r.more():
        raise ValueError("trailing starter pack bytes")
    return out


def load_sbtp(path) -> dict:
    bundle.require_bundle_path(path, bundle.COMPILED)
    return _load_sbtp_bytes(bundle.read_resource(bundle.COMPILED))


def load_pack(directory=None) -> Pack:
    """Read the alpha library from this installation. External packs cannot be installed."""
    if directory is not None:
        bundle.require_bundle_path(directory, "spec/starter")
    palette, raw, _ = bundle.read_resources(bundle.PALETTE, bundle.COMPILED, bundle.SLOTS)
    manifest = json.loads(palette)
    if manifest["pack_id"] != 1 or manifest["sbtp"]["sha256"] != hashlib.sha256(raw).hexdigest():
        raise ValueError("Compiled starter pack does not match its bundled palette")
    return Pack(manifest, _load_sbtp_bytes(raw))


_INSTALLED: dict = {}


def install(pack: Pack):
    raise ValueError(bundle.BUNDLE_ONLY)


def get_pack(pack_id=1) -> Pack | None:
    if pack_id not in _INSTALLED:
        try:
            p = load_pack() if pack_id == 1 else None
        except (OSError, ValueError, KeyError, TypeError):
            return None
        if p is None:
            return None
        _INSTALLED[pack_id] = p
    return _INSTALLED[pack_id]


def uninstall(pack_id=1):
    _INSTALLED.pop(pack_id, None)


# ------------------------------------------------------------------ fallback (no pack)
def fallback_lines(ref: TplRef, pack: Pack | None = None):
    """(title, [label: value, ...], notice) for a receiver that cannot expand the reference"""
    lines = []
    for k, v in ref.slots.items():
        label = SL.BY_NAME[k][2] if k in SL.BY_NAME else k
        if k == "qsos":
            for i, q in enumerate(v, 1):
                lines.append(f"QSO {i}: {q['call']}  {q['utc']}z  {q['band']}  {q['mode']}  {q['rst_s']}/{q['rst_r']}")
        else:
            lines.append(f"{label}: {SL.display(k, v)}")
    theme = TH.THEMES.get(ref.theme)
    title = f"Template #{ref.template}" + (f", theme {theme['label']}" if theme else (f", theme #{ref.theme}" if ref.theme else ""))
    notice = (f"This message uses template #{ref.template} of starter pack {ref.pack_id}, which this receiver does not "
              f"have. Showing the contents as a list. Update the app to get newer bundled templates.")
    return title, lines, notice
