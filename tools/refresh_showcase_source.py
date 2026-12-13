#!/usr/bin/env python3
"""Update the native showcase tiles from the actual committed gallery files.

The Night Field backdrop and unpriced Lunar Net illustration are hand-authored.
Only the marked blocks are generated. Gallery prices are .sbrd file lengths;
the shared board inset measures its offline replay fixtures.
"""
from __future__ import annotations

from hashlib import sha256
import argparse
import json
from pathlib import Path
import re
import tempfile
from types import SimpleNamespace

from scribe.asm import assemble, dis_ops
from scribe.builder import Builder
from scribe.format import FILE_MAGIC, decode
from scribe.svgio import SvgCompiler, to_svg
from scribe.tiles import configure

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "docs/media/readme-v2"
SOURCE = MEDIA / "front-art/showcase.scribe-asm"
BOARD = ROOT / "docs/research/shared-board"

# Reserve only the empty footer space to the right of the existing copy.
BOARD_BOX = (1848, 1980, 1506, 255)

# Panel rectangle in native coordinates; the illustration is aspect fitted inside.
TILES = (
    ("route", "MAPPING", (126, 459, 1035, 804)),
    ("ics213", "FORMS", (1203, 459, 603, 804)),
    (None, "CUSTOM DESIGNS", (1848, 459, 750, 804)),
    ("model-3d", "3D MODELS", (2640, 459, 714, 804)),
    ("schematic", "SCHEMATICS", (126, 1314, 912, 624)),
    ("dimensions", "DIMENSIONED DRAWINGS", (1080, 1314, 507, 624)),
    ("chart", "GRAPHS & CHARTS", (1629, 1314, 825, 624)),
    ("qsl", "QSL & LOGGING", (2496, 1314, 858, 624)),
    ("audio", "MIDI AUDIO", (126, 1980, 540, 255)),
)


def replace_block(source, marker, replacement):
    start, end = f"; generated {marker}:start\n", f"; generated {marker}:end\n"
    before, middle = source.split(start)
    _, after = middle.split(end)
    return before + start + replacement + end + after


def vector_tile(doc, panel, slug):
    svg = to_svg(doc, hershey_paths=True)
    compiler = SvgCompiler(svg, scale=3, detect_splines=False)
    if any(el.tag.rsplit("}", 1)[-1] not in {
        "svg", "g", "defs", "linearGradient", "radialGradient", "stop", "path",
        "rect", "circle", "ellipse", "line", "polyline", "polygon"
    } or el.get("clip-path") for el in compiler.root.iter() if isinstance(el.tag, str)):
        raise ValueError(f"{slug}: tile export includes geometry the SVG importer cannot preserve")
    compiler.b.pal = panel.pal
    compiler.compile()
    return compiler.b.cur.ops, compiler.b.w, compiler.b.h


def board_metrics():
    """Measure the actual serialized replay vectors, not rounded transport estimates."""
    session = json.loads((BOARD / "session.json").read_text())
    hide = json.loads((BOARD / "ref_hide.json").read_text())
    roster = json.loads((BOARD / "roster.json").read_text())

    def stream_size(item):
        size = len(bytes.fromhex(item["stream_hex"]))
        if size != item["bytes"]:
            raise ValueError("shared board stream length disagrees with its fixture")
        return size

    turns = session["objects"]
    if len(turns) != 10:
        raise ValueError("the shared board showcase describes a ten-turn fixture")
    snapshot = stream_size(session["prices"]["snapshot"])
    join = session["late_join"]
    late_join = sum((snapshot, len(bytes.fromhex(join["request_hex"])),
                     stream_size(join["receipt"])))
    hide_ref = len(bytes.fromhex(hide["entry_hex"]))
    if late_join != join["snapshot_service_B"] or hide_ref != hide["entry_bytes"]:
        raise ValueError("shared board byte labels disagree with the replay fixture")
    for entries in (roster["assignments"], [event["message"] for event in roster["events"]
                                             if event["kind"] == "assign"]):
        if not entries or set(map(stream_size, entries)) != {roster["assignment_bytes"]}:
            raise ValueError("shared board join assignment price disagrees with its streams")
    return dict(ten_turns=sum(map(stream_size, turns)), snapshot=snapshot, late_join=late_join,
                hide_ref=hide_ref, hide_object=stream_size(next(
                    item for item in turns if item["key"] == "author-hide")),
                join_assignment=roster["assignment_bytes"])


def draw_board(panel):
    prices = board_metrics()
    x, y, w, h = BOARD_BOX
    panel.rect(x, y, w, h, r=22, fill="#15282f", stroke="#48786e", width=2)
    panel.text(x+34, y+48, "SHARED BOARD", font=1, size=24,
               align="l", tcolor="#9cbfb2", width=2)
    panel.text(x+w-34, y+48, "OFFLINE REPLAY / STREAM BYTES", font=0, size=20,
               align="r", tcolor="#9cbfb2", width=2)
    labels = (
        ("TEN TURNS", "ten_turns"), ("SNAPSHOT", "snapshot"), ("LATE JOIN", "late_join"),
        ("HIDE REF ENTRY", "hide_ref"), ("HIDE OBJECT", "hide_object"),
        ("JOIN ASSIGNMENT", "join_assignment"),
    )
    for index, (label, key) in enumerate(labels):
        left = x+34+(index % 3)*488
        by = y+121+(index // 3)*66
        panel.text(left, by, label, font=0, size=21, align="l", tcolor="#edf6f0", width=2)
        panel.text(left+427, by, f"{prices[key]} B",
                   font=1, size=24, align="r", tcolor="#ffcb74", width=2)
    panel.text(x+w-34, y+229, "EXCLUDES KNOWN ROOT AND ANNOUNCEMENT", font=0, size=17,
               align="r", tcolor="#9cbfb2", width=2)


def refresh(source):
    rows = {row["id"]: row for row in json.loads((MEDIA / "examples.json").read_text())["examples"]}
    panel = Builder(3480, 2280)
    # Existing hand-authored palette highest slot is 147.
    panel.pal.next = 148
    labels = []
    ops = []
    records = []
    for slug, heading, (x, y, w, h) in TILES:
        panel.rect(x, y, w, h, r=36 if slug != "audio" else 22, fill="#15282f",
                   stroke="#48786e", width=2)
        title_size = 24 if slug != "dimensions" else 16
        panel.text(x+34, y+62 if slug != "audio" else y+48, heading,
                   font=1, size=title_size, align="l", tcolor="#9cbfb2", width=2)
        if slug is None:
            continue
        row = rows[slug]
        (path,) = row["source"]
        if row["art"] != path:
            raise ValueError(f"{slug}: image and measured file must match")
        raw = (ROOT / path).read_bytes()
        if not raw.startswith(FILE_MAGIC):
            raise ValueError(f"{slug}: expected a native .sbrd file")
        label = f"{len(raw):,} B"
        panel.text(x+w-34, y+62 if slug != "audio" else y+48, label,
                   font=1, size=24, align="r", tcolor="#ffcb74", width=2)
        labels.append((slug, path, len(raw)))
        ops.extend(dis_ops(panel.cur.ops, ""))
        panel.cur.ops.clear()
        # Export the exact native source through the receiver and recompile its vector
        # appearance at 3x internal precision, not a screenshot pasted into the poster.
        doc = decode(raw, policy="reject")
        if slug == "route":
            # MAPVIEW clips receiver-rendered land geometry. Preserve the native map
            # and its waypoint/route records instead of flattening an SVG export.
            drawing, refs = doc
            header = SimpleNamespace(**doc.canvas)
            remap = {o[1] + 1: panel.color(tuple(o[2:])) for o in header.ops if o[0] == "COLOR"}
            if len(remap) != len(header.ops) or [c.type for c in doc] != ["D", "r"]:
                raise ValueError("route: unexpected chunk or palette")
            draw_ops = [("FILL", remap[header.bg]), ("STROKE", 0),
                        ("RECT", (0, 0), header.w, header.h)]
            for op in drawing.ops:
                if op[0] in ("FILL", "STROKE", "TCOLOR"):
                    op = (op[0], remap.get(op[1], op[1]))
                draw_ops.append(op)
            records = [".chunk r {}", *dis_ops(refs.ops, "")]
            art_w, art_h = header.w, header.h
        else:
            draw_ops, art_w, art_h = vector_tile(doc, panel, slug)
        top = 91 if slug != "audio" else 66
        avail_w, avail_h = w-56, h-top-26
        scale = int(1024 * min(avail_w / art_w, avail_h / art_h))
        tx = round(x + (w-art_w*scale/1024) / 2)
        ty = round(y + top + (avail_h-art_h*scale/1024) / 2)
        ops.extend([f"; {slug}: {path} · file SHA-256 {sha256(raw).hexdigest()}",
                    "PUSH", f"CLIPRECT ({x+22}, {y+top}), {w-44}, {avail_h}",
                    f"TRANSLATE {tx}, {ty}", f"MATRIX {scale}, 0, 0, {scale}, 0, 0",
                    "ALPHA 255", "FILL 0", "STROKE 0", "DASH ()", "CAPJOIN 0", "TALIGN 0"])
        ops.extend(dis_ops(draw_ops, ""))
        ops.append("POP")
    panel.text(735, 2077, "Send the instructions, not the image.",
               font=1, size=34, width=4, tcolor="#edf6f0", align="l")
    panel.text(735, 2145, "Labels are SCRIBE file sizes, not airtime.",
               font=0, size=24, width=2, tcolor="#9cbfb2", align="l")
    panel.text(735, 2204, "The receiver draws the route over its own basemap.",
               font=0, size=24, width=2, tcolor="#9cbfb2", align="l")
    draw_board(panel)
    ops.extend(dis_ops(panel.cur.ops, ""))
    palette = "\n".join(dis_ops(panel.pal.ops, "  ")) + "\n"        # inside the header canvas
    source = replace_block(source, "gallery palette", palette)
    source = replace_block(source, "gallery tiles", "\n".join(ops) + "\n")
    source = replace_block(source, "route records", "\n".join(records) + "\n")
    raw = assemble(source)
    return re.sub(r"^; SCRIBE assembly \(\d+ bytes\)", f"; SCRIBE assembly ({len(raw)} bytes)", source), labels


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as cache:
        configure(online=False, cache=Path(cache))
        original = SOURCE.read_text()
        artwork, labels = refresh(original)
    if args.check and original != artwork:
        cli.error("stale showcase tiles: run tools/refresh_showcase_source.py")
    if not args.check:
        SOURCE.write_text(artwork)
    for slug, path, size in labels:
        print(f"{slug}: {size} B ({path})")
    for metric, size in board_metrics().items():
        print(f"board {metric}: {size} B")


if __name__ == "__main__":
    main()
