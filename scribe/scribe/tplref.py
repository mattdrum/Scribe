"""Template-by-reference (SPEC section 31): an ``x`` chunk, registry ext id 67, advisory capability bit 131072.

The sender names a template and a theme from a *starter pack* the receiver also has, and sends only the slot values.
Wire format of the payload after the ``x`` chunk's ``u ext_id``::

    TPLREF = b flags  [u pack_id]  u template_id  [u theme_id]  [overrides]  slots
    flags  = bit0 theme id present (else the template's default theme), bit1 palette overrides present,
             bit2 pack id present (else pack 1); bit3 keyed slot encoding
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
from dataclasses import dataclass, field
from functools import lru_cache
from copy import deepcopy
from pathlib import Path
from .resources import RESOURCE_ROOT

import brotli
from .receive_io import read_file

from . import format as F
from . import slots as SL, style_values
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
    style: int | None = None
    lib_version: int | None = None
    switches: list[tuple[int, int]] = field(default_factory=list)
    header_ext: list[tuple[int, bytes]] = field(default_factory=list)
    received_fields: tuple = field(default=(), repr=False, compare=False)
    original_payload: bytes | None = field(default=None, repr=False, compare=False)

    _received_state: tuple | None = field(default=None, init=False, repr=False, compare=False)

    def _state(self):
        return (self.template, self.theme, self.overrides, self.slots, self.pack_id, self.style,
                self.lib_version, self.switches, self.header_ext)

    def forward_payload(self):
        """Forward the received extension verbatim, even when the local layout is a fallback."""
        return self.original_payload if self.original_payload is not None else encode(self)

    def hint(self, key):
        for k, data in reversed(self.header_ext):
            if k == key:
                r = R(data)
                try:
                    value = wire._read_uint(r)
                except ValueError:
                    return None
                if r.more():
                    return None
                return value
        return None


def encode(ref: TplRef) -> bytes:
    if ref.original_payload and ref.original_payload[0] & 8:
        if ref._state() == ref._received_state:
            return ref.original_payload
        return _write(ref, _edited_fields(ref))
    return encode_new(ref)


def encode_new(ref: TplRef) -> bytes:
    """Encode semantic authoring inputs afresh, including when measuring migration budgets."""
    return _write(ref, compact_slots.read_fields(SL.encode_slots(ref.slots)))


def _edited_fields(ref):
    # Keep opaque entries, receive order and earlier occurrences of known duplicate fields.
    edited = {f.slot_id: f for f in compact_slots.read_fields(SL.encode_slots(ref.slots))}
    known = [bool(SL.decode_fields([f])[0]) for f in ref.received_fields]
    last = {f.slot_id: i for i, f in enumerate(ref.received_fields) if known[i]}
    fields = []
    for i, f in enumerate(ref.received_fields):
        if not known[i]:
            fields.append(f)
        elif f.slot_id in edited:
            fields.append(edited.pop(f.slot_id) if last[f.slot_id] == i else f)
    return fields + list(edited.values())


def _write(ref, fields):
    # An alias is also a header candidate when it represents this exact schema and artwork.
    template, style, switches = ref.template, ref.style, ref.switches
    map_off = list(map(tuple, switches)) == [(6, 1)]
    if (style or template >= 128 or map_off) and ref.pack_id == 1 and not ref.header_ext and ref.lib_version is None and (not switches or map_off):
        from . import templates
        aliases = {layout["id"]: name for name, layout in templates.TEMPLATES.items()}
        schema, artwork = selected_artwork(template, style, aliases, switches)
        if schema and artwork in schema.get("aliases", ()) and (not style or str(style) in schema["styles"]):
            alias = templates.TEMPLATES[artwork]["id"]
            if not switches or (map_off and alias == 4):
                template, style, switches = alias, None, []
    w = W()
    flags = (1 if ref.theme is not None else 0) | (2 if ref.overrides else 0) | (4 if ref.pack_id != 1 else 0)
    flags |= (16 if style else 0) | (32 if switches else 0)
    flags |= (64 if ref.lib_version is not None else 0) | (128 if ref.header_ext else 0)
    w.u8(flags | 8)
    if flags & 4:
        w.u(ref.pack_id)
    if flags & 64:
        wire._uint(w, ref.lib_version)
    w.u(template)
    if flags & 16:
        wire._uint(w, style)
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
        w.u(len(switches))
        for key, value in switches:
            wire._uint(w, key)
            wire._uint(w, value)
    if flags & 128:
        w.u(len(ref.header_ext))
        for key, body in ref.header_ext:
            wire._uint(w, key)
            w.u(len(body))
            w.raw(body)
    w.b += compact_slots.smallest(fields)
    return bytes(w.b)


def decode(data: bytes, *, fuel=None) -> TplRef:
    data = F.receive_bytes(data)
    r = R(data, fuel=fuel)
    flags = r.u8()
    if flags & 0xf0 and not flags & 8:
        raise ValueError("reserved TPLREF flag bits set")
    pack_id = r.u() if flags & 4 else 1
    lib_version = wire._read_uint(r) if flags & 64 else None
    tid = r.u()
    style = wire._read_uint(r) if flags & 16 else None
    theme = r.u() if flags & 1 else None
    ov = {}
    if flags & 2:
        for _ in range(r.u()):
            role = r.u8()
            rgb = [r.u8() for _ in range(3)]
            if role < len(TH.ROLES):
                ov[TH.ROLES[role]] = "#%02x%02x%02x" % tuple(rgb)
    switches = [(wire._read_uint(r), wire._read_uint(r)) for _ in range(wire._read_uint(r))] if flags & 32 else []
    ext = [(wire._read_uint(r), wire._blob(r)) for _ in range(wire._read_uint(r))] if flags & 128 else []
    fields = ()
    if flags & 8:
        fields = tuple(compact_slots.decode_list(r.raw(r.end - r.p), fuel=fuel))
        slots, unknown = style_values.decode_fields(fields, fuel=fuel)
    else:
        slots, unknown = SL.decode_alpha_slots(r)
    r.charge(4 * len(data))  # receive snapshot, copies, and retained keyed values
    ref = TplRef(tid, theme, ov, slots, pack_id, unknown, style, lib_version, switches, ext, fields, bytes(data))
    ref._received_state = deepcopy(ref._state())
    return ref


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


@lru_cache(maxsize=1)
def schema_defaults():
    from .style_library import bundled_library
    library = bundled_library()
    return {row["id"]: dict(row, styles=library["style_sets"].get(row.get("style_set"), {}))
            for row in library["templates"]}


def selected_artwork(schema_id, style, aliases, switches=()):
    schemas = schema_defaults()
    artwork = aliases.get(schema_id)
    if artwork is None:
        row = schemas.get(schema_id)
        artwork = row.get("artwork") if row else None
    else:
        row = next((s for s in schemas.values() if artwork in s.get("aliases", ())), None)
    if row and style:
        artwork = row.get("styles", {}).get(str(style), artwork)
    if artwork in ("classic-l", "classic-l-nomap"):
        map_mode = dict(switches).get(6, 1 if schema_id == 4 else 0)
        if map_mode == 1:
            artwork = "classic-l-nomap"
        elif map_mode == 2:
            artwork = "classic-l"
    return row, artwork


def _blob_label(value):
    try:
        text = value.decode("utf-8")
        if text.isprintable() or not text:
            return text
    except UnicodeDecodeError:
        pass
    return value.hex()


def _field_display(f):
    v = f.value
    if isinstance(v, wire.TypedValue):
        payload = v.payload
        typ = next((t for t in SL.TYPES.values() if t["id"] == v.type_id), None)
        if typ and v.version == 0 and typ["wire_class"] in (0, 1) and typ["name"] not in SL.CUSTOM_ENUMS:
            reader = R(payload)
            try:
                n = wire._read_uint(reader)
                if not reader.more():
                    return str((n >> 1) ^ -(n & 1) if typ["wire_class"] == 1 else n)
            except ValueError:
                pass
        return f"{_blob_label(payload)} (type {v.type_id}, v{v.version})"
    return _blob_label(v) if isinstance(v, bytes) else str(v)


def extra_fields(ref, places=(), *, fuel=None):
    rows = []
    for f in ref.received_fields:
        values, _ = style_values.decode_fields([f], fuel=fuel)
        if fuel is not None:
            raw = f.value.payload if isinstance(f.value, wire.TypedValue) else f.value
            fuel.charge(64 + (8 * len(raw) if isinstance(raw, bytes) else 0))
        definition = SL.KEYED_SLOTS.get(f.slot_id, {})
        name = definition.get("name")
        if values and name in places:
            continue
        label = SL.SLOTS[f.slot_id][2] if f.slot_id in SL.SLOTS else name or f"slot #{f.slot_id}"
        if not values:
            value = _field_display(f)
        elif name == "qsos":
            value = "\n".join(f"{q['call']} {q['utc']}Z {q['band']} {q['mode']} {q['rst_s']}/{q['rst_r']}" for q in values[name])
        else:
            value = SL.display(name, values[name])
        rows.append(dict(id=f.slot_id, label=label, value=value))
    return rows


class Pack:
    """A starter pack: the manifest (templates, themes, slot registry) and the compiled T chunks."""

    def __init__(self, manifest: dict, compiled: dict):
        self.manifest = manifest
        self.pack_id = manifest["pack_id"]
        self.compiled = compiled                                  # (template_id, theme_id) -> T chunk
        self.templates = {t["id"]: t for t in manifest["templates"]}
        self.alias_ids = set(self.templates)
        if hasattr(compiled, "library"):
            self.templates.update((t["id"], t) for t in compiled.library["additional_artwork"])
        self.themes = {t["id"]: t for t in manifest["themes"]}

    def has(self, template, theme) -> bool:
        return (template, theme) in self.compiled

    def resolve(self, ref):
        """The requested schema, its available artwork, effective theme and a single notice."""
        schemas = schema_defaults()
        schema = ref.template
        known = lambda n: n in self.alias_ids or n in schemas
        note = None
        if not known(schema):
            hint = ref.hint(1)
            family = next((n for n, row in schemas.items() if row.get("generic") and row["family"] == schema >> 8), None)
            schema = hint if known(hint) else family
            version = ref.lib_version if ref.lib_version is not None else ref.hint(6)
            suffix = "" if version is None else f" v{version}"
            note = f"Sent with template library{suffix}; shown with a default layout. Update the template library to see it as designed."
        style = ref.style if schema == ref.template else ref.hint(2)
        row, artwork = selected_artwork(schema, style, {i:t["key"] for i,t in self.templates.items()}, ref.switches)
        style_fallback = bool(style and str(style) not in (row or {}).get("styles", {}))
        alias = next((n for n, t in self.templates.items() if t["key"] == artwork), None)
        default = self.templates[alias]["default_theme"] if alias is not None else 2
        theme = ref.theme or default
        if theme not in self.themes:
            theme = default if default in self.themes else 2
        if note is None:
            reasons = []
            if style_fallback:
                reasons.append("style")
            if ref.theme and ref.theme != theme:
                reasons.append("theme")
            if reasons:
                note = "Shown with the default " + " and ".join(reasons) + "."
        return schema, alias, theme, note

    def expand(self, ref: TplRef, resolved=None, *, fuel=None):
        """-> (T chunk, F chunk) ready for the renderer. KeyError if the pack lacks the template or theme."""
        _, alias, theme, _ = resolved or self.resolve(ref)
        tm = self.templates[alias]
        if isinstance(self.compiled, dict):
            t0 = self.compiled[(alias, theme)]
        else:
            t0 = self.compiled.admitted((alias, theme), fuel=fuel)
        if fuel is not None:
            fuel.charge(len(t0.ops) + len(tm["fields"]) + len(ref.overrides))
        t = F.Chunk("T", ops=_apply_overrides(t0.ops, ref.overrides), tid=t0.tid, w=t0.w, h=t0.h, bg=t0.bg)
        flat = style_values.flat(ref.slots, fuel=fuel)
        values = [style_values.expand_field(f, flat, fuel=fuel) for f in tm["fields"]]
        return t, F.Chunk("F", tid=t.tid, tcrc=F.template_crc(t, fuel=fuel), values=values)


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


MAX_PACK_BODY = 512 * 1024
MAX_PACK_ENTRIES = 512
BUNDLED_PACK_SHA256 = "d945863311d490ae0ab368ef3e4c2011076b561a211f709f5fa2b3df701901f1"


def _load_sbtp_bytes(raw: bytes) -> dict:
    if not raw.startswith(PACK_MAGIC + b"\x01"):
        raise ValueError("not a version-1 starter pack file")
    r = R(raw, 5)
    r.u()  # pack id
    decoder = brotli.Decompressor()
    try:
        body = decoder.process(memoryview(raw)[r.p:], MAX_PACK_BODY + 1)
    except TypeError as exc:
        # Older Brotli bindings may decode only the exact pinned bundled
        # bytes. An OTA or custom pack must have a bounded decoder.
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
    return _load_sbtp_bytes(read_file(path, MAX_PACK_BODY))


def _find_dir():
    """The newest starter pack the dictionary updater (dictupdate.py) has cached, else the copy in the repository."""
    try:
        from . import dicts as D
        for v in reversed(D.installed_versions(7)):
            d = D.cache_dir() / D.file_name(7) / f"v{v}"
            if any(d.glob("starter-pack-v*.json")) and any(d.glob("starter-pack-v*.sbtp")):
                return d
    except Exception:
        pass
    return PACK_DIR


def load_pack(directory=None) -> Pack | None:
    d = Path(directory) if directory else _find_dir()
    mfs, sbs = sorted(d.glob("starter-pack-v*.json")), sorted(d.glob("starter-pack-v*.sbtp"))
    if not (mfs and sbs):
        return None
    mf, sb = mfs[-1], sbs[-1]
    manifest = json.loads(read_file(mf, MAX_PACK_BODY))
    raw = read_file(sb, MAX_PACK_BODY)
    meta = manifest.get("sbtp", {})
    if meta.get("sha256") and hashlib.sha256(raw).hexdigest() != meta["sha256"]:
        raise ValueError("starter pack data does not match its manifest (stale download?)")
    if (d.resolve() == PACK_DIR.resolve() and sb.name == SBTP_NAME
            and hashlib.sha256(raw).hexdigest() == BUNDLED_PACK_SHA256):
        from .style_library import ComposedStyles, bundled_library
        return Pack(manifest, ComposedStyles(bundled_library(), manifest["templates"]))
    return Pack(manifest, _load_sbtp_bytes(raw))


_INSTALLED: dict = {}


def install(pack: Pack):
    _INSTALLED[pack.pack_id] = pack


def get_pack(pack_id=1) -> Pack | None:
    if pack_id not in _INSTALLED:
        try:
            p = load_pack() if pack_id == 1 else None
        except (OSError, ValueError):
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
              f"have. Showing the contents as a list. Install or update the starter pack to see the card.")
    return title, lines, notice
