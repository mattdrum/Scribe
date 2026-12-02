"""Gallery samples for lexicon-coded text (SPEC section 30): a POTA spot and a holiday QSL greeting.

Callsigns are the gallery's usual stand-ins. The park (US-2942, Davy Crockett Birthplace State Park, Tennessee,
36.2069 N 82.6564 W, EM86qe) is one public fact quoted for the sample; SCRIBE does not bundle the POTA park list.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe import lexicon as L  # noqa: E402
from scribe.builder import Builder  # noqa: E402

PARK = ("US-2942", "Davy Crockett Birthplace State Park", "US-TN", 36.2069, -82.6564, "EM86qe")
SPOT = "K4MBD 14.074 FT8 US-2942 Davy Crockett Birthplace State Park TN EM86qe -10 dB TNX ES 73"
GREETING = "W1AW DE K4MBD TNX FER QSO\n73 and Merry Christmas\nHappy New Year 2027 de K4MBD"


def _text(doc, s, box):
    """Add `s` in whichever lossless form is smallest on air (plain TEXT ops or the lexicon x chunk)."""
    return L.place(doc, s, box).doc


def pota_spot():
    b = Builder(480, 300, bg="#eef3ea")
    b.mapview(10, 10, 460, 220, 40.5, -92.0, 29.5, -73.0, basemap="land", graticule=True)
    b.geomark(PARK[3], PARK[4], PARK[0], sym=0, stroke="#c1121f", fill="#c1121f", size=11, tcolor="#c1121f")
    return _text(b.build(), SPOT, (12, 240, 456, 50))


def holiday_qsl():
    b = Builder(420, 260, bg="#fbf7ef")
    b.rect(6, 6, 408, 248, stroke="#14532d", width=3, fill="#fbf7ef")
    b.rect(14, 14, 392, 232, stroke="#b91c1c", width=1, fill=None)
    for x in range(42, 390, 48):                       # a row of little stars
        b.polygon([(x, 30), (x + 4, 40), (x + 14, 40), (x + 6, 46), (x + 9, 56), (x, 50), (x - 9, 56), (x - 6, 46),
                   (x - 14, 40), (x - 4, 40)], fill="#d4a017", stroke=None)
    return _text(b.build(), GREETING, (30, 80, 360, 140))
