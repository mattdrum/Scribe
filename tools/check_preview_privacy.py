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
    "app/web/examples/map_aeqd/map_aeqd.sbrd": "1b29df7b0a4af1e17d741378ee88634c9bab16af785e59c2f54fa108dfde33f9",
    "app/web/examples/map_ares/map_ares.sbrd": "c9ef36805d4e1ab2174d81e66bfc927166f08bb77a5e8ee622bddb52d3eccf86",
    "app/web/examples/map_fieldday/map_fieldday.sbrd": "a9f565b092c2b484b3efdb7675c1718241a6bab1b6f474708d4a1a3021ae4009",
    "app/web/examples/map_hike/map_hike.sbrd": "d9ee23dcc567076bd31aeeb8688b5b8d85f41568869f20f59624b521b8b83a53",
    "app/web/examples/map_repeater/map_repeater.sbrd": "47f2db1da12394746156581de99f135bbc7b6fbf5e955f489c97dae00dac6c3c",
    "app/web/examples/map_rover/map_rover.sbrd": "da255641a9ce4c3337798f2d933affdba0704813066b1920b11cd2808e707fb7",
    "app/web/examples/map_sar/map_sar.sbrd": "f651912f86d86bac9073824047cf229edbdad2223cf7701aa39650613a4f5b61",
    "app/web/examples/sat_pass/sat_pass.sbrd": "6a2a30afde1f3c1e11627da1661f3893fb19a1728c22d328b62e159f90310a08",
    "app/web/examples/weather_map/weather_map.sbrd": "2d1d218967ef6c79eedf9a4497243023bf849153d55a6ec7298f39f23f5a2c64",
    "samples/gallery/map_aeqd/map_aeqd.asm": "86f0eb3cac6ab8ddbf29b72468616d99df305451685bb07a4c623c93c71e2a01",
    "samples/gallery/map_aeqd/map_aeqd.sbrd": "1b29df7b0a4af1e17d741378ee88634c9bab16af785e59c2f54fa108dfde33f9",
    "samples/gallery/map_ares/map_ares.asm": "00beeff4ed2eb4b70aff3b0c438e46bceed6a7f04e42623e55ada701ef521bff",
    "samples/gallery/map_ares/map_ares.sbrd": "c9ef36805d4e1ab2174d81e66bfc927166f08bb77a5e8ee622bddb52d3eccf86",
    "samples/gallery/map_fieldday/map_fieldday.asm": "eb0d339a0a740db2b62afa81c496919e1b7934078406cdd28093a181b7e69424",
    "samples/gallery/map_fieldday/map_fieldday.sbrd": "a9f565b092c2b484b3efdb7675c1718241a6bab1b6f474708d4a1a3021ae4009",
    "samples/gallery/map_hike/map_hike.asm": "27dc4554f7c9b9e818d8c576ea18d81e06cc013daa99653b958b37581398abd0",
    "samples/gallery/map_hike/map_hike.sbrd": "d9ee23dcc567076bd31aeeb8688b5b8d85f41568869f20f59624b521b8b83a53",
    "samples/gallery/map_repeater/map_repeater.asm": "8bd814fb4f0c95685af7d83be72c9efd3ef7fcbd4c5f3e7551b0f8b7c6f84de1",
    "samples/gallery/map_repeater/map_repeater.sbrd": "47f2db1da12394746156581de99f135bbc7b6fbf5e955f489c97dae00dac6c3c",
    "samples/gallery/map_rover/map_rover.asm": "a93f4ac0c1b33639eecd2f209cc1c7837ba449e959f439063806eaa67187685f",
    "samples/gallery/map_rover/map_rover.sbrd": "da255641a9ce4c3337798f2d933affdba0704813066b1920b11cd2808e707fb7",
    "samples/gallery/map_sar/map_sar.asm": "efe1437af02b02f8468186fe86acc53902331420f0d2bc192507aade23357064",
    "samples/gallery/map_sar/map_sar.sbrd": "f651912f86d86bac9073824047cf229edbdad2223cf7701aa39650613a4f5b61",
    "samples/gallery/pota_spot/pota_spot.asm": "84b7907c89d257b97bab4ff66cce20a4146aaa719c62e390dfa8578cf0e81a35",
    "samples/gallery/pota_spot/pota_spot.sbrd": "97a65b7e827da49ee167d7d9486e9fd306d1d34e9e55aa879347655eecdd8976",
    "samples/gallery/sat_pass/sat_pass.asm": "8c5d2f121fbee6b1339be3db121f909d8e536bd766a8c6eb7344a64cd6559a0c",
    "samples/gallery/sat_pass/sat_pass.sbrd": "6a2a30afde1f3c1e11627da1661f3893fb19a1728c22d328b62e159f90310a08",
    "samples/gallery/skywarn_report/skywarn_report.asm": "817343e96fa0e7d35f23221da01d40639dbf36bd5bfec194e8cdda4dc08f3fd8",
    "samples/gallery/skywarn_report/skywarn_report.sbrd": "ce20c596a4e55a5c635fcc055df774f50d1d7d115a49833585671176e9e3e71b",
    "samples/gallery/weather_map/weather_map.asm": "c78c9716e226af5b1b00d698097a475a8517b7179107c8c68378147694752819",
    "samples/gallery/weather_map/weather_map.sbrd": "2d1d218967ef6c79eedf9a4497243023bf849153d55a6ec7298f39f23f5a2c64",
    # Existing conformance corpus; source sweep and vector review.
    "conformance/valid/orbit.sbrd": "54b44efb6fff84b2fc62a238db5225d75084319b7773682f3e25a7a6364c7a00",
    "scribe/samples/p2/orbit.sbrd": "54b44efb6fff84b2fc62a238db5225d75084319b7773682f3e25a7a6364c7a00",
    "scribe/samples/p3/ham.sbrd": "d2230b8799d03bc33dec8d20bd7ac0975c2613b04960000e8b802265d3c3a894",
    "scribe/samples/p3/sar.gpx": "5915d87b3fc47549d74bdb720c6d2c50ddd9d35320d0962d475bf43e037154b8",
    # Existing sar reference identity/round-trip fixtures; source sweep.
    "samples/refs/sar_markup/annotation.asm": "0822bca2ee2c2575e2d9cd9deca5589dd0fa8ee53d096da1d2a925c02d76f4fe",
    "samples/refs/sar_markup/annotation.sbrd": "dde77c7aedafdf1663d35de93c35f45bfa9fc70acf424df82ac55d7b9e133aac",
    "samples/refs/sar_markup/parent.asm": "efe1437af02b02f8468186fe86acc53902331420f0d2bc192507aade23357064",
    "samples/refs/sar_markup/parent.sbrd": "f651912f86d86bac9073824047cf229edbdad2223cf7701aa39650613a4f5b61",
    "samples/refs/sar_markup/resend_whole_map.asm": "22f52c43361a553203546c33c10190ed6ddf5f38334ff9589bcf8a17b104bd2d",
    "samples/refs/sar_markup/resend_whole_map.sbrd": "966e396bca88327349cd0a64ce551f6a1e144adb106d8feb5124e1f5d90b7a90",
    # Pinned starter examples; template source sweep.
    "samples/starter/templates/dx-l-multi/dx-l-multi.ref.sbrd": "7af5ef3cafe1f22e46b50881a1c8feb9295dce1cfdcd53ce9d9b03702dee7df7",
    "samples/starter/templates/dx-l-multi/dx-l-multi.sbrd": "6c102856b16cf13bc33bc172a03b88f846cc2f938b0f986bf30652b38fd19542",
    "samples/starter/templates/dx-l/dx-l.ref.sbrd": "305076a0d5ce3741741fd1a3472ff15f47a7c209ce08b63baa77ac26697e4cc3",
    "samples/starter/templates/dx-l/dx-l.sbrd": "b1260a3bb94237c310d3a47e0829ce40149b27b2e03a3f53b7ebb4fef4a35335",
    "samples/starter/templates/dx-p/dx-p.ref.sbrd": "badbd4e8f15d7cc582e5c6a8931a5bcf4900386cb2a1977849d65fca4d0a6a5e",
    "samples/starter/templates/dx-p/dx-p.sbrd": "15af7621ccc95e245d9035f45c3528516fc21194c50c8bb8323939940e934bb1",
    "samples/starter/templates/pota-l-multi/pota-l-multi.ref.sbrd": "f79ca6d46d95737e089e67711a68abf7a0e988a99847baee586bca282a9c4cce",
    "samples/starter/templates/pota-l-multi/pota-l-multi.sbrd": "0fdb04bf1960ca5e0d84f7548cf72c7f05fded1d848c31bc555fc2e28654984a",
    "samples/starter/templates/pota-l/pota-l.ref.sbrd": "d31992f0e1fecb382b3e73f0d24b53bafe68b1189dd4174bf8f452189da922c6",
    "samples/starter/templates/pota-l/pota-l.sbrd": "078229b4b4020839e4355e0847e6ee0a3cf0811869307b2d235ffee21c533429",
    "samples/starter/templates/pota-p/pota-p.ref.sbrd": "d0cc612b439855b3c38e5d5fde7bff2aab5c0fe198369d171a4675705605ac9f",
    "samples/starter/templates/pota-p/pota-p.sbrd": "ce165cae39e9b75b776e77f0ebe4120f4329fd26476b7c8880ac9097520b74de",
    "samples/starter/templates/sota-l/sota-l.ref.sbrd": "b65f7ee0073687ee196bc5a1182423861f40a57cc32f1d398b5f76857931fab0",
    "samples/starter/templates/sota-l/sota-l.sbrd": "521d947337b4c69eb3d07b3c5c02417982feba1477e8a9c7163ee6a200f1a288",
    "samples/starter/templates/sota-p/sota-p.ref.sbrd": "23468f56b56dcda70522b72cc5f26287cc6695d1a51b9e746c95924b48ba0202",
    "samples/starter/templates/sota-p/sota-p.sbrd": "717b06044aacc8d13292e1f017d23a3a34d843bef9bc9098ddd64414582abb22",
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
