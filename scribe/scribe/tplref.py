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
from dataclasses import dataclass, field
from pathlib import Path
from .resources import RESOURCE_ROOT

import brotli
from .receive_io import read_file

from . import format as F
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
    style: int | None = None
    switches: list[tuple[int, int]] = field(default_factory=list)
    lib_version: int | None = None
    header_ext: list[tuple[int, bytes]] = field(default_factory=list)

    received_payload: bytes | None = field(default=None, repr=False, compare=False, kw_only=True)
    rendered: list = field(default_factory=list, compare=False)
    stopped_at: dict | None = field(default=None, compare=False)
    notices: list = field(default_factory=list, compare=False)

    def field_error(self, ordinal, sid):
        self.rendered.append(dict(ordinal=ordinal, slot=sid, error="unreadable field"))
        definition = SL.KEYED_SLOTS.get(sid)
        if definition:
            self.slots.pop(definition["name"], None)
        if "some fields could not be read" not in self.notices:
            self.notices.append("some fields could not be read")

    def damaged(self, ordinal, sid):
        self.stopped_at = dict(ordinal=ordinal, slot=sid)
        self.notices.append("damaged card")

    def projection(self):
        return dict(rendered=self.rendered, stopped_at=self.stopped_at, notices=self.notices,
                    verification="unverified" if self.notices else "unchecked")


def encode(ref: TplRef) -> bytes:
    if ref.received_payload is not None:
        original = decode(ref.received_payload)
        if ref == original:
            return ref.received_payload
        if original.notices or original.unknown_slots:
            raise ValueError("cannot edit this reference losslessly")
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
    fields = compact_slots.read_fields(SL.encode_slots(ref.slots))
    w.b += compact_slots.smallest(fields)
    return bytes(w.b)


def _header_count(r):
    count = r.u()
    if count > (r.end - r.p) // 2:
        raise ValueError("truncated TPLREF header list")
    r.charge(32 * count)  # retained keys, values and list entries
    return count


def decode(data: bytes, *, fuel=None) -> TplRef:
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
    ref = TplRef(tid, theme, ov, {}, pack_id, [], style, switches, lib_version, header_ext)
    if flags & 8:
        _read_keyed(r, ref)
        if ref.notices or ref.unknown_slots:
            ref.received_payload = data
    else:
        ordinal, sid = 0, None
        try:
            for ordinal in range(r.u()):
                r.charge(128)
                sid = None
                sid = r.u8()
                if sid not in SL.SLOTS:
                    ref.unknown_slots.append(sid)
                    break
                name, typ, _, _ = SL.SLOTS[sid]
                if typ == "str":
                    raw = compact_slots._text_value(r, True)
                    if raw is None:
                        ref.field_error(ordinal, sid)
                        continue
                    value = raw.decode("utf-8")
                elif typ not in ("qsos", "mode", "band"):
                    start = r.p
                    r.u()
                    try:
                        value = SL._dec_value(R(r.b, start, r.p, fuel=r.fuel), typ)
                    except (F.ReceiveWorkLimit, F.DecodeTextLimit, F.DecodeTextArithmetic):
                        raise
                    except (ValueError, OverflowError, IndexError):
                        ref.field_error(ordinal, sid)
                        continue
                else:
                    value = SL._dec_value(r, typ)
                ref.slots[name] = value
                ref.rendered.append(dict(ordinal=ordinal, slot=sid, value=value))
        except (F.ReceiveWorkLimit, F.DecodeTextLimit, F.DecodeTextArithmetic):
            raise
        except (ValueError, OverflowError, IndexError):
            ref.damaged(ordinal, sid)
        if ref.notices or ref.unknown_slots:
            ref.received_payload = data
    return ref


def _read_keyed(r, ref):
    ordinal, sid = 0, None

    def receive(f):
        nonlocal ordinal
        r.charge(128)
        try:
            if f.value is None:
                raise ValueError("invalid bounded field")
            known, unknown = SL.decode_fields([f], fuel=r.fuel)
        except (F.ReceiveWorkLimit, F.DecodeTextLimit, F.DecodeTextArithmetic):
            raise
        except SL.IncompleteQsoTable as exc:
            ref.field_error(ordinal, f.slot_id)
            if exc.rows:
                ref.slots["qsos"] = exc.rows
        except (ValueError, OverflowError):
            ref.field_error(ordinal, f.slot_id)
        else:
            ref.unknown_slots.extend(unknown)
            for name, value in known.items():
                ref.slots[name] = value
                shown = value.removeprefix("hash ") if SL.KEYED_NAMES[name]["type"] == "image" else value
                ref.rendered.append(dict(ordinal=ordinal, slot=f.slot_id, value=shown))
        ordinal += 1

    try:
        start = r.p
        lead = r.u8()
        short = compact_slots.SHORT_BASE < lead <= compact_slots.SHORT_LAST
        if short:
            count = lead - compact_slots.SHORT_BASE
        else:
            r.p = start
            count = r.u()
        for _ in range(count):
            sid = None
            if short:
                sid = r.u8()
                receive(compact_slots.short_field(r, sid, recover=True))
                continue
            key = r.u()
            sid, wc = divmod(key, 4)
            value = wire.read_value(r, key)
            if value is None:
                r.charge(128)
                ref.field_error(ordinal, sid)
                ordinal += 1
            elif (sid, wc) == (0, 2):
                try:
                    for f in compact_slots.group_fields(R(value, fuel=r.fuel), recover=True):
                        receive(f)
                except (F.ReceiveWorkLimit, F.DecodeTextLimit, F.DecodeTextArithmetic):
                    raise
                except ValueError:
                    ref.field_error(ordinal, sid)
                    ordinal += 1
            else:
                receive(wire.Field(sid, wc, value))
        if r.more():
            ref.damaged(ordinal, None)
    except (F.ReceiveWorkLimit, F.DecodeTextLimit, F.DecodeTextArithmetic):
        raise
    except ValueError:
        ref.damaged(ordinal, sid)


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


class Pack:
    """A starter pack: the manifest (templates, themes, slot registry) and the compiled T chunks."""

    def __init__(self, manifest: dict, compiled: dict):
        self.manifest = manifest
        self.pack_id = manifest["pack_id"]
        self.compiled = compiled                                  # (template_id, theme_id) -> T chunk
        self.templates = {t["id"]: t for t in manifest["templates"]}
        self.themes = {t["id"]: t for t in manifest["themes"]}

    def has(self, template, theme) -> bool:
        return (template, theme) in self.compiled

    def expand(self, ref: TplRef):
        """-> (T chunk, F chunk) ready for the renderer. KeyError if the pack lacks the template or theme."""
        tm = self.templates[ref.template]
        theme = ref.theme if ref.theme is not None else tm["default_theme"]
        t0 = self.compiled[(ref.template, theme)]
        t = F.Chunk("T", ops=_apply_overrides(t0.ops, ref.overrides), tid=t0.tid, w=t0.w, h=t0.h, bg=t0.bg)
        flat = SL.flat(ref.slots)
        for row in ref.rendered:
            if "error" in row:
                slot = SL.KEYED_SLOTS.get(row["slot"])
                if slot and slot["name"] not in ref.slots:
                    flat[slot["name"]] = "[unreadable field]"
        values = [SL.expand_field(f, flat) for f in tm["fields"]]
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
        # Older Brotli bindings may decode only the exact pinned bundled bytes.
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
    if Path(path).resolve() != (PACK_DIR / SBTP_NAME).resolve():
        raise ValueError("alpha starter packs must come from the installed bundle")
    return load_pack().compiled


def load_pack(directory=None) -> Pack:
    """Load and verify the three installed resources named in the alpha inventory."""
    if directory is not None and Path(directory).resolve() != PACK_DIR.resolve():
        raise ValueError("alpha starter packs must come from the installed bundle")
    inventory_path = ROOT / "spec/library/manifest-v1.json"
    inventory = json.loads(read_file(inventory_path))
    if (inventory.get("format") != "scribe-template-library" or inventory.get("manifest_version") != 1
            or inventory.get("pack_id") != 1 or inventory.get("dictionary_id") != 7
            or "keys" in inventory or inventory_path.with_suffix(".json.sig").exists()):
        raise ValueError("expected the unsigned alpha library inventory")
    paths = (f"spec/starter/{MANIFEST_NAME}", f"spec/starter/{SBTP_NAME}", "spec/library/slot-registry-v1.json")
    files = {}
    for entry in inventory["files"]:
        name = entry["path"]
        if name not in paths or name in files:
            raise ValueError("unexpected file in the bundled starter inventory")
        raw = read_file(ROOT / name, MAX_PACK_BODY)
        if entry["size"] != len(raw) or entry["hash"] != {"alg": 1, "digest": hashlib.sha256(raw).hexdigest()}:
            raise ValueError(f"bundled starter inventory mismatch: {name}")
        files[name] = raw
    if set(files) != set(paths):
        raise ValueError("incomplete bundled starter inventory")
    manifest = json.loads(files[paths[0]])
    raw = files[paths[1]]
    if manifest["pack_id"] != 1 or manifest["sbtp"]["sha256"] != hashlib.sha256(raw).hexdigest():
        raise ValueError("starter pack data does not match its manifest")
    return Pack(manifest, _load_sbtp_bytes(raw))


_INSTALLED: dict = {}


def install(pack: Pack):
    raise ValueError("alpha starter packs must come from the installed bundle")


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
    def append_value(k, v):
        label = SL.BY_NAME[k][2] if k in SL.BY_NAME else k
        if k == "qsos":
            for i, q in enumerate(v, 1):
                lines.append(f"QSO {i}: {q['call']}  {q['utc']}z  {q['band']}  {q['mode']}  {q['rst_s']}/{q['rst_r']}")
        else:
            lines.append(f"{label}: {SL.display(k, v)}")
    if ref.notices:
        last = {row["slot"]: row for row in ref.rendered}
        for row in ref.rendered:
            sid = row["slot"]
            slot = SL.KEYED_SLOTS.get(sid)
            if "error" in row:
                if slot and slot["type"] == "qsos" and last[sid] is row and "qsos" in ref.slots:
                    append_value("qsos", ref.slots["qsos"])
                lines.append(f"Slot {sid}: [unreadable field]")
            elif slot:
                append_value(slot["name"], row["value"])
    else:
        for name, value in ref.slots.items():
            append_value(name, value)
    theme = TH.THEMES.get(ref.theme)
    title = f"Template #{ref.template}" + (f", theme {theme['label']}" if theme else (f", theme #{ref.theme}" if ref.theme else ""))
    notice = (f"This message uses template #{ref.template} of starter pack {ref.pack_id}, which this receiver does not "
              f"have. Showing the contents as a list. Install or update the starter pack to see the card.")
    return title, lines, notice
