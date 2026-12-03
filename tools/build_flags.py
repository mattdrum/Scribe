"""Build receiver-side SCRIBE vector symbols from the pinned country-flag-icons npm tarball."""
import argparse
import hashlib
import json
import sys
import tarfile
from pathlib import Path

import brotli
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe.svgio import compile_svg
from scribe.format import STD_PALETTE

SHA256 = "ec9f66cc5c4cae2f9a2f9cbad413445182b3ffbaf336579649f7e506ffe79a46"
EXTRAS = {"GB-ENG":"England","GB-NIR":"Northern Ireland","GB-SCT":"Scotland","GB-WLS":"Wales",
          "BQ-BO":"Bonaire","BQ-SA":"Saba","BQ-SE":"Sint Eustatius","GE-AB":"Abkhazia","GE-OS":"South Ossetia"}
NAMES = {"AC":"Ascension Island","EU":"European Union","IC":"Canary Islands","TA":"Tristan da Cunha","XK":"Kosovo"}


def create(archive, iso):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Expected country-flag-icons 1.5.21")
    names = {entry["alpha_2"]:entry.get("common_name",entry["name"]) for entry in json.loads(iso.read_text())["3166-1"]}
    results, catalog = {}, []
    with tarfile.open(archive) as src:
        members = sorted(m for m in src.getnames() if m.startswith("package/3x2/") and m.endswith(".svg"))
        codes = {Path(m).stem for m in members}
        assert names.keys() <= codes and len(codes) == 263
        for member in members:
            code = Path(member).stem
            sid = (20000 + (ord(code[0])-65)*26 + ord(code[1])-65 if len(code)==2
                   else 20700+list(EXTRAS).index(code))
            raw = src.extractfile(member).read()
            svg = etree.fromstring(raw)
            width = float(svg.get("viewBox").split()[2]) if svg.get("viewBox") else float(svg.get("width"))
            doc = compile_svg(raw, scale=768/width, detect_splines=False)
            h = doc[0]
            body = [op for c in doc if c.type == "D" for op in c.ops]
            # Normalize the artwork to a centred 48 x 32 symbol and clip the source viewBox.
            used = {op[1]-1 for op in body if op[0] in ("STROKE","FILL") and 1<=op[1]<=16}
            colors = [("COLOR",i,*STD_PALETTE[i]) for i in sorted(used)]
            results[sid] = [["SCALE",16,16],["TRANSLATE",-h.w//2,-h.h//2],["CLIPRECT",[0,0],h.w,h.h],
                            *colors,*h.ops,*body]
            name = EXTRAS.get(code) or NAMES.get(code) or names[code]
            catalog.append({"id":sid,"name":name+" flag","code":code,"folder":"Flags/"+name[0].upper()})
        (ROOT/"scribe/lib/flags-LICENSE.txt").write_bytes(src.extractfile("package/LICENSE").read().replace(b"\r\n",b"\n"))
    data = brotli.compress(json.dumps(results,separators=(",",":")).encode(),quality=11)
    pin = hashlib.sha256(data).hexdigest()[:8]
    (ROOT/"scribe/lib/flags-v1.json.br").write_bytes(data)
    for item in catalog:
        item["requires"] = [13,1,pin]
    (ROOT/"web/flags.json").write_text(json.dumps(catalog,ensure_ascii=False,indent=1)+"\n")
    print(f"{len(catalog)} vector flags, {len(data)} bundled bytes, REQLIB 13 v1 {pin}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tarball",type=Path)
    parser.add_argument("--iso",type=Path,default=Path("/usr/share/iso-codes/json/iso_3166-1.json"))
    args = parser.parse_args()
    create(args.tarball,args.iso)
