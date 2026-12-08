#!/usr/bin/env python3
"""Check tracked station strings and authored coordinates against the privacy policy.

The textual check keeps its existing About/credit exemptions. Earth geometry
and raster GPS tags are checked by content in the authored sample roots below;
public receiver map data and historical captures are not authored examples.
Use --list-coordinate-exemptions to see exact immutable legacy paths, and
--strict-existing to fail on them too. No grandfathering applies to the
README artwork or hero. Diagnostics never disclose coordinates.
"""
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
from math import cos, radians
import re
from struct import unpack_from
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Case-insensitive. The grid needle also matches its subsquare forms.
# Pieces are joined so this file does not itself contain the denied strings.
NEEDLES = ("k4" + "mbd", "chu" + "ckey", "em" + "86")
ALLOW = {
    "web/licenses.html",
    "scribe/layers/dem/README.md",
    # Project identity on the About page, not a sample station.
    "docs/wiki/About.md",
}


# Authored previews and positive sample vectors, not imported basemap/DEM
# data or historical fuzz/regression captures. The byte/string check above
# still applies under its own existing rules.
COORDINATE_ROOTS = (
    "samples/", "scribe/samples/", "app/web/examples/",
    "docs/media/", "docs/review/", "conformance/valid/",
)
COORDINATE_FORMATS = {".sbrd", ".asm", ".scribe-asm", ".gpx"}
EXIF_FORMATS = {".jpeg", ".jpg", ".png"}
# Latitude then longitude, south/west inclusive and north/east exclusive.
PRIVATE_SQUARE = (36, -84, 37, -82)
# Exact prior authored/public data exceptions below are version-pinned. A
# different file at the same path is checked as a new preview.
COORDINATE_LEGACY = {
    # Gallery and packaged regression/demo maps; separate fictional-source sweep.
    "app/web/examples/map_aeqd/map_aeqd.sbrd": "6a8e43cb4dc02b9b77f166a905a9a70b1032691420c3329785f660e7ad6f8193",
    "app/web/examples/map_ares/map_ares.sbrd": "c9ef36805d4e1ab2174d81e66bfc927166f08bb77a5e8ee622bddb52d3eccf86",
    "app/web/examples/map_fieldday/map_fieldday.sbrd": "a9f565b092c2b484b3efdb7675c1718241a6bab1b6f474708d4a1a3021ae4009",
    "app/web/examples/map_hike/map_hike.sbrd": "d9ee23dcc567076bd31aeeb8688b5b8d85f41568869f20f59624b521b8b83a53",
    "app/web/examples/map_repeater/map_repeater.sbrd": "7d2e802f2f50fc3c038273791b7686af64373110587e39dc6b71ac1f3fdc0093",
    "app/web/examples/map_rover/map_rover.sbrd": "da255641a9ce4c3337798f2d933affdba0704813066b1920b11cd2808e707fb7",
    "app/web/examples/map_sar/map_sar.sbrd": "6f6a311d9ef7ec6948c2d30883409b39dbeb24b99c54aa4c897c0b7f73a4dd09",
    "app/web/examples/sat_pass/sat_pass.sbrd": "5dd587057bdbdfeb7c4ae90de7c4964e158fd12914b012869d277a4175117ed6",
    "app/web/examples/weather_map/weather_map.sbrd": "5df8158e155d4a939ce404ae1150cd8bfa5f34d6f127388a5917d416c3a949d6",
    "samples/gallery/map_aeqd/map_aeqd.asm": "0cd095cdc46b46ad7ab2daeb4cd5fa0f9603da2994f1b2544688d009009477f5",
    "samples/gallery/map_aeqd/map_aeqd.sbrd": "6a8e43cb4dc02b9b77f166a905a9a70b1032691420c3329785f660e7ad6f8193",
    "samples/gallery/map_ares/map_ares.asm": "00beeff4ed2eb4b70aff3b0c438e46bceed6a7f04e42623e55ada701ef521bff",
    "samples/gallery/map_ares/map_ares.sbrd": "c9ef36805d4e1ab2174d81e66bfc927166f08bb77a5e8ee622bddb52d3eccf86",
    "samples/gallery/map_fieldday/map_fieldday.asm": "eb0d339a0a740db2b62afa81c496919e1b7934078406cdd28093a181b7e69424",
    "samples/gallery/map_fieldday/map_fieldday.sbrd": "a9f565b092c2b484b3efdb7675c1718241a6bab1b6f474708d4a1a3021ae4009",
    "samples/gallery/map_hike/map_hike.asm": "27dc4554f7c9b9e818d8c576ea18d81e06cc013daa99653b958b37581398abd0",
    "samples/gallery/map_hike/map_hike.sbrd": "d9ee23dcc567076bd31aeeb8688b5b8d85f41568869f20f59624b521b8b83a53",
    "samples/gallery/map_repeater/map_repeater.asm": "f4c4473de132ad3abd845dadaa7a2c73f0af4a0b1fa0e691288f436b4a2b0277",
    "samples/gallery/map_repeater/map_repeater.sbrd": "7d2e802f2f50fc3c038273791b7686af64373110587e39dc6b71ac1f3fdc0093",
    "samples/gallery/map_rover/map_rover.asm": "a93f4ac0c1b33639eecd2f209cc1c7837ba449e959f439063806eaa67187685f",
    "samples/gallery/map_rover/map_rover.sbrd": "da255641a9ce4c3337798f2d933affdba0704813066b1920b11cd2808e707fb7",
    "samples/gallery/map_sar/map_sar.asm": "a9dc98d56beda41e9b6ea5812f8fa4d9fe3d8ec2723678269ba5c778e84eeed3",
    "samples/gallery/map_sar/map_sar.sbrd": "6f6a311d9ef7ec6948c2d30883409b39dbeb24b99c54aa4c897c0b7f73a4dd09",
    "samples/gallery/pota_spot/pota_spot.asm": "84b7907c89d257b97bab4ff66cce20a4146aaa719c62e390dfa8578cf0e81a35",
    "samples/gallery/pota_spot/pota_spot.sbrd": "97a65b7e827da49ee167d7d9486e9fd306d1d34e9e55aa879347655eecdd8976",
    "samples/gallery/sat_pass/sat_pass.asm": "e5c198928b985cc510505f17746a6e70f77fa49df7017a2eed6c90376429de4f",
    "samples/gallery/sat_pass/sat_pass.sbrd": "5dd587057bdbdfeb7c4ae90de7c4964e158fd12914b012869d277a4175117ed6",
    "samples/gallery/skywarn_report/skywarn_report.asm": "915b9bffac5b44b959538072b317d96c17f9c681e35390347802433ad90fe206",
    "samples/gallery/skywarn_report/skywarn_report.sbrd": "3264fe3ff4152066df6b1f05d2e31ab1093218923883ccbc665cd9902dadf99f",
    "samples/gallery/weather_map/weather_map.asm": "7ba05f2734fbe644f52ce39c0f5084f4f91140ddf03cc40c1a5c9d9af3e57834",
    "samples/gallery/weather_map/weather_map.sbrd": "5df8158e155d4a939ce404ae1150cd8bfa5f34d6f127388a5917d416c3a949d6",
    # Existing conformance corpus; source sweep and vector review.
    "conformance/valid/orbit.sbrd": "54b44efb6fff84b2fc62a238db5225d75084319b7773682f3e25a7a6364c7a00",
    "scribe/samples/p2/orbit.sbrd": "54b44efb6fff84b2fc62a238db5225d75084319b7773682f3e25a7a6364c7a00",
    "scribe/samples/p3/ham.sbrd": "d2230b8799d03bc33dec8d20bd7ac0975c2613b04960000e8b802265d3c3a894",
    "scribe/samples/p3/sar.gpx": "5915d87b3fc47549d74bdb720c6d2c50ddd9d35320d0962d475bf43e037154b8",
    # Existing sar reference identity/round-trip fixtures; source sweep.
    "samples/refs/sar_markup/annotation.asm": "ba06f142d921a669e9a6517d9ab9be428aae71e572fb792d414d26e54926ff55",
    "samples/refs/sar_markup/annotation.sbrd": "5cb436b3cb4b1575ab0fd0972ab37ba7e8bbce2f42a4f65c0d723c086c7c1883",
    "samples/refs/sar_markup/parent.asm": "a9dc98d56beda41e9b6ea5812f8fa4d9fe3d8ec2723678269ba5c778e84eeed3",
    "samples/refs/sar_markup/parent.sbrd": "6f6a311d9ef7ec6948c2d30883409b39dbeb24b99c54aa4c897c0b7f73a4dd09",
    "samples/refs/sar_markup/resend_whole_map.asm": "763db7a8f14068cf76399dac1092991d27992fec76c292571dbd831f8b76b6f9",
    "samples/refs/sar_markup/resend_whole_map.sbrd": "7b5dd816582e59e36a86798ab609dcff9a0a04d16530b1ed3326e6325c8f0d44",
    # Pinned starter examples; template source sweep.
    "samples/starter/templates/dx-l-multi/dx-l-multi.ref.sbrd": "44237526b1e9aae572ecd7ea6b8c2f80db1de4ba9758074e6b86db1db811a23a",
    "samples/starter/templates/dx-l-multi/dx-l-multi.sbrd": "ea68b4691ea7f58f2f03abf0c48cf44638e92f32714ceb300aafbf0e776be382",
    "samples/starter/templates/dx-l/dx-l.ref.sbrd": "b94f62ab344401f36db24e6a9eff1128d488066c161c4dd08bfc03b341265826",
    "samples/starter/templates/dx-l/dx-l.sbrd": "55c65601fc4d011259dcb5df966566cba1d62b5c585aa906e7c9550ad9f91618",
    "samples/starter/templates/dx-p/dx-p.ref.sbrd": "06fb6dd3c53d7f1dd681d081fc3cf6862694806ab0b435a7ad6c6f90ae4cfd06",
    "samples/starter/templates/dx-p/dx-p.sbrd": "14e328805e09183753735e17bb5e1617038d2cd110b3165d2beb52f299eae25a",
    "samples/starter/templates/pota-l-multi/pota-l-multi.ref.sbrd": "6afc416215c4fe81ea7a4c6a0afce3799396f651b8cec8bebdc762d5dcfe2d82",
    "samples/starter/templates/pota-l-multi/pota-l-multi.sbrd": "f917111c50d3cc2e29a5fca58315c690974166a7980cb4add522ed84d14ec3d8",
    "samples/starter/templates/pota-l/pota-l.ref.sbrd": "15c6b99caf9fce4e5cdb8b34003918189ca229568236651740fe63c079a7ab08",
    "samples/starter/templates/pota-l/pota-l.sbrd": "77557ea28a39ab7a648fb127a7adaa6a320cab9c262f24024621a5401f6f457e",
    "samples/starter/templates/pota-p/pota-p.ref.sbrd": "568b718ffb6b45e07f5dae7d91fbe6540f98be575dbe910e6e5ceca151481fc6",
    "samples/starter/templates/pota-p/pota-p.sbrd": "c6374035e5d11baa57317bdea597d19b683740e8b4f4a67bc96032d315fcd4e6",
    "samples/starter/templates/sota-l/sota-l.ref.sbrd": "8466f0818fc8faaabe9d9c08d95a2c471fe8fc337b7dc8e1c4172e751bb3e60c",
    "samples/starter/templates/sota-l/sota-l.sbrd": "aac548f9afd575c000669fb525c42a5d9f9a4584ad8b3439f8cf217ee21cdc5e",
    "samples/starter/templates/sota-p/sota-p.ref.sbrd": "46fc9512c085054d409a807ddbd387e51ddfccca5aeab2f959565de50ac646ff",
    "samples/starter/templates/sota-p/sota-p.sbrd": "1dfd67a4e54671762cd060e11668ab7cfdd1a91721d07a0eab6dceaaaf276a91",
}


def inside(point):
    south, west, north, east = PRIVATE_SQUARE
    return south <= point[0] < north and west <= point[1] < east


def viewport_hits(top, left, bottom, right):
    south, west, north, east = PRIVATE_SQUARE
    if not (max(top, bottom) >= south and min(top, bottom) < north):
        return False
    spans = ((left, right),) if left <= right else ((left, 180), (-180, right))
    return any(hi >= west and lo < east for lo, hi in spans)


def segment_hits(a, b):
    """Clip an authored leg against the half-open cell exactly, including edges."""
    la, lo, hi_la, hi_lo = PRIVATE_SQUARE
    # (parameter bound, inclusive): a north/east-edge-only touch is outside.
    lon_a, lon_b = a[1], b[1]
    if abs(lon_b - lon_a) > 180:
        lon_b += 360 if lon_b < lon_a else -360
    for west in (lo - 360, lo, lo + 360):
        enter, leave = (Fraction(0), True), (Fraction(1), True)
        for start, end, lower, upper in ((a[0], b[0], la, hi_la),
                                         (lon_a, lon_b, west, west + hi_lo - lo)):
            if start == end:
                if not lower <= start < upper:
                    break
                continue
            t1 = Fraction(lower - start) / Fraction(end - start)
            t2 = Fraction(upper - start) / Fraction(end - start)
            if start < end:
                bounds = (t1, True), (t2, False)
            else:
                bounds = (t2, False), (t1, True)
            low, high = bounds
            enter = max(enter, low, key=lambda item: (item[0], not item[1]))
            leave = min(leave, high, key=lambda item: (item[0], item[1]))
        else:
            if enter[0] < leave[0] or enter[0] == leave[0] and enter[1] and leave[1]:
                return True
    return False


def path_hits(points, closed=False):
    if any(inside(point) for point in points):
        return True
    if any(segment_hits(a, b) for a, b in pairwise(points)):
        return True
    return bool(closed and len(points) > 1 and segment_hits(points[-1], points[0]))


def fixed_pair(lat, lon, precision=0):
    """Coordinate precision code 0–3 means 10⁻⁵–10⁻⁸ degree."""
    scale = 10 ** (5 + precision)
    return Fraction(lat, scale), Fraction(lon, scale)


def point_prec(op, base):
    return op[base][0] if len(op) > base else 0


def iter_ops(doc):
    from scribe.format import BY_NAME

    stacks = [iter(chunk.ops) for chunk in reversed(doc)]
    while stacks:
        op = next(stacks[-1], None)
        if op is None:
            stacks.pop()
            continue
        yield op
        syntax = BY_NAME.get(op[0], (None, ()))[1]
        if syntax and syntax[-1] == "ops":
            stacks.append(iter(op[-1]))


def document_hits(doc):
    """Return semantic classes only: diagnostics never echo the coordinates."""
    ops = list(iter_ops(doc))
    waypoints = {
        op[1]: fixed_pair(op[2], op[3], point_prec(op, 9))
        for op in ops if op[0] == "WPT"
    }
    found = set()
    point_ops = {"GEOMARK": 5, "MTEXT": 5, "MCOORD": 6, "MRINGS": 7, "MRAY": 8}
    for op in ops:
        kind = op[0]
        hit = False
        if kind in point_ops:
            hit = inside(fixed_pair(op[1], op[2], point_prec(op, point_ops[kind])))
        elif kind == "WPT":
            # Inspect every declaration even if a later declaration reuses its id.
            hit = inside(fixed_pair(op[2], op[3], point_prec(op, 9)))
        elif kind in {"MAPVIEW", "MLAYER"}:
            bounds = op[4:8] if kind == "MAPVIEW" else op[4] if len(op) > 4 else None
            if bounds is not None:
                first = fixed_pair(*bounds[:2])
                last = fixed_pair(*bounds[2:])
                if kind == "MAPVIEW" and op[8] == 2:
                    # Azimuthal view specifies a center and angular radius,
                    # not two corners. The conservative lat/lon envelope
                    # is sufficient for a privacy gate.
                    lat, lon = first
                    radius = abs(last[0])
                    span = min(180, radius / max(0.00001, cos(radians(min(90, abs(lat) + radius)))))
                    hit = viewport_hits(lat + radius, max(-180, lon - span),
                                        lat - radius, min(180, lon + span))
                    if not hit and lon - span < -180:
                        hit = viewport_hits(lat + radius, lon - span + 360, lat - radius, 180)
                    if not hit and lon + span > 180:
                        hit = viewport_hits(lat + radius, -180, lat - radius, lon + span - 360)
                else:
                    hit = viewport_hits(*first, *last)
        elif kind == "GEOPATH":
            hit = path_hits([fixed_pair(*p[:2]) for p in op[2][1]], closed=bool(op[1] & 1))
        elif kind == "MLINE":
            precision = point_prec(op, 7)
            hit = segment_hits(fixed_pair(*op[1:3], precision), fixed_pair(*op[3:5], precision))
        elif kind == "ROUTE":
            precision = point_prec(op, 5)
            points = [waypoints.get(it[1]) if it[0] == "w" else fixed_pair(*it[1:3], precision) for it in op[4]]
            hit = any(inside(p) for p in points if p is not None) or any(
                a is not None and b is not None and segment_hits(a, b)
                for a, b in pairwise(points + (points[:1] if op[3] else []))
            )
        elif kind in {"GTRACK", "AREA"}:
            precision = point_prec(op, 5)
            hit = any(path_hits([fixed_pair(*p[:2], precision) for p in path], closed=kind == "AREA")
                      for path in op[4])
        if hit:
            found.add(kind)
    return sorted(found)


def raster_exif_hits(suffix, data):
    """Inspect coordinate tags only, never decode the raster's pixels."""
    from PIL import Image

    if suffix == ".png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return ()
        offset = 8
        exif = Image.Exif()
        while offset + 12 <= len(data):
            size, kind = unpack_from(">I4s", data, offset)
            end = offset + 12 + size
            if end > len(data):
                raise ValueError("bad PNG metadata frame")
            if kind == b"eXIf":
                if size > 65_536:
                    raise ValueError("oversized EXIF metadata")
                exif.load(data[offset+8:end-4])
                break
            if kind == b"IEND":
                break
            offset = end
    else:
        with Image.open(BytesIO(data), formats=("JPEG",)) as img:
            exif = img.getexif()
    tags = exif.get_ifd(34853)
    if not tags or not {1, 2, 3, 4}.issubset(tags):
        return ()

    def dms(parts, ref, positive, negative):
        if isinstance(ref, bytes):
            ref = ref.decode("ascii").rstrip("\0")
        if len(parts) != 3 or ref not in (positive, negative):
            raise ValueError("bad GPS coordinate metadata")
        values = [Fraction(x.numerator, x.denominator) for x in parts]
        if values[0] < 0 or any(not 0 <= x < 60 for x in values[1:]):
            raise ValueError("bad GPS angle")
        degrees = values[0] + values[1]/60 + values[2]/3600
        return degrees if ref == positive else -degrees

    pair = dms(tags[2], tags[1], "N", "S"), dms(tags[4], tags[3], "E", "W")
    return ("EXIF GPS",) if inside(pair) else ()


def sample_coordinate_hits(rel, data):
    suffix = Path(rel).suffix.lower()
    hero_dump = rel == "samples/hero/hero.hex"
    authored = rel.startswith(COORDINATE_ROOTS)
    if suffix in EXIF_FORMATS and (authored or "/" not in rel):
        return raster_exif_hits(suffix, data)
    if not authored or (suffix not in COORDINATE_FORMATS and not hero_dump):
        return ()
    # Import only for semantic sample audits, not a textual scan of arbitrary files.
    if str(ROOT / "scribe") not in sys.path:
        sys.path.insert(0, str(ROOT / "scribe"))
    from scribe import asm, format, maps

    if hero_dump:
        data = bytes.fromhex(" ".join(line.split("  ", 1)[1] for line in data.decode("ascii").splitlines()
                                      if re.match(r"^[0-9a-fA-F]+  ", line)))
    elif suffix in {".asm", ".scribe-asm"}:
        data = asm.assemble(data.decode("utf-8"))
    elif suffix == ".gpx":
        records = maps.gpx_import(data.decode("utf-8"))
        return document_hits([format.Chunk("R", ops=records)])
    return document_hits(format.decode(data, policy="best-effort"))


def main():
    flags = set(sys.argv[1:])
    if flags - {"--list-coordinate-exemptions", "--strict-existing"}:
        sys.exit("usage: check_preview_privacy.py [--list-coordinate-exemptions] [--strict-existing]")
    list_holds = "--list-coordinate-exemptions" in flags
    strict = "--strict-existing" in flags
    listed = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    paths = [p.decode() for p in listed.split(b"\0") if p]
    hits, holds = [], []
    for rel in paths:
        lower = rel.lower()
        if rel in ALLOW:
            continue
        for needle in NEEDLES:
            if needle in lower:
                hits.append(f"{rel} (path)")
                break
        path = ROOT / rel
        if path.is_symlink():
            data = path.readlink().as_posix().encode()
        elif path.is_file():
            data = path.read_bytes()
        else:
            continue
        folded = data.lower()
        try:
            coord = sample_coordinate_hits(rel, data)
        except (ValueError, SyntaxError, KeyError, IndexError, TypeError, AttributeError, OverflowError, ZeroDivisionError, OSError) as exc:
            hits.append(f"{rel} (could not inspect authored coordinates: {type(exc).__name__})")
        else:
            if coord and COORDINATE_LEGACY.get(rel) == sha256(data).hexdigest():
                holds.append(rel)
                if strict:
                    hits.append(f"{rel} (held coordinates: {', '.join(coord)})")
            elif coord:
                hits.append(f"{rel} (coordinates: {', '.join(coord)})")
        for needle in NEEDLES:
            if needle.encode() in folded:
                hits.append(f"{rel} (contents)")
                break
    if list_holds and holds:
        print("Grandfathered sample coordinate paths:\n" + "\n".join(holds))
    if hits:
        sys.exit("personal station data is still in the tree:\n" + "\n".join(hits))
    print(f"privacy check passed ({len(paths)} tracked files; {len(holds)} exact legacy coordinate exceptions)")


if __name__ == "__main__":
    main()
