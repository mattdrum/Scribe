"""Measure actual review paint against the two corresponding issued/pilot predecessor rasters."""

import argparse
import csv
from functools import lru_cache
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from render_review import (
    BY_KEY,
    FLAVORS,
    INK,
    PAPER,
    ROOT,
    ROWS,
    font,
    site,
    themes,
    tile,
)


def baselines():
    output = {}
    for boxed, name in ((False, "visibility.csv"), (True, "boxed-visibility.csv")):
        with (site.OUT / name).open() as src:
            for r in csv.DictReader(src):
                if r["stage"] not in ("Issued", "C2"):
                    continue
                index = (
                    int(r["id"]),
                    r["theme"],
                    r["background"],
                    r["weight"],
                    int(r.get("size", 13)),
                    boxed,
                )
                output[index] = max(output.get(index, 0), int(r["pixels_at_least_3"]))
    return output


MAPS = site.bases()


@lru_cache(maxsize=256)
def ground(sid, name):
    x, y = (sid * 13) % 52 + 6, (sid * 17) % 52 + 6
    image = MAPS[name].crop((x, y, x + site.SIDE, y + site.SIDE))
    color = (
        "#"
        + bytes(
            np.median(np.asarray(image)[26:38, 26:38], axis=(0, 1)).astype("uint8")
        ).hex()
    )
    return image, color


@lru_cache(maxsize=10000)
def badge(key, flavor, mode, theme, size, width, under, boxed):
    r = BY_KEY[key]
    if r["presentation"] == "alias":
        return badge(r["canonical_key"], flavor, mode, theme, size, width, under, boxed)
    if flavor == "Clean" and mode == "color" and key.startswith("wp."):
        th = "modern" if theme == "light" else "dark"
        fn = site.fixed_proof if boxed else site.proof
        args = () if boxed else (size,)
        image = fn(r["legacy_use"], "Compound", th, *args, width, under)
        return image[0] if boxed else image
    # A legend cell has a square knockout. The map version includes the outer casing
    # beyond nominal glyph size, as in #101. Only this badge is composited on the crop.
    side = 13 if boxed else round(size * 1.36)
    paper = max((PAPER[theme], INK[theme]), key=lambda c: themes.contrast(c, under))
    paint = Image.new("RGBA", (side, side), paper)
    # Paint the intrinsic category contour inside the terrain-responsive casing.
    inset = 2 if boxed else max(1, round(size * 0.12))
    inner = side - 2 * inset
    polarity = "#f9f9f9" if paper == INK["light"] else "#141414"
    mark = tile(
        key,
        flavor,
        mode,
        theme,
        inner,
        width={3: 1.7, 4: 2.3, 8: 4.0}[width],
        underlay=polarity,
    )
    if boxed:
        # The tiny key has a two-device-pixel surround. Choose the interior polarity
        # against the sampled map color, keeping semantics and frame geometry identical.
        reverse = "#141414" if polarity == "#f9f9f9" else "#f9f9f9"
        alt = tile(
            key,
            flavor,
            mode,
            theme,
            inner,
            width={3: 1.7, 4: 2.3, 8: 4.0}[width],
            underlay=reverse,
        )
        fill = Image.new("RGB", (inner, inner), under)
        mark = max(
            (mark, alt), key=lambda version: site.contrast_counts(version, fill)[1]
        )
    paint.paste(mark, (inset, inset))
    image = Image.new("RGBA", (site.SIDE, site.SIDE))
    image.paste(paint, ((site.SIDE - side) // 2, (site.SIDE - side) // 2))
    return image


def run(path):
    floors = baselines()
    assert len(floors) == 49 * 2 * 4 * 3 * 4
    failed = total = 0
    minimum = None
    with path.open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            (
                "review_row",
                "flavor",
                "mode",
                "cases",
                "regressions",
                "worst_delta",
                "issued_or_C2",
                "rendered",
                "theme",
                "terrain",
                "stroke",
                "size",
                "boxed",
            )
        )
        for r, flavor, mode in product(ROWS, FLAVORS, ("color", "mono")):
            count = bad = 0
            worst = None
            for theme, name, (weight, width), (size, boxed) in product(
                PAPER,
                MAPS,
                site.WEIGHTS,
                [(k, False) for k in site.SIZES] + [(13, True)],
            ):
                sid = r["legacy_use"]
                bg, under = ground(sid, name)
                floor = floors[
                    sid,
                    "modern" if theme == "light" else "dark",
                    name,
                    weight,
                    size,
                    boxed,
                ]
                mark = badge(
                    r["scribe_key"], flavor, mode, theme, size, width, under, boxed
                )
                if boxed:
                    l, t, h, b = mark.getbbox()
                    assert max(h - l, b - t) <= 13
                rendered = Image.alpha_composite(bg.convert("RGBA"), mark).convert(
                    "RGB"
                )
                _, area = site.contrast_counts(rendered, bg)
                case = (area - floor, floor, area, theme, name, weight, size, boxed)
                worst = min(worst, case) if worst else case
                bad += area < floor
                count += 1
            writer.writerow((r["review_id"], flavor, mode, count, bad, *worst))
            minimum = min(minimum, worst[0]) if minimum is not None else worst[0]
            failed += bad
            total += count
    assert total == 241 * 4 * 2 * 2 * 4 * 3 * 4
    print(f"{total} comparisons, {failed} regressions; minimum margin {minimum} pixels")
    return failed


def examples():
    """A readable crop of the same placements and scales measured by run()."""
    subjects = [
        "wp.hotel",
        "wp.fire_truck",
        "wp.yagi",
        "wp.repeater",
        "incident.aad",
        "aprs.p.21",
    ]
    cells = ((13, True), (26, False))
    sheet = Image.new("RGB", (560, 32 + len(subjects) * 106), PAPER["light"])
    d = ImageDraw.Draw(sheet)
    for j, flavor in enumerate(FLAVORS):
        d.text((116 + j * 110, 6), flavor, font=font(13, True), fill=INK["light"])
    for i, key in enumerate(subjects):
        row = BY_KEY[key]
        y = 32 + i * 106
        name = tuple(MAPS)[i % 4]
        theme = tuple(PAPER)[i % 2]
        d.text((4, y + 2), row["review_id"], font=font(12, True), fill=INK["light"])
        d.text((4, y + 20), name + " / " + theme, font=font(10), fill=INK["light"])
        bg, under = ground(row["legacy_use"], name)
        for j, flavor in enumerate(FLAVORS):
            for k, mode in enumerate(("color", "mono")):
                for m, (size, boxed) in enumerate(cells):
                    mark = badge(key, flavor, mode, theme, size, 4, under, boxed)
                    pic = Image.alpha_composite(bg.convert("RGBA"), mark).crop(
                        (7, 7, 57, 57)
                    )
                    sheet.paste(pic, (110 + j * 110 + m * 51, y + k * 51))
    sheet.save(ROOT / "sheets" / "terrain-examples.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "terrain-visibility.csv")
    parser.add_argument(
        "--examples", action="store_true", help="regenerate the terrain sample sheet"
    )
    args = parser.parse_args()
    if args.examples:
        examples()
    raise SystemExit(bool(run(args.output)))
