"""Drawing-local 13 px symbol candidates. Keep the installed libraries unchanged."""

from render_review import NAVY, mapmarkers


# Eleven pixels of drawing inside a thirteen-pixel marker. These silhouettes
# have their own negative space, independent of the full-size stroke paths.
SMALL = {
    544: (
        ".......##..",
        ".#.....##..",
        ".##...##...",
        ".###.##....",
        ".#####.....",
        "..####.....",
        "...####....",
        "....####...",
        "....#......",
        "...##......",
        "..#####....",
    ),
    547: (
        "......##...",
        "....##.#...",
        "..##.###.#.",
        "##.###.....",
        "####...###.",
        ".......#..#",
        "######.#..#",
        "###########",
        "##..###..##",
        "..##...##..",
        "..##...##..",
    ),
    555: (
        ".#.#.#...#.",
        ".#.#.#..##.",
        ".#.#.#..##.",
        ".#.#.#..##.",
        ".#####..##.",
        "..###...##.",
        "...#.....#.",
        "...#.....#.",
        "...#.....#.",
        "...#.....#.",
        "...#.....#.",
    ),
}


def small_symbol(b, sid, *, offset=(0, 0)):
    # GEOMARK draws at quarter scale. Use whole-pixel runs in the same
    # local body for both placements, merging identical runs down a column.
    ink = b.color("#ffffff")
    ops = [
        ("PUSH",),
        ("STROKE", 0),
        ("FILL", ink),
        ("RRECT", (-26, -26), 52, 52, 8),
        ("FILL", b.color(NAVY)),
        ("RRECT", (-24, -24), 48, 48, 6),
        ("FILL", ink),
    ]
    if offset != (0, 0):
        # For alignment experiments only. Keep the offset inside PUSH/POP.
        ops.insert(1, ("TRANSLATE", *offset))
    rows = SMALL[sid]
    assert len(rows) == 11
    previous = {}
    for y, row in enumerate(rows):
        assert len(row) == 11 and set(row) <= {".", "#"}
        current = {}
        x = 0
        while x < len(row):
            if row[x] == ".":
                x += 1
                continue
            end = (row + ".").index(".", x)
            run = (x, end)
            if run in previous:
                index = previous[run]
                tag, point, width, height = ops[index]
                ops[index] = (tag, point, width, height + 4)
            else:
                index = len(ops)
                ops.append(("RECT", (4 * x - 22, 4 * y - 22), 4 * (end - x), 4))
            current[run] = index
            x = end
        previous = current
    ops.append(("POP",))
    return mapmarkers.intern(b, ops, nonzero=True)


def small_use(b, sid, x, y, zoom=1):
    # Place the centre of the odd-width mark at (x-0.5, y-0.5).
    with b.group(translate=(x - 1, y - 1), scale=0.5):
        b.use(small_symbol(b, sid), 1, 1, zoom / 2)


def check_shape(sid, mark):
    # Threshold only the 11 x 11 interior of the 13 x 13 aligned tile.
    # Ensure the actual encoded geometry preserves every negative space.
    rows = tuple(
        "".join("#" if px[0] > 128 else "." for px in row) for row in mark[26:37, 26:37]
    )
    assert rows == SMALL[sid]
