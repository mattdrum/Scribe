"""Check complete animation cards against independently specified RGB frames on three readers."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import gi
from PIL import Image

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scribe"))
from scribe import format as F, render


def rasterize(svg):
    loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
    loader.write(svg.encode())
    loader.close()
    buf = loader.get_pixbuf()
    mode = "RGBA" if buf.get_has_alpha() else "RGB"
    size = (buf.get_width(), buf.get_height())
    image = Image.frombytes(mode, size, buf.get_pixels(), "raw", mode, buf.get_rowstride())
    if mode == "RGBA":
        assert image.getchannel("A").getextrema() == (255, 255), "expected an opaque canvas"
    return image.convert("RGB")


def golden_digest(size, translation):
    # Hand-specified paint coverage on the integer grid, independent of all readers.
    dx, dy = translation
    image = Image.new("RGB", size, "white")
    for color, (left, top, right, bottom) in [
        ("red", (3, 3, 8, 6)), ("blue", (4, 9, 15, 11)), ("blue", (13, 10, 15, 16))
    ]:
        image.paste(color, (left + dx, top + dy, right + dx, bottom + dy))
    image.paste("#008000", (35, 18, 43, 23))  # following D chunk, outside the object
    return hashlib.sha256(image.tobytes()).hexdigest()


def check_frame(label, image, size, expected_hash):
    assert image.size == size, (label, image.size)
    actual = hashlib.sha256(image.tobytes()).hexdigest()
    assert actual == expected_hash, (label, actual, expected_hash)


def check(native_cli, wasm_path):
    vectors = json.loads((HERE / "animation-tracks.json").read_text())
    wasm = json.loads(subprocess.check_output(["node", HERE / "render-animation-wasm.mjs", wasm_path]))
    assert {card["name"] for card in vectors["cards"]} == {"color", "reveal", "mixed", "unassigned"}
    ticks = vectors["ticks"]
    assert ticks == [0, 10, 30, 50, 90, 110, 120]
    size = tuple(vectors["canvas"])
    for name, frame in vectors["frames"].items():
        assert golden_digest(size, frame["translation"]) == frame["rgb_sha256"], name
    assert vectors["notices"] == []
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "card.sbrd"
        svg = Path(tmp) / "native.svg"
        for card in vectors["cards"]:
            name = card["name"]
            raw = bytes.fromhex(card["stream_hex"])
            source.write_bytes(raw)
            doc = F.decode(raw)
            assert not doc.warnings and not doc.undecodable, name
            assert [c.type for c in doc] == ["H", "A", "D", "D"], name
            assert F.encode(doc) == raw, name
            tracks = [("TRACK", 1, tr["property"], tr["ease"], [tuple(k) for k in tr["keys"]])
                      for tr in card["tracks"]]
            assert doc[1].ops == [("TIMELINE", 150, 10, 0), *tracks], name
            for tick, frame, web in zip(ticks, card["expected_frames"], wasm[name], strict=True):
                expected = vectors["frames"][frame]["rgb_sha256"]
                t = tick / 100
                info = {}
                surface = render.render_png(doc, t=t, info=info)
                assert info["notices"] == vectors["notices"], (name, tick, info["notices"])
                check_frame((name, tick, "Python"), render.surface_to_pil(surface), size, expected)
                cli = subprocess.run([native_cli, source, svg, str(t), "0"], check=True, capture_output=True, text=True)
                # render_cli prints the canvas size followed by a line for each notice.
                assert cli.stdout.splitlines() == [f"{size[0]}x{size[1]}"], (name, tick, cli.stdout)
                check_frame((name, tick, "Rust"), rasterize(svg.read_text()), size, expected)
                assert web["notices"] == vectors["notices"], (name, tick, web["notices"])
                check_frame((name, tick, "WASM"), rasterize(web["svg"]), size, expected)
    print(f"{len(vectors['cards'])} cards × {len(ticks)} frames × 3 readers matched the RGB goldens without notices.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native_cli", type=Path)
    parser.add_argument("wasm", type=Path)
    args = parser.parse_args()
    check(args.native_cli.resolve(), args.wasm.resolve())
