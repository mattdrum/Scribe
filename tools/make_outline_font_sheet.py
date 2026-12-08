#!/usr/bin/env python3
"""Contact sheet for the proposed outline-font ADR (not itself normative)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))

from PIL import Image, ImageDraw, ImageFont
from scribe.builder import Builder
from scribe.render import render_png

OUT = ROOT / "docs/adr/img/outline-fonts-contact-sheet.png"
SCALE = 2
# Panel canvas in card units (then scaled).
PW, PH = 520, 150


def render_card(ops_cb, w=PW, h=PH, scale=SCALE) -> Image.Image:
    b = Builder(w, h)
    b.rect(0, 0, w, h, fill=2, stroke=0)  # white paper
    ops_cb(b)
    doc = b.build()
    path = Path("/tmp/outline-sheet-panel.png")
    render_png(doc, str(path), scale=scale)
    return Image.open(path).convert("RGB")


def caption_bar(title: str, width: int, height: int = 36) -> Image.Image:
    im = Image.new("RGB", (width, height), (36, 36, 36))
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except OSError:
        font = ImageFont.load_default()
    d.text((10, 8), title, fill=(245, 245, 245), font=font)
    return im


def panel(title, cb, w=PW, h=PH):
    pic = render_card(cb, w, h)
    bar = caption_bar(title, pic.width)
    out = Image.new("RGB", (pic.width, pic.height + bar.height), (255, 255, 255))
    out.paste(bar, (0, 0))
    out.paste(pic, (0, bar.height))
    return out


def stack_row(images, gap=12, bg=(240, 240, 240)):
    h = max(im.height for im in images)
    w = sum(im.width for im in images) + gap * (len(images) + 1)
    canvas = Image.new("RGB", (w, h + 2 * gap), bg)
    x = gap
    for im in images:
        canvas.paste(im, (x, gap + (h - im.height) // 2))
        x += im.width + gap
    return canvas


def stack_col(images, gap=16, bg=(240, 240, 240)):
    w = max(im.width for im in images)
    h = sum(im.height for im in images) + gap * (len(images) + 1)
    canvas = Image.new("RGB", (w, h), bg)
    y = gap
    for im in images:
        canvas.paste(im, ((w - im.width) // 2, y))
        y += im.height + gap
    return canvas


def main():
    a = panel("1. Hershey FONT 1 futuram — the hollow 'bold' that started this",
              lambda b: b.text(24, 100, "CQ W1AW", font=1, size=48, tcolor=1, width=2))
    b = panel("2. Noto Sans Bold FONT 21 — same words, real bold, 0 extra wire bytes",
              lambda b: b.text(24, 100, "CQ W1AW", font=21, size=48, tcolor=1))
    c = panel("3. Hershey FONT 0 futural, heavy pen (the current workaround)",
              lambda b: b.text(24, 100, "CQ W1AW", font=0, size=48, tcolor=1, width=5))
    d = panel("4. Noto Sans Regular FONT 20 — proposed authoring default",
              lambda b: b.text(24, 100, "CQ W1AW", font=20, size=48, tcolor=1))

    def families(b):
        # five faces, same size, allowed sample calls
        y = 40
        for fid, label, sample in (
            (20, "Sans", "K2XYZ"),
            (24, "Serif", "K2XYZ"),
            (28, "Mono", "K2XYZ"),
            (32, "Script", "K2XYZ"),
            (36, "Condensed", "K2XYZ"),
        ):
            b.text(16, y, label, font=20, size=11, tcolor=3)
            b.text(130, y + 8, sample, font=fid, size=22, tcolor=1)
            y += 26
    e = panel("5. Five families at FONT 20 / 24 / 28 / 32 / 36  (sample K2XYZ)",
              families, PW, 200)

    def styles(b):
        # Two rows so each face has room; WA4XAB at 22 units is ~110–130 wide.
        for i, (fid, label) in enumerate(
            ((20, "Regular"), (21, "Bold"), (22, "Italic"), (23, "Bold Italic"))
        ):
            x = 24 + (i % 2) * 250
            y = 36 + (i // 2) * 58
            b.text(x, y, label, font=20, size=11, tcolor=3)
            b.text(x, y + 28, "WA4XAB", font=fid, size=22, tcolor=1)
    f = panel("6. Real Regular / Bold / Italic / Bold Italic  (sample WA4XAB)",
              styles, PW, 200)

    def path_text(bldr):
        bldr.style(font=20, size=22, tcolor=1, width=1, stroke=3)
        p = bldr.path(30, 90)
        p.move(30, 90)
        p.cubic((140, 30), (280, 150), (490, 80))
        p.text("CQ DE W1QTH", align="mid")
    g = panel("7. TEXTPATH with Noto Sans along a curve  (sample W1QTH)",
              path_text, PW, 150)

    def path_hershey(bldr):
        bldr.style(font=0, size=22, tcolor=1, width=2, stroke=3)
        p = bldr.path(30, 90)
        p.move(30, 90)
        p.cubic((140, 30), (280, 150), (490, 80))
        p.text("CQ DE W1QTH", align="mid")
    h = panel("8. The same TEXTPATH in Hershey FONT 0, for comparison",
              path_hershey, PW, 150)

    sheet = stack_col([
        stack_row([a, b]),
        stack_row([c, d]),
        stack_row([e, f]),
        stack_row([g, h]),
    ])
    # Footer
    foot = Image.new("RGB", (sheet.width, 48), (240, 240, 240))
    dr = ImageDraw.Draw(foot)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
    except OSError:
        font = ImageFont.load_default()
    dr.text((16, 14),
            "Mock renders from the Python reference renderer and the pinned subsets in scribe/fonts/outline-v1/. Not normative.",
            fill=(60, 60, 60), font=font)
    final = Image.new("RGB", (sheet.width, sheet.height + foot.height), (240, 240, 240))
    final.paste(sheet, (0, 0))
    final.paste(foot, (0, sheet.height))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    final.save(OUT, "PNG", optimize=True)
    print(f"wrote {OUT} {OUT.stat().st_size} bytes {final.size}")


CATALOGUE_OUT = Path("/tmp/outline-fonts-catalogue.png")
GROUP_ORDER = [
    ("sans", "Sans"), ("serif", "Serif"), ("mono", "Monospace"), ("condensed", "Condensed"),
    ("slab", "Slab"), ("rounded", "Rounded"), ("display", "Display"), ("script", "Script"),
    ("handwriting", "Handwriting"), ("stencil", "Stencil"), ("typewriter", "Typewriter"),
    ("retro-pixel", "Retro / pixel"), ("technical", "Technical / label"),
]
SAMPLES_BY_COL = ["W1AW", "K2XYZ", "WA4XAB", "W1QTH"]


def catalogue():
    from scribe import outline
    fams = outline.families()
    cols = 4
    cw, ch = 300, 104
    head = 34
    gap = 10
    rows_total = 0
    layout = []
    for gkey, glabel in GROUP_ORDER:
        members = [f for f in fams if f["group"] == gkey]
        if not members:
            continue
        nrows = (len(members) + cols - 1) // cols
        layout.append((glabel, members, nrows))
        rows_total += nrows
    width = gap + cols * (cw + gap)
    height = gap + sum(head + nrows * (ch + gap) + gap for _, _, nrows in layout)
    sheet = Image.new("RGB", (width, height), (240, 240, 240))
    try:
        lab = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
        labb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    except OSError:
        lab = labb = ImageFont.load_default()
    y = gap
    for glabel, members, nrows in layout:
        d = ImageDraw.Draw(sheet)
        d.text((gap + 4, y + 4), glabel, fill=(20, 20, 20), font=labb)
        y += head
        for i, f in enumerate(members):
            cx = gap + (i % cols) * (cw + gap)
            cy = y + (i // cols) * (ch + gap)
            sample = SAMPLES_BY_COL[i % cols]

            def cb(b, fid=f["regular"], sample=sample):
                b.text(14, 88, sample, font=fid, size=32, tcolor=1)
            pic = render_card(cb, cw, ch, scale=1)
            pd = ImageDraw.Draw(pic)
            pack = "core" if f["pack"] == "core" else f"{f['pack']} pack"
            pd.text((8, 4), f"{f['regular']}  {f['label']}  ·  {pack}", fill=(90, 90, 90), font=lab)
            sheet.paste(pic, (cx, cy))
        y += nrows * (ch + gap) + gap
    sheet.save(CATALOGUE_OUT, "PNG", optimize=True)
    print(f"wrote {CATALOGUE_OUT} {CATALOGUE_OUT.stat().st_size} bytes {sheet.size}")


if __name__ == "__main__":
    main()
    catalogue()
    # One sheet: comparison panels on top, the full family catalogue below.
    a = Image.open(OUT).convert("RGB")
    b = Image.open(CATALOGUE_OUT).convert("RGB")
    w = max(a.width, b.width)
    out = Image.new("RGB", (w, a.height + b.height), (240, 240, 240))
    out.paste(a, ((w - a.width) // 2, 0))
    out.paste(b, ((w - b.width) // 2, a.height))
    out.save(OUT, "PNG", optimize=True)
    print(f"wrote {OUT} {out.size}")
