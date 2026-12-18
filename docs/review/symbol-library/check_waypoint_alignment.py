"""Check compact artwork at different projected positions on a fixed 1x canvas."""

from itertools import product

import numpy as np

from map_transfer import MapBuilder, verify
from render_review import Builder, LIBRARIES, SIDE, libs, mapmarkers, pixels
from small_symbols import SMALL, small_symbol

# Longitude and latitude in the examples project to X + i/4 and Y + j/4.
# The three extents below cover 1.28, 0.64 and 0.32 degrees in a 64 px view.
X, Y = 19, 41
STEPS = (500, 250, 125)  # 1e-5 degrees per quarter pixel


def trial(sid, step, i, j, align):
    b = Builder(SIDE, SIDE)
    lat, lon = 1, 2
    unit = step / 100000
    west = lon - (4 * X + i) * unit
    north = lat + (4 * Y + j) * unit
    span = 4 * SIDE * unit
    b.mapview(
        0,
        0,
        SIDE,
        SIDE,
        north,
        west,
        north - span,
        west + span,
        basemap="none",
        frame=False,
    )
    MapBuilder(b).waypoint(lat, lon, sym=mapmarkers.MARKERS[sid].name)
    # GEOMARK scales local artwork by 1/4. Aim for the centre of the
    # containing pixel. At an exact boundary use the pixel to the right/below.
    offset = (2 - i, 2 - j) if align else (0, 0)
    b.geomark(lat, lon, sym=small_symbol(b, sid, offset=offset))
    wire, doc = verify(b, [sid])
    geography = [
        op for c in doc for op in c.ops if op[0] in ("MAPVIEW", "GEOMARK", "WPT")
    ]
    assert sorted(op[0] for op in geography) == ["GEOMARK", "MAPVIEW", "WPT"]

    mark = pixels(b)
    left, top, right, bottom = mark.getchannel("A").getbbox()
    solid = np.asarray(mark)[Y - 5 : Y + 6, X - 5 : X + 6, 0] > 128
    expected = np.array([[c == "#" for c in row] for row in SMALL[sid]])
    changed = int(np.count_nonzero(solid != expected))
    if align:
        assert (left, top, right, bottom) == (X - 6, Y - 6, X + 7, Y + 7)
        assert not changed, (sid, step, i, j, changed)
    return wire, geography, max(right - left, bottom - top), changed


def check():
    assert {i: libs.lib_hash(i).hex() for i in LIBRARIES} == LIBRARIES
    for sid in SMALL:
        expanded = changed = samples = 0
        overhead = set()
        for step, i, j in product(STEPS, range(4), range(4)):
            raw, location, side, errors = trial(sid, step, i, j, False)
            aligned, after, _, _ = trial(sid, step, i, j, True)
            assert location == after, (sid, step, i, j)
            if (i, j) == (2, 2):
                assert raw == aligned
            samples += 1
            expanded += side > 13
            changed += errors > 0
            overhead.add(len(aligned) - len(raw))
        assert overhead == {0, 3}
        print(
            sid,
            "samples",
            samples,
            "over 13 px",
            expanded,
            "interior changed",
            changed,
            "aligned bytes added",
            sorted(overhead),
        )


if __name__ == "__main__":
    check()
