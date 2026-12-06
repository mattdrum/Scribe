"""Compare stock examples with ADR 0047 in an isolated Python receiver instance."""

import argparse
import csv
import subprocess
from tempfile import TemporaryDirectory
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import ImageChops

from scribe import format as F, render
from scribe.builder import Builder
from scribe import stdlib, mapsyms


class Approved(render.Interpreter):
    def fresh_state(self):
        state = super().fresh_state()
        state["width"] = 1
        return state


def pixels(doc, page, receiver, t):
    be = render.CairoBackend()
    it = receiver(be, page=page, t=t)
    it.run(doc)
    return render.surface_to_pil(
        be.surface
    ) if be.surface is not None else None, "; ".join(it.notices)


def difference(old, new):
    diff = ImageChops.difference(old, new)
    mask = diff.convert("L", matrix=(1, 1, 1, 0))
    return mask.width * mask.height - mask.histogram()[0], ",".join(
        map(str, diff.getbbox() or ())
    )


def native_difference(binary, data, page, t):
    import gi

    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf

    with TemporaryDirectory() as temp:
        input = Path(temp) / "input.sbrd"
        target = Path(temp) / "scene.svg"
        input.write_bytes(data)
        scenes = []
        for cli in binary:
            subprocess.run(
                [cli, input, target, str(t), str(page)], check=True, capture_output=True
            )
            scenes.append(target.read_bytes())
        if scenes[0] == scenes[1]:
            return 0, ""
        images = []
        for scene in scenes:
            loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
            loader.write(scene)
            loader.close()
            buf = loader.get_pixbuf()
            mode = "RGBA" if buf.get_has_alpha() else "RGB"
            images.append(
                Image.frombytes(
                    mode,
                    (buf.get_width(), buf.get_height()),
                    buf.get_pixels(),
                    "raw",
                    mode,
                    buf.get_rowstride(),
                ).convert("RGB")
            )
        return difference(*images)


def compare(job):
    name, data, binary = job
    try:
        doc = F.decode(data)
    except F.ScribeReject as exc:
        native = native_difference(binary, data, 0, 0) if binary else ("", "")
        return [[name, 0, 0, 0, 0, 0, "", *native, "Rejected by Python: " + str(exc)]]
    rows = []
    # Inspect authored keys and the middle of each interpolation interval as well as t=0.
    ticks = {0}
    for c in doc:
        if c.type == "A":
            for op in c.ops:
                if op[0] == "TRACK":
                    ticks.update(tick for tick, _ in op[-1])
    ordered = sorted(ticks)
    times = sorted(
        {v / 100 for v in ordered}
        | {(a + b) / 200 for a, b in zip(ordered, ordered[1:])}
    )
    for page in sorted({0} | {c.page for c in doc if c.type == "G"}):
        for t in times:
            old, note = pixels(doc, page, render.Interpreter, t)
            new, _ = pixels(doc, page, Approved, t)
            native = native_difference(binary, data, page, t) if binary else ("", "")
            if old is None and new is None:
                rows.append(
                    [
                        name,
                        page,
                        t,
                        0,
                        0,
                        0,
                        "",
                        *native,
                        note or "No standalone canvas",
                    ]
                )
            else:
                count, box = difference(old, new)
                rows.append(
                    [name, page, t, old.width, old.height, count, box, *native, note]
                )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "--native",
        nargs=2,
        metavar=("WIDTH2_CLI", "WIDTH1_CLI"),
        help="also compare the two Rust render_cli builds",
    )
    args = parser.parse_args()
    jobs = [
        (str(p), p.read_bytes())
        for base in (
            "samples",
            "scribe/samples",
            "app/web/examples",
            "docs/review/icon-pilot",
        )
        for p in sorted(Path(base).rglob("*.sbrd"))
    ]
    for sid in sorted(set(stdlib.STDLIB) | set(mapsyms.SYMBOLS)):
        b = Builder(128, 128, bg="white")
        b.use(sid, 64, 64)
        jobs.append((f"USE {sid}", F.encode(b.build())))
    with (
        args.out.open("w", newline="") as output,
        ProcessPoolExecutor(max_workers=3) as pool,
    ):
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(
            [
                "source",
                "page",
                "time_s",
                "width_px",
                "height_px",
                "changed_pixels",
                "changed_bbox_xyxy",
                "native_changed_pixels",
                "native_bbox_xyxy",
                "receiver_notice",
            ]
        )
        for rows in pool.map(
            compare, ((n, data, args.native) for n, data in jobs), chunksize=1
        ):
            writer.writerows(rows)
            output.flush()


if __name__ == "__main__":
    main()
