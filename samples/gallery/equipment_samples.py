"""Gallery samples for the equipment dictionary (SPEC section 29).

The equipment in these cards is illustrative (the gallery's usual K2XYZ stand-in), not a record of a real station.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe import equip as E  # noqa: E402
from scribe.builder import Builder  # noqa: E402

CALL = "K2XYZ"
D = E.load()


def _i(cat, name):
    i = D.find(cat, name)
    if i is None:
        raise KeyError((cat, name))
    return i


def ref(cat, name, **attrs):
    return E.ref(cat, _i(cat, name), attrs)


def _modes(*names):
    return [_i("mode", n) for n in names]


def station_equipment():
    return [
        ref("rig", "Icom IC-7300", power_w=100, role=0),
        ref("amplifier", "Ameritron AL-80B", role=0),
        ref("tuner", "LDG Electronics AT-1000"),
        ref("antenna", "Hy-Gain TH-3JRS", height_dm=180, rotator=E.code("rotator", _i("rotator", "Hy-Gain HAM-IV"))),
        ref("antenna", "Dipole", bands=E.bands_to_mask(["80 m"]), height_dm=20 * 10),
        ref("feedline", "LMR-400", length_dm=300),
        ref("tower", "Rohn 25G", sections=4, height_dm=122),
        ref("computer", "Raspberry Pi 5", os="Linux", ram_mb=8192, iface=0b101),
        ref("software", "WSJT-X", modes=_modes("FT8", "FT4")),
        ref("software", "fldigi", modes=_modes("PSK31", "RTTY")),
        ref("software", "Winlink Express", modes=_modes("VARA HF")),
        ref("software", "N1MM Logger+"),
        ref("interface", "SignaLink USB"),
        ref("power", "Astron RS-35A"),
        ref("accessory", "Bencher BY-1"),
    ]


def station_card():
    b = Builder(640, 420, bg="#f6f1e7")
    b.rect(8, 8, 624, 404, stroke="#1d3557", width=2, fill="#fbf8f1")
    b.rect(8, 8, 624, 70, fill="#1d3557", stroke=None)
    b.text(24, 58, CALL, size=44, font=1, tcolor="white", width=4)
    b.text(616, 40, "STATION CARD", size=14, align="r", font=1, tcolor="#ffd23f", width=2)
    b.text(616, 62, "Newington, Connecticut  FN42ab", size=11, align="r", tcolor="white", width=1)
    b.text(24, 104, "EQUIPMENT", size=11, align="l", font=1, tcolor="#7a2e0e", width=2)
    b.text(344, 104, "RECENT QSOs", size=11, align="l", font=1, tcolor="#7a2e0e", width=2)
    b.table(344, 116, [74, 84, 60, 54], 24,
            [["CALL", "MHz", "MODE", "RST"], ["W1AW", "14.074", "FT8", "-06"], ["K2QRP", "7.074", "FT8", "-11"],
             ["VE3XYZ", "3.573", "CW", "599"], ["DL1ABC", "14.020", "CW", "579"]],
            fill="#f4f1ea", stroke="#1d3557", tcolor="#1d3557", size=10)
    for k, t in enumerate(("Names and specs at left are not stored as text.",
                           "Each line is a dictionary code (1-2 bytes) plus",
                           "a few attributes. The receiver expands it from",
                           "its own copy of the equipment dictionary.")):
        b.text(344, 272 + 13 * k, t, size=6, align="l", tcolor="#333", width=1)
    b.text(24, 406, "Equipment is illustrative (gallery convention), not a record of a real station.",
           size=7, align="l", tcolor="#5c6b7a", width=1)
    doc = b.build()
    eq = E.Equip(station_equipment(), box=(24, 112, 304, 284), title=None)
    doc.append(E.chunk(eq))
    return doc


def fieldday_setup():
    b = Builder(640, 372, bg="#e9f1e4")
    b.rect(8, 8, 624, 356, stroke="#2d5a27", width=2, fill="#f4f8ef")
    b.rect(8, 8, 624, 54, fill="#2d5a27", stroke=None)
    b.text(24, 42, "FIELD DAY 2026  " + CALL, size=20, align="l", font=1, tcolor="white", width=3)
    b.text(616, 46, "3 stations + comms", size=11, align="r", tcolor="#d9f0c8", width=1)
    # site sketch (bottom): tents, antenna supports and wires
    b.rect(24, 236, 592, 112, fill="#cfe3c2", stroke="#2d5a27", width=1)
    for x, lab in ((60, "A"), (250, "B"), (440, "C")):
        b.polygon([(x, 316), (x + 40, 276), (x + 80, 316)], fill="#f8f8f8", stroke="#2d5a27", width=1.5)
        b.text(x + 40, 308, lab, size=14, align="c", font=1, tcolor="#2d5a27", width=2)
    b.line(100, 276, 100, 244, stroke="#6b4f1d", width=2)      # pole at station A
    b.line(40, 248, 160, 248, stroke="#b45309", width=1)       # EFHW wire
    b.line(290, 276, 290, 242, stroke="#6b4f1d", width=2)      # pole at B
    b.polyline([(220, 266), (290, 246), (360, 266)], stroke="#b45309", width=1)   # inverted V
    b.line(480, 276, 480, 258, stroke="#6b4f1d", width=2)
    b.circle(480, 254, 4, fill="#38bdf8", stroke="#0f172a", width=1)             # mesh node
    b.text(320, 360, "Equipment is illustrative (gallery convention), not a record of a real station.", size=7, align="c", tcolor="#5c6b7a", width=1)
    doc = b.build()
    a = E.Equip([
        ref("rig", "Elecraft KX3", power_w=10),
        ref("antenna", "End-fed half wave (EFHW)"),
        ref("tower", "Fiberglass telescoping pole"),
        ref("feedline", "RG-58", length_dm=50),
        ref("accessory", "Bencher BY-1"),
    ], title="A  CW / SSB", box=(24, 72, 200, 150))
    bb = E.Equip([
        ref("rig", "Xiegu G90", power_w=20),
        ref("antenna", "Inverted-V", height_dm=90),
        ref("computer", "Raspberry Pi 4 Model B", os="Linux"),
        ref("software", "WSJT-X", modes=_modes("FT8")),
        ref("software", "Pat (Winlink client)", modes=_modes("VARA HF")),
        ref("interface", "Digirig Mobile"),
    ], title="B  Digital", box=(234, 72, 190, 150))
    c = E.Equip([
        ref("rig", "Baofeng UV-5R", power_w=5),
        ref("antenna", "Handheld rubber duck"),
        ref("rig", "Heltec WiFi LoRa 32 V3"),
        ref("software", "Meshtastic firmware/apps"),
        ref("software", "Direwolf", modes=_modes("APRS")),
    ], title="C  Comms / mesh", box=(434, 72, 190, 150))
    for e in (a, bb, c):
        doc.append(E.chunk(e))
    return doc
