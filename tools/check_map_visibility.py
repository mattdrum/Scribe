"""Check completeness and both baseline comparisons in the freshly rendered ledgers."""
import csv
from collections import defaultdict
from itertools import product
from pathlib import Path

from render_map_site import OUT, SIZES, THEMES, WEIGHTS, bases


def check(filename, sizes):
    cells = defaultdict(dict)
    with (OUT / filename).open() as stream:
        for row in csv.DictReader(stream):
            key = (int(row["id"]), row["theme"], row["background"], row["weight"], int(row.get("size", 13)))
            assert row["stage"] not in cells[key], (key, row["stage"])
            cells[key][row["stage"]] = int(row["pixels_at_least_3"])
    expected = set(product(range(512, 561), THEMES, bases(), [w for w, _ in WEIGHTS], sizes))
    assert set(cells) == expected, (filename, set(cells) ^ expected)
    for key, areas in cells.items():
        assert set(areas) == {"Issued", "C2", "Compound"}
        assert areas["Compound"] >= max(areas["Issued"], areas["C2"]), (key, areas)


if __name__ == "__main__":
    check("visibility.csv", SIZES)
    check("boxed-visibility.csv", (13,))

