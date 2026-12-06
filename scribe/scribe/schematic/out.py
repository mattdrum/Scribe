"""Rendering / stream helpers."""
from ..builder import Builder
from .. import themes
from ..render import render_png
from .expand import expand


def doc_from_ops(w, h, ops, bg="white"):
    b = Builder(w, h, bg=bg)
    b.cur.ops.extend(ops)
    return b.build()


def render_schem(s, w, h, path, scale=2.0, extra_ops=(), *, theme="modern"):
    colors = themes.get(theme)["colors"]
    b = Builder(w, h, bg=colors["paper"])
    ink = b.color(colors["ink"])
    ops, e = expand(s, ink=ink)
    b.cur.ops.extend(extra_ops)
    b.cur.add("TCOLOR", ink)
    b.cur.ops.extend(ops)
    render_png(b.build(), path, scale=scale)
    return e
