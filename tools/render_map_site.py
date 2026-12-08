"""Rebuild the map, site and electrical review from encoded V1 artwork."""

import csv
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scribe import fieldicons, format as F, mapmarkers as mm, render, siteicons, themes
from scribe.builder import Builder
from scribe.schematic import schem, schem_op, siteparts
from scribe.svgio import optimize_path, parse_path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/review/map-site"
SIZES = (13, 26, 44)
WEIGHTS = (("Thin", 3), ("Spec", 4), ("Heavy", 8))
THEMES = ("modern", "dark")
SIDE = 64
D = 4
BOOK = "https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf"
ANT = "https://www.arrl.org/arrl-antenna-book"
IEC = "https://webstore.iec.ch/en/publication/2723"
NAPSG = "https://www.napsgfoundation.org/wp-content/uploads/2015/10/IncidentSymbol_Guideline_20160830_v2.0_PDF.pdf"
REF = {
    "12ax7": ("12AX7 twin-triode data sheet", "https://www.r-type.org/pdfs/12ax7.pdf"),
    "6dj8": (
        "ECC88 / 6DJ8 internal connections",
        "https://www.r-type.org/pdfs/ecc88.pdf",
    ),
    "0d3": ("0D3 regulator data sheet", "https://www.r-type.org/pdfs/0d3.pdf"),
    "6e5": ("6E5 indicator data sheet", "https://www.r-type.org/pdfs/6e5.pdf"),
    "el84": (
        "EL84 internal electrode connections",
        "https://www.r-type.org/pdfs/el84.pdf",
    ),
    "3500z": (
        "3-500Z envelope and base drawing",
        "https://frank.pocnet.net/sheets/088/3/3-500Z.pdf",
    ),
    "rf": ("ARRL Handbook, RF design and test equipment", BOOK),
    "cavity": (
        "Pass/reject cavity arrangements and coupling loops",
        "https://www.repeater-builder.com/antenna/pdf/emr-antenna-duplexer-manual.pdf",
    ),
    "bands": ("ARRL Antenna Book, transmission lines and matching networks", ANT),
    "surge": ("IEC 60617, protective devices", IEC),
    "relay": ("IEC 60617, switching devices", IEC),
    "rack": (
        "IEC 60297-3-100, 482.6 mm mounting dimensions",
        "https://webstore.iec.ch/en/publication/1283",
    ),
    "enclosure": (
        "NEMA 250, outdoor enclosure construction",
        "https://www.nema.org/docs/default-source/standards-document-library/nema-250-2014-contents-and-scope.pdf",
    ),
    "repeater": ("ARRL Handbook, repeaters and station control", BOOK),
    "distribution": ("ARRL Handbook, receivers and RF power amplifiers", BOOK),
    "voip": (
        "Link-node hardware and the simplex / repeater interface",
        "https://www.echolink.org/interfaces.htm",
    ),
    "power": ("ARRL Handbook, power supplies and station power", BOOK),
    "solar": ("ARRL Handbook, power sources and storage", BOOK),
    "network": ("ARRL Handbook, digital communications and networking", BOOK),
    "sbc": (
        "Single-board computer mechanical and connector drawings",
        "https://www.raspberrypi.com/documentation/computers/raspberry-pi.html",
    ),
    "packet": ("ARRL Handbook, packet radio", BOOK),
    "audio": ("ARRL Handbook, station audio and interfacing", BOOK),
    "time": (
        "GPS timing and frequency reference",
        "https://www.gps.gov/applications/timing/",
    ),
    "mesh": ("Amateur mesh node hardware and links", "https://docs.arednmesh.org/"),
    "site": ("ARRL Antenna Book, building antenna systems and towers", ANT),
    "ground": (
        "Grounding and Bonding for the Radio Amateur",
        "https://www.arrl.org/grounding-and-bonding-for-the-amateur",
    ),
}


def ref(key):
    label, url = REF[key]
    return f"[{label}]({url})"


def csvfile(name, header, rows):
    with (OUT / name).open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def docbytes(b):
    return F.encode(b.build())


class Overlay(render.CairoBackend):
    def begin(self, w, h, transparent=False):
        return super().begin(w, h, True)


def pixels(b):
    be = Overlay(size=(SIDE, SIDE))
    it = render.Interpreter(be)
    it.run(F.decode(docbytes(b)))
    if it.incomplete or it.warnings or it.notices:
        raise ValueError((it.incomplete, it.warnings, it.notices))
    buf = BytesIO()
    be.surface.write_to_png(buf)
    buf.seek(0)
    image = Image.open(buf).convert("RGBA")
    bounds = image.getchannel("A").getbbox()
    if not bounds or min(bounds[:2]) < 1 or max(bounds[2:]) >= SIDE:
        raise ValueError(f"empty or clipped proof: {bounds}")
    return image


def canvas(wire):
    b = Builder(SIDE * D, SIDE * D)
    b.cur.add("WIDTH", wire)
    b.cur.add("CAPJOIN", 5)
    return b


def layer(b, sid, x, y, size):
    with b.group(translate=(x, y), scale=size / 32):
        b.use(sid, 0, 0)


@lru_cache(maxsize=4096)
def proof(sid, stage, theme, size, wire, underlay, boxed=False):
    m = mm.MARKERS[sid]
    b = canvas(wire)
    cs = themes.get(theme)["colors"]
    b.style(stroke=cs["ink"], fill=None, tcolor=cs["ink"])
    x = (SIDE // 2) * D + 2
    y = (
        (SIDE // 2) * D + 2
        if m.anchor == "centre"
        else round((SIDE + 1.2 * size) / 2) * D
    )
    if stage == "Issued" or (stage == "C2" and sid not in fieldicons.ALIASES):
        layer(b, sid, x, y, size * D)
    elif stage == "C2":

        def expand(v):
            if isinstance(v, (tuple, list)):
                return type(v)(expand(i) for i in v)
            return v * D

        body = fieldicons.geometry(fieldicons.ALIASES[sid], "stylized", size)
        b.symbol(0).cur.ops.extend(
            (op[0], *(expand(v) for v in op[1:])) if op[0] != "P_END" else op
            for op in body
        )
        b.use(0, x, y)
        b.cur.ops.insert(
            -1, ("STROKE", b.color(fieldicons.paint_for(sid, themes.get(theme))))
        )
    else:
        mm.place(
            b, sid, x, y, size * D, theme, underlay=underlay, boxed=boxed,
            compact=size <= 13,
        )
    return pixels(b)


def bases():
    # One geographic crop for all four cartographic treatments; no fabricated contours.
    with np.load(ROOT / "scribe/layers/dem/srtm1_crop.npz") as dem:
        z = dem["z"][156:412, 256:512].astype(float)
    dy, dx = np.gradient(z)
    relief = np.clip((0.65 * dx + 0.75 * dy) / 15, -1, 1)

    def blend(a, b, v):
        return np.asarray(a) + (np.asarray(b) - a) * v[:, :, None]

    datasets = {}
    for name, low, high, step in [
        ("Topo", (246, 241, 217), (123, 149, 112), 20),
        ("Light", (248, 248, 240), (222, 230, 214), 100),
        ("Dark", (26, 34, 43), (49, 68, 72), 100),
        ("Terrain", (204, 181, 126), (52, 95, 65), 0),
    ]:
        raw = blend(low, high, np.clip((z - z.min()) / max(1, np.ptp(z)), 0, 1))
        if name in ("Terrain", "Topo"):
            raw += relief[:, :, None] * (68 if name == "Terrain" else 12)
        if step:
            levels = np.floor(z / step)
            edge = (levels != np.roll(levels, 1, 0)) | (levels != np.roll(levels, 1, 1))
            edge[[0, -1], :] = False
            edge[:, [0, -1]] = False
            raw[edge] += 22 if name == "Dark" else -34 if name == "Topo" else -12
        datasets[name] = Image.fromarray(np.clip(raw, 0, 255).astype("uint8")).resize(
            (SIDE * 2, SIDE * 2), Image.Resampling.LANCZOS
        )
    return datasets


@lru_cache(maxsize=8)
def font(size, bold=False):
    return ImageFont.truetype("DejaVuSans" + ("-Bold" if bold else "") + ".ttf", size)


def txt(draw, x, y, t, size=13, fill="#172d3c", bold=False):
    draw.text((x, y), str(t), font=font(size, bold), fill=fill)


def band(d, w, y, title):
    d.rectangle((0, y, w, y + 24), fill="#263f50")
    txt(d, 5, y + 3, title, 14, "#f2f6f4", True)


def luminance(im):
    s = np.asarray(im, dtype=float) / 255
    return np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4) @ np.array(
        [0.2126, 0.7152, 0.0722]
    )


def contrast_counts(im, bg):
    la, lb = luminance(im), luminance(bg)
    ratio = (np.maximum(la, lb) + 0.05) / (np.minimum(la, lb) + 0.05)
    return float(ratio.max()), int((ratio >= 3).sum())


def marker_cost(sid, size):
    b = Builder(64, 64)
    start = len(F.encode(b.build()))
    mm.place(b, sid, 0, 0, size)
    first = len(F.encode(b.build())) - start
    mm.place(b, sid, 0, 0, size)
    repeat = len(F.encode(b.build())) - start - first
    issued = Builder(64, 64)
    issued.use(sid, 0, 0)
    return len(F.encode(issued.build())) - start, first, repeat


def marker_sheets():
    maps = bases()
    pages = [
        "# Map marker comparisons",
        "Each sheet follows one permanent waypoint in three columns. **Issued** is the registered V1 marker, **C2** is the drawing in #97 (or issued art where #97 kept it), and **Compound** is this candidate. Each column shows 13, 26 and 44 px at native scale. One map unit is one output pixel. Thin is 3/8 grid, Spec is 1/2, Heavy is 1. The thin row at 13 px is a stress test below the floor.",
        "The four backgrounds use one real elevation crop. The topographic treatment has 20 m contours. The light and dark base maps use 100 m contours. The busy terrain treatment combines elevation tint and hillshade. The markers are fictional placements. [NASA/NGA SRTM crop](../../../scribe/layers/dem/README.md) · [Raw visibility measurements](visibility.csv) · [Byte deltas](costs.csv) · [Review index](README.md)",
    ]
    rows = []
    costs = []
    checks = {}
    for sid, m in mm.MARKERS.items():
        cw = SIDE * 3
        left = 51
        w = left + cw * 3
        im = Image.new("RGB", (w, 62 + 8 * (25 + 3 * SIDE)), "#e9eff1")
        d = ImageDraw.Draw(im)
        band(d, w, 0, f"USE {sid}   {m.name.replace('_', ' ')}   ·   {m.anchor} anchor")
        for j, stage in enumerate(("Issued", "C2", "Compound")):
            txt(d, left + j * cw + 2, 30, stage, 13, bold=True)
            txt(d, left + j * cw + 2, 46, "13         26         44", 11)
        y = 62
        for t in THEMES:
            for terrain, bg0 in maps.items():
                px = (sid * 13) % 52 + 6
                py = (sid * 17) % 52 + 6
                bg = bg0.crop((px, py, px + SIDE, py + SIDE))
                underlay = (
                    "#"
                    + bytes(
                        np.median(np.asarray(bg)[26:38, 26:38], axis=(0, 1)).astype(
                            "uint8"
                        )
                    ).hex()
                )
                band(
                    d,
                    w,
                    y,
                    ("Light" if t == "modern" else "Dark")
                    + " theme   ·   "
                    + terrain
                    + " map",
                )
                y += 25
                for weight, wire in WEIGHTS:
                    txt(d, 3, y + 17, weight, 12, bold=weight == "Spec")
                    for j, stage in enumerate(("Issued", "C2", "Compound")):
                        for k, size in enumerate(SIZES):
                            ico = proof(sid, stage, t, size, wire, underlay)
                            p = Image.alpha_composite(bg.convert("RGBA"), ico).convert(
                                "RGB"
                            )
                            im.paste(p, (left + j * cw + k * SIDE, y))
                            peak, area = contrast_counts(p, bg)
                            rows.append(
                                [
                                    sid,
                                    m.name,
                                    t,
                                    terrain,
                                    weight,
                                    size,
                                    stage,
                                    round(peak, 3),
                                    area,
                                ]
                            )
                            checks.setdefault(
                                (sid, t, terrain, weight, size), []
                            ).append(area)
                    y += SIDE
        filename = f"marker-{sid}.png"
        im.save(OUT / "sheets" / filename, optimize=True)
        rc = [marker_cost(sid, sz) for sz in SIZES]
        for sz, (orig, first, repeat) in zip(SIZES, rc):
            costs.append(
                ["waypoint", sid, m.name, sz, orig, first, first - orig, repeat]
            )
        pages.extend(
            [
                f"## {sid} · {m.name.replace('_', ' ')}",
                f"Role **{m.role}** · {m.frame} frame · {m.anchor} anchor. First-placement deltas at 13 / 26 / 44 px: "
                + " / ".join(f"+{first - orig}" for orig, first, _ in rc)
                + " B. [Registered identity](../../../spec/appendix-libraries.md) · [NAPSG frame conventions]("
                + NAPSG
                + ")",
                f"![USE {sid} {m.name}, 3 stages on four maps, both themes and all weights](sheets/{filename})",
            ]
        )
    (OUT / "MAPS.md").write_text("\n\n".join(pages) + "\n")
    csvfile(
        "visibility.csv",
        [
            "id",
            "name",
            "theme",
            "background",
            "weight",
            "size",
            "stage",
            "peak_contrast",
            "pixels_at_least_3",
        ],
        rows,
    )
    regressions = [key for key, areas in checks.items() if areas[2] < max(areas[:2])]
    if regressions:
        raise ValueError(
            f"nominal map visibility decreased in {len(regressions)} cells: {regressions[0]}"
        )
    return costs


def fixed_proof(sid, stage, theme, wire, underlay):
    # Keep the complete anti-aliased footprint inside 13 device pixels.
    # Only the few issued drawings whose strokes protrude need a smaller USE.
    for quarter in range(52, 19, -1):
        size = quarter / 4
        pic = proof(sid, stage, theme, size, wire, underlay, boxed=stage == "Compound")
        l, t, r, b = pic.getchannel("A").getbbox()
        if max(r - l, b - t) <= 13:
            return pic, size
    raise ValueError(f"cannot fit {stage} {sid} into a 13 px key")


def bounded_sheets(costs):
    maps = bases()
    rows = []
    comparisons = []
    page = [
        "# Fixed 13 px map keys",
        "Every coloured pixel, including antialiasing and casing, fits inside 13 × 13 px. The exterior knockout belongs to the legend cell; the inset coloured frame carries the feature class. The nine columns repeat Thin, Spec and Heavy for the issued marker, C2 and the compound. The same underlying map pixels appear in each column. [Nominal map scales](MAPS.md) · [Measured footprints](boxed-visibility.csv) · [Review index](README.md)",
    ]
    markers = list(mm.MARKERS.items())
    for i in range(0, len(markers), 3):
        group = markers[i : i + 3]
        cell = 34
        left = 86
        width = left + 9 * cell
        img = Image.new("RGB", (width, 48 + len(group) * (25 + 8 * cell)), "#e9eff1")
        d = ImageDraw.Draw(img)
        band(d, width, 0, "Fixed 13 px  ·  all three stroke settings")
        for j, lab in enumerate(("Issued", "C2", "Compound")):
            txt(d, left + j * 3 * cell, 26, lab + "  T/S/H", 11)
        y = 48
        for sid, m in group:
            band(d, width, y, f"USE {sid}  {m.name.replace('_', ' ')}")
            y += 25
            b = Builder(64, 64)
            base = len(docbytes(b))
            mm.place(
                b,
                sid,
                0,
                0,
                13,
                underlay=themes.get("modern")["colors"]["paper"],
                boxed=True,
            )
            first = len(docbytes(b)) - base
            mm.place(
                b,
                sid,
                0,
                0,
                13,
                underlay=themes.get("modern")["colors"]["paper"],
                boxed=True,
            )
            repeat = len(docbytes(b)) - base - first
            issued, _, _ = marker_cost(sid, 13)
            costs.append(
                [
                    "boxed waypoint",
                    sid,
                    m.name,
                    13,
                    issued,
                    first,
                    first - issued,
                    repeat,
                ]
            )
            for theme in THEMES:
                for terrain, bg0 in maps.items():
                    px = (sid * 13) % 52 + 6
                    py = (sid * 17) % 52 + 6
                    bg = bg0.crop((px, py, px + SIDE, py + SIDE))
                    under = (
                        "#"
                        + bytes(
                            np.median(np.asarray(bg)[26:38, 26:38], axis=(0, 1)).astype(
                                "uint8"
                            )
                        ).hex()
                    )
                    txt(
                        d,
                        2,
                        y + 10,
                        ("Lt" if theme == "modern" else "Dk") + " · " + terrain,
                        11,
                    )
                    for k, (weight, wire) in enumerate(WEIGHTS):
                        areas = []
                        for j, stage in enumerate(("Issued", "C2", "Compound")):
                            ico, nom = fixed_proof(sid, stage, theme, wire, under)
                            pic = Image.alpha_composite(
                                bg.convert("RGBA"), ico
                            ).convert("RGB")
                            peak, area = contrast_counts(pic, bg)
                            areas.append(area)
                            l, t, r, b = ico.getchannel("A").getbbox()
                            rows.append(
                                [
                                    sid,
                                    theme,
                                    terrain,
                                    weight,
                                    stage,
                                    nom,
                                    r - l,
                                    b - t,
                                    round(peak, 3),
                                    area,
                                ]
                            )
                            pad = (SIDE - cell) // 2
                            img.paste(
                                pic.crop((pad, pad, pad + cell, pad + cell)),
                                (left + (3 * j + k) * cell, y),
                            )
                        comparisons.append(
                            (areas[-1] - max(areas[:2]), sid, theme, terrain, weight)
                        )
                    y += cell
        file = f"boxed-{group[0][0]}.png"
        img.save(OUT / "sheets" / file, optimize=True)
        page.extend(
            [
                f"## {group[0][0]}–{group[-1][0]}",
                f"![Fixed-box comparisons for {', '.join(m.name for _, m in group)}](sheets/{file})",
            ]
        )
    csvfile(
        "boxed-visibility.csv",
        [
            "id",
            "theme",
            "background",
            "weight",
            "stage",
            "nominal_size",
            "ink_width",
            "ink_height",
            "peak_contrast",
            "pixels_at_least_3",
        ],
        rows,
    )
    (OUT / "BOXED.md").write_text("\n\n".join(page) + "\n")
    return comparisons


def part_proof(id, size, wire, t):
    b = canvas(wire)
    ink = themes.get(t)["colors"]["ink"]
    b.style(stroke=ink)
    part = siteparts.PARTS[id]
    ops = optimize_path(
        parse_path(part.path),
        lambda pt: tuple(round(v * size * D / 64) for v in pt),
        detect_splines=False,
    ) + [("P_END", 2)]
    b.symbol(0).cur.ops.extend(ops)
    b.use(0, (SIDE // 2) * D + 2, (SIDE // 2) * D + 2)
    return pixels(b)


def part_cost(id):
    s = schem.Schematic(step=8, hide_ref=True, hide_val=True)

    def length():
        b = Builder(64, 64)
        b.cur.ops.append(schem_op(s))
        return len(docbytes(b))

    base = length()
    name = siteparts.install(s, id)
    s.add(name, 0, 0)
    first = length() - base
    s.add(name, 0, 0)
    return first, length() - base - first


def new_sheets(costs):
    pages = [
        "# New electrical parts and site equipment",
        "Each row shows the same centreline at 13, 26 and 44 px. Thin, Spec and Heavy are 3/8, 1/2 and 1 grid unit. Light theme is on the left and dark on the right. The 13 px thin row is below the supported floor. Electrical proofs use the exact tag-2 path at caller-selected weight; an ordinary SCHEM circuit uses its own wire and body weights. Equipment IDs are pack-local. [Review index](README.md) · [Exact costs](costs.csv)",
    ]
    entries = [
        ("Tube schematics" if id < 1029 else "RF schematics", p)
        for id, p in siteparts.PARTS.items()
    ] + [(p.category, p) for p in siteicons.ITEMS.values()]
    import itertools

    for category, items in itertools.groupby(entries, key=lambda it: it[0]):
        items = [p for _, p in items]
        pages.append("## " + category)
        for offset in range(0, len(items), 3):
            group = items[offset : offset + 3]
            w = 42 + 6 * SIDE
            h = 45 + len(group) * (25 + 3 * SIDE)
            im = Image.new("RGB", (w, h), "#e9eff1")
            d = ImageDraw.Draw(im)
            band(d, w, 0, category)
            txt(d, 42, 27, "Light  ·  13 / 26 / 44")
            txt(d, 42 + 3 * SIDE, 27, "Dark  ·  13 / 26 / 44")
            y = 45
            detail = []
            for p in group:
                band(d, w, y, f"{p.id}   {p.name}")
                y += 25
                electrical = p.id >= 1024
                firstcost = []
                for size in SIZES:
                    if electrical:
                        first, repeat = part_cost(p.id)
                    else:
                        b = Builder(64, 64)
                        base = len(docbytes(b))
                        siteicons.place(b, p.id, 0, 0, size)
                        first = len(docbytes(b)) - base
                        siteicons.place(b, p.id, 0, 0, size)
                        repeat = len(docbytes(b)) - base - first
                    firstcost.append(first)
                    costs.append(
                        [
                            "SCHEM tag 2" if electrical else "site pack",
                            p.id,
                            p.name,
                            size,
                            0,
                            first,
                            first,
                            repeat,
                        ]
                    )
                for weight, wire in WEIGHTS:
                    txt(d, 2, y + 17, weight, 11)
                    for j, t in enumerate(THEMES):
                        cs = themes.get(t)["colors"]
                        for k, size in enumerate(SIZES):
                            if electrical:
                                pic = part_proof(p.id, size, wire, t)
                            else:
                                b = canvas(wire)
                                b.style(stroke=cs["ink"])
                                siteicons.place(
                                    b,
                                    p.id,
                                    (SIDE // 2) * D + 2,
                                    (SIDE // 2) * D + 2,
                                    size * D,
                                )
                                pic = pixels(b)
                            paper = Image.new("RGBA", (SIDE, SIDE), cs["paper"])
                            im.paste(
                                Image.alpha_composite(paper, pic).convert("RGB"),
                                (42 + (j * 3 + k) * SIDE, y),
                            )
                    y += SIDE
                pin_note = (
                    " Pins: " + ", ".join(pin[0] for pin in p.pins) + "."
                    if electrical
                    else ""
                )
                detail.append(
                    f"**{p.id} · {p.name}.** {p.cue}{pin_note} First placement +"
                    + "/+".join(map(str, firstcost))
                    + " B. "
                    + ref(p.ref)
                )
            filename = f"new-{group[0].id}.png"
            im.save(OUT / "sheets" / filename, optimize=True)
            pages.extend(
                [
                    f"![{', '.join(p.name for p in group)}, all sizes and weights on both papers](sheets/{filename})",
                    *detail,
                ]
            )
    (OUT / "NEW.md").write_text("\n\n".join(pages) + "\n")


def examples():
    s = schem.Schematic(origin=(45, 45), step=8, hide_val=True)
    for i, p in enumerate(siteparts.PARTS.values()):
        s.add(siteparts.install(s, p.id), (i % 4) * 13, (i // 4) * 14)
    b = Builder(420, 560, bg=themes.get("modern")["colors"]["paper"])
    b.cur.ops.append(schem_op(s))
    (OUT / "parts.sbrd").write_bytes(docbytes(b))
    b = Builder(440, 550, bg=themes.get("dark")["colors"]["paper"])
    b.style(stroke=themes.get("dark")["colors"]["ink"])
    b.cur.add("WIDTH", 1)
    for i, p in enumerate(siteicons.ITEMS.values()):
        b.symbol(p.id).cur.ops.extend(mm.path_ops(p.path, 34))
        b.use(p.id, 44 + (i % 5) * 85, 34 + (i // 5) * 58)
    (OUT / "equipment.sbrd").write_bytes(docbytes(b))
    b = Builder(400, 300, bg=themes.get("modern")["colors"]["paper"])
    # Fictional exercise around Newington, CT (grid FN31). Same relative
    # layout as the earlier review sample, shifted off the denied home square.
    b.mapview(0, 0, 400, 300, 41.78, -72.83, 41.62, -72.63, basemap="none", frame=False)
    from scribe.maps import MapBuilder

    chart = MapBuilder(b)
    for i, sid in enumerate(mm.MARKERS):
        chart.waypoint(
            41.762 - (i // 7) * 0.021,
            -72.810 + (i % 7) * 0.027,
            sym=sid - 512,
            marker_theme="modern",
            marker_size=20,
        )
    (OUT / "waypoints.sbrd").write_bytes(docbytes(b))


def recognition_strip():
    ids = [548, 539, 540, 541, 547, 549, 528, 529]
    sheet = Image.new("RGB", (70 * len(ids), 160), "#f2f1e9")
    draw = ImageDraw.Draw(sheet)
    for column, sid in enumerate(ids):
        x = 70 * column
        draw.text((x + 10, 4), str(column + 1), fill="#111111")
        for row, (theme, paper) in enumerate((("modern", "#eeede4"), ("dark", "#253346"))):
            mark, _ = fixed_proof(sid, "Compound", theme, 4, paper)
            crop = mark.crop(mark.getbbox())
            tile = Image.new("RGB", (18, 18), paper)
            tile.paste(crop, ((18 - crop.width) // 2, (18 - crop.height) // 2), crop)
            y = 25 + 65 * row
            sheet.paste(tile, (x + 4, y))
            sheet.paste(tile.resize((45, 45), Image.Resampling.NEAREST), (x + 20, y))
    sheet.save(OUT / "sheets/recognition.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sheets").mkdir(exist_ok=True)
    costs = marker_sheets()
    comparisons = bounded_sheets(costs)
    new_sheets(costs)
    csvfile(
        "costs.csv",
        [
            "namespace",
            "id",
            "name",
            "size",
            "before_bytes",
            "first_bytes",
            "delta_bytes",
            "repeat_bytes",
        ],
        costs,
    )
    examples()
    recognition_strip()
    failures = [row for row in comparisons if row[0] < 0]
    if failures:
        raise ValueError(
            f"13 px key visibility decreased in {len(failures)} cells: {min(failures)}"
        )


if __name__ == "__main__":
    main()
