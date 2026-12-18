"""Apply the receiver background comparison to the proposed larger outlines."""

from dataclasses import replace
from io import BytesIO

import numpy as np

from large_symbols import OUTLINES
from map_transfer import (
    MARKS,
    STYLES,
    MapBuilder,
    backgrounds,
    measure,
    underlay,
    verify,
    write_csv,
)
from render_review import (
    ACCENT,
    INK,
    LIBRARIES,
    MUTED,
    OUT,
    SIDE,
    THEMES,
    Builder,
    bases,
    contrast_counts,
    libs,
    pixels,
    mapmarkers,
    render_png,
    themes,
)

SIZES = (44, 26)
ROUTES = STYLES + ("Wider waypoint",)
WAYPOINT_WIDTH = {44: 2, 26: 1.25}


def place(b, route, sid, x, y, size, theme, patch, records, *, hide_glyph=False):
    # Give the review drawing a new glyph without replacing any registry entry.
    marker = replace(mapmarkers.MARKERS[sid], glyph=OUTLINES[sid])
    if route == "Sender ink":
        ink = max((t[2] for t in THEMES), key=lambda c: themes.contrast(patch, c))
        local = mapmarkers.intern(
            b, mapmarkers.path_ops(marker.glyph, 64), nonzero=True
        )
        with b.group(translate=(x, y), scale=0.25):
            b.style(stroke=ink, fill=None, width=4 if size == 26 else 3.5, capjoin=5)
            b.use(local, 0, 0, size / 16)
    elif route == "Cased USE":
        mapmarkers.place(
            b,
            marker,
            x,
            y,
            size,
            theme,
            underlay=patch,
            width=max(1, round(size / 11) / 2),
        )
    else:
        assert route in ("Waypoint", "Wider waypoint")
        paints = mapmarkers.paints(themes.get(theme), marker.role, underlay=patch)
        width = WAYPOINT_WIDTH[size] if route == "Wider waypoint" else None
        with b.group():
            b.mapview(
                x - 32, y - 32, SIDE, SIDE, 1, 0, 0, 1, basemap="none", frame=False
            )
            records.waypoint(0.5, 0.5, sym=marker.name)
            mapmarkers.place(
                b,
                marker,
                0.5,
                0.5,
                size,
                theme,
                underlay=patch,
                geographic=True,
                width=width,
                overrides={"glyph": paints["face"]} if hide_glyph else None,
            )


def check_waypoint_ink(maps):
    # Measure the glyph itself against its own face. The outer edge of a
    # marker can contrast with a map even when its lettering disappears.
    counts = []
    for sid, _ in MARKS:
        for _, image in backgrounds(sid, maps):
            for theme in ("modern", "dark"):
                for size in SIZES:
                    marks = []
                    for route, hide in (
                        ("Waypoint", True),
                        ("Waypoint", False),
                        ("Wider waypoint", False),
                    ):
                        b = Builder(SIDE, SIDE)
                        place(
                            b,
                            route,
                            sid,
                            32,
                            32,
                            size,
                            theme,
                            underlay(image),
                            MapBuilder(b),
                            hide_glyph=hide,
                        )
                        verify(b, [sid])
                        marks.append(np.asarray(pixels(b), dtype=float)[:, :, :3])
                    face, fine, wider = marks
                    before = contrast_counts(fine, face)[1]
                    after = contrast_counts(wider, face)[1]
                    assert after > before, (sid, theme, size, before, after)
                    counts.append((before, after))
    print(
        len(counts),
        "waypoint comparisons, minimum glyph pixels before and after",
        np.min(counts, axis=0),
    )


def sheet(maps):
    b = Builder(896, 1322, bg="#edf1f3")
    records = MapBuilder(b)
    expected = []

    def label(x, y, s, size=14, ink=INK, centre=False):
        b.text(
            x,
            y,
            s,
            tcolor=ink,
            size=size,
            width=1 if size < 18 else 2,
            align="c-mid" if centre else "l-mid",
        )

    label(29, 35, "Scribe  /  Larger map symbols", 25)
    label(
        30,
        74,
        "The sender uses Light. Each row keeps those colours on a different map.",
        14,
        MUTED,
    )
    for i, (sid, name) in enumerate(MARKS):
        cx = 296 + i * 226
        label(cx, 115, name, 16, INK, True)
        for j, size in enumerate(SIZES):
            label(cx - 42 + j * 84, 142, f"{size} px", 13, MUTED, True)
    for row, receiver in enumerate(maps):
        y = 160 + row * 286
        b.rect(18, y, 860, 275, r=10, fill="#ffffff", stroke=None)
        label(37, y + 22, receiver.upper(), 14, ACCENT)
        for j, route in enumerate(ROUTES):
            label(37, y + 47 + j * 64, route)
        for i, (sid, _) in enumerate(MARKS):
            crops = dict(backgrounds(sid, maps))
            patch = underlay(crops["Light"])
            png = BytesIO()
            crops[receiver].save(png, format="PNG")
            tile = mapmarkers.intern(
                b, [("IMAGE", (-32, -32), SIDE, SIDE, 1, png.getvalue())]
            )
            for j, size in enumerate(SIZES):
                for k, route in enumerate(ROUTES):
                    cx, cy = 254 + 226 * i + 84 * j, y + 47 + 64 * k
                    b.use(tile, cx, cy)
                    place(b, route, sid, cx, cy, size, "modern", patch, records)
                    if route.lower().endswith("waypoint"):
                        expected.append(sid)
    wire, doc = verify(b, expected)
    (OUT / "large-maps.sbrd").write_bytes(wire)
    render_png(doc, str(OUT / "large-maps.png"))


if __name__ == "__main__":
    assert {i: libs.lib_hash(i).hex() for i in LIBRARIES} == LIBRARIES
    maps = bases()
    rows = list(measure(maps, sizes=SIZES, styles=ROUTES, place_marker=place))
    assert len(rows) == 1152
    for style in ROUTES:
        areas = [row[6] for row in rows if row[4] == style]
        print(
            style, "zero area", areas.count(0), "of", len(areas), "minimum", min(areas)
        )
        if style != "Sender ink":
            assert min(areas) > 0
    write_csv(OUT / "large-maps.csv", rows)
    check_waypoint_ink(maps)
    sheet(maps)
