"""Lower block placements to shared opcode fragments for native and WASM receivers."""
from difflib import SequenceMatcher
from . import blocks
from .format import Pen, W, encode_ops


def _ops(ops, pen):
    result = []
    for op in ops:
        out = W()
        encode_ops([op], out, pen)
        result.append(bytes(out.b))
    return result


def _parts(style, theme):
    """Keep page decoration independent of the style. Preserve pen state across blocks."""
    w, h = style["size"]
    cx = blocks.Ctx(w, h, theme, "compile", {})
    cx.place("page", (0, 0, w, h))
    palette = len(cx.b.pal.ops)
    pen = Pen()
    page = _ops(cx.b.pal.ops, pen)
    # Palette declarations do not move the drawing pen.
    decoration = _ops(cx.b.cur.ops, pen)
    parts = []
    for name, rect, params in style["blocks"]:
        start = len(cx.b.cur.ops)
        cx.place(name, rect, **params)
        parts.append(_ops(cx.b.cur.ops[start:], pen))
    return page, _ops(cx.b.pal.ops[palette:], Pen()), decoration, parts


def _runs(variants):
    """Split blocks at common op boundaries. Keep only varying spans theme-selectable."""
    first = variants[0]
    offsets = []
    shared = set(range(len(first)))
    for ops in variants:
        match = SequenceMatcher(None, first, ops, autojunk=False)
        positions = {i + k: j + k for i, j, length in match.get_matching_blocks() for k in range(length)}
        shared.intersection_update(positions)
        offsets.append(positions)
    cursors = [0] * len(variants)
    literal = []
    for i in sorted(shared):
        next_pos = [mapping[i] for mapping in offsets]
        if next_pos != cursors:
            if literal:
                yield b"".join(literal)
                literal.clear()
            yield [b"".join(ops[a:b]) for ops, a, b in zip(variants, cursors, next_pos)]
        literal.append(first[i])
        cursors = [j + 1 for j in next_pos]
    if literal:
        yield b"".join(literal)
    if any(pos != len(ops) for pos, ops in zip(cursors, variants)):
        yield [b"".join(ops[pos:]) for pos, ops in zip(cursors, variants)]


def lower(library):
    pool = {}
    choices = {}
    def fragment(data):
        return pool.setdefault(data, len(pool))

    def program(variants):
        ids = []
        for run in _runs(variants):
            if isinstance(run, bytes):
                ids.append(fragment(run))
            else:
                selection = tuple(fragment(data) for data in run)
                ids.append(-1 - choices.setdefault(selection, len(choices)))
        return ids

    theme_ids = sorted(map(int, library["themes"]))
    pages = {}
    for style in library["styles"].values():
        parts = [_parts(style, library["themes"][str(i)]) for i in theme_ids]
        size = "x".join(map(str, style["size"]))
        pages[size] = [[fragment(b"".join(palette)), fragment(b"".join(deco))]
                       for palette, _, deco, _ in parts]
        style["palette_program"] = program([extra for _, extra, _, _ in parts])
        style["draw_program"] = [op for block in zip(*(body for _, _, _, body in parts))
                                 for op in program(block)]
    return dict(theme_ids=theme_ids, pages=pages, fragments=[data.hex() for data in pool],
                choices=list(choices))
