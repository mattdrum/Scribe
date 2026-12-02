"""Starter-pack themes (SPEC section 31.3): an orthogonal look layer.

A theme is data plus five draw layers, none of which know about templates: a palette of twelve *roles*, a font and
stroke-weight choice per text style, a background treatment, a border (frame) style, ornaments and an accent shape for
header bands. Any template and any block combines with any theme. A message names its theme by id (1-2 bytes);
the sender may override individual palette roles inline (``accent``, ``head`` ...) without changing anything else.

The twelve roles (their order is the wire order of an override)::

    0 bg       page behind the card         6 head     header band / banner fill
    1 paper    card face                    7 headink  text on a header band
    2 ink      main text                    8 line     rules, borders, table grid
    3 muted    secondary text               9 panel    table header / inset panels
    4 accent   emphasis, pins, paths       10 hilite   highlight (gold, brass)
    5 accent2  second accent               11 shade    shadow / pattern colour
"""
from __future__ import annotations

import math

ROLES = ["bg", "paper", "ink", "muted", "accent", "accent2", "head", "headink", "line", "panel", "hilite", "shade"]
ROLE_SLOT0 = 16                  # palette slot of role 0 in compiled templates (slot + 1 is the paint value)
OVERLAY_SLOT0 = 48               # first palette slot of the colours in the chunks a sender adds after a template reference
STYLES = ["title", "head", "body", "mono", "script"]

# id, key, label, tags, colours (bg paper ink muted accent accent2 head headink line panel hilite shade),
# fonts (title head body mono script), weights (title head body mono script), bg, frame, ornament, accent shape
_T = [
    (1, "parchment", "Classic parchment", "classic light",
     "#e6d8b8 #f6edd6 #3a2a14 #7a6445 #8b2e1a #2f5d62 #4a3520 #f6edd6 #6b5233 #ecdfbd #c9972b #3a2a14",
     (6, 5, 5, 5, 9), (2.5, 1.5, 1, 1, 1.5), "fibers", "double", "flourish", "ribbon"),
    (2, "modern", "Modern flat", "modern light",
     "#e9edf2 #ffffff #1b2733 #5b6d80 #1a5fd0 #d93a3a #1a5fd0 #ffffff #cfd7e0 #f1f5f9 #ffb703 #1b2733",
     (1, 1, 0, 0, 1), (2.5, 1.8, 1, 1, 1.2), "flat", "thin", "none", "tab"),
    (3, "dark", "Dark", "modern dark",
     "#06090d #111820 #e6edf3 #8b98a5 #58a6ff #f0883e #1d2a3b #e6edf3 #34404e #182230 #f2cc60 #000000",
     (1, 1, 0, 0, 1), (2.5, 1.8, 1, 1, 1.2), "gradient", "rounded", "ticks", "bar"),
    (4, "contrast", "High contrast (accessible)", "accessible light",
     "#ffffff #ffffff #000000 #1a1a1a #0033a0 #8a0000 #000000 #ffe600 #000000 #ffffff #ffe600 #000000",
     (3, 3, 2, 2, 3), (4, 3, 2, 2, 3), "flat", "thick", "none", "bar"),
    (5, "retro", "Retro 70s", "retro light",
     "#f0dcb8 #fbf1da #3b2314 #7a4c2c #b0380a #1f7a70 #3b2314 #fbf1da #3b2314 #f3e2bd #e9a820 #3b2314",
     (4, 4, 3, 3, 11), (3, 2, 1.2, 1.2, 1.5), "dots", "rounded", "stripes", "stripe"),
    (6, "tactical", "Military / tactical", "tactical dark",
     "#2b2f20 #d6d1b1 #1f2417 #4a4e34 #3f4f1a #8e3520 #2f3623 #d6d1b1 #2f3623 #c5c09e #c9a227 #1f2417",
     (1, 1, 0, 0, 1), (3.2, 2.2, 1.3, 1.3, 1.3), "hatch", "corners", "chevrons", "slash"),
    (7, "nautical", "Nautical", "nautical light",
     "#0d2b45 #f4f0e6 #0d2b45 #4a6378 #c8102e #1d5c8c #0d2b45 #f4f0e6 #0d2b45 #e4ebee #d4a017 #0d2b45",
     (6, 5, 5, 5, 9), (2.5, 1.6, 1, 1, 1.5), "waves", "rope", "anchor", "ribbon"),
    (8, "christmas", "Holiday: Christmas", "holiday dark",
     "#0f3d2a #fbf6ea #1f2a22 #5d6b5f #b3122b #1f6b3d #1f6b3d #fbf6ea #b3122b #f3ecd6 #e0b43a #1f2a22",
     (6, 5, 5, 5, 10), (2.5, 1.6, 1, 1, 1.5), "snow", "lights", "stars", "ribbon"),
    (9, "winter", "Holiday: winter ice", "holiday light",
     "#cfe2f3 #f7fbff #16324f #4f6a85 #2a5fa8 #4f7fb0 #16324f #f7fbff #3d7cc9 #e5f0fa #b8c2cf #16324f",
     (1, 1, 0, 0, 9), (2.2, 1.6, 1, 1, 1.2), "snow", "double", "snow", "bar"),
    (10, "mono", "Minimal mono", "minimal light",
     "#ffffff #ffffff #111111 #6b6b6b #111111 #777777 #ffffff #111111 #111111 #f6f6f6 #111111 #111111",
     (0, 0, 0, 0, 0), (1.5, 1.2, 1, 1, 1), "flat", "none", "none", "underline"),
    (11, "print", "Print-friendly B&W", "print light",
     "#ffffff #ffffff #000000 #3c3c3c #000000 #3c3c3c #ffffff #000000 #000000 #ffffff #000000 #000000",
     (2, 2, 2, 2, 9), (1.8, 1.4, 1, 1, 1.2), "flat", "single", "none", "outline"),
    (12, "blueprint", "Blueprint", "technical dark",
     "#082a52 #0f4a8c #e8f1ff #9bbde6 #ffe066 #7fd1ff #082a52 #e8f1ff #cfe3ff #14599f #ffe066 #082a52",
     (1, 1, 0, 0, 1), (2.2, 1.6, 1, 1, 1.2), "grid", "corners", "ticks", "bar"),
    (13, "sunset", "Sunset gradient", "modern dark",
     "#1b0b3a #3b1a6e #fff4e6 #ffd9b8 #ffd166 #ff7e5f #1b0b3a #ffd166 #ff9a6a #4c2486 #ffd166 #000000",
     (1, 1, 0, 0, 9), (2.5, 1.8, 1, 1, 1.3), "gradient", "rounded", "stars", "slash"),
    (14, "park", "Park / field", "outdoor light",
     "#d6e2c6 #f8f6ec #23361d #5f6f52 #2d6a32 #b5651d #2d6a32 #f8f6ec #4b6b3a #e9eddc #c8a24a #23361d",
     (5, 4, 3, 3, 9), (2.5, 1.6, 1, 1, 1.4), "contour", "stitched", "pines", "tab"),
]


def _mk(row):
    tid, key, label, tags, cols, fonts, weights, bg, frame, orn, accent = row
    c = cols.split()
    assert len(c) == len(ROLES), key
    return {
        "id": tid, "key": key, "label": label, "tags": tags.split(),
        "colors": dict(zip(ROLES, c)),
        "fonts": dict(zip(STYLES, fonts)),
        "weights": dict(zip(STYLES, weights)),
        "bg": bg, "frame": frame, "ornament": orn, "accent": accent,
    }


THEMES = {t[0]: _mk(t) for t in _T}
BY_KEY = {t["key"]: t for t in THEMES.values()}
DEFAULT = 1
FILLED_HEADS = {"bar", "ribbon", "slash", "stripe"}      # accent shapes with a filled band behind the header text


def list_themes():
    return [dict(t) for t in THEMES.values()]


def get(theme=None, overrides=None) -> dict:
    """Resolve a theme by id or key (None = default) and apply role overrides {role: '#rrggbb'}.
    The result's 'id' is kept; 'overrides' records what was changed."""
    if theme is None:
        theme = DEFAULT
    t = THEMES.get(theme) if isinstance(theme, int) else BY_KEY.get(theme)
    if t is None:
        raise KeyError(f"unknown theme {theme!r}")
    t = {**t, "colors": dict(t["colors"]), "overrides": {}}
    for k, v in (overrides or {}).items():
        if k not in ROLES:
            raise KeyError(f"unknown palette role {k!r}; roles: {ROLES}")
        t["colors"][k] = v
        t["overrides"][k] = v
    return t


def lum(hexcol: str) -> float:
    h = hexcol.lstrip("#")[:6]
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]


def contrast(a: str, b: str) -> float:
    la, lb = lum(a), lum(b)
    if la < lb:
        la, lb = lb, la
    return (la + 0.05) / (lb + 0.05)


def head_text_role(theme) -> str:
    return "headink" if theme["accent"] in FILLED_HEADS else "ink"


# =====================================================================  layers (draw through a Ctx, see blocks.py)
def background(cx, th):
    """page, card face and pattern. cx.card is the card rectangle."""
    W, H = cx.W, cx.H
    x, y, w, h = cx.card
    rr = 14 if th["frame"] in ("rounded",) else 0
    cx.rect(0, 0, W, H, fill="bg", stroke=None)
    bg = th["bg"]
    if bg == "gradient":
        g = cx.grad("lin", (0, y, 0, y + h), [(0, "paper"), (1, "panel" if th["key"] != "sunset" else "head")])
        cx.rect(x, y, w, h, r=rr, fill=g, stroke=None)
    else:
        cx.rect(x, y, w, h, r=rr, fill="paper", stroke=None)
    if bg == "fibers":
        with cx.repeat(11, 0, 34):
            cx.line(x + 10, y + 40, x + w - 10, y + 40, stroke="shade", width=1, alpha=14)
    elif bg == "grid":
        with cx.repeat(int(w // 20), 20, 0):
            cx.line(x + 10, y + 4, x + 10, y + h - 4, stroke="line", width=1, alpha=30)
        with cx.repeat(int(h // 20), 0, 20):
            cx.line(x + 4, y + 10, x + w - 4, y + 10, stroke="line", width=1, alpha=30)
    elif bg == "dots":
        with cx.repeat(int(h // 18), 0, 18):
            with cx.repeat(int(w // 18), 18, 0):
                cx.circle(x + 12, y + 12, 1.5, fill="hilite", stroke=None, alpha=110)
    elif bg == "hatch":
        cx.push()
        cx.clip_rect(x, y, w, h)
        with cx.repeat(int((w + h) // 14), 14, 0):
            cx.line(x - h, y + h, x, y, stroke="shade", width=1, alpha=18)
        cx.pop()
    elif bg == "waves":
        for k in range(5):
            yy = y + h * (0.28 + 0.15 * k)
            with cx.group(60):
                cx.path(x + 8, yy, stroke="accent2", width=1, fill=None).quad((x + 22, yy - 8), (x + 36, yy)).tquads(
                    [(x + 36 + 14 * j, yy) for j in range(1, int((w - 44) // 14) + 1)]).end(fill=False)
    elif bg == "snow":
        s = 7
        with cx.group(130):
            for i in range(22):
                s = (s * 1103515245 + 12345) & 0x7FFFFFFF
                px = x + 10 + (s >> 8) % int(w - 20)
                s = (s * 1103515245 + 12345) & 0x7FFFFFFF
                py = y + 10 + (s >> 8) % int(h - 20)
                cx.circle(px, py, 1 + i % 3 * 0.8, fill="accent2" if th["key"] == "winter" else "hilite", stroke=None)
    elif bg == "contour":
        with cx.group(30):
            for k in range(6):
                cx.ellipse(x + w * 0.78, y + h * 0.7, 30 + 34 * k, 18 + 22 * k, fill=None, stroke="accent", width=1)


def frame(cx, th):
    x, y, w, h = cx.card
    st = th["frame"]
    if st == "none":
        return
    if st == "thin":
        cx.rect(x, y, w, h, stroke="line", width=1, fill=None)
    elif st == "single":
        cx.rect(x, y, w, h, stroke="line", width=2, fill=None)
    elif st == "thick":
        cx.rect(x, y, w, h, stroke="line", width=4, fill=None)
        cx.rect(x + 7, y + 7, w - 14, h - 14, stroke="line", width=1, fill=None)
    elif st == "double":
        cx.rect(x, y, w, h, stroke="line", width=2, fill=None)
        cx.rect(x + 5, y + 5, w - 10, h - 10, stroke="line", width=1, fill=None)
    elif st == "rounded":
        cx.rect(x, y, w, h, r=14, stroke="line", width=2, fill=None)
    elif st == "stitched":
        cx.rect(x, y, w, h, stroke="line", width=2, fill=None)
        cx.rect(x + 5, y + 5, w - 10, h - 10, stroke="line", width=1, fill=None, dash=(5, 4))
    elif st == "corners":
        cx.rect(x, y, w, h, stroke="line", width=1, fill=None, alpha=110)
        for (px, py, sx, sy) in ((x, y, 1, 1), (x + w, y, -1, 1), (x, y + h, 1, -1), (x + w, y + h, -1, -1)):
            cx.polyline([(px + sx * 26, py), (px, py), (px, py + sy * 26)], stroke="line", width=3.5, fill=None)
    elif st == "rope":
        cx.rect(x, y, w, h, stroke="line", width=1, fill=None)
        # twisted rope: a ring of small circles along the inset edge
        inset = 5
        nx, ny = int((w - 2 * inset) // 7), int((h - 2 * inset) // 7)
        with cx.repeat(nx, 7, 0):
            cx.circle(x + inset + 3, y + inset, 2.2, stroke="line", width=1, fill="accent", alpha=255)
        with cx.repeat(nx, 7, 0):
            cx.circle(x + inset + 3, y + h - inset, 2.2, stroke="line", width=1, fill="accent", alpha=255)
        with cx.repeat(ny, 0, 7):
            cx.circle(x + inset, y + inset + 3, 2.2, stroke="line", width=1, fill="accent", alpha=255)
        with cx.repeat(ny, 0, 7):
            cx.circle(x + w - inset, y + inset + 3, 2.2, stroke="line", width=1, fill="accent", alpha=255)
    elif st == "lights":
        cx.rect(x, y, w, h, stroke="line", width=1, fill=None)
        inset = 6
        nx, ny = int((w - 2 * inset) // 16), int((h - 2 * inset) // 16)
        for k, col in enumerate(("accent", "accent2", "hilite", "accent2")):
            with cx.repeat(nx // 4, 64, 0):
                cx.circle(x + inset + 4 + 16 * k, y + inset, 3, fill=col, stroke=None)
            with cx.repeat(nx // 4, 64, 0):
                cx.circle(x + inset + 4 + 16 * k, y + h - inset, 3, fill=col, stroke=None)
            with cx.repeat(max(1, ny // 4), 0, 64):
                cx.circle(x + inset, y + inset + 4 + 16 * k, 3, fill=col, stroke=None)
            with cx.repeat(max(1, ny // 4), 0, 64):
                cx.circle(x + w - inset, y + inset + 4 + 16 * k, 3, fill=col, stroke=None)


def _star(cx, px, py, r, fill, alpha=255):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((px + rr * math.cos(a), py + rr * math.sin(a)))
    cx.polygon(pts, fill=fill, stroke=None, alpha=alpha)


def _flake(cx, px, py, r, col):
    for k in range(3):
        a = k * math.pi / 3
        cx.line(px - r * math.cos(a), py - r * math.sin(a), px + r * math.cos(a), py + r * math.sin(a),
                stroke=col, width=1.2, fill=None)


def ornament(cx, th):
    """corner and footer ornaments (inside the frame, under the content)."""
    x, y, w, h = cx.card
    o = th["ornament"]
    fy = y + h - 15
    if o == "none":
        return
    if o == "flourish":
        for (px, py, a0) in ((x + 8, y + 8, 180), (x + w - 8, y + 8, 270), (x + 8, y + h - 8, 90),
                             (x + w - 8, y + h - 8, 0)):
            cx.arc(px, py, 12, a0, 90, stroke="accent", width=1.4, fill=None)
            cx.arc(px, py, 7, a0, 90, stroke="accent", width=1, fill=None)
        cx.line(x + w / 2 - 40, fy + 6, x + w / 2 + 40, fy + 6, stroke="accent", width=1, fill=None)
        cx.circle(x + w / 2, fy + 6, 2.5, fill="accent", stroke=None)
    elif o == "stars":
        for k in range(7):
            _star(cx, x + 24 + k * (w - 48) / 6, fy + 5, 4.5 if k % 2 else 3, "hilite")
    elif o == "anchor":
        for px in (x + 22, x + w - 22):
            cx.circle(px, fy + 2, 2.2, stroke="accent", width=1.4, fill=None)
            cx.line(px, fy + 4, px, fy + 14, stroke="accent", width=1.6, fill=None)
            cx.arc(px, fy + 8, 6, 0, 180, stroke="accent", width=1.6, fill=None)
        cx.line(x + 50, fy + 7, x + w - 50, fy + 7, stroke="accent2", width=1, fill=None, dash=(2, 3))
    elif o == "snow":
        for k in range(5):
            _flake(cx, x + 30 + k * (w - 60) / 4, fy + 6, 5, "accent2" if th["key"] == "winter" else "hilite")
    elif o == "chevrons":
        with cx.repeat(int((w - 40) // 14), 14, 0):
            cx.polyline([(x + 20, fy + 1), (x + 27, fy + 7), (x + 20, fy + 13)], stroke="hilite", width=2.2, fill=None)
    elif o == "stripes":
        for k, col in enumerate(("accent", "hilite", "accent2")):
            cx.rect(x + 10, fy + 1 + k * 4, w - 20, 3, fill=col, stroke=None)
    elif o == "ticks":
        n = int((w - 28) // 12)
        with cx.repeat(n, 12, 0):
            cx.line(x + 14, y + 4, x + 14, y + 8, stroke="line", width=1, fill=None, alpha=160)
        with cx.repeat(n, 12, 0):
            cx.line(x + 14, y + h - 4, x + 14, y + h - 8, stroke="line", width=1, fill=None, alpha=160)
    elif o == "pines":
        for k in range(int((w - 40) // 22) + 1):
            px = x + 22 + k * 22
            cx.polygon([(px - 6, fy + 14), (px, fy + 1), (px + 6, fy + 14)], fill="accent", stroke=None, alpha=190)


def header_shape(cx, th, rect):
    """the backdrop of a header band occupying rect; returns the text role to use on it."""
    x, y, w, h = rect
    a = th["accent"]
    if a == "bar":
        cx.rect(x, y, w, h, fill="head", stroke=None)
        cx.rect(x, y + h - 3, w, 3, fill="accent", stroke=None)
    elif a == "ribbon":
        n = min(14, h // 3)
        cx.polygon([(x, y), (x + w, y), (x + w - n, y + h / 2), (x + w, y + h), (x, y + h), (x + n, y + h / 2)],
                   fill="head", stroke=None)
        cx.line(x + n + 4, y + 4, x + w - n - 4, y + 4, stroke="hilite", width=1, fill=None)
        cx.line(x + n + 4, y + h - 4, x + w - n - 4, y + h - 4, stroke="hilite", width=1, fill=None)
    elif a == "slash":
        cx.polygon([(x, y), (x + w, y), (x + w - h * 0.6, y + h), (x, y + h)], fill="head", stroke=None)
        cx.polygon([(x + w - h * 0.6 - 10, y + h), (x + w - h * 0.6 - 2, y + h), (x + w + 8, y), (x + w, y)],
                   fill="accent", stroke=None)
    elif a == "stripe":
        cx.rect(x, y, w, h, fill="head", stroke=None)
        for k, col in enumerate(("accent", "hilite", "accent2")):
            cx.rect(x, y + h - 12 + k * 4, w, 3, fill=col, stroke=None)
    elif a == "tab":
        cx.rect(x, y + 2, 7, h - 4, fill="accent", stroke=None)
        cx.line(x + 14, y + h - 1, x + w, y + h - 1, stroke="line", width=1, fill=None)
    elif a == "underline":
        cx.line(x, y + h - 4, x + w, y + h - 4, stroke="accent", width=2, fill=None)
        cx.line(x, y + h, x + w, y + h, stroke="accent", width=1, fill=None)
    elif a == "outline":
        cx.rect(x, y, w, h, stroke="line", width=2, fill=None)
        cx.rect(x + 3, y + 3, w - 6, h - 6, stroke="line", width=1, fill=None)
    return head_text_role(th)
