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
    "app/web/examples/map_aeqd/map_aeqd.sbrd": "364bb69641b889702b35e38b835c6d254bb6560d2d82271e9c98f5547a8c1cac",
    "app/web/examples/map_ares/map_ares.sbrd": "ccb0bafc8e7344c8ce60c1f88461ab6780f503cf432f0c2fe910ba150e511423",
    "app/web/examples/map_fieldday/map_fieldday.sbrd": "b0b14c46202eddf68ed794e36529b2cf8d9d5abe63ef115f0a0b09809d0449bb",
    "app/web/examples/map_hike/map_hike.sbrd": "5bdcd1f7c3eeb31fe05c79ee66630012e03010858578b8f9acdf53faf537938b",
    "app/web/examples/map_repeater/map_repeater.sbrd": "72d1348f500ea51428cddde2be0a013949db0a10ea6445123fb7290a20c80e4a",
    "app/web/examples/map_rover/map_rover.sbrd": "fa57b1880aef03fb1bd7e4f4172a3f42ef7aca7d4021a9c1276a94159f38ed2f",
    "app/web/examples/map_sar/map_sar.sbrd": "61c3d809168206c3c2ce8bd9b05dd3225ac1f1bf314ecd623f6650ede463f6ec",
    "app/web/examples/sat_pass/sat_pass.sbrd": "13b9566a2faa4ce29fc9b5ca1c94d74f81f0a7dfc5a10e8a69e1ae0dd98b8f81",
    "app/web/examples/weather_map/weather_map.sbrd": "a6b02e9985dffdec07aa5cdb19c034918324c5f33bd65ac464548ba177a53cc8",
    "samples/gallery/map_aeqd/map_aeqd.asm": "a56abfe706852a50ae44334e2437d6b1f91cfb7bf63c90fdb65fb3ed65cb474a",
    "samples/gallery/map_aeqd/map_aeqd.sbrd": "364bb69641b889702b35e38b835c6d254bb6560d2d82271e9c98f5547a8c1cac",
    "samples/gallery/map_ares/map_ares.asm": "74539bb12ad6cc9661a5dbd5ea7ccad6ddb76e83f158b74cf792540c2e563f8f",
    "samples/gallery/map_ares/map_ares.sbrd": "ccb0bafc8e7344c8ce60c1f88461ab6780f503cf432f0c2fe910ba150e511423",
    "samples/gallery/map_fieldday/map_fieldday.asm": "9000a7070a0be86722101d0e52e663f39334a3a5599c9da897a6e421d1ea1a6a",
    "samples/gallery/map_fieldday/map_fieldday.sbrd": "b0b14c46202eddf68ed794e36529b2cf8d9d5abe63ef115f0a0b09809d0449bb",
    "samples/gallery/map_hike/map_hike.asm": "d41a1be4c8ac855520f3cbd89018a0debf6820bacd4dc14302b2f0cd446a9d53",
    "samples/gallery/map_hike/map_hike.sbrd": "5bdcd1f7c3eeb31fe05c79ee66630012e03010858578b8f9acdf53faf537938b",
    "samples/gallery/map_repeater/map_repeater.asm": "3df974057fdc495682d97742dd52da72ee0d1df47d5fb4ee7f69f700413508b2",
    "samples/gallery/map_repeater/map_repeater.sbrd": "72d1348f500ea51428cddde2be0a013949db0a10ea6445123fb7290a20c80e4a",
    "samples/gallery/map_rover/map_rover.asm": "1f412f0b576ee8cda923643140fb5f244c5db7c826c7faaa0456cc0586ef437d",
    "samples/gallery/map_rover/map_rover.sbrd": "fa57b1880aef03fb1bd7e4f4172a3f42ef7aca7d4021a9c1276a94159f38ed2f",
    "samples/gallery/map_sar/map_sar.asm": "6ff8ee3180c8d90d68b577934bcdecb3cb9fea7cf29696312df06e5f7dc360df",
    "samples/gallery/map_sar/map_sar.sbrd": "61c3d809168206c3c2ce8bd9b05dd3225ac1f1bf314ecd623f6650ede463f6ec",
    "samples/gallery/pota_spot/pota_spot.asm": "92030106d87789bb1c5ec558b8a88af753ea45d2300480f882b3af904fa24ca8",
    "samples/gallery/pota_spot/pota_spot.sbrd": "5a0117d4670061b42aae02026f9a794c145a0dbe8458b58facd0ba57880f5238",
    "samples/gallery/sat_pass/sat_pass.asm": "e714a8cb51714fe4ca94bc4112f18ffd6ee00d79da8e786f0cdb00b472c0acbd",
    "samples/gallery/sat_pass/sat_pass.sbrd": "13b9566a2faa4ce29fc9b5ca1c94d74f81f0a7dfc5a10e8a69e1ae0dd98b8f81",
    "samples/gallery/skywarn_report/skywarn_report.asm": "986d592712f0b5249b005b8655337f59e207c28654831e13fb3c909a8d68eefa",
    "samples/gallery/skywarn_report/skywarn_report.sbrd": "089a2c92d30f90cd5ecfd0ac2f6e189c7659202a050def7c134beceaf9656853",
    "samples/gallery/weather_map/weather_map.asm": "de49de5876130a99e522289d85effee02af8781d6f19e941559905e33340e8b1",
    "samples/gallery/weather_map/weather_map.sbrd": "a6b02e9985dffdec07aa5cdb19c034918324c5f33bd65ac464548ba177a53cc8",
    # Existing conformance corpus; source sweep and vector review.
    "conformance/valid/orbit.sbrd": "53bc6f4eca30a9104f8d49d35eefa0fc67a269f419d64472db3cfb9557b45d86",
    "scribe/samples/p2/orbit.sbrd": "53bc6f4eca30a9104f8d49d35eefa0fc67a269f419d64472db3cfb9557b45d86",
    "scribe/samples/p3/ham.sbrd": "8c9bfdb881c09d9567becb06a89a162f15f5370ffc2620c989f4fa1b4639b478",
    "scribe/samples/p3/sar.gpx": "5915d87b3fc47549d74bdb720c6d2c50ddd9d35320d0962d475bf43e037154b8",
    # Existing sar reference identity/round-trip fixtures; source sweep.
    "samples/refs/sar_markup/annotation.asm": "81f5f51dfdcaf51d5a84912129082dffcdc364a10239b67b5cc6922dff71e282",
    "samples/refs/sar_markup/annotation.sbrd": "897611ded31ddb5e60bcfdd3acd301baa6bd1d061693256e6a73f5c5ffdb2f98",
    "samples/refs/sar_markup/parent.asm": "6ff8ee3180c8d90d68b577934bcdecb3cb9fea7cf29696312df06e5f7dc360df",
    "samples/refs/sar_markup/parent.sbrd": "61c3d809168206c3c2ce8bd9b05dd3225ac1f1bf314ecd623f6650ede463f6ec",
    "samples/refs/sar_markup/resend_whole_map.asm": "bed0bbc9a60c6f82fb18f382c65c5d1ac00eaff7a589c68321083d5988c34aab",
    "samples/refs/sar_markup/resend_whole_map.sbrd": "a1862ec4d0f95f0eb1a6a36296b0a4a5ae42958645acbf03fffead4c54bf17d9",
    # Pinned starter examples; template source sweep.
    "samples/starter/templates/dx-l-multi/dx-l-multi.ref.sbrd": "46f1de1b10d540b4cf06ed8c3ff82a335d65001a784ca2a3193a1b136fec055d",
    "samples/starter/templates/dx-l-multi/dx-l-multi.sbrd": "39eafdd4d447ed8383b51a2acedf3f25b49d496c55947546483e9863acef797f",
    "samples/starter/templates/dx-l/dx-l.ref.sbrd": "5c0c194a97008a58341cfd2ae45bed5253567e1d1488657a3308d2008fb41d5e",
    "samples/starter/templates/dx-l/dx-l.sbrd": "619d4c6b2b5a5a0b33294dc9630b84222f256df533db8c6a585928fc6a4f9732",
    "samples/starter/templates/dx-p/dx-p.ref.sbrd": "17f714e0a2f3005338ba5b9780e9917e6307741c891ee8968d38c557c10534c4",
    "samples/starter/templates/dx-p/dx-p.sbrd": "045287f062e3b8878f7a87b99f4ba4f53752a405a5fd6bbb8ef60d5157ea341d",
    "samples/starter/templates/pota-l-multi/pota-l-multi.ref.sbrd": "ccfdb80eb15ff66da3571c226cdc83e6c6882c89edebdfbe989a3257732bc39c",
    "samples/starter/templates/pota-l-multi/pota-l-multi.sbrd": "540ff65d512d1a9e7dfb2845414fddbcc7cd2280908bdafb2154bb3a591fb867",
    "samples/starter/templates/pota-l/pota-l.ref.sbrd": "3bc55b6294ab765aea1c4d5fc3817f61857ee715bb57ff270c2f95a97b8268e1",
    "samples/starter/templates/pota-l/pota-l.sbrd": "8d8840bdca406083d2b5b40e3189222ddeb4399e0c371fd1951023903474d7bc",
    "samples/starter/templates/pota-p/pota-p.ref.sbrd": "da055416ffd0be0e53a50a02759586c11ccdea51e565e70c76210cd50b9e1e1a",
    "samples/starter/templates/pota-p/pota-p.sbrd": "e20d266a4af8b0ce263afaa35ca5d9fe24abb1c3bca39d548aaa33167a0f1d4e",
    "samples/starter/templates/sota-l/sota-l.ref.sbrd": "680f064309b727d049873f0e1cfc8c4fe802c04b94c49822b62ed0a9b39a2cfc",
    "samples/starter/templates/sota-l/sota-l.sbrd": "04066a32e837000a1de51f5e0454e85e7516fa043f6580b979e8eb25fcbc253f",
    "samples/starter/templates/sota-p/sota-p.ref.sbrd": "1793e1cd2782ded7c926ba62d866ea8102abe4367974d0aa86f2303f482b21fb",
    "samples/starter/templates/sota-p/sota-p.sbrd": "bd992f5ee369882f8d6c40d97776fb376f5264d950155d19fd6ec0332e7a0fc7",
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
