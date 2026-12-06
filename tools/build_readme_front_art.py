#!/usr/bin/env python3
"""Rebuild the README hero and showcase from their committed native assembly."""
import argparse
import tempfile
from pathlib import Path

from scribe.asm import assemble
from scribe.format import FILE_MAGIC, decode, as_file
from scribe.render import render_png
from scribe.tiles import configure

ROOT = Path(__file__).resolve().parents[1]
HERO = Path("samples/hero")
ART = Path("docs/media/readme-v2/front-art")
BRANDING = ART.parent / "branding"


def build(dest, stem, asm, renders):
    raw = assemble((ROOT / asm).read_text())
    if not raw.startswith(FILE_MAGIC):
        raise ValueError(f"{asm} must declare file form")
    doc = decode(raw, policy="reject")
    (dest / stem.with_suffix(".sbrd")).write_bytes(raw)
    for path, size in renders:
        render_png(doc, str(dest / path), size=size)
    return raw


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
