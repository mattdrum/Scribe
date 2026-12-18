"""Reproduce the reviewed 8 px waypoints and compare scaled 13 px artwork."""

from PIL import Image

from map_transfer import MapBuilder, verify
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
    Builder,
    libs,
    mapmarkers,
    pixels,
    render_png,
)
from small_symbols import SMALL, small_symbol

# Six interior pixels plus a one-pixel margin on each side.
DRAFT = {
    544: (
        "....##",
        "#..##.",
        "####..",
        ".####.",
        "..#...",
        ".###..",
    ),
    547: (
        "...##.",
        ".##...",
        "#..###",
        "##.#.#",
        "######",
        ".#..#.",
    ),
    555: (
        "#.#..#",
        "#.#.##",
        "###.##",
        ".#...#",
        ".#...#",
        ".#...#",
    ),
}


def tile(b, rows):
    white = b.color("#ffffff")
    ops = [
        ("PUSH",),
        ("STROKE", 0),
        ("FILL", white),
        ("RRECT", (-16, -16), 32, 32, 6),
        ("FILL", b.color(NAVY)),
        ("RRECT", (-14, -14), 28, 28, 4),
        ("FILL", white),
    ]
    assert len(rows) == 6
    for y, row in enumerate(rows):
        assert len(row) == 6 and set(row) <= set(".#")
        x = 0
        while x < len(row):
            if row[x] == ".":
                x += 1
                continue
            end = (row + ".").index(".", x)
            ops.append(("RECT", (4 * x - 12, 4 * y - 12), 4 * (end - x), 4))
            x = end
    ops.append(("POP",))
    return mapmarkers.intern(b, ops, nonzero=True)


def waypoint(b, records, x, y, sid, local, size):
    # Odd widths need a half-pixel centre. Even widths need an integer centre.
    viewport = SIDE - size % 2
    with b.group():
        b.mapview(
            x - SIDE // 2,
            y - SIDE // 2,
            viewport,
            viewport,
            1,
            0,
            0,
            1,
            basemap="none",
            frame=False,
        )
        records.waypoint(0.5, 0.5, sym=mapmarkers.MARKERS[sid].name)
        b.geomark(0.5, 0.5, sym=local)


def fit(op, side):
    # Round shared edges once in local units to keep adjoining runs joined.
    # The registered footprint would be 32 units at side=8, or 52 at 13.
    if op[0] not in ("RECT", "RRECT"):
        return op

    def edge(x):
        return round(x * side / 13)

    tag, (x, y), width, height, *radius = op
    w = edge(x + width) - edge(x)
    h = edge(y + height) - edge(y)
    assert w > 0 and h > 0
    return (tag, (edge(x), edge(y)), w, h, *map(edge, radius))


def interior(mark, left, top, side):
    # Match the 13 px review threshold and exclude the one-pixel margin.
    return tuple(
        "".join(
            "#" if mark.getpixel((x, y))[0] > 128 else "."
            for x in range(left + 1, left + side - 1)
        )
        for y in range(top + 1, top + side - 1)
    )


def scaled_symbol(b, sid, side):
    original = small_symbol(b, sid)
    ops = dict(b.symbols)[original].cur.ops
    return mapmarkers.intern(b, [fit(op, side) for op in ops], nonzero=True)


def sample(sid, side, *, draft=False):
    b = Builder(SIDE, SIDE)
    if draft:
        assert side == 8
        local = tile(b, DRAFT[sid])
    else:
        local = scaled_symbol(b, sid, side)
    waypoint(b, MapBuilder(b), SIDE // 2, SIDE // 2, sid, local, side)
    verify(b, [sid])
    mark = pixels(b)
    start = (SIDE - side) // 2
    end = start + side
    assert mark.getchannel("A").getbbox() == (start, start, end, end)
    return interior(mark, start, start, side)


def compare_sizes():
    for sid in DRAFT:
        assert sample(sid, 8, draft=True) == DRAFT[sid]
        for side in range(8, 14):
            rows = sample(sid, side)
            if side == 13:
                assert rows == SMALL[sid]
            if sid == 555:
                # Three fork tines and the knife need four distinct runs.
                runs = max(len(r.replace(".", " ").split()) for r in rows)
                print(side, "px, maximum separate strokes in one restaurant row", runs)
                assert runs == (2, 3, 3, 3, 3, 4)[side - 8]


def sheet():
    assert {i: libs.lib_hash(i).hex() for i in LIBRARIES} == LIBRARIES
    b = Builder(776, 476, bg="#edf1f3")
    records = MapBuilder(b)
    expected = []
    checks = []
    compare_sizes()

    def label(x, y, text, size=14, ink=INK, centre=False):
        b.text(
            x,
            y,
            text,
            tcolor=ink,
            size=size,
            width=1 if size < 18 else 2,
            align="c-mid" if centre else "l-mid",
        )

    label(24, 30, "Scribe   /   8 px waypoints", 24)
    label(
        25,
        64,
        "Enlarged pixel patterns above. Check the small symbols at 100%.",
        13,
        MUTED,
    )
    for k, (sid, name) in enumerate(NAMES[1:]):
        cx = 144 + 244 * k
        b.rect(cx - 116, 92, 232, 330, r=10, fill="#ffffff", stroke=None)
        label(cx, 119, name, 17, INK, True)
        approved = small_symbol(b, sid)
        scaled = scaled_symbol(b, sid, 8)
        reduced = sample(sid, 8)
        draft = tile(b, DRAFT[sid])
        for dx, title, rows in [(-53, "Scaled", reduced), (53, "Draft", DRAFT[sid])]:
            b.use(tile(b, rows), cx + dx, 190, 2.75)
            label(cx + dx, 257, title, 13, ACCENT, True)
        for cy, paper in [(303, PAPER), (351, NAVY)]:
            b.rect(cx - 104, cy - 24, 208, 48, fill=paper, stroke=None)
            for dx, local, rows in [
                (-68, approved, SMALL[sid]),
                (0, scaled, reduced),
                (68, draft, DRAFT[sid]),
            ]:
                size = len(rows) + 2
                checks.append((cx + dx, cy, size, rows))
                waypoint(b, records, cx + dx, cy, sid, local, size)
                expected.append(sid)
        for dx, text in [(-68, "13 px"), (0, "Scaled"), (68, "Draft")]:
            label(cx + dx, 397, text, 12, MUTED, True)
    label(
        26, 450, "13 px is approved. Scaled and Draft are both 8 px trials.", 13, MUTED
    )
    wire, doc = verify(b, expected)
    (OUT / "waypoints.sbrd").write_bytes(wire)
    info = {}
    render_png(doc, str(OUT / "waypoints.png"), info=info)
    assert not info["incomplete"] and not info["warnings"] and not info["notices"]
    assert len(checks) == 18
    with Image.open(OUT / "waypoints.png") as sheet_image:
        for x, y, side, rows in checks:
            half = (side + 1) // 2
            assert interior(sheet_image, x - half, y - half, side) == rows, (x, y)


if __name__ == "__main__":
    sheet()
