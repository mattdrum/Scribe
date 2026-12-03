"""Template-by-reference (SPEC section 31): an ``x`` chunk, registry ext id 67, advisory capability bit 131072.

The sender names a template and a theme from a *starter pack* the receiver also has, and sends only the slot values.
Wire format of the payload after the ``x`` chunk's ``u ext_id``::

    TPLREF = b flags  [u pack_id]  u template_id  [u theme_id]  [overrides]  slots
    flags  = bit0 theme id present (else the template's default theme), bit1 palette overrides present,
             bit2 pack id present (else pack 1); bits 3-7 reserved, must be 0
    overrides = u n, n * (b role, b r, b g, b b)           role 0..11 (themes.ROLES)
    slots  = u n, n * (b slot_id, value)                    slots.py: global ids, typed values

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

import brotli

from . import format as F
from . import flags
from . import hershey
from . import slots as SL
from . import themes as TH
from .format import R, W

EXT_ID = 67
CAP_TPLREF = 131072
PACK_MAGIC = b"SBTP"
ROOT = Path(__file__).resolve().parents[2]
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


def encode(ref: TplRef) -> bytes:
    w = W()
    flags = (1 if ref.theme is not None else 0) | (2 if ref.overrides else 0) | (4 if ref.pack_id != 1 else 0)
    w.u8(flags)
    if flags & 4:
        w.u(ref.pack_id)
    w.u(ref.template)
    if flags & 1:
        w.u(ref.theme)
    if flags & 2:
        items = sorted((TH.ROLES.index(k), v) for k, v in ref.overrides.items())
        w.u(len(items))
        for r, col in items:
            w.u8(r)
            for i in (1, 3, 5):
                w.u8(int(col[i:i + 2], 16))
    w.b += SL.encode_slots(ref.slots)
    return bytes(w.b)


def decode(data: bytes) -> TplRef:
    r = R(data)
    flags = r.u8()
    if flags & ~7:
        raise ValueError("reserved TPLREF flag bits set")
    pack_id = r.u() if flags & 4 else 1
    tid = r.u()
    theme = r.u() if flags & 1 else None
    ov = {}
    if flags & 2:
        for _ in range(r.u()):
            role = r.u8()
            rgb = [r.u8() for _ in range(3)]
            if role < len(TH.ROLES):
                ov[TH.ROLES[role]] = "#%02x%02x%02x" % tuple(rgb)
    slots, unknown = SL.decode_slots(r)
    return TplRef(tid, theme, ov, slots, pack_id, unknown)


def chunk(ref: TplRef) -> F.Chunk:
    c = F.Chunk("x")
    c.ext_id = EXT_ID
    c.data = encode(ref)
    return c


def from_chunk(c):
    if c.type == "x" and getattr(c, "ext_id", None) == EXT_ID:
        try:
            return decode(c.data)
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


def _fit_fields(ops, widths, values):
    """Adjust the TSIZE preceding each FIELD with a declared line width."""
    size_op, font = None, 0
    for i, op in enumerate(ops):
        if op[0] == "FONT":
            font = op[1]
        elif op[0] == "TSIZE":
            size_op = i
        elif op[0] == "FIELD" and size_op is not None:
            index = op[2]
            text = values[index]
            drafted = "°±⌀Ωλ"
            normal = "".join(ch for ch in text if ch not in drafted)
            advance = sum(10 * g.char_width for g in hershey.font(font).glyphs_for_text(normal))
            advance += 147 * (len(text) - len(normal))
            if advance:
                size = max(1, min(ops[size_op][1], widths[index] * 210 // advance))
                ops[size_op] = ("TSIZE", size)
            size_op = None


class Pack:
    """A starter pack: the manifest (templates, themes, slot registry) and the compiled T chunks."""

    def __init__(self, manifest: dict, compiled: dict):
        self.manifest = manifest
        self.pack_id = manifest["pack_id"]
        self.compiled = compiled                                  # (template_id, theme_id) -> T chunk
        self.templates = {t["id"]: t for t in manifest["templates"]}
        self.themes = {t["id"]: t for t in manifest["themes"]}

    def has(self, template, theme) -> bool:
        theme, _ = flags.theme_parts(theme)
        return (template, theme) in self.compiled

    def expand(self, ref: TplRef):
        """-> (T chunk, F chunk) ready for the renderer. KeyError if the pack lacks the template or theme."""
        tm = self.templates[ref.template]
        theme = ref.theme if ref.theme is not None else tm["default_theme"]
        theme, background = flags.theme_parts(theme)
        t0 = self.compiled[(ref.template, theme)]
        t = F.Chunk("T", ops=_apply_overrides(t0.ops, ref.overrides), tid=t0.tid, w=t0.w, h=t0.h, bg=t0.bg)
        flat = SL.flat(ref.slots)
        values = [SL.expand_field(f, flat) for f in tm["fields"]]
        if tm.get("field_widths"):
            _fit_fields(t.ops, tm["field_widths"], values)
        if background is not None:
            start = next((i for i,op in enumerate(t.ops) if op[0] not in ("COLOR","COLORA","LINGRAD","RADGRAD","HATCH","PATTERN")), 0)
            at = start
            if ref.pack_id == 1:
                for i in range(start,min(start+12,len(t.ops))):
                    op = t.ops[i]
                    if op[0] == "RECT" and op[2]*100 >= t.w*85 and op[3]*100 >= t.h*85:
                        at = i+1
            elif t.ops[start][0] == "PUSH":
                at = next(i+1 for i in range(start,len(t.ops)) if t.ops[i][0]=="POP")
            t.ops[at:at] = flags.backdrop(t.w,t.h,background)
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


def load_sbtp(path) -> dict:
    raw = Path(path).read_bytes()
    if raw[:4] != PACK_MAGIC or raw[4] != 1:
        raise ValueError("not a version-1 starter pack file")
    r = R(raw, 5)
    r.u()                      # pack id
    body = brotli.decompress(bytes(raw[r.p:]))
    r = R(body)
    out = {}
    for _ in range(r.u()):
        tid, thid, n = r.u(), r.u(), r.u()
        chunk_raw = bytes(body[r.p:r.p + n])
        r.p += n
        doc = F.decode(chunk_raw, header=False)
        out[(tid, thid)] = next(c for c in doc if c.type == "T")
    return out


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
    manifest = json.loads(mf.read_text())
    meta = manifest.get("sbtp", {})
    if meta.get("sha256") and hashlib.sha256(sb.read_bytes()).hexdigest() != meta["sha256"]:
        raise ValueError("starter pack data does not match its manifest (stale download?)")
    return Pack(manifest, load_sbtp(sb))


_INSTALLED: dict = {}


def install(pack: Pack):
    _INSTALLED[pack.pack_id] = pack


def get_pack(pack_id=1) -> Pack | None:
    if pack_id not in _INSTALLED:
        if pack_id == 2:
            path = ROOT / "spec" / "station-cards" / "library-v1.json"
            if not path.is_file():
                return None
            manifest = json.loads(path.read_text())
            chunks = {tuple(map(int, key.split("-"))): F.Chunk("T", tid=t["tid"], w=t["w"], h=t["h"],
                      bg=t["bg"], ops=t["ops"]) for key,t in manifest["compiled"].items()}
            p = Pack(manifest, chunks)
        else:
            p = load_pack() if pack_id == 1 else None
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
        label = SL.BY_NAME[k][2]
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
