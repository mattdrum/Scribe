"""Scribe artwork review for the junction and the 26 and 44 px map markers."""

import numpy as np
from PIL import Image

from render_review import (
    ACCENT,
    Builder,
    F,
    INK,
    LIBRARIES,
    MUTED,
    NAMES,
    OUT,
    THEMES,
    contrast_counts,
    define,
    libs,
    mapmarkers,
    marker_style,
    render_png,
)

PANELS = (194, 649)
COLUMNS = (
    (59, "Old 44", 44),
    (164, "New 44", 44),
    (267, "New 26", 26),
    (375, "Mono 44", 44),
)
WIRE_OFFSETS = (75, 219, 363)

# Use the same 24-unit drawing space as the original map glyphs. The extra
# precision in local coordinates keeps sub-pixel gaps open at 26 px.
OUTLINES = {
    544: (
        "M3 4Q1 12 6 16Q11 20 18 18Z"
        "M9.5 10L14.5 5M14 5a1.25 1.25 0 1 0 2.5 0a1.25 1.25 0 1 0 -2.5 0"
        "M8 17.5L6 22M12 19L14 22M4 22H17"
        "M19 4Q20.6 5 20.5 7.5M20 1Q23 3 23 7.5"
    ),
    547: (
        "M3.5 18H1V10H14V7H19L23 12V18H20.5M15.5 18H8.5M14 10V18"
        "M17 7V12H23M16.5 4.5H18.5M4 13H10M3.5 7.6V10"
        "M3.5 18a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0 -5 0Z"
        "M15.5 18a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0 -5 0Z"
        "M1 5.5L12 1L13 3.7L2 8.2ZM4.6 4L5.6 6.7M8.4 2.5L9.4 5.2"
    ),
    555: (
        "M3 2V8Q3 11 6.5 11Q10 11 10 8V2M6.5 2V8"
        "M5.5 11L5 21Q6.5 23 8 21L7.5 11"
        "M20 2Q14 4 14 14H17.5L17 21Q18.5 23 20 21Z"
    ),
}


def build():
    b = Builder(1120, 795, bg="#edf1f3")
    for n, (sid, _) in enumerate(NAMES, 1):
        define(b, n, sid)
        if sid in OUTLINES:
            b.symbol(10 + n).cur.ops.extend(mapmarkers.path_ops(OUTLINES[sid], 64))
    b.symbol(5).cur.add("CIRCLE", (0, 0), 5)

    def text(x, y, s, size=14, ink=INK, centre=False):
        b.text(
            x,
            y,
            s,
            tcolor=ink,
            size=size,
            width=1 if size < 18 else 2,
            align="c-mid" if centre else "l-mid",
        )

    text(31, 34, "Scribe  /  Larger map symbols", 25)
    text(
        32,
        73,
        "Compare the earlier outline with each new size. The last column uses one ink.",
        14,
        MUTED,
    )
    text(32, 126, "01  MAPS", 14, ACCENT)
    for i, (_, name) in enumerate(NAMES[1:]):
        text(32, 223 + 92 * i, name, 15)
    text(32, 512, "02  WIRES", 14, ACCENT)
    text(32, 580, "13 px", 16)
    text(32, 605, "Actual size", 12, MUTED)
    text(32, 689, "13 px", 16)
    text(32, 714, "Detail at 5x", 12, MUTED)

    for x, (_, paper, ink, dim, divider, fire, theme) in zip(PANELS, THEMES):
        b.rect(x, 101, 438, 355, r=12, fill=paper, stroke=None)
        b.rect(x, 481, 438, 263, r=12, fill=paper, stroke=None)
        text(x + 25, 126, theme.upper(), 13, ink)
        for dx, title, _ in COLUMNS:
            text(x + dx, 163, title, 13, dim, True)
        b.line(x + 111, 151, x + 111, 433, stroke=divider, width=1)
        for i, (sid, _) in enumerate(NAMES[1:]):
            for j, (dx, _, size) in enumerate(COLUMNS):
                c = fire if sid == 547 and j != 3 else ink
                # Old paths span 32 units and new ones span 64. Both must
                # occupy the same nominal size after the USE scale.
                with b.group(
                    translate=(x + dx, 223 + 92 * i), scale=0.25 if j else 0.5
                ):
                    if j:
                        b.style(
                            stroke=c,
                            fill=None,
                            width=4 if size == 26 else 3.5,
                            capjoin=5,
                        )
                    else:
                        marker_style(b, c, size)
                    b.use(12 + i if j else 2 + i, 0, 0, size / 16)

        for dx, title in zip(WIRE_OFFSETS, ("Crossing", "A - Fine", "B - Bold")):
            text(x + dx, 521, title, 13, dim, True)
        b.line(x + 23, 628, x + 415, 628, stroke=divider, width=1)
        for y, zoom in [(582, 1), (685, 5)]:
            for j, dx in enumerate(WIRE_OFFSETS):
                with b.group(translate=(x + dx, y), scale=zoom / 2):
                    b.line(-11, 1, 13, 1, stroke=ink, width=2)
                    b.line(1, -11, 1, 13, stroke=ink, width=2)
                    b.style(stroke=ink, fill=ink, width=1)
                    if j:
                        b.use(1 if j == 1 else 5, 1, 1, 13 / 16)
    text(
        32,
        771,
        "B is selected for 13 px junctions. The three compact map symbols are unchanged.",
        12,
        MUTED,
    )
    return b.build()


def check_sheet(rgb):
    for x in PANELS:
        crossing, fine, bold = [
            rgb[576:589, x + dx - 6 : x + dx + 7] for dx in WIRE_OFFSETS
        ]
        assert contrast_counts(bold, crossing)[1] > contrast_counts(fine, crossing)[1]
        for i, (sid, _) in enumerate(NAMES[1:]):
            y = 223 + 92 * i
            for dx, label, size in COLUMNS[1:]:
                cx = x + dx
                tile = rgb[y - 25 : y + 25, cx - 25 : cx + 25]
                bg = np.full_like(tile, tile[0, 0])
                assert contrast_counts(tile, bg)[1] > 0, (sid, label)
                # Include antialiased edges when checking the nominal cell.
                margin = (50 - size) // 2
                ink = np.any(tile != bg, axis=2)
                assert ink[margin:-margin, margin:-margin].sum() == ink.sum(), (
                    sid,
                    label,
                )


if __name__ == "__main__":
    assert {i: libs.lib_hash(i).hex() for i in LIBRARIES} == LIBRARIES
    wire = F.encode(build(), file=True)
    doc = F.decode(wire, policy="reject")
    assert (
        F.encode(doc, file=True) == wire
        and not doc.warnings
        and not doc.undecodable
        and not libs.check_libset(doc)
    )
    (OUT / "large-symbols.sbrd").write_bytes(wire)
    render_png(doc, str(OUT / "large-symbols.png"))
    with Image.open(OUT / "large-symbols.png") as image:
        check_sheet(np.asarray(image.convert("RGB"), dtype=float))
