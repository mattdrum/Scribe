"""Rendering a message in its thread: overlay, correction, orphan, ack (SPEC section 28.5).

A viewer holds a `refs.Store`. `render_message` returns the picture for one message, with a header strip
that says how it relates to the messages it names. The strip is receiver chrome; it is never part of
the message and it is not in the byte counts.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

from PIL import Image, ImageDraw, ImageFont

from . import format as F
from . import refs as R
from .builder import Builder
from .render import render_png, surface_to_pil

WASH_ALPHA = 120                      # parent dimmed under an overlay (of 255)
TEAL, AMBER, RED, GREY, GREEN = (13, 110, 130), (180, 100, 0), (170, 30, 30), (70, 80, 90), (30, 120, 60)


@dataclass
class View:
    image: Image.Image
    status: str                       # plain reply quote annotate orphan correction superseded ack forward
    banner: list = field(default_factory=list)
    notices: list = field(default_factory=list)
    missing: list = field(default_factory=list)       # Refs whose parent this receiver does not hold (FETCH candidates)
    refs: list = field(default_factory=list)


def _font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _canvas(doc):
    h = next((c for c in doc if c.type == "H"), None)
    return (h.w, h.h) if h is not None else (0, 0)


def _copy_doc(src, chunks):
    d = F.Doc()
    d.__dict__.update(src.__dict__)
    d[:] = chunks
    return d


def _content_chunks(doc):
    return [c for c in doc if c.type != R.CHUNK]


def overlay_doc(parent_doc, child_doc):
    """Parent chunks, a wash, then the child's chunks drawn on the parent's canvas with the parent's map view."""
    w, h = _canvas(parent_doc)
    chunks = [copy.copy(c) for c in _content_chunks(parent_doc)]
    wash = F.Chunk("D")
    wash.ops = [("FILL", 2), ("STROKE", 0), ("ALPHA", WASH_ALPHA), ("RECT", (0, 0), w, h)]
    chunks.append(wash)
    pal = []
    for c in child_doc:
        if c.type == "H":
            pal = [op for op in c.ops if op[0] in ("COLOR", "COLORA", "LINGRAD", "RADGRAD", "HATCH", "PATTERN")]
    first = True
    for c in _content_chunks(child_doc):
        if c.type == "H":
            continue
        c = copy.copy(c)
        c.ops = list(c.ops)
        if c.type == "D":
            c.inherit_ctx = True
            if first:
                c.ops = pal + c.ops
                first = False
        chunks.append(c)
    d = _copy_doc(parent_doc, chunks)
    d.warnings = tuple(dict.fromkeys(tuple(parent_doc.warnings) + tuple(child_doc.warnings)))
    return d


def effective_doc(store, m, _depth=0):
    """The content a message stands for, with its relation applied: a correction is the patched parent,
    an annotation is the parent with the annotation drawn over it. Returns (doc, status, parent, ref, note)."""
    prim = _primary(m)
    if prim is None or _depth > 16:
        return _copy_doc(m.doc, _content_chunks(m.doc)), "plain", None, None, ""
    p = store.find(prim)
    if p is None:
        return _copy_doc(m.doc, _content_chunks(m.doc)), "orphan", None, prim, ""
    if prim.rel == R.REL["supersede"]:
        if not R.correction_valid(p, m):
            return _copy_doc(m.doc, _content_chunks(m.doc)), "reply", p, prim, "correction not from the original sender; shown as a reply"
        pdoc = effective_doc(store, p, _depth + 1)[0]
        doc, note = R.apply_supersede(pdoc, m.doc, prim.target)
        return doc, "correction", p, prim, note
    if prim.rel == R.REL["annotate"]:
        pdoc = effective_doc(store, p, _depth + 1)[0]
        return overlay_doc(pdoc, m.doc), "annotate", p, prim, ""
    name = R.REL_NAME.get(prim.rel, "reply")
    return _copy_doc(m.doc, _content_chunks(m.doc)), name if name in ("quote", "forward", "ack") else "reply", p, prim, ""


def _primary(m):
    for r in m.refs:
        if r.rel in (R.REL["annotate"], R.REL["supersede"]):
            return r
    for r in m.refs:
        if r.rel != R.REL["root"]:
            return r
    return None


def _label(r: R.Ref, p=None):
    who = (p.origin if p is not None and p.origin else None) or r.origin_text()
    return f"{who + ' ' if who else ''}{R.short(r.id)}"


def _ack_card(text_lines):
    b = Builder(340, 30 + 16 * len(text_lines), bg="#f4f1ea")
    b.rect(0, 0, 340, 22, fill="#1d3557", stroke=None)
    b.text(8, 16, "ACK", size=11, font=1, tcolor="white", width=2)
    for i, t in enumerate(text_lines):
        b.text(10, 40 + 16 * i, t, size=10, tcolor="#1a1a1a", width=1)
    return b.build()


_UNIT = ("km", "mi", "nm")


def _describe_geo(op):
    """One text line for a map drawing op that needs a view this receiver does not have."""
    n, a = op[0], op[1:]
    if n == "MRINGS":
        return f"circle {a[2] / 10:g} {_UNIT[a[4]]} around {a[0] / 1e5:.4f}, {a[1] / 1e5:.4f}"
    if n == "MTEXT":
        return f"note at {a[0] / 1e5:.4f}, {a[1] / 1e5:.4f}: {a[3]}"
    if n == "MLINE":
        return f"line {a[0] / 1e5:.4f}, {a[1] / 1e5:.4f} to {a[2] / 1e5:.4f}, {a[3] / 1e5:.4f}" + (f" ({a[5]})" if a[5] else "")
    if n == "MRAY":
        return f"ray from {a[0] / 1e5:.4f}, {a[1] / 1e5:.4f} bearing {a[2] / 10:g}"
    if n == "MCOORD":
        return f"coordinate {a[0] / 1e5:.4f}, {a[1] / 1e5:.4f} {a[4]}".strip()
    return None


def _orphan_doc(child_doc, ref):
    """Standalone render of a message whose parent is missing. Its own canvas; map items it cannot place
    (no MAPVIEW) are listed as text, position only."""
    from . import maps as M
    chunks = [copy.copy(c) for c in _content_chunks(child_doc)]
    if not any(c.type == "H" for c in chunks):
        h = F.Chunk("H"); h.w, h.h, h.bg = 640, 360, 2
        chunks.insert(0, h)
    hc = next(c for c in chunks if c.type == "H")
    if hc.bg == 0:
        hc.bg = 2
    w, hh = hc.w, hc.h
    has_view = any(op[0] == "MAPVIEW" for c in chunks if c.type == "D" for op in c.ops)
    lines = []
    if not has_view:
        for c in chunks:
            if c.type == "D":
                keep = []
                for op in c.ops:
                    if op[0] in M.DRAW_OPS and op[0] != "MOPT":
                        d = _describe_geo(op)
                        if d:
                            lines.append(d)
                    elif op[0] != "MOPT":
                        keep.append(op)
                c.ops = keep
        for c in chunks:
            if c.type == "r":
                for op in c.ops:
                    if op[0] == "WPT":
                        norm, _ = M.normalize_record(op)
                        lines.append(f"waypoint {norm[7] or '(unnamed)'} at {norm[2] / 1e5:.4f}, {norm[3] / 1e5:.4f}")
                    elif op[0] in ("ROUTE", "GTRACK", "AREA"):
                        lines.append(f"{op[0].lower()} {op[2] if isinstance(op[2], str) else ''}".strip())
    if lines:
        t = F.Chunk("D")
        n = len(lines)
        bw = min(w - 20, 56 + max(len(s_) for s_ in lines) * 7)
        ops = [("FILL", 2), ("STROKE", 3), ("WIDTH", 2), ("RECT", (10, 10), bw, 34 + 15 * n),
               ("TSIZE", 10), ("TCOLOR", 1), ("WIDTH", 2),
               ("TEXT", (20, 30), "Map items in this message (the map was not received):")]
        for i, s_ in enumerate(lines):
            ops.append(("TEXT", (24, 50 + 15 * i), s_[:70]))
        t.ops = ops
        chunks.append(t)
    return _copy_doc(child_doc, chunks), bool(lines)


def _patch_card(m, prim):
    """A correction whose original is missing: say what it changes."""
    lines = [f"correction of {_label(prim)} (original not received)"]
    t = prim.target
    if t is None:
        lines.append("replaces the whole message; showing the replacement below")
    else:
        lines.append(f"changes {t}")
        for c in m.doc:
            if c.type == "F":
                for i, v in enumerate(c.values):
                    lines.append(f"  field {(t.a[0] + i) if t.kind == R.K_FIELD else i}: {v}")
    return lines


def render_message(store, m, templates=None, scale=1.0):
    """Picture of message `m` in the context of `store`."""
    doc, status, parent, prim, note = effective_doc(store, m)
    banner, notices, missing = [], [], []
    color = TEAL
    stamp = None
    if status == "orphan":
        missing = [r for r in m.refs if r.rel != R.REL["root"] and store.find(r) is None]
        if _is_ack(m):
            doc = _ack_card([f"re: {_label(prim)}", "original not received"])
        elif prim.rel == R.REL["supersede"] and prim.target is not None:
            doc = _ack_card(_patch_card(m, prim))
        else:
            doc, _ = _orphan_doc(m.doc, prim)
        banner = [f"re: {_label(prim)}   ({prim.rel_name})", "ORIGINAL NOT RECEIVED: showing this message on its own"]
        color = AMBER
    elif status == "annotate":
        who = m.origin or "?"
        banner = [f"re: {_label(prim, parent)}   annotation by {who}"]
        if prim.target is not None:
            banner[0] += f"   [{prim.target}]"
    elif status == "correction":
        banner = [f"CORRECTION of {_label(prim, parent)}   ({note})"]
        color = GREEN
    elif status == "reply":
        t = R.title_of(parent.doc) if parent is not None else None
        banner = [f"{prim.rel_name}  re: {_label(prim, parent)}" + (f"  \"{t[:34]}\"" if t else "")]
        if note:
            banner.append(note)
            color = AMBER
    elif status == "quote":
        banner = [f"quoting {_label(prim, parent)}"]
    elif status == "forward":
        banner = [f"forwarded copy of {_label(prim, parent)}"]
    elif status == "ack":
        t = R.title_of(parent.doc) if parent is not None else None
        banner = []
        if not any(c.type == "D" and c.ops for c in m.doc):
            doc = _ack_card([f"received {_label(prim, parent)}"] + ([f"\"{t[:40]}\""] if t else []))
    if not any(c.type in ("H", "F") for c in doc):         # a field message takes its canvas from the template
        h = F.Chunk("H"); h.w, h.h, h.bg = 640, 360, 2
        doc.insert(0, h)
    # a newer valid correction exists: say so on this (old) message
    head, conflict = store.head(m)
    if head is not m:
        stamp = "SUPERSEDED"
        banner = [f"SUPERSEDED by {R.short(head.digest)} ({head.origin or '?'})" + ("  [conflicting corrections]" if conflict else "")] + banner
        color = RED
    info = {}
    surf = render_png(doc, scale=scale, templates=templates, info=info)
    img = surface_to_pil(surf).convert("RGB")
    notices = [n for n in info.get("notices", []) if n]
    if status == "orphan":
        notices = [n for n in notices if "map op without MAPVIEW" not in n]
    if stamp:
        img = _stamp(img, stamp)
    if banner:
        img = _strip(img, banner, color, scale)
    return View(img, "superseded" if stamp else status, banner, notices, missing, list(m.refs))


def _is_ack(m):
    return not any(c.type in ("D", "T", "F") and (c.ops or c.type == "F") for c in m.doc)


def _strip(img, lines, color, scale=1.0):
    fs = max(10, round(11 * max(scale, 1.0)))
    f = _font(fs)
    lh = fs + 7
    out = Image.new("RGB", (img.width, img.height + lh * len(lines) + 4), color)
    d = ImageDraw.Draw(out)
    for i, t in enumerate(lines):
        d.text((8, 3 + i * lh), t, fill=(255, 255, 255), font=f)
    out.paste(img, (0, lh * len(lines) + 4))
    return out


def _stamp(img, text):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    f = _font(max(18, img.width // 9))
    tw = ImageDraw.Draw(ov).textlength(text, font=f)
    tile = Image.new("RGBA", (int(tw) + 30, f.size + 20), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    td.rectangle([0, 0, tile.width - 1, tile.height - 1], outline=(200, 30, 30, 170), width=4)
    td.text((15, 6), text, fill=(200, 30, 30, 170), font=f)
    tile = tile.rotate(18, expand=True, resample=Image.BICUBIC)
    ov.paste(tile, ((img.width - tile.width) // 2, (img.height - tile.height) // 2), tile)
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


# ------------------------------------------------------------------ whole threads
def thread_messages(store, root):
    """Depth-first, arrival order within a level: [(depth, Message)]. Only reply/quote/ack/forward/annotate/
    supersede children hang below their parent."""
    out, seen = [], set()

    def walk(m, d):
        if m.digest in seen:
            return
        seen.add(m.digest)
        out.append((d, m))
        kids = sorted({c.digest: c for _, c in store.children(m)}.values(), key=lambda c: (c.arrived, c.digest))
        for k in kids:
            walk(k, d + 1)
    walk(root, 0)
    return out


def render_thread(store, root, templates=None, width=520, scale=1.0):
    """The thread as a conversation: each message at its depth, with its header strip and byte count."""
    items = thread_messages(store, root)
    views = [(d, m, render_message(store, m, templates, scale)) for d, m in items]
    pad, gap, ind = 14, 16, 26
    f = _font(11)
    W_ = width + ind * max(d for d, _, _ in views) + 2 * pad
    parts = []
    for d, m, v in views:
        im = v.image
        if im.width > width:
            im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        parts.append((d, m, v, im))
    H_ = pad + sum(im.height + 22 + gap for _, _, _, im in parts) + pad
    out = Image.new("RGB", (W_, H_), (236, 240, 244))
    dr = ImageDraw.Draw(out)
    y = pad
    ys = {}
    for d, m, v, im in parts:
        x = pad + ind * d
        label = f"{(m.origin or '?')} {R.short(m.digest)}   {len(m.raw)} bytes"
        dr.text((x, y), label, fill=(40, 50, 60), font=f)
        y += 18
        ys[m.digest] = (x, y, im.height)
        dr.rectangle([x - 2, y - 2, x + im.width + 1, y + im.height + 1], outline=(120, 130, 140), width=1)
        out.paste(im, (x, y))
        y += im.height + gap + 4
    for d, m, v, im in parts:
        for r in m.refs:
            p = store.find(r)
            if p is not None and p.digest in ys and m.digest in ys and d > 0:
                px, py, ph = ys[p.digest]
                cx, cy, _ = ys[m.digest]
                dr.line([(px + 12, py + ph + 3), (px + 12, cy - 9), (cx - 3, cy - 9)], fill=(90, 100, 110), width=2)
                break
    return out
