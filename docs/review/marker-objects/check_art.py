"""Validate the registry, every contact sheet, simulated pixels and exact icon collisions."""

import argparse
import csv
import itertools
from collections import Counter, defaultdict
from io import StringIO

import numpy as np
from PIL import Image
from render_review import (
    BY_KEY,
    CVD,
    FLAVORS,
    OUT,
    PAPER,
    ROOT,
    ROWS,
    TWENTY,
    simulate,
    tile,
)


def reader(file):
    with (ROOT / file).open() as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    assert reader("registry.csv") == [{k: str(v) for k, v in r.items()} for r in ROWS]
    codes = reader("aprs-crosswalk.csv")
    assert {(r["table"], r["code"]) for r in codes} == set(
        itertools.product("PA", map(chr, range(33, 127)))
    )
    incidents = reader("incident-crosswalk.csv")
    assert len({r["catalog_code"] for r in incidents}) == len(incidents)
    assert all(r["scribe_key"] in BY_KEY for r in codes + incidents if r["scribe_key"])
    assert len({r["review_id"] for r in ROWS}) == len(BY_KEY) == len(ROWS) == 241
    canonical = [r for r in ROWS if r["presentation"] == "canonical"]
    assert len({r["draft_value"] for r in canonical}) == len(canonical) == 129
    assert all(r["draft_value"].startswith("D-") == (r in canonical) for r in ROWS)
    assert all(not r["draft_value"] for r in ROWS if r["source"] == "APRS")
    assert all(512 <= r["legacy_use"] <= 560 for r in ROWS)
    assert len(set(TWENTY)) == 20 and len(ROWS[:49]) == 49
    collisions = defaultdict(set)
    tested = 0
    cvds = 0
    for flavor in FLAVORS:
        for start in range(0, len(ROWS), 20):
            stem = f"{flavor.lower()}-{1 + start // 20:02}"
            color = Image.open(OUT / f"{stem}-color.png").convert("RGB")
            mono = Image.open(OUT / f"{stem}-mono.png")
            assert mono.mode == "1" and mono.size == color.size and color.width == 500
            for name, mat in CVD.items():
                actual = Image.open(OUT / f"{stem}-{name}.png").convert("RGB")
                assert np.array_equal(actual, simulate(color, mat))
                cvds += 1
        for size, mode, theme in itertools.product((13, 26), ("mono", "color"), PAPER):
            by_image = defaultdict(list)
            for key in BY_KEY:
                im = tile(key, flavor, mode, theme, size)
                assert im.size == (size, size) and len(im.getcolors(size**2)) >= 2
                if mode == "mono":
                    assert len(im.getcolors(size**2)) == 2
                if BY_KEY[key]["presentation"] == "canonical":
                    by_image[im.tobytes()].append(key)
                elif BY_KEY[key]["presentation"] == "alias":
                    assert (
                        im.tobytes()
                        == tile(
                            BY_KEY[key]["canonical_key"], flavor, mode, theme, size
                        ).tobytes()
                    )
                tested += 1
            for group in by_image.values():
                for pair in itertools.combinations(sorted(group), 2):
                    collisions[pair].add(f"{flavor}/{mode}/{theme}/{size}")
    buf = StringIO()
    cw = csv.writer(buf, lineterminator="\n")
    cw.writerow(["id_a", "id_b", "identical_in_n_conditions", "conditions"])
    for (a, b), conditions in sorted(collisions.items()):
        cw.writerow([a, b, len(conditions), " ".join(sorted(conditions))])
    file = ROOT / "recognition-collisions.csv"
    if args.write:
        file.write_text(buf.getvalue())
    else:
        assert file.read_text() == buf.getvalue()
    print(
        tested,
        "icon cells,",
        cvds,
        "simulated contact sheets,",
        len(collisions),
        "pairs of pixel-identical identities",
    )
    print(Counter(r["disposition"] for r in codes))
    print(sorted(collisions)[:15])


if __name__ == "__main__":
    main()
