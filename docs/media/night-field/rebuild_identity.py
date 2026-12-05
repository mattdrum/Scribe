#!/usr/bin/env python3
"""Build Night Field icons, startup artwork and review sheet from the SVG sources.

From the repo root: PYTHONPATH=scribe python docs/media/night-field/rebuild_identity.py
Requires SCRIBE's Python rendering dependencies plus CairoSVG and Pillow.
The comparison reads the original exports from the pack's recorded Git baseline.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
from pathlib import Path
import re
import subprocess
import sys
from xml.etree import ElementTree as ET

try:
    import cairo
except ImportError:
    import cairocffi as cairo
    sys.modules["cairo"] = cairo

import cairosvg
from PIL import Image, ImageChops, ImageDraw, ImageFont

from scribe.asm import assemble, disassemble
from scribe.format import decode, encode
from scribe.render import render_png
from scribe.svgio import compile_svg, to_svg

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
BEFORE = "79c83d6a1b92f841a87c3afa11e39a86718ee803"
TILE = "#19262B"
SIZES = (16, 24, 32, 48, 192, 512)
SMALL = (16, 24, 32)
ADAPTIVE_CANVAS = 432  # x4 of the 108 dp source
RESAMPLE = Image.Resampling.LANCZOS


def prior(rel):
    path = ROOT.relative_to(REPO) / rel
    return subprocess.check_output(["git", "show", f"{BEFORE}:{path.as_posix()}"], cwd=REPO)


def svg(body, side=128):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {side} {side}">'
            f'{body}</svg>\n')


def raw_body(source):
    return source.split(">", 1)[1].rsplit("</svg>", 1)[0]


def svg_pixels(source, size):
    result = cairosvg.svg2png(bytestring=source.encode(), output_width=size, output_height=size)
    with Image.open(io.BytesIO(result)) as image:
        return image.convert("RGBA")


def build_native(directory, name=None, design="design.svg", dimensions=None):
    name = name or directory.name
    source = (directory / design).read_text()
    raw = encode(compile_svg(source, detect_splines=False))
    assembly = disassemble(raw)
    assert assemble(assembly) == raw, name
    doc = decode(raw, policy="reject")
    assert not any(op[0] == "IMAGE" for chunk in doc for op in chunk.ops), name
    base = directory / name
    base.with_suffix(".sbrd").write_bytes(raw)
    base.with_suffix(".scribe-asm").write_text(assembly)
    base.with_suffix(".svg").write_text(to_svg(doc, hershey_paths=True))
    if dimensions:
        native_pixels(doc, base.with_suffix(".png"), dimensions)
    return doc


def native_pixels(doc, path, size):
    info = {}
    render_png(doc, str(path), size=size, info=info)
    assert not any(info[k] for k in ("incomplete", "warnings", "notices")), (path, info)
    with Image.open(path) as image:
        assert image.size == size, path


def platform_body(body, *, mono=False):
    # Both monochrome outlines and color foregrounds are real transparent vectors.
    if mono:
        body = re.sub(r"#[0-9A-Fa-f]{6}", "#FFFFFF", body)
    return f'<g transform="translate(54,54) scale(.50) translate(-64,-66)">{body}</g>'


def safe_extent(image):
    mask = image.getchannel("A")
    x0, y0, x1, y1 = mask.getbbox()
    c = image.width / 2
    a = mask.load()
    return max(math.hypot(x+.5-c, y+.5-c)
               for y in range(y0, y1) for x in range(x0, x1) if a[x,y])


def masked(foreground, shape, *, themed=False):
    # Simulate a launcher crop of the middle 72 dp, not a device screenshot.
    margin = (108 - 72) * 2
    size = ADAPTIVE_CANVAS - 2 * margin
    fg = foreground.crop((margin, margin, margin+size, margin+size))
    bg = Image.new("RGBA", fg.size, "#D5E3ED" if themed else TILE)
    if themed:
        bg.paste("#253F56", (0, 0, size, size), fg.getchannel("A"))
    else:
        bg.alpha_composite(fg)
    window = Image.new("L", fg.size)
    draw = ImageDraw.Draw(window)
    if shape == "circle":
        draw.ellipse((0, 0, size-1, size-1), fill=255)
    elif shape == "rounded":
        draw.rounded_rectangle((0, 0, size-1, size-1), radius=size//5, fill=255)
    elif shape == "squircle":
        c = (size-1)/2
        pts = [(round(c+c*math.copysign(abs(math.cos(t/100))**.5, math.cos(t/100))),
                round(c+c*math.copysign(abs(math.sin(t/100))**.5, math.sin(t/100))))
               for t in range(629)]
        draw.polygon(pts, fill=255)
    else:
        raise ValueError(shape)
    assert ImageChops.subtract(fg.getchannel("A"), window).getbbox() is None, shape
    bg.putalpha(window)
    return bg


def exports(kind):
    directory = ROOT / f"identity/{kind}-icon"
    mark = ROOT / f"identity/{kind}-mark"
    build_native(mark, dimensions=(128, 128))
    full = build_native(directory, dimensions=(256, 256))
    hint = build_native(directory, "icon-small", "design-small.svg")
    frames = {}
    for size in SIZES:
        dest = directory / f"icon-{size}.png"
        native_pixels(hint if size in SMALL else full, dest, (size, size))
        with Image.open(dest) as image:
            frames[size] = image.convert("RGBA")
    native_pixels(full, directory / "icon-128.png", (128, 128))
    with Image.open(directory / "icon-128.png") as image:
        frames[128] = image.convert("RGBA")
    ico = directory / "favicon.ico"
    frames[192].save(ico, sizes=[(s,s) for s in frames if s <= 192],
                     append_images=[im for s, im in frames.items() if s < 192])
    with Image.open(ico) as image:
        assert image.ico.sizes() == {(s,s) for s in frames if s <= 192}
        for s in SMALL:
            assert image.ico.getimage((s,s)).convert("RGBA").tobytes() == frames[s].tobytes()

    source = raw_body((mark / "design.svg").read_text())
    compact = raw_body((directory / "design-small.svg").read_text())
    compact = re.sub(r"^<rect[^>]*/>", "", compact, count=1)
    platform = {}
    for layer, body, mono in (("android-foreground", source, False),
                              ("android-monochrome", compact, True)):
        vector = svg(platform_body(body, mono=mono), 108)
        (directory / f"{layer}.svg").write_text(vector)
        raster = svg_pixels(vector, ADAPTIVE_CANVAS)
        extent = safe_extent(raster)/4
        assert extent <= 33, (layer, extent)
        if mono:
            assert all(rgb[:3] == (255, 255, 255) for rgb in raster.getdata() if rgb[3])
        raster.save(directory / f"{layer}.png")
        platform[layer] = raster
        print(f"{kind}: {layer} radius {extent:.2f}/33 dp")
    round_icon = masked(platform["android-foreground"], "circle").resize((192, 192), RESAMPLE)
    round_icon.save(directory / "android-round-192.png")
    ios = directory / "ios-1024.png"
    native_pixels(full, ios, (1024, 1024))
    with Image.open(ios) as image:
        assert image.mode == "RGB", (kind, image.mode)
    return frames, platform


def contact_sheet(results):
    out = Image.new("RGB", (2240, 2460), "#10191F")
    draw = ImageDraw.Draw(out)
    label = ImageFont.load_default(22)
    note = ImageFont.load_default(17)
    title = ImageFont.load_default(39)
    color, quiet = "#EFF5F1", "#AFC1C2"
    draw.text((38,32), "NIGHT FIELD  /  ICON REVISION r1", fill=color, font=title)
    draw.text((40,92), "Before and after · reference-size exports at left · platform mask simulations at right",
              fill=quiet, font=label)
    for label_txt, x in zip(SIZES, (43,96,156,229,335,578)):
        draw.text((x,142), f"{label_txt} px", fill=quiet, font=note)
    draw.text((1165,142), "Android adaptive · transparent source and themed mask", fill=quiet, font=label)
    for kind, base in (("scribe",194),("quill",1314)):
        after, layers = results[kind]
        prior_mark = raw_body(prior(f"identity/{kind}-mark/design.svg").decode())
        before_layer = svg_pixels(svg(platform_body(prior_mark),108), ADAPTIVE_CANVAS)
        for revised, y in ((False,base),(True,base+553)):
            draw.text((39,y), f"{kind.upper()}   /   {'AFTER' if revised else 'BEFORE'}", fill=color, font=label)
            for s, x in zip(SIZES, (50,105,165,233,335,578)):
                if revised:
                    im = after[s]
                elif s == 32:
                    old = prior(f"identity/{kind}-icon/{kind}-icon.sbrd")
                    mem = io.BytesIO()
                    render_png(decode(old, policy="reject"), size=(32,32)).write_to_png(mem)
                    im = Image.open(mem).convert("RGBA")
                else:
                    im = Image.open(io.BytesIO(prior(f"identity/{kind}-icon/icon-{s}.png"))).convert("RGBA")
                out.paste(im, (x,y+40), im)
            fg = layers["android-foreground"] if revised else before_layer
            mono = layers["android-monochrome"] if revised else before_layer
            for x, form in zip((1165, 1340, 1515, 1690, 1865, 2040), ("safe", "circle","rounded","squircle","themed","ios")):
                if form == "safe":
                    im = fg.resize((140,140),RESAMPLE)
                    draw.rectangle((x,y+40,x+139,y+179), outline="#344850", fill="#19262B")
                    out.paste(im,(x,y+40),im)
                    draw.ellipse((x+27,y+67,x+113,y+153),outline="#7E9398",width=1)
                elif form == "ios":
                    tile = after[512] if revised else Image.open(
                        io.BytesIO(prior(f"identity/{kind}-icon/icon-512.png")))
                    im = tile.resize((140,140), RESAMPLE).convert("RGBA")
                    window = Image.new("L", im.size)
                    ImageDraw.Draw(window).rounded_rectangle((0,0,139,139), radius=32, fill=255)
                    im.putalpha(window)
                    out.paste(im,(x,y+40),im)
                else:
                    im = masked(mono if form == "themed" else fg, "circle" if form == "themed" else form,
                                themed=form=="themed").resize((140,140), RESAMPLE)
                    out.paste(im,(x,y+40),im)
                labels = {"safe":"66/108 safe zone","circle":"Round","rounded":"Rounded square",
                          "squircle":"Squircle","themed":"Android 13 tint","ios":"iOS crop"}
                draw.text((x,y+190),labels[form],fill=quiet,font=note)
        if kind == "scribe":
            draw.line((39,1300,2190,1300),fill="#304148",width=1)
    draw.text((39,2430), "The earlier set has no dedicated adaptive or monochrome layer; its crop and tint are simulated.",
              fill=quiet, font=note)
    out.save(ROOT/"identity/icon-contact-sheet.png", optimize=True)


def main():
    results = {kind: exports(kind) for kind in ("scribe", "quill")}
    for path in sorted((ROOT/"splash").iterdir()):
        size = (460,880) if path.name.endswith("phone") else (1120,660)
        design = ET.parse(path / "design.svg").getroot()
        lines = design.findall(".//{http://www.w3.org/2000/svg}text")
        assert len(lines) == 1 and lines[0].text, path
        build_native(path, dimensions=size)
    build_native(ROOT/"identity/scribe-quill-lockup", dimensions=(1080,500))
    contact_sheet(results)
    formats = {".sbrd", ".scribe-asm", ".svg", ".png", ".jpg", ".ico"}
    files = sorted(p for p in ROOT.rglob("*") if p.is_file() and p.suffix in formats)
    manifest = []
    for p in files:
        payload = p.read_bytes()
        manifest.append({"file": str(p.relative_to(ROOT)), "bytes": len(payload),
                         "sha256": hashlib.sha256(payload).hexdigest()})
    (ROOT/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")


if __name__ == "__main__":
    main()
