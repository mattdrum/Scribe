"""Pinned outline fonts: bundled core (FONT ids 20-39) plus optional font packs (40+).

Text on the wire is still UTF-8 plus a FONT id. These ids name receiver-side
TrueType files pinned by SHA-256 in scribe/fonts/outline-v1/manifest.json (the
bundled core) and in scribe/fonts/outline-packs/<pack>/manifest.json (optional
packs that a receiver fetches or installs). Ids 0-19 remain the Hershey stroke
table (library 1) and are not handled here.

Outline ids are allocated in blocks of four (Regular, Bold, Italic, Bold Italic)
from 20 upward, append-only. Every id of 20 or more that this receiver cannot
draw (pack not installed, Lite receiver, pin mismatch, or an id nobody has
allocated yet) is drawn with the nearest Hershey face and reported with a
visible notice.

A receiver without this table falls back to the nearest Hershey face. See
docs/adr/proposed-outline-fonts.md.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from fontTools.misc.transform import Transform
from fontTools.pens.basePen import BasePen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

from .resources import RESOURCE_ROOT

def _find_root(name: str) -> Path:
    here = Path(__file__).resolve().parents[1] / "fonts" / name
    if here.is_dir():
        return here
    # Installed wheel: data may live under the package _data tree or the checkout root.
    for cand in (
        RESOURCE_ROOT / "scribe" / "fonts" / name,
        RESOURCE_ROOT / "fonts" / name,
    ):
        if cand.is_dir():
            return cand
    return here


ROOT = _find_root("outline-v1")
PACKS_ROOT = _find_root("outline-packs")

# Provisional capability bit (ignorable, advisory, unset by default). 2^20 is
# reserved by the proposed LBOX ADR, so this table uses the next position.
CAP_BIT = 1 << 21

FIRST_ID = 20
# Last id of the bundled core. Kept for callers that still name it; outline ids
# continue past it in the optional packs.
LAST_ID = 39
CORE_LAST_ID = 39
BLOCK = 4

# Visible once when a picture asks for an outline id and this table is missing
# or a file fails its SHA-256 pin.
FALLBACK_NOTICE = (
    "Drawn with the built-in stroke font (this receiver has no outline font table)."
)
PIN_NOTICE = (
    "An outline font file did not match its pinned SHA-256; that face was drawn "
    "with the built-in stroke font."
)
LITE_NOTICE = (
    "Drawn with the built-in stroke font (Lite receivers use Hershey only)."
)
PACK_NOTICE = (
    "Drawn with the built-in stroke font ({family} is in the optional '{pack}' font pack, "
    "which is not installed on this receiver)."
)
UNKNOWN_NOTICE = (
    "Drawn with the built-in stroke font (FONT {fid} is not a known outline font)."
)


class _SegPen(BasePen):
    """Collect a glyph outline as the renderer's (M/L/C/Q/Z) segments."""

    def __init__(self, glyph_set):
        super().__init__(glyph_set)
        self.segs = []

    def _moveTo(self, p):
        self.segs.append(("M", p))

    def _lineTo(self, p):
        self.segs.append(("L", p))

    def _curveToOne(self, p1, p2, p3):
        self.segs.append(("C", p1, p2, p3))

    def _qCurveToOne(self, p1, p2):
        self.segs.append(("Q", p1, p2))

    def _closePath(self):
        self.segs.append(("Z",))

    def _endPath(self):
        pass


def _pair_kerning(font: TTFont) -> dict[tuple[int, int], int]:
    """Extract GPOS/kern pair adjustments keyed by glyph id."""
    pairs: dict[tuple[int, int], int] = {}
    if "kern" in font:
        for sub in font["kern"].kernTables:
            if getattr(sub, "coverage", 0) & 0xFF00:
                continue  # skip format bits that are not horizontal
            for (a, b), val in sub.kernTable.items():
                try:
                    pairs[(font.getGlyphID(a), font.getGlyphID(b))] = int(val)
                except (KeyError, TypeError, ValueError):
                    continue
    gpos = font.get("GPOS")
    if gpos is None:
        return pairs
    table = gpos.table
    lookups = getattr(getattr(table, "LookupList", None), "Lookup", None) or []
    feature_lookups = set()
    gsub_list = getattr(getattr(table, "FeatureList", None), "FeatureRecord", None) or []
    for rec in gsub_list:
        if rec.FeatureTag == "kern":
            feature_lookups.update(rec.Feature.LookupListIndex)
    for i, lookup in enumerate(lookups):
        if feature_lookups and i not in feature_lookups:
            # Still accept Pair Adjustment lookups; some fonts name them otherwise.
            if lookup.LookupType not in (2, 9):
                continue
        _walk_pair_lookup(font, lookup, pairs)
    return pairs


def _walk_pair_lookup(font, lookup, pairs):
    for sub in lookup.SubTable:
        if lookup.LookupType == 9 and getattr(sub, "ExtensionLookupType", None) == 2:
            sub = sub.ExtSubTable
        if sub.__class__.__name__ not in ("PairPos",) and getattr(sub, "Format", None) not in (1, 2):
            # fontTools uses otTables.PairPos
            if not hasattr(sub, "PairSet") and not hasattr(sub, "Class1Record"):
                continue
        fmt = getattr(sub, "Format", None)
        if fmt == 1 and hasattr(sub, "PairSet"):
            coverage = list(sub.Coverage.glyphs)
            for i, pset in enumerate(sub.PairSet):
                left = coverage[i]
                lid = font.getGlyphID(left)
                for rec in pset.PairValueRecord:
                    adj = _value_x(rec.Value1) + _value_x(getattr(rec, "Value2", None))
                    if adj:
                        pairs[(lid, font.getGlyphID(rec.SecondGlyph))] = adj
        elif fmt == 2 and hasattr(sub, "Class1Record"):
            cov = set(sub.Coverage.glyphs)
            c1 = _class_map(sub.ClassDef1)
            c2 = _class_map(sub.ClassDef2)
            # Invert class defs to glyph lists.
            by1: dict[int, list[str]] = {}
            by2: dict[int, list[str]] = {}
            for name in cov:
                by1.setdefault(c1.get(name, 0), []).append(name)
            # Class2 applies to any glyph in the class def, not only coverage.
            all_right = set(c2) | set(getattr(sub.ClassDef2, "classDefs", {}) or [])
            # fontTools ClassDef.names? use get()
            # Build a map of all glyphs known to class def 2:
            right_names = set()
            if hasattr(sub.ClassDef2, "classDefs"):
                right_names.update(sub.ClassDef2.classDefs)
            for name in list(right_names):
                by2.setdefault(c2.get(name, 0), []).append(name)
            for i, recs in enumerate(sub.Class1Record):
                lefts = by1.get(i, [])
                for j, rec in enumerate(recs.Class2Record):
                    adj = _value_x(rec.Value1) + _value_x(getattr(rec, "Value2", None))
                    if not adj:
                        continue
                    rights = by2.get(j, [])
                    for a in lefts:
                        aid = font.getGlyphID(a)
                        for b in rights:
                            pairs[(aid, font.getGlyphID(b))] = adj


def _class_map(class_def) -> dict[str, int]:
    if class_def is None:
        return {}
    if hasattr(class_def, "classDefs"):
        return dict(class_def.classDefs)
    return {}


def _value_x(value) -> int:
    if value is None:
        return 0
    return int(getattr(value, "XAdvance", 0) or 0)


class OutlineFace:
    __slots__ = ("fid", "family", "style", "path", "sha256", "font", "glyph_set",
                 "cmap", "advances", "kerning", "units_per_em", "cap_height",
                 "glyph_order")

    def __init__(self, rec: dict, path: Path):
        self.fid = rec["id"]
        self.family = rec["family"]
        self.style = rec["style"]
        self.path = path
        self.sha256 = rec["sha256"]
        self.font = TTFont(path)
        self.glyph_set = self.font.getGlyphSet()
        self.glyph_order = self.font.getGlyphOrder()
        cmap = self.font.getBestCmap() or {}
        self.cmap = {int(cp): name for cp, name in cmap.items()}
        hmtx = self.font["hmtx"].metrics
        self.advances = {name: int(hmtx[name][0]) for name in hmtx}
        self.kerning = _pair_kerning(self.font)
        self.units_per_em = int(self.font["head"].unitsPerEm)
        cap = int(rec.get("cap_height") or getattr(self.font["OS/2"], "sCapHeight", 0) or 0)
        if cap <= 0 and "H" in [self.cmap.get(ord("H"), "")]:
            from fontTools.pens.boundsPen import BoundsPen
            bp = BoundsPen(self.glyph_set)
            self.glyph_set[self.cmap[ord("H")]].draw(bp)
            cap = int(round(bp.bounds[3])) if bp.bounds else self.units_per_em
        self.cap_height = cap or self.units_per_em

    def has(self, ch: str) -> bool:
        return ord(ch) in self.cmap

    def scale(self, size: float) -> float:
        return size / self.cap_height

    def _gid(self, name: str) -> int:
        try:
            return self.font.getGlyphID(name)
        except KeyError:
            return 0

    def kern(self, left: str, right: str) -> int:
        return self.kerning.get((self._gid(left), self._gid(right)), 0)

    def advance_units(self, text: str) -> float:
        total = 0
        prev = None
        for ch in text:
            name = self.cmap.get(ord(ch))
            if name is None:
                # Missing glyph: advance of .notdef so layout stays stable.
                name = ".notdef"
            if prev is not None:
                total += self.kern(prev, name)
            total += self.advances.get(name, self.advances.get(".notdef", 0))
            prev = name
        return total

    def advance_width(self, text: str, size: float) -> float:
        return self.advance_units(text) * self.scale(size)

    def glyph_path(self, name: str, x: float, y: float, k: float) -> list:
        # SCRIBE y grows down; font outlines have y up. The origin is the
        # glyph's typographic origin at the baseline, with cap height = size.
        pen = _SegPen(self.glyph_set)
        # x' = x + px * k; y' = y - py * k
        tpen = TransformPen(pen, Transform(k, 0, 0, -k, x, y))
        self.glyph_set[name].draw(tpen)
        return pen.segs

    def place(self, text: str, x: float, y: float, size: float, talign: int) -> tuple[list, float]:
        k = self.scale(size)
        width = self.advance_units(text) * k
        ha, va = talign & 3, (talign >> 2) & 3
        ox = x - (width / 2 if ha == 1 else width if ha == 2 else 0)
        oy = y + (size / 2 if va == 1 else size if va == 2 else 0)
        segs = []
        prev = None
        pos = 0.0
        missing = []
        for ch in text:
            name = self.cmap.get(ord(ch))
            if name is None:
                missing.append(ch)
                name = ".notdef"
            if prev is not None:
                pos += self.kern(prev, name) * k
            segs.extend(self.glyph_path(name, ox + pos, oy, k))
            pos += self.advances.get(name, 0) * k
            prev = name
        return segs, width, missing

    def work(self, text: str) -> int:
        """Rough staging units: point count of every glyph drawn."""
        n = 0
        for ch in text:
            name = self.cmap.get(ord(ch), ".notdef")
            glyph = self.glyph_set.get(name)
            if glyph is None:
                n += 4
                continue
            n += 4 + max(2, int(getattr(glyph, "endPtsOfContours", [-1])[-1] + 1
                                if hasattr(glyph, "endPtsOfContours") and glyph.endPtsOfContours
                                else 8))
        return n


@lru_cache(None)
def _manifest() -> dict:
    """The bundled core manifest (scribe/fonts/outline-v1/manifest.json)."""
    path = ROOT / "manifest.json"
    if not path.is_file():
        return {}
    return json.loads(path.read_text())


@lru_cache(None)
def _catalog() -> dict:
    path = PACKS_ROOT / "catalog.json"
    if not path.is_file():
        return {}
    return json.loads(path.read_text())


@lru_cache(None)
def _pack_manifests() -> dict[str, dict]:
    out = {}
    for pack in _catalog().get("packs", []):
        path = PACKS_ROOT / pack["dir"] / "manifest.json"
        if path.is_file():
            out[pack["id"]] = json.loads(path.read_text())
    return out


# Receiver profile and installed packs. None means "read the environment".
#   SCRIBE_RECEIVER_PROFILE = full (default) | lite
#   SCRIBE_FONT_PACKS       = all (default: every pack present on disk) | none | text,script,...
_profile: str | None = None
_installed_packs: tuple[str, ...] | None = None


def set_receiver_profile(profile: str | None) -> None:
    """'lite' makes this receiver Hershey-only; 'full' or None uses the outline tables."""
    global _profile
    if profile not in (None, "full", "lite"):
        raise ValueError(f"unknown receiver profile {profile!r}")
    _profile = profile


def receiver_profile() -> str:
    import os
    value = _profile if _profile is not None else os.environ.get("SCRIBE_RECEIVER_PROFILE", "full")
    return "lite" if value.strip().lower() == "lite" else "full"


def set_installed_packs(packs) -> None:
    """Choose which optional packs are installed: iterable of pack ids, 'all', 'none' or None (environment)."""
    global _installed_packs
    if packs is None or isinstance(packs, str):
        _installed_packs = (packs,) if packs is not None else None
    else:
        _installed_packs = tuple(packs)
    _faces.cache_clear()


def installed_packs() -> tuple[str, ...]:
    import os
    known = [p["id"] for p in _catalog().get("packs", [])]
    spec = _installed_packs
    if spec is None:
        env = os.environ.get("SCRIBE_FONT_PACKS")
        spec = (env,) if env is not None else ("all",)
    if len(spec) == 1 and spec[0].strip().lower() == "all":
        return tuple(known)
    if len(spec) == 1 and spec[0].strip().lower() in ("none", ""):
        return ()
    wanted = []
    for item in spec:
        for part in str(item).split(","):
            part = part.strip()
            if part and part in known and part not in wanted:
                wanted.append(part)
    return tuple(wanted)


@lru_cache(None)
def available() -> bool:
    """True when the bundled core is present (every core face file exists)."""
    man = _manifest()
    if not man or not (ROOT / "manifest.json").is_file():
        return False
    for rec in man.get("faces", []):
        if not (ROOT / rec["file"]).is_file():
            return False
    return True


def _sha256(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


# Loaded faces keyed by the id of the file that was loaded (alias ids map onto these).
_loaded: dict[int, OutlineFace] = {}
_failed: dict[int, str] = {}   # id -> "pin" | "missing"
_index_cache: dict | None = None


def _index() -> dict:
    """id -> (base dir, face record, alias target or None, pack) from manifests. Cheap: no font is opened."""
    global _index_cache
    if _index_cache is not None:
        return _index_cache
    idx: dict[int, tuple] = {}
    sources = [("core", ROOT, _manifest())]
    for pack_id, man in _pack_manifests().items():
        sources.append((pack_id, PACKS_ROOT / pack_id, man))
    aliases_all = []
    for pack_id, base, man in sources:
        if not man:
            continue
        for rec in man.get("faces", []):
            idx[rec["id"]] = (base, rec, None, pack_id)
        for a, b in man.get("aliases", {}).items():
            aliases_all.append((int(a), int(b), pack_id))
    for a, b, pack_id in aliases_all:
        if b in idx and a not in idx:
            base, rec, _, _ = idx[b]
            idx[a] = (base, rec, b, pack_id)
    _index_cache = idx
    return idx


def _load(fid: int) -> OutlineFace | None:
    idx = _index()
    entry = idx.get(fid)
    if entry is None:
        return None
    base, rec, target, pack_id = entry
    file_id = rec["id"]
    if file_id in _loaded:
        return _loaded[file_id]
    if file_id in _failed:
        return None
    path = base / rec["file"]
    if not path.is_file():
        _failed[file_id] = "missing"
        return None
    if _sha256(path) != rec["sha256"]:
        _failed[file_id] = "pin"
        return None
    face = OutlineFace(rec, path)
    _loaded[file_id] = face
    return face


def _faces() -> dict[int, OutlineFace]:
    """Every installed face, loaded. Used by callers that want the whole table."""
    out = {}
    installed = set(installed_packs())
    for fid, (_b, _r, _t, pack) in _index().items():
        if pack != "core" and pack not in installed:
            continue
        face = _load(fid)
        if face is not None:
            out[fid] = face
    return out


def _clear_faces() -> None:
    global _index_cache
    _loaded.clear()
    _failed.clear()
    _index_cache = None


_faces.cache_clear = _clear_faces  # type: ignore[attr-defined]


@lru_cache(None)
def _registry() -> dict[int, dict]:
    """Every allocated outline id -> {family, label, pack, style, hershey}."""
    reg: dict[int, dict] = {}
    styles = ("regular", "bold", "italic", "bolditalic")
    # Core families, ids 20-39.
    core_fb = {int(k): int(v) for k, v in _manifest().get("fallback_hershey", {}).items()}
    for fam in _core_families():
        for i, style in enumerate(styles):
            fid = fam["regular"] + i
            reg[fid] = {"family": fam["key"], "label": fam["label"], "pack": "core",
                        "style": style, "hershey": core_fb.get(fid, 0)}
    for fam in _catalog().get("families", []):
        for style in styles:
            fid = fam["ids"][style]
            reg[fid] = {"family": fam["key"], "label": fam["label"], "pack": fam["pack"],
                        "style": style, "hershey": fam["hershey_fallback"][style]}
    return reg


def next_free_id() -> int:
    return int(_catalog().get("id_scheme", {}).get("next_free", CORE_LAST_ID + 1))


def is_outline_id(fid) -> bool:
    """Any FONT id of 20 or more: an allocated outline face, or an unallocated id that falls back to Hershey."""
    return isinstance(fid, int) and not isinstance(fid, bool) and fid >= FIRST_ID


def is_allocated_outline_id(fid) -> bool:
    return is_outline_id(fid) and fid in _registry()


def resolve(fid) -> OutlineFace | None:
    if not is_outline_id(fid):
        return None
    if receiver_profile() == "lite":
        return None
    entry = _index().get(fid)
    if entry is None:
        return None
    pack = entry[3]
    if pack != "core" and pack not in installed_packs():
        return None
    return _load(fid)


def hershey_fallback_id(fid: int) -> int:
    rec = _registry().get(fid)
    if rec is None:
        return 0
    return rec["hershey"]


def fallback_notice(fid: int) -> str | None:
    """Visible notice when an outline id is drawn with Hershey; None when it is drawn as an outline."""
    if not is_outline_id(fid):
        return None
    if resolve(fid) is not None:
        return None
    if receiver_profile() == "lite":
        return LITE_NOTICE
    rec = _registry().get(fid)
    if rec is None:
        return UNKNOWN_NOTICE.format(fid=fid)
    entry = _index().get(fid)
    file_id = entry[1]["id"] if entry else fid
    if _failed.get(file_id) == "pin":
        return PIN_NOTICE
    if rec["pack"] != "core" and rec["pack"] not in installed_packs():
        return PACK_NOTICE.format(family=rec["label"], pack=rec["pack"])
    if not available() and rec["pack"] == "core":
        return FALLBACK_NOTICE
    # Installed pack whose file is missing.
    return PACK_NOTICE.format(family=rec["label"], pack=rec["pack"])


def layout_run(face: OutlineFace, text: str, x: float, y: float, size: float, talign: int):
    """Place a string. Returns (outline_segs, width, hershey_chars, utext_chars).

    hershey_chars / utext_chars are lists of (ch, gx, gy) at the same cap height,
    used when a code point is missing from the pinned face.
    """
    from . import hershey
    k = face.scale(size)
    # Width still uses .notdef for missing glyphs so alignment is stable.
    width = face.advance_units(text) * k
    ha, va = talign & 3, (talign >> 2) & 3
    ox = x - (width / 2 if ha == 1 else width if ha == 2 else 0)
    oy = y + (size / 2 if va == 1 else size if va == 2 else 0)
    segs = []
    hershey_chars = []
    utext_chars = []
    prev = None
    pos = 0.0
    hershey_glyphs = hershey.font(0).all_glyphs
    for ch in text:
        name = face.cmap.get(ord(ch))
        if prev is not None:
            pos += face.kern(prev, name or ".notdef") * k
        gx = ox + pos
        if name is not None:
            segs.extend(face.glyph_path(name, gx, oy, k))
            adv = face.advances.get(name, 0)
            prev = name
        else:
            adv = face.advances.get(".notdef", 0)
            if ch in hershey_glyphs:
                hershey_chars.append((ch, gx, oy))
            else:
                utext_chars.append((ch, gx, oy))
            prev = ".notdef"
        pos += adv * k
    return segs, width, hershey_chars, utext_chars


def glyph_at(face: OutlineFace, ch: str, cx: float, cy: float, size: float, angle: float) -> list:
    """Filled outline of one character, centred on (cx, cy) and rotated by angle (radians)."""
    import math
    name = face.cmap.get(ord(ch))
    if name is None:
        return []
    k = face.scale(size)
    adv = face.advances.get(name, 0) * k
    ca, sa = math.cos(angle), math.sin(angle)
    # Glyph origin is at the left baseline; centre it on the path point.
    # Local (lx, ly) in canvas space after y-flip: (px*k, -py*k), then rotate
    # and add (cx - adv/2 rotated? centre of advance).
    # We draw with a composed transform: translate(cx,cy) · rotate · translate(-adv/2, 0) · scale(k,-k)
    from fontTools.misc.transform import Transform
    t = Transform(1, 0, 0, 1, cx, cy)
    t = t.transform(Transform(ca, sa, -sa, ca, 0, 0))
    t = t.transform(Transform(1, 0, 0, 1, -adv / 2, 0))
    t = t.transform(Transform(k, 0, 0, -k, 0, 0))
    pen = _SegPen(face.glyph_set)
    tpen = TransformPen(pen, t)
    face.glyph_set[name].draw(tpen)
    return pen.segs


# ADR 0013 switch key 4 (already on the wire; this is the recommended mapping).
# Theme "weight" is a Hershey stroke width today. For an outline family, a
# weight at or above 1.8 selects the Bold face of that family.
TYPE_STYLE = {
    0: "default",
    1: "serif",
    2: "sans",
    3: "mono",
    4: "hershey",
    5: "condensed",
}

_FAMILY_BASE = {"sans": 20, "serif": 24, "mono": 28, "script": 32, "condensed": 36}


def style_id(family: str, bold: bool = False, italic: bool = False) -> int:
    base = _FAMILY_BASE[family]
    return base + (1 if bold else 0) + (2 if italic else 0)


def map_type_style(font_id: int, weight: float, type_style: int) -> int:
    """Remap a theme font id under ADR 0013 switch 4.

    type_style 0 leaves the id alone (the theme's own choice). type_style 4
    forces a Hershey fallback of the current id if it is an outline face, or
    leaves a Hershey id unchanged. Other values select a family; Bold is taken
    from the theme weight.
    """
    kind = TYPE_STYLE.get(type_style, "default")
    if kind in ("default", None):
        return font_id
    if kind == "hershey":
        return hershey_fallback_id(font_id) if is_outline_id(font_id) else font_id
    bold = float(weight) >= 1.8
    # Italic is not a theme field in V1.
    return style_id(kind, bold=bold, italic=False)



# Hershey faces that already mean "bold" or "italic" in the 0-19 table.
_HERSHEY_BOLD = {1, 3, 6, 8, 10}
_HERSHEY_ITALIC = {7, 8}


def remap_font_id(fid: int, type_style: int) -> int:
    """Map a FONT id under ADR 0013 switch 4, inferring bold/italic from the id itself."""
    kind = TYPE_STYLE.get(type_style, "default")
    if kind == "default" or not type_style:
        return fid
    if kind == "hershey":
        return hershey_fallback_id(fid) if is_outline_id(fid) else fid
    if is_outline_id(fid):
        style = (fid - FIRST_ID) % 4
        bold, italic = style in (1, 3), style in (2, 3)
    else:
        bold, italic = fid in _HERSHEY_BOLD, fid in _HERSHEY_ITALIC
    return style_id(kind, bold=bold, italic=italic)


def apply_type_style(ops, type_style: int):
    """Return a copy of ops with FONT ids remapped, or the same list if type_style is 0."""
    if not type_style:
        return ops

    def walk(items):
        out = []
        for op in items:
            if not isinstance(op, (list, tuple)) or not op:
                out.append(op)
                continue
            name = op[0]
            args = list(op[1:])
            if name == "FONT" and args:
                args[0] = remap_font_id(args[0], type_style)
            # Recurse into known nested op lists.
            if name == "REPEAT" and args:
                args[-1] = walk(args[-1]) if isinstance(args[-1], (list, tuple)) else args[-1]
            if name == "SYMDEF" and len(args) >= 2 and isinstance(args[-1], (list, tuple)):
                args[-1] = walk(args[-1])
            out.append(type(op)((name, *args)) if isinstance(op, tuple) else [name, *args])
        return out

    return walk(ops)


def _core_families() -> list[dict]:
    return [
        {"key": "sans", "label": "Noto Sans", "group": "sans", "pack": "core", "regular": 20, "bold": 21, "italic": 22, "bolditalic": 23},
        {"key": "serif", "label": "Noto Serif", "group": "serif", "pack": "core", "regular": 24, "bold": 25, "italic": 26, "bolditalic": 27},
        {"key": "mono", "label": "Noto Sans Mono", "group": "mono", "pack": "core", "regular": 28, "bold": 29, "italic": 30, "bolditalic": 31},
        {"key": "script", "label": "Dancing Script", "group": "script", "pack": "core", "regular": 32, "bold": 33, "italic": 34, "bolditalic": 35},
        {"key": "condensed", "label": "Noto Sans Condensed", "group": "condensed", "pack": "core", "regular": 36, "bold": 37, "italic": 38, "bolditalic": 39},
    ]


def families() -> list[dict]:
    """Editor-facing list of every family (core and optional packs) and its four style ids."""
    out = [dict(f, license="OFL-1.1") for f in _core_families()]
    for fam in _catalog().get("families", []):
        out.append({"key": fam["key"], "label": fam["label"], "group": fam["group"], "pack": fam["pack"],
                    "license": fam["license"], **fam["ids"]})
    return out


def library_hash() -> bytes:
    """Canonical 4-byte library hash: SHA-256 of the sorted face pins and aliases."""
    import hashlib
    man = _manifest()
    parts = []
    for rec in sorted(man.get("faces", []), key=lambda r: r["id"]):
        parts.append(f"{rec['id']}:{rec['file']}:{rec['sha256']}".encode())
    for k, v in sorted((int(a), int(b)) for a, b in man.get("aliases", {}).items()):
        parts.append(f"alias:{k}:{v}".encode())
    h = hashlib.sha256()
    for p in parts:
        h.update(p)
    return h.digest()[:4]


def charge_work(fid: int, text: str, charge) -> None:
    face = resolve(fid)
    charge(len(text))
    if face is None:
        return
    charge(4 * face.work(text))
