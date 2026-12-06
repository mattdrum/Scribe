"""Gallery samples for lexicon-coded text (SPEC section 30): a POTA spot and a holiday QSL greeting.

Callsigns and the park site are fictional exercise data. The spot tests common radio lexicon terms, not park lookup.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe import lexicon as L  # noqa: E402
from scribe.builder import Builder  # noqa: E402

PARK = ("DRILL-A", 42.0625, -71.9583)
SPOT = ("K2XYZ 14.074 FT8 DRILL-A Demo Cay Park FN42ab -10 dB\n"
        "CQ CQ POTA DE K2XYZ\nTNX FER QSO ES 73")
GREETING = "W1AW DE K2XYZ TNX FER QSO\n73 and Merry Christmas\nHappy New Year 2027 de K2XYZ"


def _text(doc, s, box):
    """Add `s` in whichever lossless form is smallest on air (plain TEXT ops or the lexicon x chunk)."""
    return L.place(doc, s, box).doc


def pota_spot():
    b = Builder(480, 300, bg="#eef3ea")
    b.mapview(10, 10, 460, 220, 44.0, -75.0, 40.0, -69.0, basemap="land", graticule=True)
    b.geomark(PARK[1], PARK[2], PARK[0], sym=0, stroke="#c1121f", fill="#c1121f", size=11, tcolor="#c1121f")
    return _text(b.build(), SPOT, (12, 240, 456, 50))


def holiday_qsl():
    b = Builder(420, 260, bg="#fbf7ef")
    b.rect(6, 6, 408, 248, stroke="#14532d", width=3, fill="#fbf7ef")
    b.rect(14, 14, 392, 232, stroke="#b91c1c", width=1, fill=None)
    for x in range(42, 390, 48):                       # a row of little stars
        b.polygon([(x, 30), (x + 4, 40), (x + 14, 40), (x + 6, 46), (x + 9, 56), (x, 50), (x - 9, 56), (x - 6, 46),
                   (x - 14, 40), (x - 4, 40)], fill="#d4a017", stroke=None)
    return _text(b.build(), GREETING, (30, 80, 360, 140))
