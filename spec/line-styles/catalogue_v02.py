"""ADR v02-11 (0.2) line-kind catalogue: ids, picker groups, recipes and natural parameters.

Shared by the style-sheet generator and the ADR tables. Picker groups are UI only and are
never sent on air. Pattern parameters are absolute grid units and never scale with WIDTH.

Parameter codes (wire bits of the params mask, see ADR v02-11 section 5):
  PS pattern size, PP pattern period, GAP rail gap, PH phase, DU duty, DA damping,
  DP depth, MC modcycles, SD seed, ST steps, BT bits, WD pattern weight (brush/chalk/antenna), RT ratio (chirp)
Each entry: (code, name shown for this kind, unit, default).
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "line-index"))

GROUPS = ["General", "Drafting and engineering", "Electrical and RF", "Waveforms",
          "Maps and boundaries", "Weather", "Decorative", "Hand-drawn"]

DASH = lambda l, g: [("PS", "dash length", "grid units", l), ("PP", "gap", "grid units", g)]
DOTS = lambda d, s: [("PS", "dot diameter", "grid units", d), ("PP", "spacing", "grid units", s)]
UNIT = lambda z, s, zn="unit size": [("PS", zn, "grid units", z), ("PP", "spacing", "grid units", s)]
RAIL = lambda g, s=None, z=None: [("GAP", "rail gap", "grid units", g)] + ([("PS", "cross-piece size", "grid units", z)] if z else []) + ([("PP", "pitch / spacing", "grid units", s)] if s else [])
WAVE = lambda a, w, extra=(): [("PS", "amplitude", "grid units", a), ("PP", "wavelength (period)", "grid units", w), ("PH", "phase", "1/256 cycle", 0)] + list(extra)
COIL = lambda d, p: [("PS", "coil diameter", "grid units", d), ("PP", "pitch", "grid units", p)]
DUTY = lambda d: ("DU", "duty", "0-255", d)

# id: dict(name, group, also, src (prototype kind or None), adr0016 (old id or None), recipe, params, motion)
C = {}
def k(i, name, group, src, old, recipe, params, motion="u/s", also=()):
    C[i] = dict(name=name, group=group, also=list(also), src=src, old=old, recipe=recipe, params=params, motion=motion)

G = "General"
k(0, "solid", G, None, None, "today's plain stroke (no LSTYLE)", [], "-")
k(1, "long dash", G, 1, 1, "DASH 14,6", DASH(14, 6), also=["Maps and boundaries"])
k(2, "short dash", G, 2, 2, "DASH 7,5", DASH(7, 5), also=["Drafting and engineering"])
k(3, "dotted", G, 3, 3, "DASH 1,6, round caps (trail / path, dotted leader)", DOTS(2, 6), also=["Maps and boundaries"])
k(4, "dash-dot", G, 4, 4, "DASH 14,5,1,5 (county line)", DASH(14, 5), also=["Maps and boundaries", "Drafting and engineering"])
k(5, "dash-dot-dot", G, 5, 5, "DASH 14,5,1,5,1,5 (boundary)", DASH(14, 5), also=["Maps and boundaries"])
k(6, "double line", G, 7, 7, "two rails, gap 4.5", RAIL(4.5), "-", also=["Drafting and engineering"])
k(7, "simple wavy", G, "wavy", None, "low sine, amplitude 2, wavelength 20 (new in v02-11)", WAVE(2, 20), "cyc/s", also=["Decorative"])
k(8, "zigzag", G, 45, 45, "triangle wave, amplitude 4, wavelength 9", WAVE(4, 9), "cyc/s", also=["Waveforms"])
k(9, "sine", G, 49, 49, "sine, amplitude 4, wavelength 14", WAVE(4, 14), "cyc/s", also=["Waveforms"])

D = "Drafting and engineering"
k(10, "phantom line", D, 10, 10, "DASH 22,4,5,4,5,4", DASH(22, 4))
k(11, "hidden line", D, 11, 11, "DASH 4,3", DASH(4, 3))
k(59, "triple line", D, 8, 8, "three rails, gap 7", RAIL(7), "-")
k(49, "centre line", D, 9, 9, "DASH 22,4,5,4", DASH(22, 4))
k(60, "break line (short break)", D, 87, None, "solid with one freehand zigzag across it at the middle; PS = zigzag height, PP = zigzag width", UNIT(12, 8, "zigzag height"), "-")
k(61, "cutting plane", D, 83, None, "thick DASH 18,3,3,3,3,3 with direction arrows at both ends (end markers 1)", DASH(18, 3))
k(62, "dimension line", D, 84, None, "thin solid with filled arrows (marker 1) at both ends; size = arrow size", UNIT(7, 7, "arrow size"), "-")
k(63, "extension line", D, 85, None, "thin solid with a gap at the object end (PS = gap)", [("PS", "gap at object", "grid units", 2)], "-")
k(64, "leader line", D, 86, None, "thin solid with a filled arrow at the end; dotted leader = kind 3", UNIT(7, 7, "arrow size"), "-")
k(65, "construction line", D, 88, None, "thin light DASH 20,3,2,3", DASH(20, 3))
k(18, "section edge (hatching)", D, 18, 18, "line plus slanted ticks on one side (outside)", UNIT(7, 5, "tick size"))
k(66, "piping: hot water supply", D, 89, None, "pipeline (kind 24 recipe) with text tag HWS in gaps", RAIL(5, 44) + [("PS", "tag size", "grid units", 8)])
k(67, "piping: cold water supply", D, 90, None, "pipeline with text tag CWS", RAIL(5, 44) + [("PS", "tag size", "grid units", 8)])
k(68, "piping: gas", D, 91, None, "pipeline with text tag G", RAIL(5, 44) + [("PS", "tag size", "grid units", 8)])
k(69, "piping: steam", D, 92, None, "pipeline with text tag ST", RAIL(5, 44) + [("PS", "tag size", "grid units", 8)])
k(70, "piping: drain", D, 93, None, "pipeline with text tag D", RAIL(5, 44) + [("PS", "tag size", "grid units", 8)])
k(71, "HVAC duct", D, 94, None, "wide double line (gap 12) plus centre dash 10,4,1,4", RAIL(12))
k(17, "ticks", D, 17, 17, "perpendicular ticks, one side", UNIT(5, 6, "tick size"))
k(19, "crosses", D, 19, 19, "plus marks on the line (survey, section)", UNIT(6, 13, "cross size"))

E = "Electrical and RF"
k(45, "ladder line", E, 6, 6, "two rails (gap 7) plus rungs (pitch 8)", RAIL(7, 8, 7))
k(12, "hazard tape", "Maps and boundaries", 12, 12, "two-tone stripes yellow/black (incident perimeter)", DASH(6, 6))
k(39, "coax", E, 39, 39, "two rails (gap 5.5) plus centre conductor", RAIL(5.5), "-")
k(40, "twisted pair", E, 40, 40, "two sines 180 degrees apart, two-tone", COIL(5.2, 12), "cyc/s")
k(41, "shielded cable", E, 41, 41, "centre line enclosed by dashed rails (gap 8)", RAIL(8, 8))
k(42, "bus (with slash)", E, 42, 42, "thick line plus slash ticks", UNIT(9, 28, "slash size"))
k(43, "harness bundle", E, 43, 43, "three rails plus band ticks", RAIL(6, 30, 12))
k(44, "fibre", E, 44, 44, "thin outer rails plus inner dashed light line", RAIL(4, 7))
k(46, "spring", E, 46, 46, "clipped (trapezoid) zigzag", COIL(10, 10), "cyc/s")
k(47, "coil (inductor)", E, 47, 47, "semicircular humps on one side", COIL(10, 10), "cyc/s")
k(48, "loops", E, 48, 48, "prolate cycloid loops (coiled cord)", COIL(7, 12), "cyc/s")
k(72, "twin-lead", E, "twin", None, "two parallel conductors joined by a thin web, no rungs (new)", RAIL(6), "-")
k(73, "waveguide", E, 96, None, "double line (gap 8) with slanted hatching between", RAIL(8, 12))
k(74, "ground / earth", E, 97, None, "line plus earth symbols (three decreasing bars) on one side", UNIT(7, 22, "symbol size"))
k(75, "high-voltage line", E, 98, None, "line plus lightning bolts centred on it", UNIT(8, 26, "bolt size"))
k(76, "antenna element", E, 99, None, "heavy line; pattern weight sets the element thickness", [("WD", "pattern weight", "grid units", 3)], "-")
k(77, "data link / wireless", E, 100, None, "dashed line with lightning bolts in the gaps", DASH(6, 5) + [("PS", "bolt size", "grid units", 8)])
k(78, "conduit", E, 95, None, "dashed line 16,7 with dots in the gaps", DASH(16, 7), also=["Drafting and engineering"])

W = "Waveforms"
k(50, "square", W, 50, 50, "square wave", WAVE(4, 16, [DUTY(128)]), "cyc/s")
k(51, "triangle", W, 51, 51, "triangle wave", WAVE(4, 14), "cyc/s")
k(52, "sawtooth", W, 52, 52, "rising ramp, vertical fall", WAVE(4, 14), "cyc/s")
k(53, "pulse train", W, 53, 53, "unipolar pulse, duty adjustable (also the PWM-at-fixed-duty form)", WAVE(7, 16, [DUTY(64)]), "cyc/s")
k(54, "damped sine", W, 54, 54, "decaying sine", WAVE(6, 12, [("DA", "damping", "1/16 e-fold per cycle", 22)]), "cyc/s")
k(55, "AM", W, 55, 55, "carrier plus cosine envelope", WAVE(5, 6, [("DP", "depth", "0-255", 191), ("MC", "modcycles", "1/8 cycle", 20)]), "cyc/s")
k(56, "FM", W, 56, 56, "phase-modulated carrier", WAVE(4, 9, [("DP", "modulation index", "1/16 rad", 64), ("MC", "modcycles", "1/8 cycle", 12)]), "cyc/s")
k(57, "chirp / sweep", W, 57, 57, "wavelength changes along the path", WAVE(4, 12, [("RT", "end/start wavelength ratio", "1/16", 64)]), "cyc/s")
k(58, "noise", W, 58, 58, "seeded value noise", WAVE(4, 10, [("SD", "seed", "u", 7)]), "cyc/s")
k(79, "reverse sawtooth", W, 101, None, "falling ramp, vertical rise", WAVE(4, 14), "cyc/s")
k(80, "half-wave rectified", W, 102, None, "sine with negative half-cycles removed", WAVE(6, 14), "cyc/s")
k(81, "full-wave rectified", W, 103, None, "absolute sine", WAVE(6, 14), "cyc/s")
k(82, "staircase", W, 104, None, "steps; ST = steps per cycle", WAVE(4, 24, [("ST", "steps per cycle", "u", 4)]), "cyc/s")
k(83, "exponential decay", W, 105, None, "RC discharge; DA sets the time constant", WAVE(5, 22, [("DA", "decay", "1/16 e-fold per cycle", 64)]), "cyc/s")
k(84, "exponential charge", W, 106, None, "RC charge; DA sets the time constant", WAVE(5, 22, [("DA", "rise", "1/16 e-fold per cycle", 64)]), "cyc/s")
k(85, "PWM", W, 107, None, "pulse train whose duty follows a seeded or listed pattern per cycle", WAVE(6, 16, [DUTY(128), ("SD", "pattern seed", "u", 1)]), "cyc/s")
k(86, "Gaussian pulse", W, 108, None, "bell pulse; DU sets the width as a fraction of the period", WAVE(7, 26, [DUTY(31)]), "cyc/s")
k(87, "heartbeat / ECG", W, 109, None, "P-QRS-T template repeated", WAVE(7, 40), "cyc/s")
k(88, "bit stream NRZ", W, 110, None, "level per bit from the seed or a bit list", WAVE(4, 12, [("SD", "seed", "u", 1), ("BT", "bits", "bit list", "seed")]), "cyc/s")
k(89, "bit stream Manchester", W, 111, None, "mid-bit transition per bit (IEEE 802.3 convention)", WAVE(4, 12, [("SD", "seed", "u", 1), ("BT", "bits", "bit list", "seed")]), "cyc/s")

M = "Maps and boundaries"
k(20, "railroad", M, 20, 20, "line plus cross-ties", UNIT(9, 7, "tie length"))
k(21, "fence (x)", M, 21, 21, "line plus x marks", UNIT(5, 10, "x size"))
k(22, "fence (o)", M, 22, 22, "line plus open circles", UNIT(5, 10, "circle diameter"))
k(23, "power line", M, 23, 23, "line plus pole ticks and dots", UNIT(9, 24, "pole tick size"))
k(24, "pipeline", M, 24, 24, "double line (gap 5) plus joints", RAIL(5, 26, 9))
k(25, "road (cased)", M, 25, 25, "double line (gap 8) plus centre dash", RAIL(8, 14))
k(26, "tunnel", M, 26, 26, "double line with dashed rails", RAIL(6, 10))
k(27, "wall", M, 27, 27, "double line plus slanted hatch between", RAIL(5, 5))
k(28, "levee / embankment", M, 28, 28, "line, ticks outside, parallel thin line", UNIT(5, 5, "tick size"))
k(29, "cliff / escarpment", M, 29, 29, "alternating long and short hachures", UNIT(9, 12, "hachure length"))
k(30, "contour (intermediate)", M, 30, 30, "thin solid, maroon", [], "-")
k(31, "contour (index)", M, 31, 31, "thick solid, maroon", [], "-")
k(90, "international boundary", M, 59, None, "dash 16,10 with a cross in each gap", DASH(16, 10) + [("PS", "cross size", "grid units", 6)])
k(91, "state / province boundary", M, 60, None, "DASH 18,4,4,4", DASH(18, 4))
k(92, "property line", M, 61, None, "dash 16,8 with an open circle in each gap", DASH(16, 8) + [("PS", "circle diameter", "grid units", 4)])
k(93, "river / stream", M, 62, None, "gentle blue sine", WAVE(1.6, 26), "cyc/s")
k(94, "shoreline", M, 63, None, "blue line with short ticks on the water side", UNIT(3, 5, "tick size"))
k(95, "depth contour", M, 64, None, "thin blue DASH 8,4", DASH(8, 4))
k(96, "shipping lane", M, 65, None, "dashed magenta line with arrowheads", DASH(10, 6) + [("PS", "arrow size", "grid units", 7)])
k(97, "airway", M, 66, None, "line with chevrons", UNIT(6, 30, "chevron size"))
k(98, "restricted airspace", M, 67, None, "dashed red line with inward hatching", DASH(8, 4) + [("PS", "hatch size", "grid units", 6)])
k(99, "flight path", M, 68, None, "dashed line with arrowheads", DASH(12, 5) + [("PS", "arrow size", "grid units", 8)])
k(100, "evacuation route", M, 69, None, "green line with chevrons", UNIT(8, 14, "chevron size"))
k(16, "arrows along line", M, 16, 16, "filled arrowheads along travel (routes, flow)", UNIT(8, 20, "arrow size"))
k(15, "chevrons", M, 15, 15, "open chevrons along travel", UNIT(7, 11, "chevron size"), also=["Decorative"])

X = "Weather"
k(32, "cold front", X, 32, 32, "blue line plus filled triangles on the side of motion", UNIT(9, 17, "triangle size"))
k(33, "warm front", X, 33, 33, "red line plus filled semicircles", UNIT(9, 17, "semicircle size"))
k(34, "occluded front", X, 34, 34, "purple line plus alternating triangle and semicircle", UNIT(9, 15, "unit size"))
k(35, "stationary front", X, 35, 35, "triangles one side, semicircles the other; red/blue line", UNIT(9, 16, "unit size"))
k(36, "trough", X, 36, 36, "maroon long dash 13,6", DASH(13, 6))
k(37, "dry line", X, 37, 37, "scallops (small semicircles)", UNIT(7, 11, "scallop size"))
k(38, "squall line", X, 38, 38, "red DASH 14,5,2,5,2,5", DASH(14, 5))

Y = "Decorative"
k(13, "beads", Y, 13, 13, "filled circles on the line", UNIT(5, 9, "bead diameter"))
k(14, "diamonds", Y, 14, 14, "filled diamonds on the line", UNIT(7, 13, "diamond size"))
k(101, "chain", Y, 71, None, "linked ovals", UNIT(9, 8, "link size"))
k(102, "stitches", Y, 73, None, "short slanted stitches, no base line", UNIT(6, 8, "stitch length"))
k(103, "double wave", Y, 77, None, "two parallel sines", WAVE(1.5, 14), "cyc/s")
k(104, "hearts", Y, 78, None, "heart units on the line", UNIT(8, 14, "heart size"))
k(105, "stars", Y, 79, None, "open star units on the line", UNIT(8, 14, "star size"))
k(106, "scalloped", Y, 80, None, "open semicircles on one side", UNIT(8, 8, "scallop size"))
k(107, "cloud outline", Y, 81, None, "cloud bumps on one side", UNIT(10, 10, "bump size"))

H = "Hand-drawn"
k(108, "barbed wire", H, 70, None, "line with slanted barbs alternating sides", UNIT(5, 10, "barb size"), also=["Maps and boundaries"])
k(109, "rope (twisted)", H, 72, None, "two strands, sines 180 degrees apart", COIL(4.4, 8), "cyc/s")
k(110, "sketchy pencil", H, 74, None, "smooth seeded wobble", WAVE(1.0, 7, [("SD", "seed", "u", 11)]), "cyc/s")
k(111, "brush", H, 75, None, "three overlapping strokes of different weight", [("WD", "brush width", "grid units", 3.6)], "-")
k(112, "chalk", H, 76, None, "grainy seeded line; WD = grain weight", WAVE(0.9, 3, [("SD", "seed", "u", 5), ("WD", "grain weight", "grid units", 2.2)]), "cyc/s")
k(113, "torn edge", H, 82, None, "seeded jagged edge", WAVE(2.2, 5, [("SD", "seed", "u", 3)]), "cyc/s")

def group_members(g):
    ids = [i for i in sorted(C) if C[i]["group"] == g or g in C[i]["also"]]
    return ids

def load_draw():
    import kinds_v02 as kv
    from kinds import line, rails, wavedraw, INK
    def solid(c, p, mv): line(c, p, INK, 1.4)
    def wavy(c, p, mv): wavedraw(c, p, "sine", INK, 1.3, mv, amp=2, wl=20)
    def twin(c, p, mv):
        rails(c, p, 6, 2, INK, 1.6); line(c, p, "#c9b27a", 3.0)
        rails(c, p, 6, 2, INK, 1.2)
    extra = {None: solid, "wavy": wavy, "twin": twin}
    def draw(i):
        src = C[i]["src"]
        if src in extra and not isinstance(src, int): return extra[src]
        return kv.K[src][2]
    return draw

if __name__ == "__main__":
    ids = sorted(C)
    assert ids == list(range(len(ids))), [i for n, i in enumerate(ids) if n != i]
    print(len(C), "kinds")
    for g in GROUPS: print(g, len(group_members(g)), group_members(g))
    olds = [v["old"] for v in C.values() if v["old"]]
    print("0016 ids covered:", sorted(olds) == list(range(1, 59)), len(olds))
