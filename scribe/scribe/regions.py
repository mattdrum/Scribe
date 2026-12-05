"""Optional per-state emergency-ops packs (REB1). Not part of the app binary.

A card asks for one with MLAYER id 10 and `param` = the state FIPS code. The bytes
stay on the receiver: the dictionary update downloads them, the stream does not.
"""
from __future__ import annotations

import json
import struct
from pathlib import Path

from . import dicts as D
from .receive_io import read_file

FIPS_FILE = {47: "tn-emops-v1.reb"}


def _candidates(fips: int):
    name = FIPS_FILE.get(fips)
    if not name:
        return []
    out = []
    try:
        for v in reversed(D.installed_versions(8)):
            out.append(D.cache_dir() / "regions" / f"v{v}" / name)
    except Exception:
        pass
    out.append(D.ROOT / "spec" / "regions" / name)
    return out


def load(fips: int):
    for p in _candidates(fips):
        if p.exists():
            try:
                return _parse(read_file(p)), p
            except (ValueError, IndexError, OSError, struct.error):
                continue
    return None, None


def _parse(b: bytes):
    if b[:4] != b"REB1" or b[4] != 1:
        raise ValueError("not an REB1 region pack")
    p = 5
    fips = struct.unpack_from("<H", b, p)[0]
    p += 2
    n = b[p]
    p += 1
    state = b[p:p + n].decode()
    p += n
    nroads = struct.unpack_from("<I", b, p)[0]
    p += 4
    roads = []
    for _ in range(nroads):
        np = struct.unpack_from("<H", b, p)[0]
        p += 2
        roads.append([struct.unpack_from("<ii", b, p + 8 * i) for i in range(np)])
        p += 8 * np
    ntowns = struct.unpack_from("<I", b, p)[0]
    p += 4
    towns = []
    for _ in range(ntowns):
        lat, lon = struct.unpack_from("<ii", b, p)
        p += 8
        ln = b[p]
        p += 1
        towns.append((lat, lon, b[p:p + ln].decode()))
        p += ln
    nfac = struct.unpack_from("<I", b, p)[0]
    p += 4
    fac = []
    for _ in range(nfac):
        kind = b[p]
        p += 1
        lat, lon = struct.unpack_from("<ii", b, p)
        p += 8
        ln = b[p]
        p += 1
        fac.append((kind, lat, lon, b[p:p + ln].decode()))
        p += ln
    return {"fips": fips, "state": state, "roads": roads, "towns": towns, "facilities": fac}


def notice(fips: int) -> str:
    state = {47: "Tennessee"}.get(fips, f"FIPS {fips}")
    return (f"Regional detail for {state} is not installed. Showing Natural Earth. "
            f"Download the emergency-ops pack. Upgrade recommended.")


def draw(it, st, fips: int) -> bool:
    pack, _path = load(fips)
    if pack is None:
        return False
    for ring in pack["roads"]:
        it.geopath(st, 0, (0, ring), paint=(None, ("solid", (180, 90, 40, 255))))
    for lat, lon, name in pack["towns"]:
        it.geomark(st, lat, lon, 0, "")
    labels = {1: "H", 2: "S", 4: "F"}
    for kind, lat, lon, _name in pack["facilities"]:
        it.geomark(st, lat, lon, 0, labels.get(kind, ""))
    return True


def sources():
    p = D.ROOT / "spec" / "regions" / "tn-emops-v1.json"
    return json.loads(p.read_text())["sources"]
