"""Rebuild the issue 195 proof from the Scribe root with PYTHONPATH=scribe."""

from pathlib import Path
import csv
import sys

import numpy as np

sys.path.insert(0, str(Path.cwd() / "tools"))
from render_map_site import SIDE, SIZES, bases, contrast_counts, pixels
from scribe import themes
from scribe import format as F, libs, mapmarkers
from scribe.builder import Builder
from scribe.render import render_png

OUT = Path(__file__).resolve().parent
LIBRARIES = {5: "8fc6ef9f", 10: "e76b2226"}
NAMES = [
    (277, "Junction"),
    (544, "Dish antenna"),
    (547, "Fire engine"),
    (555, "Restaurant"),
]
WIDTH, HEIGHT = 1080, 660
NAVY = "#152331"
PAPER = "#fdfcf6"
INK = "#192f3f"
MUTED = "#506877"
ACCENT = "#096e65"

THEMES = [
    (195, PAPER, "#202d36", "#526773", "#dce0dd", "#bf2919", "Light"),
    (632, NAVY, "#e3ebf0", "#abc4d0", "#334859", "#ff6271", "Dark"),
]


def define(b, local, sid):
    sub = b.symbol(local)
    if sid == 277:
        sub.cur.add("CIRCLE", (0, 0), 3)
    else:
        sub.cur.ops.extend(mapmarkers.path_ops(mapmarkers.MARKERS[sid].glyph, 32))


def marker_style(b, ink, size):
    b.style(stroke=ink, fill=None, width=2.8 if size == 13 else 2.2, capjoin=5)


def proof():
    # Double resolution makes all three nominal sizes exact in sixteenths.
    b = Builder(WIDTH * 2, HEIGHT * 2, bg="#eaf0f2")

    def label(x, y, s, size=14, col=INK, weight=1.2, centre=False):
        b.text(
            x * 2,
            y * 2,
            s,
            size=size * 2,
            align="c-mid" if centre else "l-mid",
            tcolor=col,
            width=weight * 2,
        )

    def box(x, y, w, h, c, r=0):
        b.rect(x * 2, y * 2, w * 2, h * 2, r=r * 2, fill=c, stroke=None)

    def line(x1, y1, x2, y2, c, lw=1):
        b.line(x1 * 2, y1 * 2, x2 * 2, y2 * 2, stroke=c, width=2 * lw)

    def place(sid, x, y, size, proposed, ink, accent):
        # These drawing-local bodies inherit the chosen paints at each use.
        if sid == 277:
            span = round(size * 0.45)
            wire = 1 if size == 13 else 1.5
            line(x - span, y, x + span, y, ink, wire)
            line(x, y - span, x, y + span, ink, wire)
            b.style(stroke=ink, fill=ink, width=1)
        else:
            marker_style(b, accent if sid == 547 else ink, size)
        b.use(proposed if proposed else sid, x * 2, y * 2, size / 16)

    for local, (sid, _) in enumerate(NAMES, 1):
        define(b, local, sid)
    box(30, 26, 6, 61, ACCENT, 3)
    label(53, 36, "SCRIBE   /   LIBRARIES 5 + 10", 13, ACCENT, 1.5)
    label(51, 72, "Field symbol review", 29, INK, 2.3)
    label(807, 68, "Issue 195   /   Draft", 14, MUTED, 1.4)
    for local, (sid, name) in enumerate(NAMES, 1):
        y = 224 + 94 * (local - 1)
        label(29, y - 11, name, 15, INK, 1.4)
        label(31, y + 14, "USE " + str(sid), 13, MUTED, 1.2)
    for x, bg, ink, dim, rule, accent, title in THEMES:
        box(x, 111, 418, 449, bg, 12)
        label(x + 55, 135, title.upper(), 13, ink, 1.5, True)
        for dx, name in [
            (55, "V1 / 44"),
            (150, "44 px"),
            (222, "26 px"),
            (292, "13 px"),
            (368, "Mono"),
        ]:
            label(x + dx, 166, name, 12, dim, 1.2, True)
        label(x + 257, 135, "CANDIDATES", 13, ink, 1.45, True)
        line(x + 103, 128, x + 103, 544, rule)
        for local, (sid, _) in enumerate(NAMES, 1):
            y = 224 + 94 * (local - 1)
            line(x + 13, y - 42, x + 405, y - 42, rule)
            for dx, size, body in [
                (55, 44, None),
                (150, 44, local),
                (222, 26, local),
                (292, 13, local),
                (368, 44, local),
            ]:
                place(sid, x + dx, y, size, body, ink, ink if dx == 368 else accent)
    line(35, 601, 73, 601, INK, 1.5)
    line(54, 582, 54, 620, INK, 1.5)
    label(88, 601, "Crossing", 14, INK, 1.25)
    place(277, 243, 601, 44, 1, INK, INK)
    label(276, 601, "Junction", 14, INK, 1.25)
    label(464, 601, "V1 shows installed art. Mono uses a single ink.", 14, INK, 1.25)
    label(
        31,
        638,
        "Sizes refer to this PNG at 100%. The four candidates are local to the sample drawing.",
        13,
        MUTED,
        1.2,
    )
    return b.build()


def raster(sid, size, ink, candidate):
    # Use the same sixteenth-unit scales and half-unit stroke widths as the sheet.
    b = Builder(2 * SIDE, 2 * SIDE)
    if candidate:
        define(b, 1, sid)
    marker_style(b, ink, size)
    b.use(1 if candidate else sid, SIDE, SIDE, size / 16)
    return np.asarray(pixels(b), dtype=float)


def count(mark, bg):
    alpha = mark[:, :, 3:] / 255
    rgb = np.rint(alpha * mark[:, :, :3] + (1 - alpha) * bg)
    return contrast_counts(rgb, bg)[1]


def measure():
    backgrounds = bases()
    for sid, _ in NAMES[1:]:
        # Match the map-site review's SRTM crop and median underlay sample.
        x, y = (sid * 13) % 52 + 6, (sid * 17) % 52 + 6
        for size in SIZES:
            original = raster(sid, size, INK, False)
            alternatives = {
                ink: raster(sid, size, ink, True) for _, _, ink, *_rest in THEMES
            }
            for _, _, ink, _, _, fire, theme in THEMES:
                chosen = fire if sid == 547 else ink
                line = raster(sid, size, chosen, True)
                for terrain, image in backgrounds.items():
                    bg = np.asarray(image, dtype=float)[y : y + SIDE, x : x + SIDE]
                    underlay = (
                        "#"
                        + bytes(
                            np.median(bg[26:38, 26:38], axis=(0, 1)).astype("uint8")
                        ).hex()
                    )
                    adaptive = max(
                        alternatives, key=lambda c: themes.contrast(underlay, c)
                    )
                    yield dict(
                        legacy_use=sid,
                        size_px=size,
                        paper=theme.lower(),
                        background=terrain,
                        installed_area=count(original, bg),
                        proposed_area=count(line, bg),
                        selected_ink=chosen,
                        local_ink=adaptive,
                        local_ink_area=count(alternatives[adaptive], bg),
                    )


if __name__ == "__main__":
    assert {i: libs.lib_hash(i).hex() for i in LIBRARIES} == LIBRARIES
    card = OUT / "symbols.sbrd"
    wire = F.encode(proof(), file=True)
    card.write_bytes(wire)
    doc = F.decode(wire, policy="reject")
    assert not doc.warnings and not doc.undecodable and not libs.check_libset(doc)
    assert F.encode(doc, file=True) == wire
    defs = [op[1] for c in doc for op in c.ops if op[0] == "SYMDEF"]
    assert defs == [1, 2, 3, 4]
    render_png(doc, str(OUT / "symbols.png"), scale=0.5)

    rows = list(measure())
    assert len(rows) == 72
    with (OUT / "map-contrast.csv").open("w", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for sid, _ in NAMES[1:]:
        samples = [r for r in rows if r["legacy_use"] == sid]
        print(
            sid,
            "zero area with page ink",
            sum(r["proposed_area"] == 0 for r in samples),
            "zero with local ink",
            sum(r["local_ink_area"] == 0 for r in samples),
            "minimum with local ink",
            min(r["local_ink_area"] for r in samples),
        )
