"""Regenerate web/library.json using the reference libraries and the Simple Icons 14.15.0 npm archive."""
import io
import json
from pathlib import Path
import sys
import tarfile

import cairosvg
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe.mapsyms import SYMS, SYM_BASE
from scribe.schematic.schem import Schematic, encode
from scribe.schematic.symlib import REG


def component(info, value=None):
    drawing = Schematic(step=8, hide_ref=True)
    drawing.add(info.name, 0, 0, value=value)
    return {"name": value or info.name.replace("_", " "), "folder": "Schematic parts/" + info.cat.title(),
            "hex": encode(drawing).hex(), "box": info.build().bbox()}


def logo(archive, slug, name, category):
    svg = archive.extractfile("package/icons/" + slug + ".svg").read()
    png = cairosvg.svg2png(bytestring=svg, output_width=96, output_height=96)
    image = Image.open(io.BytesIO(png)).convert("RGBA")
    out = io.BytesIO()
    image.quantize(colors=16).save(out, "PNG", optimize=True)
    return {"name": name, "folder": "Logos/" + category, "png": out.getvalue().hex()}


def main():
    catalog = [component(info) for info in REG]
    by_name = {info.name: info for info in REG}
    parts = {"npn": ["2N3904", "2N2222A", "BC547"], "pnp": ["2N3906"], "diode": ["1N4148", "1N4007"],
             "opamp": ["LM358", "LM741"], "nmos": ["2N7000", "IRF510"], "schottky": ["1N5819"]}
    for kind, values in parts.items():
        for value in values:
            catalog.append(component(by_name[kind], value))
    for i, (name, _, desc, _) in enumerate(SYMS):
        catalog.append({"name": name.replace("_", " "), "description": desc, "folder": "Map markers/" +
                        ("Shapes" if i < 9 else "Places and activities"), "id": SYM_BASE + i})
    with tarfile.open(sys.argv[1], "r:gz") as archive:
        for slug, name, category in [
            ("github", "GitHub", "Contact"), ("mastodon", "Mastodon", "Contact"), ("youtube", "YouTube", "Contact"),
            ("arduino", "Arduino", "Electronics"), ("kicad", "KiCad", "Electronics"),
            ("raspberrypi", "Raspberry Pi", "Electronics"), ("linux", "Linux", "Computing"), ("bluetooth", "Bluetooth", "Connectivity"),
            ("mqtt", "MQTT", "Connectivity"), ("ieee", "IEEE", "Engineering"),
            ("openstreetmap", "OpenStreetMap", "Mapping"), ("creativecommons", "Creative Commons", "Publishing"),
            ("signal", "Signal", "Contact")]:
            catalog.append(logo(archive, slug, name, category))
    (ROOT / "web/library.json").write_text(json.dumps(catalog, indent=1) + "\n")


if __name__ == "__main__":
    main()
