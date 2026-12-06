"""Offline review compositor. Run with the repo's scribe package, PyGObject, Pillow and NumPy."""

import json
import sys
from functools import lru_cache
from html import escape
from pathlib import Path

import gi
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from scribe import mapmarkers as pilot, themes

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[2] / "tools"))
import render_map_site as site

OUT = ROOT / "sheets"
ROWS = json.loads((ROOT / "registry.json").read_text())["glyphs"]
BY_KEY = {r["scribe_key"]: r for r in ROWS}
NODES = json.loads((ROOT / "glyph-paths.json").read_text())
PILOT = {m.name: m for m in pilot.MARKERS.values()}
FLAVORS = ("Ham-APRS", "Incident", "Tactical", "Clean")
PAPER = {"light": "#faf8ef", "dark": "#182431"}
INK = {"light": "#182431", "dark": "#faf8ef"}
# Each pair is deep on light paper, pale on dark paper. One-ink uses only paper and ink.
PAINT = {
    "waypoint": ("#39465a", "#b5c7da"),
    "poi": ("#14547f", "#96d6fa"),
    "radio": ("#386331", "#a5e290"),
    "transport": ("#0d6260", "#83dcd5"),
    "incident": ("#593c7c", "#d6bbfa"),
    "medical": ("#8a2744", "#ffa3bf"),
    "hazard": ("#795000", "#ffd66e"),
    "weather": ("#265785", "#a3d4fa"),
    "fire": ("#9c1530", "#ff818d"),
    "flag-red": ("#91303a", "#ffabb2"),
    "flag-blue": ("#214d8d", "#a4caff"),
    "aid": ("#146248", "#92e6b8"),
}
SHAPES = {
    "square": "M3 3h22v22H3Z",
    "circle": "M14 2a12 12 0 1 1 0 24a12 12 0 1 1 0-24Z",
    "house": "M2 11l12-9 12 9v14H2Z",
    "hexagon": "M8 2h12l7 12-7 12H8L1 14Z",
    "capsule": "M8 4h12q7 0 7 10t-7 10H8q-7 0-7-10T8 4Z",
    "diamond": "M14 1l13 13-13 13L1 14Z",
    "triangle": "M14 1l13 25H1Z",
    "shield": "M2 3h24v12q-2 7-12 12Q4 22 2 15Z",
    "pin": "M14 27Q2 16 3 11a11 10 0 0 1 22 0Q26 16 14 27Z",
}
# Severity 1.0 matrices, linear RGB (Machado, Oliveira & Fernandes 2009).
CVD = {
    "protanopia": [
        [0.152286, 1.052583, -0.204868],
        [0.114503, 0.786281, 0.099216],
        [-0.003882, -0.048116, 1.051998],
    ],
    "deuteranopia": [
        [0.367322, 0.860646, -0.227968],
        [0.280085, 0.672501, 0.047413],
        [-0.011820, 0.042940, 0.968881],
    ],
    "tritanopia": [
        [1.255528, -0.076749, -0.178779],
        [-0.078411, 0.930809, 0.147602],
        [0.004733, 0.691367, 0.303900],
    ],
}


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(name, size)


def path(d, **attrs):
    return (
        '<path d="' + d + '" ' + " ".join(f'{k}="{v}"' for k, v in attrs.items()) + "/>"
    )


def lettering(value, x, y, size, paint):
    return (
        f'<text x="{x}" y="{y}" text-anchor="middle" font-family="DejaVu Sans" '
        f'font-size="{size}" font-weight="bold" stroke="none" fill="{paint}">{escape(value)}</text>'
    )


def glyph(r, small, paint):
    art = r["glyph_art"]
    if art.startswith("wp:"):
        name = art[3:]
        d = PILOT[name].glyph
        if small:
            d = pilot.LEGEND_GLYPHS.get(name, d)
        return path(d, fill=paint if name == "digipeater" else "none")
    if art.startswith("text:"):
        return lettering(art[5:], 12, 19, 24 if len(art[5:]) == 1 else 16, paint)
    return "".join(
        "<"
        + tag
        + " "
        + " ".join(f'{k}="{escape(str(v), quote=True)}"' for k, v in attrs.items())
        + "/>"
        for tag, attrs in NODES[art]
    )


def raster(svg, size):
    loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
    loader.set_size(size, size)
    loader.write(svg.encode())
    loader.close()
    px = loader.get_pixbuf()
    return Image.frombytes(
        "RGBA" if px.get_has_alpha() else "RGB",
        (size, size),
        px.get_pixels(),
        "raw",
        "RGBA" if px.get_has_alpha() else "RGB",
        px.get_rowstride(),
        1,
    ).convert("RGB")


@lru_cache(maxsize=6400)
def tile(
    key,
    flavor,
    mode,
    theme,
    size,
    state="",
    heading=None,
    affiliation=None,
    width=2.3,
    halo=True,
    underlay=None,
):
    r = BY_KEY[key]
    if r["presentation"] == "alias":
        return tile(
            r["canonical_key"],
            flavor,
            mode,
            theme,
            size,
            state,
            heading,
            affiliation,
            width,
            halo,
            underlay,
        )
    paper, ink = PAPER[theme], INK[theme]
    pilot_theme = "modern" if theme == "light" else "dark"
    if (
        flavor == "Clean"
        and mode == "color"
        and key.startswith("wp.")
        and not (state or affiliation or heading is not None)
    ):
        # Same geometry, role resolver and actual renderer as the approved-look pilot.
        bg = underlay or themes.get(pilot_theme)["colors"]["paper"]
        wire = {1.7: 3, 2.3: 4, 4.0: 8}[width]
        if size == 13:
            art, _ = site.fixed_proof(
                r["legacy_use"], "Compound", pilot_theme, wire, bg
            )
        else:
            art = site.proof(r["legacy_use"], "Compound", pilot_theme, size, wire, bg)
        if underlay:
            return art
        art = art.crop(art.getbbox())
        art.thumbnail((size, size), Image.Resampling.LANCZOS)
        cell = Image.new("RGB", (size, size), bg)
        cell.paste(art, ((size - art.width) // 2, (size - art.height) // 2), art)
        return cell
    if underlay and themes.contrast(ink, underlay) > themes.contrast(paper, underlay):
        paper, ink = ink, paper
    role = PAINT[r["fill_role"]][theme == "dark"] if mode == "color" else ink
    # APRS has a colored pictogram on paper, Incident has a category tab, Tactical
    # uses a heavy perimeter and reverse-ink footer, Clean uses the completely filled face.
    if underlay and mode == "color":
        role = max(PAINT[r["fill_role"]], key=lambda c: themes.contrast(c, paper))
    shape = SHAPES[r["frame"]]
    filled = flavor == "Clean"
    face = role if filled else paper
    glyph_ink = paper if filled else role if flavor == "Ham-APRS" else ink
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28">',
        f'<rect width="28" height="28" fill="{paper}"/>',
        '<defs><clipPath id="f">' + path(shape) + "</clipPath></defs>",
    ]
    edge = {"Ham-APRS": 1.5, "Incident": 1.7, "Tactical": 2.6, "Clean": 1}[flavor]
    if halo:
        svg.append(path(shape, fill="none", stroke=ink, **{"stroke-width": edge + 2.0}))
        svg.append(
            path(shape, fill="none", stroke=paper, **{"stroke-width": edge + 1.0})
        )
    svg.append(
        path(
            shape,
            fill=face,
            stroke=ink if flavor == "Tactical" else role,
            **{"stroke-width": edge},
        )
    )
    if flavor == "Incident":
        svg.append(f'<path d="M0 0h28v6H0Z" fill="{role}" clip-path="url(#f)"/>')
    if flavor == "Tactical":
        svg.append(f'<path d="M0 22h28v6H0Z" fill="{role}" clip-path="url(#f)"/>')
    scale = 0.74 if r["frame"] in ("triangle", "diamond", "pin") else 0.84
    dy = 1.5 if r["frame"] == "triangle" else -2 if r["frame"] == "pin" else 0
    svg.append(
        f'<g transform="translate({14 - 12 * scale} {14 - 12 * scale + dy}) scale({scale})" '
        f'fill="none" stroke="{glyph_ink}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round">'
    )
    svg.append(glyph(r, size == 13, glyph_ink))
    if flavor == "Ham-APRS" and key in ("wp.digipeater", "aprs.a.23"):
        svg.append(f'<circle cx="12" cy="12" r="2.7" stroke="none" fill="{paper}"/>')
    svg.append("</g>")
    if r["detail"]:
        svg.extend(
            [
                f'<rect x="17" y="16" width="10" height="11" rx="1" fill="{face}" stroke="{glyph_ink}"/>',
                lettering(r["detail"], 22, 25.5, 10.5, glyph_ink),
            ]
        )
    overlay = {
        "planned": "M2 5h3m3 0h3",
        "active": "M2 5l3 3 6-6",
        "closed": "M3 2l6 7m0-7L3 9",
        "damaged": "M7 1L3 6h5l-3 5",
        "priority": "M6 1v5m0 2v2",
    }
    if state:
        # Frame treatment remains visible around the full interior in one ink.
        # Clear the existing class stroke before drawing an interrupted outline.
        svg.append(path(shape, fill="none", stroke=paper, **{"stroke-width": 4.4}))
        stroke = {
            "planned": "3 3",
            "active": "",
            "closed": "",
            "damaged": "7 3 1 3",
            "priority": "",
        }[state]
        svg.append(
            path(
                shape,
                fill="none",
                stroke=ink,
                **{
                    "stroke-width": 3.8 if state == "priority" else 2,
                    "stroke-dasharray": stroke or "none",
                },
            )
        )
        if state in ("active", "priority"):
            svg.append(
                path(
                    shape,
                    transform="translate(2,2) scale(.857)",
                    fill="none",
                    stroke=ink,
                    **{"stroke-width": 1.4},
                )
            )
        elif state == "closed":
            svg.append(
                path("M3 25L25 3", fill="none", stroke=ink, **{"stroke-width": 2})
            )
        svg.extend(
            [
                f'<rect x="0" y="0" width="12" height="12" fill="{paper}"/>',
                path(overlay[state], fill="none", stroke=ink, **{"stroke-width": 2.5}),
            ]
        )
    if heading is not None:
        svg.append(
            f'<g transform="rotate({heading} 14 14)"><path d="M14 .7l3 5h-6Z" fill="{ink}" stroke="{paper}" stroke-width=".7"/></g>'
        )
    if affiliation:
        # Keep the category contour inside an explicit outer affiliation frame.
        contour = {
            "cooperating": "M1 3h26v22H1Z",
            "neutral": "M1 1h26v26H1Z",
            "unidentified": "M14 1l13 13-13 13L1 14Z",
        }[affiliation]
        start = (
            next(i for i, element in enumerate(svg) if element.startswith("<defs>")) + 1
        )
        svg.insert(
            start, path(contour, fill="none", stroke=ink, **{"stroke-width": 1.7})
        )
        svg.insert(start + 1, '<g transform="translate(4,4) scale(.7143)">')
        svg.append("</g>")
    im = raster("".join(svg) + "</svg>", size * 4).resize(
        (size, size), Image.Resampling.LANCZOS
    )
    if mode == "mono":
        # Quantize by distance along the paper–ink axis for a genuine one-bit device.
        a, b = (
            np.array(Image.new("RGB", (1, 1), paper))[0, 0].astype(float),
            np.array(Image.new("RGB", (1, 1), ink))[0, 0].astype(float),
        )
        v = np.asarray(im).astype(float)
        im = Image.fromarray(
            np.where(
                (((v - a) @ (b - a)) > np.sum((b - a) ** 2) / 2)[:, :, None], b, a
            ).astype("uint8")
        )
    return im


def simulate(im, matrix):
    rgb = np.asarray(im).astype(np.float32) / 255
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    transformed = np.clip(linear @ np.array(matrix, dtype=np.float32).T, 0, 1)
    encoded = np.where(
        transformed <= 0.0031308,
        12.92 * transformed,
        1.055 * transformed ** (1 / 2.4) - 0.055,
    )
    return Image.fromarray(np.round(encoded * 255).astype("uint8"))


def contact(group, flavor, mode):
    # One column stays readable at phone width. Both themes on each labeled row.
    im = Image.new("RGB", (500, 40 + 42 * len(group)), PAPER["light"])
    d = ImageDraw.Draw(im)
    d.text((8, 10), flavor + " / " + mode, font=font(15, True), fill=INK["light"])
    for j, theme in enumerate(PAPER):
        d.text((323 + j * 84, 12), theme + " 13·26", font=font(10), fill=INK["light"])
    for i, r in enumerate(group):
        y = 40 + 42 * i
        d.line((5, y, 495, y), fill="#aab5b9")
        name = r["name"]
        if len(name) > 39:
            split = name.rfind(" ", 0, 38)
            split = split if split > 0 else 38
            lines = [name[:split], name[split:].strip()]
        else:
            lines = [name]
        d.text((8, y + 3), r["review_id"], font=font(12, True), fill=INK["light"])
        for k, line in enumerate(lines):
            d.text((48, y + 3 + k * 15), line, font=font(12), fill=INK["light"])
        for j, theme in enumerate(PAPER):
            x = 320 + j * 85
            d.rectangle((x, y + 1, x + 81, y + 40), fill=PAPER[theme])
            for size, offset in [(13, 11), (26, 43)]:
                im.paste(
                    tile(r["scribe_key"], flavor, mode, theme, size),
                    (x + offset, y + (42 - size) // 2),
                )
    return im


TWENTY = [
    "wp.hotel",
    "wp.yagi",
    "wp.digipeater",
    "wp.repeater",
    "wp.fire_truck",
    "wp.aid_station",
    "wp.hospital",
    "wp.red_cross",
    "wp.command_post",
    "wp.eoc",
    "incident.aaa",
    "incident.aad",
    "wp.parking",
    "wp.fuel",
    "wp.summit",
    "aprs.a.26",
    "ham.net-control",
    "ham.pota",
    "ham.sota",
    "ham.field-day",
]


def comparisons():
    for mode in ("color", "mono"):
        for theme, paper in PAPER.items():
            im = Image.new("RGB", (510, 605), paper)
            d = ImageDraw.Draw(im)
            for j, flavor in enumerate(FLAVORS):
                d.text((200 + j * 77, 6), flavor, font=font(12, True), fill=INK[theme])
            for i, key in enumerate(TWENTY):
                y = 26 + 29 * i
                r = BY_KEY[key]
                d.text(
                    (3, y + 6),
                    f"{r['review_id']}  {r['name']}",
                    font=font(11),
                    fill=INK[theme],
                )
                for j, flavor in enumerate(FLAVORS):
                    for size, offset in [(13, 0), (26, 22)]:
                        im.paste(
                            tile(key, flavor, mode, theme, size),
                            (203 + j * 77 + offset, y + (26 - size) // 2),
                        )
            im.save(OUT / f"comparison-{mode}-{theme}.png")
            if mode == "color":
                for label, matrix in CVD.items():
                    simulate(im, matrix).save(OUT / f"comparison-{theme}-{label}.png")


def statuses():
    im = Image.new("RGB", (500, 240), PAPER["light"])
    d = ImageDraw.Draw(im)
    for j, state in enumerate(
        ["", "planned", "active", "closed", "damaged", "priority"]
    ):
        x = j * 82
        d.text((x + 4, 6), state or "unspecified", font=font(11), fill=INK["light"])
        for i, flavor in enumerate(FLAVORS):
            y = 30 + i * 52
            for size, dx in ((13, 2), (26, 23)):
                im.paste(
                    tile("wp.repeater", flavor, "mono", "light", size, state, 90),
                    (x + dx, y),
                )
    im.save(OUT / "states.png")
    im = Image.new("RGB", (435, 144), PAPER["light"])
    d = ImageDraw.Draw(im)
    for j, a in enumerate((None, "cooperating", "neutral", "unidentified")):
        x = 108 * j
        d.text((x + 3, 3), a or "category only", font=font(11), fill=INK["light"])
        for i, theme in enumerate(PAPER):
            for size, dx in ((13, 10), (26, 42)):
                im.paste(
                    tile("wp.repeater", "Tactical", "mono", theme, size, affiliation=a),
                    (x + dx, 30 + i * 53),
                )
    im.save(OUT / "affiliations.png")


def main():
    OUT.mkdir(exist_ok=True)
    groups = [ROWS[i : i + 20] for i in range(0, len(ROWS), 20)]
    for flavor in FLAVORS:
        page = [
            f"# {flavor} marker proofs",
            "",
            "Both sizes are device pixels at 100% zoom. Each row gives the review row, then 13 and 26 px on light and dark paper. Each simulation transforms the corresponding color sheet.",
            "",
        ]
        for i, g in enumerate(groups, 1):
            stem = f"{flavor.lower()}-{i:02}"
            page.extend([f"## {g[0]['review_id']} through {g[-1]['review_id']}", ""])
            for mode in ("color", "mono"):
                im = contact(g, flavor, mode)
                if mode == "mono":
                    im = im.convert("1", dither=Image.Dither.NONE)
                else:
                    im = im.quantize(colors=128, dither=Image.Dither.NONE)
                im.save(OUT / f"{stem}-{mode}.png")
                page.extend(
                    [f"![{flavor} {mode}, group {i}](sheets/{stem}-{mode}.png)", ""]
                )
                if mode == "color":
                    page.extend(
                        ["<details><summary>Color vision simulations</summary>", ""]
                    )
                    for label, mat in CVD.items():
                        simulate(im.convert("RGB"), mat).quantize(
                            colors=256, dither=Image.Dither.NONE
                        ).save(OUT / f"{stem}-{label}.png")
                        page.extend(
                            [f"![{label}, group {i}](sheets/{stem}-{label}.png)", ""]
                        )
                    page.extend(["</details>", ""])
        (ROOT / f"{flavor}.md").write_text("\n".join(page))
    comparisons()
    statuses()


if __name__ == "__main__":
    main()
