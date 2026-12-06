#!/usr/bin/env python3
"""Losslessly package the authored README showcase with existing SCRIBE V1 ops.

The individual element counts are exact uncompressed op contributions, made with
the continuous drawing pen. Shared zstd matches are not assigned to elements.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
import re

from scribe.asm import assemble
from scribe.format import Pen, W, decode, encode, encode_ops, frame_chunk

SOURCE = Path(__file__).resolve().parents[1] / "docs/media/readme-v2/front-art/showcase.scribe-asm"
STYLE = {"STROKE", "FILL", "WIDTH", "FONT", "TSIZE", "TALIGN", "TCOLOR", "CAPJOIN", "DASH", "ALPHA"}
PAINT = {"STROKE", "FILL", "TCOLOR"}
EXPAND = {"P_LINES": "P_LINE", "P_QUADS": "P_QUAD", "P_TQUADS": "P_TQUAD"}


def groups(source, ops):
    """Tag the flat artwork's draw ops, retaining exact order and pen transitions."""
    drawing = False
    group = "Backdrop, linework and mark"
    previous_push = ""
    depth = None
    labels = []
    for raw in source.splitlines():
        if raw.startswith(".chunk "):
            drawing = raw.startswith(".chunk D ")
            continue
        if not drawing:
            continue
        if raw == "; generated gallery tiles:start":
            group = "Tile frames, titles and price labels"
        elif raw == "; generated gallery tiles:end":
            group = "Custom Designs / Lunar Net"
        elif match := re.match(r"; ([\w-]+): docs/media/readme-v2/", raw):
            group = f"Tile: {match[1]}"
            depth = 0
        if not raw.strip() or raw.lstrip().startswith(";"):
            continue
        if raw == "TRANSLATE 441, 156" and previous_push == "PUSH":
            labels[-1] = group = "Title and outlined lettering"
        labels.append(group)
        previous_push = raw
        if depth is not None:
            if raw == "PUSH":
                depth += 1
            elif raw == "POP":
                depth -= 1
                if depth == 0:
                    group = "Tile frames, titles and price labels"
                    depth = None
    if len(labels) != len(ops) or depth is not None:
        raise ValueError("showcase drawing is no longer the expected flat assembly")
    return list(zip(ops, labels))


def reuse_dot_grid(tagged):
    # Preserve the precise 1,344 round-capped, non-overlapping strokes and
    # their antialiasing. Refuse if the hand-authored lattice was edited.
    i = next(i for i, (o, _) in enumerate(tagged) if o == ("P_MOVE", (162, 300)))
    body = tagged[i:i + 2689]
    xy = [(162 + 69*x, 300 + 69*y) for y in range(28) for x in range(48)]
    expected = [p for x,y in xy for p in [("P_MOVE", (x, y)), ("P_LINE", (x+3, y))]]
    if [op for op, _ in body] != expected + [("P_END", 2)]:
        raise ValueError("showcase dot grid has changed")
    dot = [("P_MOVE", (162, 300)), ("P_LINE", (165, 300)), ("P_END", 2)]
    rows = ("REPEAT", 28, 0, 69, 0, [("REPEAT", 48, 69, 0, 0, dot)])
    return [*tagged[:i], (rows, body[0][1]), *tagged[i+2689:]]


def simplify(tagged):
    states, stack = {}, []
    for op, group in reuse_dot_grid(tagged):
        name = op[0]
        if name == "PUSH":
            stack.append(dict(states))
        elif name == "POP" and stack:
            states = stack.pop()
        elif name in STYLE:
            if states.get(name) == op[1:]:
                continue
            states[name] = op[1:]
        if name in EXPAND:
            # The same segments in the same path/stroke. Individual segment
            # opcodes compress better on this artwork than the chain mix.
            yield from (((EXPAND[name], item), group) for item in op[1])
        else:
            yield op, group


def compact_palette(header, tagged):
    definitions = {op[1]: op for op in header.ops}
    if any(op[0] not in {"COLOR", "COLORA", "LINGRAD", "RADGRAD"} for op in header.ops):
        raise ValueError("unexpected showcase header palette")
    direct = Counter(op[1]-1 for op, _ in tagged if op[0] in PAINT)
    used = {header.bg-1, *direct}
    while (extra := {
        p-1 for k in used & definitions.keys()
        if definitions[k][0] in ("LINGRAD", "RADGRAD") for _, p in definitions[k][-1]
    }) - used:
        used |= extra
    order = sorted(used & definitions.keys(), key=lambda k: (-direct[k], k))
    remap = {slot: i for i, slot in enumerate(order, 16)}

    def ref(old):
        return remap.get(old-1, old-1)+1

    palette = []
    for op in header.ops:
        name, old, *args = op
        if old not in remap:
            continue
        if name in ("LINGRAD", "RADGRAD"):
            args[-1] = [(off, ref(paint)) for off, paint in args[-1]]
        palette.append((name, remap[old], *args))
    new = [((op[0], ref(op[1])) if op[0] in PAINT else op, group) for op, group in tagged]
    return replace(header, bg=ref(header.bg), ops=palette), new


def pack(source):
    base = assemble(source)
    doc = decode(base, policy="reject")
    if [c.type for c in doc] != ["H", "D", "r"]:
        raise ValueError("showcase must have H, D and r chunks")
    h, d, r = doc
    before = groups(source, d.ops)
    header, after = compact_palette(h, list(simplify(before)))
    doc[:] = [header, replace(d, ops=[op for op, _ in after]), r]
    result = encode(doc, compress="robust")
    decoded = decode(result, policy="reject")
    if any(frame_chunk(c, cmode=0) != frame_chunk(a, cmode=0) for c,a in zip(decoded,doc)) or len(decoded) != len(doc):
        raise ValueError("compressed showcase failed exact logical round trip")
    if len(result) > 20_000:
        raise ValueError(f"showcase exceeds 20,000 B: {len(result):,} B")
    return base, result, before, after


def contributions(tagged):
    pen = Pen()
    result = defaultdict(int)
    for op, group in tagged:
        w = W()
        encode_ops([op], w, pen)
        result[group] += len(w.b)
    return result


def report(base, result, before, after):
    print("Exact on-disk bytes (raw → compressed):")
    for typ, n, m in zip(("H", "D", "r"), decode(base), decode(result)):
        print(f"  {typ}: {len(frame_chunk(n)):,} → {len(frame_chunk(m)):,}")
    for data in (base, result):
        sizes = sum(len(frame_chunk(c)) for c in decode(data))
        print(f"  file/version header: {len(data)-sizes} B; total: {len(data):,} B")
    print("Exact uncompressed D op contributions (before → after):")
    left,right = contributions(before),contributions(after)
    for group in left:
        print(f"  {group}: {left[group]:,} → {right[group]:,} B")
    print(f"  total D ops: {sum(left.values()):,} → {sum(right.values()):,} B (excludes pass and frame)")
    print("  hero: 0 → 0 B (separate 1,014 B file, not embedded)")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--measure", action="store_true", required=True)
    cli.parse_args()
    report(*pack(SOURCE.read_text()))


if __name__ == "__main__":
    main()
