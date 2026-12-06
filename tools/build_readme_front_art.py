#!/usr/bin/env python3
"""Rebuild the README hero and showcase from their committed native assembly."""
import argparse
import tempfile
from pathlib import Path
from unittest.mock import patch

from scribe.asm import assemble
from scribe.format import FILE_MAGIC, decode, as_file
from scribe import render
from scribe.tiles import configure

from slim_readme_showcase import pack as pack_showcase

ROOT = Path(__file__).resolve().parents[1]
HERO = Path("samples/hero")
ART = Path("docs/media/readme-v2/front-art")
BRANDING = ART.parent / "branding"


def build(dest, stem, asm, renders):
    source = (ROOT / asm).read_text()
    raw = pack_showcase(source)[1] if stem == ART / "showcase" else assemble(source)
    if not raw.startswith(FILE_MAGIC):
        raise ValueError(f"{asm} must declare file form")
    doc = decode(raw, policy="reject")
    (dest / stem.with_suffix(".sbrd")).write_bytes(raw)
    for path, size in renders:
        render_art(doc, dest / path, size)
    return raw


def render_art(doc, path, size):
    # These offline arts use only bundled public-domain Natural Earth.
    # Keep the acknowledgement in About and never suppress third-party credits.
    if any((op[-1] & 15) not in (0, 2) for c in doc for op in c.ops if op[0] == "MAPVIEW"):
        raise ValueError(f"{path}: third-party tiles are not allowed in front art")
    pixels = size[0] * size[1]
    if pixels > 4640 * 3040:
        raise ValueError(f"{path}: exceeds the offline artwork export limit")
    info = {}
    # Fixed-size trusted offline authoring, without changing app receiver limits.
    with patch.object(render.Interpreter, "paint_attributions", lambda self: None, create=True), \
         patch.object(render, "OFFSCREEN_PIXEL_LIMIT", max(render.OFFSCREEN_PIXEL_LIMIT, pixels)):
        render.render_png(doc, str(path), size=size, info=info)
    if any(info[k] for k in ("warnings", "incomplete", "notices")):
        raise ValueError(f"{path}: incomplete render: {info}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        dest = Path(directory)
        for path in (ART, HERO, BRANDING):
            (dest / path).mkdir(parents=True)
        configure(online=False, cache=dest / "no-tiles")
        raw = build(dest, HERO / "hero", HERO / "hero.asm", [(HERO / "hero.png", (888, 533))])
        (dest / HERO / "hero.hex").write_text(
            "".join(f"{i:04x}  {raw[i:i+16].hex(' ')}\n" for i in range(0, len(raw), 16))
        )
        build(dest, ART / "showcase", ART / "showcase.scribe-asm", [
            (ART / "showcase.png", (1160, 760)), (ART / "showcase-4x.png", (4640, 3040)),
        ])
        for name in ("scribe", "quill"):
            path = BRANDING / f"{name}.sbrd"
            icon = as_file((ROOT / path).read_bytes())
            decode(icon, policy="reject")
            (dest / path).write_bytes(icon)
        files = [p for p in sorted(dest.rglob("*")) if p.is_file()]
        for path in files:
            target = ROOT / path.relative_to(dest)
            if args.check:
                if not target.exists() or target.read_bytes() != path.read_bytes():
                    raise SystemExit(f"Stale generated file: {path.relative_to(dest)}")
            else:
                target.write_bytes(path.read_bytes())
        print(f"Verified {len(files)} native artwork exports" if args.check else f"Built {len(files)} exports")


if __name__ == "__main__":
    main()
