"""Rendering a message in its thread: overlay, correction, orphan, ack (SPEC section 28.5).

A viewer holds a `refs.Store`. `render_message` returns the picture for one message, with a header strip
that says how it relates to the messages it names. The strip is receiver chrome; it is never part of
the message and it is not in the byte counts.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field

from PIL import Image, ImageDraw, ImageFont

from . import format as F
from . import refs as R
from .builder import Builder
from .render import render_png, surface_to_pil

WASH_ALPHA = 120                      # parent dimmed under an overlay (of 255)
TEAL, AMBER, GREY = (13, 110, 130), (180, 100, 0), (70, 80, 90)


MAX_CONTEXT_MESSAGES = 1024
MAX_CONTEXT_REFS = 4096
MAX_CONTEXT_WORK = 65_536
MAX_THREAD_ROWS = 64
MAX_THREAD_DEPTH = 16
MAX_THREAD_SIDE = 8192
MAX_THREAD_PIXELS = 16 * 1024 * 1024
MAX_THREAD_SOURCE_PIXELS = 32 * 1024 * 1024
MAX_CARD_PIXELS = 4 * 1024 * 1024
MAX_CARD_SIDE = 4096
MAX_STAGED_CHUNKS = 32_768
MAX_STAGED_OPS = 65_536
MAX_ORPHAN_LINES = 24
MAX_PREVIEW_TEXT = 160
CUT_NOTE = "Thread preview limited; additional context or messages omitted."
CARD_NOTE = "Card preview reduced to fit the display limits."


class _Context:
    """Bounded local preview, never guess a parent from an incomplete index."""

    def __init__(self, store):
        self.left = MAX_CONTEXT_WORK
        self.conflicts = store.cap_conflicts
        self.retired = store.retired_prefixes()
        self.truncated = bool(self.retired)
        self.parents, self.adjacency, self.found, self.titles = {}, {}, {}, {}
        if store.history_incomplete or len(store) > MAX_CONTEXT_MESSAGES or sum(len(m.refs) for m in store.msgs.values()) > MAX_CONTEXT_REFS:
            self.truncated = True
            return
        for m in store.msgs.values():
            for n in R.ID_LENS:
                self.parents.setdefault(m.digest[:n], []).append(m)
            if m.digest not in self.conflicts:
                for r in m.refs:
                    self.adjacency.setdefault(r.id, []).append((r, m))

    def spend(self, n):
        if n > self.left:
            self.left = 0
            self.truncated = True
            return False
        self.left -= n
        return True

    def find(self, r):
        if r.id in self.retired:
            return None
        key = (r.id, r.origin)
        if key not in self.found:
            if not self.spend(1):
                return None
            hits = self.parents.get(r.id, ())
            if not self.spend(len(hits)):
                return None
            matching = [m for m in hits if _origin_matches(r.origin, m.origin)]
            m = matching[0] if len(matching) == 1 else None
            self.found[key] = m if m is not None and m.digest not in self.conflicts else None
        return self.found[key]

    def title(self, m):
        if m.digest not in self.titles:
            self.titles[m.digest] = self._title(m.doc)
        return self.titles[m.digest]

    def _title(self, doc):
        from .records import META
        key = META[0]["TITLE"]
        if not self.spend(len(doc)):
            return None
        for c in doc:
            if c.type != "r":
                continue
            if not self.spend(len(c.ops)):
                return None
            for op in c.ops:
                if op[0] != "META":
                    continue
                if not self.spend(len(op[1])):
                    return None
                for k, v in reversed(op[1]):
                    if k == key:
                        return _caption(v, 40) or None
                return None
        return None

    def children(self, m):
        out = []
        for n in R.ID_LENS:
            pairs = self.adjacency.get(m.digest[:n], ())
            if not self.spend(len(pairs)):
                break
            for r, child in pairs:
                parent = self.find(r)
                if parent is not None and parent.digest == m.digest:
                    out.append((r, child))
        return out


def _origin_matches(ref_origin, origin):
    if ref_origin is None or origin is None:
        return True
    if len(origin) > 48:
        return False
    try:
        return R._origin_matches(ref_origin, origin)
    except UnicodeError:
        return False


def _context(store):
    return store if isinstance(store, _Context) else _Context(store)


def _staging_cost(doc):
    return len(doc) + sum(len(c.ops) for c in doc)


def _caption(text, limit=MAX_PREVIEW_TEXT):
    return text[:limit] if isinstance(text, str) else str(text)[:limit]


@dataclass
class View:
    image: Image.Image
    status: str                       # plain reply quote annotate orphan ack forward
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
    if h is not None:
        return h.w, h.h
    cv = getattr(doc, "canvas", None)          # grammar 2 folds the canvas into the header
    return (cv.get("w", 0), cv.get("h", 0)) if cv is not None else (0, 0)


def _palette(doc):
    """The canvas palette ops, from an H chunk or from the grammar-2 header canvas."""
    for c in doc:
        if c.type == "H":
            return [op for op in c.ops if op[0] in PALETTE_OPS]
    cv = getattr(doc, "canvas", None)
    return [op for op in (cv or {}).get("ops", ()) if op[0] in PALETTE_OPS]


PALETTE_OPS = ("SSTYLE", "COLOR", "COLORA", "LINGRAD", "RADGRAD", "CONIC", "PFX", "HATCH", "PATTERN", "TEXTURE")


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
    pal = _palette(child_doc)
    first = True
    for c in _content_chunks(child_doc):
        if c.type == "H":
            continue
        c = copy.copy(c)
        if c.type == "D":
            c.inherit_ctx = True
            if first:
                c.ops = pal + c.ops
                first = False
        chunks.append(c)
    d = _copy_doc(parent_doc, chunks)
    d.warnings = tuple(dict.fromkeys(tuple(parent_doc.warnings) + tuple(child_doc.warnings)))
    d.receive_work_left = min(getattr(parent_doc, "receive_work_left", F.MAX_RECEIVE_WORK),
                              getattr(child_doc, "receive_work_left", F.MAX_RECEIVE_WORK))
    d.receive_stx_left = min(getattr(parent_doc, "receive_stx_left", F.MAX_STX_OUTPUT),
                             getattr(child_doc, "receive_stx_left", F.MAX_STX_OUTPUT))
    return d


def effective_doc(store, m, _depth=0, _staging=None):
    """Return (doc, status, parent, ref, note); proposals never replace originals."""
    store = _context(store)
    if _staging is None:
        _staging = [MAX_STAGED_CHUNKS, MAX_STAGED_OPS]
    prim = _primary(m)
    if prim is None or _depth >= MAX_THREAD_DEPTH:
        note = CUT_NOTE if prim is not None else ""
        return _copy_doc(m.doc, _content_chunks(m.doc)), "plain", None, None, note
    p = store.find(prim)
    if p is None:
        return _copy_doc(m.doc, _content_chunks(m.doc)), "orphan", None, prim, ""
    if prim.rel == R.REL["supersede"]:
        return (_copy_doc(m.doc, _content_chunks(m.doc)), "reply", p, prim,
                "Proposed correction only; original unchanged")
    if prim.rel == R.REL["annotate"]:
        chunks, ops = len(m.doc) + len(p.doc), _staging_cost(m.doc) + _staging_cost(p.doc)
        if chunks > _staging[0] or ops > _staging[1] or not store.spend(1):
            return (_copy_doc(m.doc, _content_chunks(m.doc)), "annotate", p, prim, CUT_NOTE)
        _staging[0] -= chunks
        _staging[1] -= ops
        pdoc, _, _, _, note = effective_doc(store, p, _depth + 1, _staging)
        return overlay_doc(pdoc, m.doc), "annotate", p, prim, CUT_NOTE if note == CUT_NOTE else ""
    name = R.REL_NAME.get(prim.rel, "reply")
    return _copy_doc(m.doc, _content_chunks(m.doc)), name if name in ("quote", "forward", "ack") else "reply", p, prim, ""


def _primary(m):
    refs = m.refs[:MAX_CONTEXT_REFS]
    for r in refs:
        if r.rel in (R.REL["annotate"], R.REL["supersede"]):
            return r
    for r in refs:
        if r.rel != R.REL["root"]:
            return r
    return None


def _label(r: R.Ref, p=None):
    who = _caption((p.origin if p is not None and p.origin else None) or r.origin_text() or "", 48)
    return f"{who + ' ' if who else ''}{R.short(r.id)}"


def _ack_card(text_lines, heading="ACK"):
    b = Builder(340, 30 + 16 * len(text_lines), bg="#f4f1ea")
    b.rect(0, 0, 340, 22, fill="#1d3557", stroke=None)
    b.text(8, 16, heading, size=11, font=1, tcolor="white", width=2)
    for i, t in enumerate(text_lines):
        b.text(10, 40 + 16 * i, t, size=10, tcolor="#1a1a1a", width=1)
    return b.build()


_UNIT = ("km", "mi", "nm")


def _describe_geo(op):
    """One text line for a map drawing op that needs a view this receiver does not have."""
    n, a = op[0], op[1:]
    if n == "MRINGS":
        unit = _UNIT[a[4]] if 0 <= a[4] < len(_UNIT) else ""
        return f"circle {a[2] / 10:g} {unit} around {a[0] / 1e5:.4f}, {a[1] / 1e5:.4f}"
    if n == "MTEXT":
        return f"note at {a[0] / 1e5:.4f}, {a[1] / 1e5:.4f}: {_caption(a[3], 70)}"
    if n == "MLINE":
        return f"line {a[0] / 1e5:.4f}, {a[1] / 1e5:.4f} to {a[2] / 1e5:.4f}, {a[3] / 1e5:.4f}" + (f" ({_caption(a[5], 70)})" if a[5] else "")
    if n == "MRAY":
        return f"ray from {a[0] / 1e5:.4f}, {a[1] / 1e5:.4f} bearing {a[2] / 10:g}"
    if n == "MCOORD":
        return f"coordinate {a[0] / 1e5:.4f}, {a[1] / 1e5:.4f} {_caption(a[4], 70)}".strip()
    return None


def _orphan_doc(child_doc, ref):
    """Standalone render of a message whose parent is missing. Its own canvas; map items it cannot place
    (no MAPVIEW) are listed as text, position only."""
    from . import maps as M
    if _staging_cost(child_doc) > MAX_STAGED_OPS:
        return _copy_doc(child_doc, _content_chunks(child_doc)), False
    chunks = [copy.copy(c) for c in _content_chunks(child_doc)]
    cv = getattr(child_doc, "canvas", None)
    if cv is not None:
        # Grammar 2: keep the folded canvas; a default background of 0 becomes 2.
        if cv.get("bg", 0) == 0:
            child_doc = copy.copy(child_doc)
            child_doc.canvas = dict(cv, bg=2)
        w, hh = cv.get("w", 0), cv.get("h", 0)
    else:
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
                        if len(lines) < MAX_ORPHAN_LINES:
                            d = _describe_geo(op)
                            if d:
                                lines.append(d)
                    elif op[0] != "MOPT":
                        keep.append(op)
                c.ops = keep
        for c in chunks:
            if c.type == "r":
                for op in c.ops:
                    if len(lines) >= MAX_ORPHAN_LINES:
                        break
                    if op[0] == "WPT":
                        norm, _ = M.normalize_record(op)
                        lines.append(f"waypoint {_caption(norm[7] or '(unnamed)', 70)} at {norm[2] / 1e5:.4f}, {norm[3] / 1e5:.4f}")
                    elif op[0] in ("ROUTE", "GTRACK", "AREA"):
                        lines.append(f"{op[0].lower()} {_caption(op[2], 70) if isinstance(op[2], str) else ''}".strip())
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


def _proposal_card(m, prim):
    """Identify proposed selector and field values without rendering a patched parent."""
    t = prim.target
    lines = [f"Proposed change to {t}", "Not applied"]
    if t.kind == R.K_FIELD:
        values = next((c.values for c in m.doc if c.type == "F"), ())
        for i, v in enumerate(values[:8]):
            lines.append(f"field {t.a[0] + i}: {_caption(v, 30)}")
        if len(values) > 8:
            lines.append("Additional proposed values omitted from preview")
    return _ack_card(lines, "PROPOSED CORRECTION")


def _message_plan(store, m, templates, scale):
    doc, status, parent, prim, note = effective_doc(store, m)
    banner, notices, missing = [], [], []
    color = TEAL
    if status == "orphan":
        missing = [r for r in m.refs[:MAX_CONTEXT_REFS]
                   if r.rel != R.REL["root"] and store.find(r) is None and not store.truncated]
        if prim.rel == R.REL["supersede"]:
            if prim.target is not None and prim.target.kind == R.K_FIELD:
                doc = _proposal_card(m, prim)
            else:
                doc, _ = _orphan_doc(m.doc, prim)
            banner = [f"PROPOSED CORRECTION to {_label(prim)}", "ORIGINAL NOT RECEIVED: proposal not applied"]
        else:
            if _is_ack(m):
                doc = _ack_card([f"re: {_label(prim)}", "original not received"])
            else:
                doc, _ = _orphan_doc(m.doc, prim)
            banner = [f"re: {_label(prim)}   ({prim.rel_name})", "ORIGINAL NOT RECEIVED: showing this message on its own"]
        if store.truncated:
            banner = [t.replace("ORIGINAL NOT RECEIVED", "ORIGINAL UNAVAILABLE IN PREVIEW") for t in banner]
        color = AMBER
    elif status == "annotate":
        who = _caption(m.origin or "?", 48)
        banner = [f"re: {_label(prim, parent)}   annotation by {who}"]
        if prim.target is not None:
            banner[0] += f"   [{prim.target}]"
        if note:
            banner.append(note)
    elif status == "reply":
        if prim.rel == R.REL["supersede"]:
            banner = [f"PROPOSED CORRECTION to {_label(prim, parent)}", note]
            if prim.target is not None:
                banner[0] += f"   [{prim.target}]"
                if prim.target.kind == R.K_FIELD:
                    doc = _proposal_card(m, prim)
            color = AMBER
        else:
            t = store.title(parent) if parent is not None else None
            banner = [f"{prim.rel_name}  re: {_label(prim, parent)}" + (f'  "{t[:34]}"' if t else "")]
    elif status == "quote":
        banner = [f"quoting {_label(prim, parent)}"]
    elif status == "forward":
        banner = [f"forwarded copy of {_label(prim, parent)}"]
    elif status == "ack":
        t = store.title(parent) if parent is not None else None
        banner = []
        if not any(c.type == "D" and c.ops for c in m.doc):
            doc = _ack_card([f"received {_label(prim, parent)}"] + ([f"\"{t[:40]}\""] if t else []))
    if getattr(doc, "canvas", None) is None and not any(c.type in ("H", "F") for c in doc):
        # a field message takes its canvas from the template
        h = F.Chunk("H"); h.w, h.h, h.bg = 640, 360, 2
        doc.insert(0, h)
    banner = [_caption(line) for line in banner]
    if store.truncated:
        notices.append(CUT_NOTE)
    height = _strip_height(banner, scale) if banner else 0
    w, h = _source_canvas(doc, templates)
    size, reduced = _safe_size(w, h, scale, height)
    if reduced:
        notices.append(CARD_NOTE)
    return doc, status, banner, color, notices, missing, size


def _source_canvas(doc, templates):
    # Cairo keeps the first allocated surface even if a later H/T changes its transform.
    local_templates = {}
    cv = getattr(doc, "canvas", None)
    if cv is not None:
        return cv.get("w", 0), cv.get("h", 0)
    for c in doc:
        if c.type == "H":
            return c.w, c.h
        if c.type == "T":
            local_templates[c.tid] = c
        if c.type == "F":
            t = local_templates.get(c.tid) or (templates or {}).get(c.tid)
            if t is not None:
                return t.w, t.h
    return 640, 360


def _normal_scale(scale):
    return min(64.0, scale) if isinstance(scale, (float, int)) and math.isfinite(scale) and scale > 0 else 1.0


def _safe_size(w, h, scale, strip):
    w, h = max(1, w), max(1, h)
    # Fit the content and already-sized chrome together, preserving the card's
    # aspect ratio: (w*s) * (h*s + strip) <= the final per-card pixel cap.
    linear = w * strip
    curved = 4 * w * h * MAX_CARD_PIXELS
    pixel_scale = 2 * MAX_CARD_PIXELS / (linear + math.sqrt(linear * linear + curved))
    factor = min(scale, MAX_CARD_SIDE / w, (MAX_CARD_SIDE - strip) / h, pixel_scale)
    ideal = max(1, round(w * factor)), max(1, round(h * factor))
    W = min(ideal[0], MAX_CARD_SIDE, MAX_CARD_PIXELS // (strip + 1))
    H = min(ideal[1], MAX_CARD_SIDE - strip, MAX_CARD_PIXELS // W - strip)
    return (W, H), (factor < scale or (W, H) != ideal)


def _render_plan(plan, m, templates, scale):
    doc, status, banner, color, notices, missing, size = plan
    info = {}
    try:
        surf = render_png(doc, scale=scale, size=size, templates=templates, info=info)
    except (KeyError, ValueError):
        fallback = "Card cannot be rendered in this preview."
        img = Image.new("RGB", size, (244, 241, 234))
        ImageDraw.Draw(img).text((8, 8), fallback, fill=GREY, font=_font(10))
        notices = notices + [fallback]
    else:
        img = surface_to_pil(surf)
        del surf
    notices = notices + [n for n in info.get("notices", []) if n]
    if status == "orphan":
        notices = [n for n in notices if "map op without MAPVIEW" not in n]
    if banner:
        img = _strip(img, banner, color, scale)
    return View(img, status, banner, notices, missing, list(m.refs[:MAX_CONTEXT_REFS]))


def render_message(store, m, templates=None, scale=1.0):
    """Picture of one message with bounded receive-side presentation staging."""
    scale = _normal_scale(scale)
    templates = dict(templates or {})
    return _render_plan(_message_plan(_context(store), m, templates, scale), m, templates, scale)


def _is_ack(m):
    return not any(c.type in ("D", "T", "F") and (c.ops or c.type == "F") for c in m.doc)


def _strip_font_size(scale):
    return min(64, max(10, round(11 * max(scale, 1.0))))


def _strip_height(lines, scale):
    return (_strip_font_size(scale) + 7) * len(lines) + 4


def _strip(img, lines, color, scale=1.0):
    fs = _strip_font_size(scale)
    f = _font(fs)
    lh = fs + 7
    height = _strip_height(lines, scale)
    if (img.width > MAX_CARD_SIDE or img.height + height > MAX_CARD_SIDE
            or img.width * (img.height + height) > MAX_CARD_PIXELS):
        return img
    out = Image.new("RGB", (img.width, img.height + height), color)
    d = ImageDraw.Draw(out)
    for i, t in enumerate(lines):
        d.text((8, 3 + i * lh), t, fill=(255, 255, 255), font=f)
    out.paste(img, (0, lh * len(lines) + 4))
    return out


# ------------------------------------------------------------------ whole threads
def thread_messages(store, root):
    """Bounded depth-first order, arrival order within a level."""
    store = _context(store)
    out, seen, pending = [], set(), [(0, root)]
    while pending:
        depth, m = pending.pop()
        if m.digest in seen:
            continue
        if len(out) >= MAX_THREAD_ROWS:
            store.truncated = True
            break
        if depth > MAX_THREAD_DEPTH:
            store.truncated = True
            continue
        seen.add(m.digest)
        out.append((depth, m))
        children = {c.digest: c for _, c in store.children(m) if c.digest not in seen}
        ordered = sorted(children.values(), key=lambda c: (c.arrived, c.digest), reverse=True)
        pending.extend((depth + 1, child) for child in ordered)
    return out


def render_thread(store, root, templates=None, width=520, scale=1.0):
    """Preview a bounded prefix; preadmit each source, thumbnail and final output."""
    store = _context(store)
    templates = dict(templates or {})
    width = min(2048, max(1, int(width)))
    scale = _normal_scale(scale)
    items = thread_messages(store, root)
    pad, gap, ind = 14, 16, 26
    f = _font(11)
    W_ = width + ind * max(d for d, _ in items) + 2 * pad
    parts = []
    H_, source_left = 2 * pad, MAX_THREAD_SOURCE_PIXELS
    for d, m in items:
        plan = _message_plan(store, m, templates, scale)
        _, _, banner, _, _, _, (w, h) = plan
        h += _strip_height(banner, scale) if banner else 0
        tw = min(w, width)
        th = max(1, round(h * tw / w))
        next_height = H_ + th + 22 + gap
        # Reserve a short truncation footer; do not allocate a row which could
        # not fit in the final picture or exceeds aggregate source pixel work.
        if (next_height + 16 > MAX_THREAD_SIDE or W_ * (next_height + 16) > MAX_THREAD_PIXELS
                or w * h > source_left):
            store.truncated = True
            break
        H_ = next_height
        source_left -= w * h
        im = _render_plan(plan, m, templates, scale).image
        if im.size != (tw, th):
            im = im.resize((tw, th), Image.LANCZOS)
        parts.append((d, m, im))
    connectors = {}
    displayed = {m.digest for _, m, _ in parts}
    for d, m, _ in parts:
        if not d:
            continue
        for r in m.refs[:MAX_CONTEXT_REFS]:
            p = store.find(r)
            if p is not None and p.digest in displayed:
                connectors[m.digest] = p.digest
                break
    if store.truncated:
        H_ += 16
    out = Image.new("RGB", (W_, H_), (236, 240, 244))
    dr = ImageDraw.Draw(out)
    y = pad
    ys = {}
    for d, m, im in parts:
        x = pad + ind * d
        label = f"{_caption(m.origin or '?', 48)} {R.short(m.digest)}   {len(m.raw)} bytes"
        dr.text((x, y), label, fill=(40, 50, 60), font=f)
        y += 18
        ys[m.digest] = (x, y, im.height)
        dr.rectangle([x - 2, y - 2, x + im.width + 1, y + im.height + 1], outline=(120, 130, 140), width=1)
        out.paste(im, (x, y))
        y += im.height + gap + 4
    for child, parent in connectors.items():
        px, py, ph = ys[parent]
        cx, cy, _ = ys[child]
        dr.line([(px + 12, py + ph + 3), (px + 12, cy - 9), (cx - 3, cy - 9)], fill=(90, 100, 110), width=2)
    if store.truncated:
        dr.text((pad, H_ - 19), CUT_NOTE, fill=GREY, font=f)
    return out
