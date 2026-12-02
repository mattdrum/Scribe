"""Rendering / stream helpers."""
from ..builder import Builder
from .. import format as F
from ..render import render_png
from .expand import expand


def doc_from_ops(w, h, ops, bg="white"):
    b = Builder(w, h, bg=bg)
    b.cur.ops.extend(ops)
    return b.build()


def render_schem(s, w, h, path, scale=2.0, extra_ops=()):
    ops, e = expand(s)
    doc = doc_from_ops(w, h, list(extra_ops) + ops)
    render_png(doc, path, scale=scale)
    return e
