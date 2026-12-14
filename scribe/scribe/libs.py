"""Standard library registry. Libraries are versioned separately from the core grammar
and identified by (id, version, hash4 = first 4 bytes of SHA-256 of the canonical data).
A stream may pin them with REQLIB; a receiver with a different hash shows a warning."""
from __future__ import annotations
import hashlib
from functools import lru_cache
from .resources import RESOURCE_ROOT

ROOT = RESOURCE_ROOT / "scribe"

# id: (name, version, symbol/content id range, description)
REGISTRY = {
    1: ("hershey-fonts", 1, "font ids 0-19", "Hershey stroke fonts (public domain), table in SPEC 6"),
    2: ("symbols", 1, "symbol ids 128-255", "general ham/map symbols"),
    3: ("palette", 1, "paint slots 0-15", "VGA/HTML 16 colours"),
    4: ("zstd-dict", 1, "-", "SCRIBE standard zstd dictionary (4 KB)"),
    5: ("schematic", 1, "symbol ids 256-511", "schematic symbols"),
    6: ("stx", 1, "-", "STX1 short-text model - part of core grammar v1 (frozen, not in library sets)"),
    7: ("gm-synth", 1, "programs 0-127, drums 35-81", "General MIDI program/drum map + Morse table"),
    8: ("ne110-land", 1, "basemap 2", "Natural Earth 1:110m land (public domain)"),
    17: ("line-art", 1, "recipe kinds", "line-style recipe library"),
    11: ("outline-fonts", 1, "font ids 20-211", "pinned OFL outline fonts (provisional, proposed ADR)"),
}
# id ranges
SYMBOL_RANGES = {"user": (0, 127), "lib2": (128, 255), "lib5": (256, 511), "registered-ext-libs": (512, 4095),
                 "private": (4096, None)}


def _sha(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(p if isinstance(p, bytes) else repr(p).encode())
    return h.digest()


HASHERS = {}          # id -> callable returning the 4-byte hash (libraries registered by other modules)


@lru_cache(None)
def lib_hash(lid: int) -> bytes:
    from . import format as F
    if lid in HASHERS:
        return HASHERS[lid]()
    if lid == 1:
        from .hershey import font
        return _sha(*[repr(sorted((k, v.char_width, v.strokes if hasattr(v, "strokes") else None)
                                  for k, v in font(i).all_glyphs.items())) for i in range(len(F.FONTS))])[:4]
    if lid in (2, 5):
        from .stdlib import STDLIB
        lo, hi = (128, 255) if lid == 2 else (256, 511)
        w = F.W()
        for sid in sorted(STDLIB):
            if lo <= sid <= hi:
                F.encode_ops([("SYMDEF", sid, STDLIB[sid])], w)
        return _sha(bytes(w.b))[:4]
    if lid == 3:
        return _sha(bytes(sum(F.STD_PALETTE, ())))[:4]
    if lid == 4:
        p = ROOT / "dict/scribe_std_4k.zdict"
        return _sha(p.read_bytes())[:4] if p.exists() else b"\0" * 4
    if lid == 6:
        from .textcode import lib_hash as h
        return h()
    if lid == 7:
        from .audio import MORSE
        return _sha(repr(sorted(MORSE.items())), "gm1")[:4]
    if lid == 8:
        from .format import as_stream
        return _sha(as_stream((ROOT / "lib/ne110_land.sbrd").read_bytes()))[:4]   # same data, either form
    if lid == 17:
        from .recipes import LIBRARY
        try:
            return _sha(LIBRARY.read_bytes())[:4]
        except OSError:
            return bytes(4)
    if lid == 11:
        from .outline import library_hash
        return library_hash()
    raise KeyError(lid)


# Library sets: one varint in the stream header names a whole set of library versions.
# 0 = explicit list in the header; 1 = the 2026.1 standard set below.
LIBSETS = {1: {1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 7: 1, 8: 1}}
# What a receiver does when a library is missing or differs (SPEC 3.2).
# Library mismatch never rejects the stream; the decoder always renders what it can
# and returns a notice naming the library and the two versions.
FALLBACK = {1: "draw with the local font; glyph shapes and widths may differ slightly",
            17: "draw a plain stroke for unavailable recipes",
            11: "draw with the nearest Hershey stroke font; widths and shapes will differ",
            2: "use local symbols; unknown ids draw as a placeholder box",
            3: "use the local palette",
            4: "chunks that need this dictionary are listed as undecodable; others still render. Prefer a --robust resend, or upgrade",
            5: "use local symbols; unknown ids draw as a placeholder box",
            7: "play with the local synth",
            8: "draw the map frame without the basemap"}


def lib_name(lid: int) -> str:
    return REGISTRY[lid][0] if lid in REGISTRY else f"library {lid}"


def local_version(lid: int):
    if lid == 17:
        from .recipes import LIBRARY
        if not LIBRARY.is_file():
            return None
    return REGISTRY[lid][1] if lid in REGISTRY else None


_LOCAL = object()


def mismatch_notice(lid, required_ver, local_ver=_LOCAL, extra=""):
    """Standard notice: 'Library mismatch: symbols v2 required, v1 installed. Upgrade recommended.'
    Pass local_ver=None when the library is not installed at all."""
    name = lib_name(lid)
    loc = local_version(lid) if local_ver is _LOCAL else local_ver
    if loc is None:
        have = "not installed"
    else:
        have = f"v{loc} installed"
    msg = f"Library mismatch: {name} v{required_ver} required, {have}. Upgrade recommended."
    if extra:
        msg = msg + " " + extra
    return msg


def check_libset(doc, policy=None):
    """Compare the stream's library set with the local registry. Never raises."""
    out = []
    if doc.libset == 0:
        for lid, ver, h2 in doc.libs:
            if lid not in REGISTRY:
                out.append(mismatch_notice(lid, ver))
                continue
            local = local_version(lid)
            if local == ver and lib_hash(lid)[:2] == bytes(h2):
                continue
            if local == ver:
                out.append(f"Library mismatch: {lib_name(lid)} v{ver} (sender hash differs from local v{local}). "
                           f"Upgrade recommended.")
            else:
                out.append(mismatch_notice(lid, ver, local))
    elif doc.libset not in LIBSETS:
        known = ", ".join(str(s) for s in sorted(LIBSETS)) or "none"
        out.append(f"Library mismatch: library set {doc.libset} required, set {known} installed. "
                   f"Upgrade recommended. Using local libraries.")
    return out


def check(reqs):
    """reqs: list of (id, version, hash4) -> list of notices (REQLIB)."""
    out = []
    for lid, ver, h in reqs:
        if lid not in REGISTRY:
            out.append(mismatch_notice(lid, ver))
        elif local_version(lid) != ver:
            out.append(mismatch_notice(lid, ver))
        elif lib_hash(lid) != bytes(h):
            out.append(f"Library mismatch: {lib_name(lid)} v{ver} (sender hash differs from local v{REGISTRY[lid][1]}). "
                       f"Upgrade recommended.")
    return out
