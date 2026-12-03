"""Build library 15 from FlagCDN's public-domain us-xx.svg files in the given directory.

Include the Wikimedia Commons File:Flag_of_Oregon_(reverse).svg as us-or-reverse.svg.
Build-only dependencies include picosvg==0.22.3 and skia-pathops==0.9.2.
"""
import argparse
import hashlib
import json
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import brotli
from lxml import etree
from picosvg.svg import SVG

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe.format import STD_PALETTE
from scribe.svgio import compile_svg

# Stable ID order for the obverse of each state flag.
CODES = """AK AL AR AZ CA CO CT DE FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT
NC ND NE NH NJ NM NV NY OH OK OR PA RI SC SD TN TX UT VA VT WA WI WV WY""".split()
SOURCE_SHA = "22bc71bbea79f3f8fa82bd026b4c42acc1608129672d00e240225c50ec009a61"


def compile_flag(path):
    raw = path.read_bytes()
    # Canonicalize the length units used in these SVGs to CSS pixels before outlining strokes.
    raw = re.sub(rb'([-+]?[\d.]+)(px|pt)\b',
                 lambda m: str(float(m[1]) * (4 / 3 if m[2] == b"pt" else 1)).encode(), raw)
    root = etree.fromstring(raw)
    # Indiana contains an invalid opacity declaration. SVG uses the inherited value.
    for el in root.xpath('//*[@opacity="NaN"]'):
        del el.attrib["opacity"]
    for el in root.xpath('//*[@stroke="null"]'):
        del el.attrib["stroke"]
    for sheet in root.xpath('//*[local-name()="style"]'):
        rules = re.findall(r'\.([\w-]+)\s*\{([^}]+)\}', sheet.text)
        for el in root.xpath('//*[@class]'):
            classes = el.get("class").split()
            el.set("style", ";".join([body for key, body in rules if key in classes] + [el.get("style", "")]))
        sheet.getparent().remove(sheet)
    if root.get("viewBox") is None:
        root.set("viewBox", f'0 0 {root.get("width")} {root.get("height")}')
    _, _, width, height = map(float, root.get("viewBox").split())
    # Resolve <use>, clip paths and transformed strokes into vector paths before quantizing.
    svg = etree.tostring(root)
    # Idaho already consists solely of SCRIBE-supported paths, circles and groups.
    # Retain its original strokes, including the thin lettering on the seal.
    if path.stem != "us-id":
        svg = SVG.fromstring(svg).topicosvg().tostring()
    doc = compile_svg(svg, scale=min(768 / width, 512 / height), detect_splines=False)
    header = doc[0]
    body = [op for chunk in doc if chunk.type == "D" for op in chunk.ops]
    standard = sorted({op[1] - 1 for op in body if op[0] in ("FILL", "STROKE") and 1 <= op[1] <= 16})
    ops = [("SCALE", 16, 16), ("TRANSLATE", -(header.w // 2), -(header.h // 2)),
           ("CLIPRECT", [0, 0], header.w, header.h),
           *(("COLOR", i, *STD_PALETTE[i]) for i in standard), *header.ops, *body]
    return brotli.compress(json.dumps(ops, separators=(",", ":")).encode(), quality=9)


def build(directory, subdivisions):
    paths = [directory / f"us-{code.lower()}.svg" for code in CODES]
    if hashlib.sha256(b"".join(p.read_bytes() for p in paths)).hexdigest() != SOURCE_SHA:
        raise ValueError("Source SVG checksum differs from the pinned FlagCDN collection")
    names = {row["code"]: row["name"] for row in json.loads(subdivisions.read_text())["3166-2"]}
    reverse = directory / "us-or-reverse.svg"
    if hashlib.sha256(reverse.read_bytes()).hexdigest() != "bce082f531f11b468b6ac7e0ed7102ff73ed5702473cbcf4603a7f1fb3c55688":
        raise ValueError("Source SVG checksum differs from the pinned Oregon reverse")
    paths.append(reverse)
    with ProcessPoolExecutor(4) as pool:
        blocks = list(pool.map(compile_flag, paths))
    # Independent Brotli streams let small receivers inflate just the selected state.
    offsets = [4 * (len(blocks) + 1)]
    for block in blocks:
        offsets.append(offsets[-1] + len(block))
    data = struct.pack(f"<{len(offsets)}I", *offsets) + b"".join(blocks)
    pin = hashlib.sha256(data).hexdigest()[:8]
    (ROOT / "scribe/lib/us-state-flags-v1.pack").write_bytes(data)
    entries = [{"id": 20710+i, "name": names["US-"+code]+" state flag", "code": "US-"+code,
                "folder": "Flags/United States/State flags", "requires": [15, 1, pin]}
               for i, code in enumerate(CODES)]
    entries.append({"id": 20760, "code": "US-OR-reverse", "name": "Oregon state flag (reverse)",
                    "folder": "Flags/United States/State flags", "requires": [15, 1, pin]})
    (ROOT / "web/state-flags.json").write_text(json.dumps(entries, indent=1) + "\n")
    print(f"{len(entries)} state flags, {len(data)} receiver bytes, REQLIB 15 v1 {pin}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--subdivisions", type=Path, default=Path("/usr/share/iso-codes/json/iso_3166-2.json"))
    args = parser.parse_args()
    build(args.directory, args.subdivisions)
