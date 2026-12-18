"""Review sender-selected artwork against different receiver backgrounds."""

import csv
from io import BytesIO

import numpy as np

from render_review import (
    ACCENT,
    INK,
    LIBRARIES,
    MUTED,
    NAMES,
    NAVY,
    OUT,
    PAPER,
    SIDE,
    SIZES,
    THEMES,
    Builder,
    F,
    bases,
    count,
    libs,
    mapmarkers,
    marker_style,
    pixels,
    render_png,
    themes,
)
from small_symbols import check_shape, small_symbol, small_use
from scribe.maps import MapBuilder
from scribe.mapsyms import SYM_BASE

MARKS = NAMES[1:]
STYLES = ("Sender ink", "Cased USE", "Waypoint")
BOXED = {
    "Boxed USE": 12,
    "Boxed waypoint": 14,
    "Aligned waypoint": 13,
    "Fixed USE": 12,
    "Fixed waypoint": 13,
    "Revised USE": 13,
    "Revised waypoint": 13,
}


def backgrounds(sid, maps):
    # Repeat the map-site crop for this symbol. Use identical pixels in each row.
    x, y = (sid * 13) % 52 + 6, (sid * 17) % 52 + 6
    for name, image in maps.items():
        yield name, image.crop((x, y, x + SIDE, y + SIDE))


def underlay(image):
    rgb = np.median(np.asarray(image)[26:38, 26:38], axis=(0, 1))
    return "#" + bytes(rgb.astype("uint8")).hex()


def place(b, route, sid, x, y, size, theme, patch, records):
    marker = mapmarkers.MARKERS[sid]
    fixed = route.startswith("Fixed")
    # Keep the same document-local paths and WPT identities. Fix the four
    # paints and glyph width in the test card, independent of map or paper.
    paints = {"face": NAVY, "glyph": "#ffffff", "keyline": "#000000", "halo": "#ffffff"}
    if route == "Revised USE":
        small_use(b, sid, x, y)
    elif route == "Sender ink":
        ink = max((t[2] for t in THEMES), key=lambda c: themes.contrast(patch, c))
        local = mapmarkers.intern(
            b, mapmarkers.path_ops(marker.glyph, 32), nonzero=True
        )
        with b.group(translate=(x, y), scale=0.5):
            marker_style(b, ink, size)
            b.use(local, 0, 0, size / 16)
    elif route.endswith("USE"):
        mapmarkers.place(
            b,
            sid,
            x,
            y,
            size,
            theme,
            underlay=patch,
            overrides=paints if fixed else None,
            compact=size == 13,
            boxed=route in BOXED,
            width=max(1, round(size / 11) / 2),
        )
    else:
        with b.group():
            # An odd viewport centres this point on a pixel centre.
            side = (
                SIDE - 1
                if route in ("Aligned waypoint", "Fixed waypoint", "Revised waypoint")
                else SIDE
            )
            b.mapview(
                x - 32, y - 32, side, side, 1, 0, 0, 1, basemap="none", frame=False
            )
            if route == "Revised waypoint":
                records.waypoint(0.5, 0.5, sym=marker.name)
                b.geomark(0.5, 0.5, sym=small_symbol(b, sid))
                return
            if fixed:
                records.waypoint(0.5, 0.5, sym=marker.name)
                mapmarkers.place(
                    b,
                    sid,
                    0.5,
                    0.5,
                    size,
                    theme,
                    overrides=paints,
                    boxed=True,
                    width=1,
                    geographic=True,
                )
                return
            records.waypoint(
                0.5,
                0.5,
                sym=marker.name,
                marker_size=size,
                marker_theme=theme,
                underlay=patch,
                boxed=route in BOXED,
            )


def verify(b, expected):
    wire = F.encode(b.build(), file=True)
    doc = F.decode(wire, policy="reject")
    assert not doc.warnings and not doc.undecodable and not libs.check_libset(doc)
    assert F.encode(doc, file=True) == wire
    ops = [op for chunk in doc for op in chunk.ops]
    assert [op[6] + SYM_BASE for op in ops if op[0] == "WPT"] == expected
    assert sum(op[0] == "GEOMARK" for op in ops) == len(expected)
    return wire, doc


def measure(maps, *, sizes=SIZES, styles=STYLES, place_marker=place):
    for sid, _ in MARKS:
        crops = dict(backgrounds(sid, maps))
        receivers = {k: np.asarray(v, dtype=float) for k, v in crops.items()}
        for name, col in (("Paper", PAPER), ("Navy", NAVY)):
            receivers[name] = np.broadcast_to(
                np.array(list(bytes.fromhex(col[1:])), dtype=float), (SIDE, SIDE, 3)
            )
        for sender, image in crops.items():
            patch = underlay(image)
            for theme in ("modern", "dark"):
                for size in sizes:
                    routes = styles + tuple(BOXED) if size == 13 else styles
                    revised = {}
                    for route in routes:
                        b = Builder(SIDE, SIDE)
                        place_marker(
                            b, route, sid, 32, 32, size, theme, patch, MapBuilder(b)
                        )
                        wire, _ = verify(
                            b, [sid] if route.lower().endswith("waypoint") else []
                        )
                        mark = pixels(b)
                        left, top, right, bottom = mark.getchannel("A").getbbox()
                        if route != "Sender ink":
                            assert (
                                abs(left + right - SIDE) <= 2
                                and abs(top + bottom - SIDE) <= 2
                            )
                        if route in BOXED:
                            span = BOXED[route]
                            assert right - left == bottom - top == span
                        rgba = np.asarray(mark, dtype=float)
                        if route.startswith("Revised"):
                            check_shape(sid, rgba)
                            revised[route] = rgba
                        # Never select another paint when the receiver changes.
                        for receiver, bg in receivers.items():
                            yield (
                                sid,
                                size,
                                sender,
                                theme,
                                route,
                                receiver,
                                count(rgba, bg),
                                right - left,
                                bottom - top,
                                len(wire),
                            )
                    if size == 13:
                        assert np.array_equal(
                            revised["Revised USE"], revised["Revised waypoint"]
                        )


def sheet(maps):
    b = Builder(932, 1064, bg="#edf1f3")
    records = MapBuilder(b)
    expected = []

    def label(x, y, text, size=14, colour=INK, centre=False):
        b.text(
            x,
            y,
            text,
            tcolor=colour,
            size=size,
            width=1 if size <= 16 else 2,
            align="c-mid" if centre else "l-mid",
        )

    label(28, 33, "Map symbols  /  Receiver backgrounds", 25)
    label(
        28,
        68,
        "Same colours sent from a light map. Three receiver backgrounds.",
        15,
        MUTED,
    )
    for k, (sid, name) in enumerate(MARKS):
        cx = 279 + k * 250
        label(cx, 108, name, 17, INK, True)
        for j, size in enumerate(reversed(SIZES)):
            label(cx + (j - 1) * 74, 133, f"{size} px", 13, MUTED, True)
    for row, receiver in enumerate(("Terrain", "Dark", "Paper")):
        y = 154 + row * 234
        b.rect(18, y, 896, 222, r=10, fill="#ffffff", stroke=None)
        label(
            36,
            y + 23,
            {"Terrain": "TERRAIN", "Dark": "DARK MAP", "Paper": "NO TILES"}[receiver],
            13,
            ACCENT,
        )
        for i, route in enumerate(STYLES):
            label(36, y + 46 + 65 * i, route)
        for k, (sid, _) in enumerate(MARKS):
            crops = dict(backgrounds(sid, maps))
            patch = underlay(crops["Light"])
            if receiver in crops:
                png = BytesIO()
                crops[receiver].save(png, format="PNG")
                tile = mapmarkers.intern(
                    b, [("IMAGE", (-32, -32), SIDE, SIDE, 1, png.getvalue())]
                )
            for j, size in enumerate(reversed(SIZES)):
                for i, route in enumerate(STYLES):
                    cx, cy = 279 + k * 250 + (j - 1) * 74, y + 46 + i * 65
                    if receiver in crops:
                        b.use(tile, cx, cy)
                    else:
                        b.rect(cx - 32, cy - 32, SIDE, SIDE, fill=PAPER, stroke=None)
                    place(b, route, sid, cx, cy, size, "modern", patch, records)
                    if route == "Waypoint":
                        expected.append(sid)
    b.rect(18, 856, 896, 164, r=10, fill=NAVY, stroke=None)
    label(36, 883, "BOXED", 13, "#9ce5db")
    label(36, 911, "Standard", 14, PAPER)
    label(36, 941, "First draft", 14, PAPER)
    label(36, 971, "Revised", 14, PAPER)
    for k, (sid, name) in enumerate(MARKS):
        patch = underlay(dict(backgrounds(sid, maps))["Light"])
        cx = 279 + k * 250
        label(cx, 876, name, 13, PAPER, True)
        for col, title in enumerate(("USE", "WPT", "WPT*")):
            label(cx + (col - 1) * 74, 997, title, 12, PAPER, True)
        for y, variants in (
            (906, ("Boxed USE", "Boxed waypoint", "Aligned waypoint")),
            (936, ("Fixed USE", None, "Fixed waypoint")),
            (966, ("Revised USE", None, "Revised waypoint")),
        ):
            for col, route in enumerate(variants):
                x = cx + (col - 1) * 74
                if route is None:
                    label(x, y, "-", 12, PAPER, True)
                    continue
                place(b, route, sid, x, y, 13, "modern", patch, records)
                if not route.endswith("USE"):
                    expected.append(sid)
    label(
        28,
        1039,
        "WPT* centres the waypoint on a pixel. View at 100% to judge small sizes.",
        13,
        MUTED,
    )
    wire, doc = verify(b, expected)
    (OUT / "map-transfer.sbrd").write_bytes(wire)
    render_png(doc, str(OUT / "map-transfer.png"))


def small_sheet(maps):
    b = Builder(952, 664, bg="#edf1f3")
    records = MapBuilder(b)

    def label(x, y, text, size=14, colour=INK, centre=False):
        b.text(
            x,
            y,
            text,
            tcolor=colour,
            size=size,
            width=1 if size <= 16 else 2,
            align="c-mid" if centre else "l-mid",
        )

    label(30, 39, "Map markers  /  13 px", 26)
    label(
        30,
        77,
        "The revised symbol is shown at actual size and enlarged nine times.",
        15,
        MUTED,
    )
    for k, (sid, name) in enumerate(MARKS):
        x = 174 + k * 302
        b.rect(x - 144, 108, 288, 502, r=12, fill="#ffffff", stroke=None)
        label(x, 142, name, 18, INK, True)
        label(x, 172, "USE " + str(sid), 13, MUTED, True)
        small_use(b, sid, x, 268, 9)
        label(x, 357, "DETAIL  /  9X", 12, ACCENT, True)
        for y, paper, ink in [(388, "#edf1f3", INK), (458, NAVY, PAPER)]:
            b.rect(x - 125, y, 250, 70, fill=paper, stroke=None)
            for j, route in enumerate(("Fixed USE", "Revised USE", "Revised waypoint")):
                cx = x + (j - 1) * 80
                place(b, route, sid, cx, y + 22, 13, "modern", PAPER, records)
                label(cx, y + 49, ("Before", "Now", "WPT")[j], 11, ink, True)
        for j, (_, crop) in enumerate(backgrounds(sid, maps)):
            cx = x + (2 * j - 3) * 32
            png = BytesIO()
            crop.save(png, format="PNG")
            b.image(cx - 32, 534, 64, 64, png.getvalue(), codec="png")
            small_use(b, sid, cx, 566)
    label(
        30,
        638,
        "WPT uses the same artwork at a map coordinate. View at 100% to check the small marks.",
        12,
        MUTED,
    )
    wire, doc = verify(b, [sid for sid, _ in MARKS for _ in range(2)])
    (OUT / "small-symbols.sbrd").write_bytes(wire)
    render_png(doc, str(OUT / "small-symbols.png"))


def write_csv(path, rows):
    with path.open("w", newline="") as fp:
        writer = csv.writer(fp, lineterminator="\n")
        writer.writerow(
            (
                "legacy_use",
                "size_px",
                "sender",
                "theme",
                "placement",
                "receiver",
                "area_3to1",
                "width",
                "height",
                "file_bytes",
            )
        )
        writer.writerows(rows)


if __name__ == "__main__":
    assert {i: libs.lib_hash(i).hex() for i in LIBRARIES} == LIBRARIES
    maps = bases()
    rows = list(measure(maps))
    assert len(rows) == 2304
    for style in STYLES + tuple(BOXED):
        areas = [row[6] for row in rows if row[4] == style]
        print(
            style, "zero area", areas.count(0), "of", len(areas), "minimum", min(areas)
        )
        if style in (
            "Cased USE",
            "Waypoint",
            "Fixed USE",
            "Fixed waypoint",
            "Revised USE",
            "Revised waypoint",
        ):
            assert min(areas) > 0
    write_csv(OUT / "map-transfer.csv", rows)
    sheet(maps)
    small_sheet(maps)
