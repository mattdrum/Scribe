#!/usr/bin/env python3
"""SO-131 AMSAT status-page reports as a SCRIBE bar-chart card.

Usage: gen_so131.py [REPO_ROOT]   (default: walk up from this file to the repo root)

Writes so131.sbrd and so131.png next to this file.

The built-in CHART opcode is data-driven, but it auto-scales Y to the series
max, draws gridlines at 1/4, 2/4 and 3/4 of the plot, uses a fixed series
palette, always paints a legend, and has no per-bar labels or custom X ticks.
This card needs a 0-30 axis, gridlines at 0/10/20/30, a single #2a7de1 fill,
an annotation on Nov. 27, and two-line X captions, so the bars are RECT
commands from the same Builder path used by the gallery samples.
"""
from __future__ import annotations

import sys
from pathlib import Path

def _repo_root() -> Path:
    if len(sys.argv) > 1:
        return Path(sys.argv[1])
    here = Path(__file__).resolve().parent
    for p in (here, *here.parents):
        if (p / "scribe" / "scribe" / "builder.py").is_file():
            return p
    raise SystemExit("Cannot find the SCRIBE repo root; pass it as the first argument.")


REPO = _repo_root()
sys.path.insert(0, str(REPO / "scribe"))
from scribe.builder import Builder
from scribe.format import decode, encode
from scribe.render import render_png

OUT = Path(__file__).resolve().parent

# Landscape 16:9, same proportions as 1024x576.
W, H = 1024, 576

# Reports per UTC day, Nov. 13 through Dec. 4, 2026 (22 days). Sum is 326.
VALUES = [
    0, 4, 8, 18, 18, 18, 11, 15, 13, 17, 17, 13,
    15, 20, 29, 16, 17, 16, 11, 14, 16, 20,
]
assert len(VALUES) == 22 and sum(VALUES) == 326
YMAX = 30
BLUE = "#2a7de1"
INK = "#1a1a1a"
MUTED = "#5c6b7a"
GRID = "#d9dee6"
AXIS = "#9aa3b0"

# Plot box leaves room for the title, Y labels, two-line X ticks and footer.
PLOT_X, PLOT_Y = 86, 108
PLOT_W, PLOT_H = 900, 328

# Two-line X ticks: (day index, date line, event line).
XTICKS = [
    (0, "Nov. 13", "repeater on"),
    (5, "Nov. 18", "digital Wednesdays announced"),
    (12, "Nov. 25", "first digital Wednesday"),
    (19, "Dec. 2", "second digital Wednesday"),
]
PEAK_I = 14  # Nov. 27


def y_at(v: float) -> float:
    return PLOT_Y + PLOT_H - (v / YMAX) * PLOT_H


def slot_center(i: int) -> float:
    return PLOT_X + (i + 0.5) * PLOT_W / len(VALUES)


def bar_box(i: int, v: int) -> tuple[int, int, int, int]:
    n = len(VALUES)
    slot_l = PLOT_X + i * PLOT_W / n
    slot_r = PLOT_X + (i + 1) * PLOT_W / n
    mid = (slot_l + slot_r) / 2
    bw = (slot_r - slot_l) * 0.72
    x0 = int(round(mid - bw / 2))
    x1 = int(round(mid + bw / 2))
    y0 = int(round(y_at(v)))
    y1 = int(round(y_at(0)))
    return x0, y0, max(1, x1 - x0), max(1, y1 - y0)


def build() -> Builder:
    b = Builder(W, H, bg="white")
    b.text(W / 2, 42, "SO-131 on the AMSAT status page",
           size=28, font=1, align="c", tcolor=INK, width=2)
    b.text(
        W / 2, 74,
        "Reports per UTC day of observation, Nov. 13 - Dec. 4, 2026, 326 reports in all",
        size=15, font=0, align="c", tcolor=MUTED, width=1,
    )

    # Light gridlines and Y labels at 0, 10, 20, 30.
    for v in (0, 10, 20, 30):
        gy = y_at(v)
        b.line(PLOT_X, gy, PLOT_X + PLOT_W, gy, stroke=GRID, width=1, fill=None)
        b.text(PLOT_X - 10, gy + 5, str(v), size=14, font=0, align="r", tcolor=MUTED, width=1)

    # Baseline slightly stronger so the axis reads as a base, not only a grid.
    b.line(PLOT_X, y_at(0), PLOT_X + PLOT_W, y_at(0), stroke=AXIS, width=1.5, fill=None)

    for i, v in enumerate(VALUES):
        if v <= 0:
            continue
        x, y, w, h = bar_box(i, v)
        b.rect(x, y, w, h, fill=BLUE, stroke=None)

    # Annotate the Nov. 27 peak; the label sits in the open space to its left.
    px, py, pw, ph = bar_box(PEAK_I, VALUES[PEAK_I])
    peak_top = py
    peak_cx = px + pw / 2
    label = "29 reports, Nov. 27"
    lx = peak_cx - 36
    ly = peak_top + 4
    b.text(lx, ly, label, size=14, font=0, align="r", tcolor=INK, width=1)
    # Leave a gap after the label so the leader does not read as a hyphen.
    b.line(lx + 14, peak_top + 2, peak_cx - pw / 2 - 2, peak_top + 2,
           stroke=INK, width=1, fill=None)

    # X ticks: a short mark and a two-line caption under selected days.
    base = y_at(0)
    for i, date, event in XTICKS:
        cx = slot_center(i)
        b.line(cx, base, cx, base + 8, stroke=AXIS, width=1, fill=None)
        b.text(cx, base + 28, date, size=13, font=0, align="c", tcolor=INK, width=1)
        b.text(cx, base + 48, event, size=12, font=0, align="c", tcolor=MUTED, width=1)

    b.text(
        W / 2, H - 22,
        "Data: status.amsat.org, retrieved Dec. 5, 2026. "
        "Activation announced by AMSAT-EA at 2222 UTC on Nov. 13.",
        size=12, font=0, align="c", tcolor=MUTED, width=1,
    )
    return b


def main() -> None:
    b = build()
    doc = b.build()
    raw = encode(doc, file=True)
    dec = decode(raw)
    sbrd = OUT / "so131.sbrd"
    sbrd.write_bytes(raw)
    info = {}
    render_png(dec, OUT / "so131.png", info=info)
    print(f"bytes={len(raw)} png={OUT / 'so131.png'}")
    print(f"decode_warnings={getattr(dec, 'warnings', None)}")
    print(f"render_warnings={info.get('warnings')}")
    print(f"render_notices={info.get('notices')}")
    print(f"render_incomplete={info.get('incomplete')}")


if __name__ == "__main__":
    main()
