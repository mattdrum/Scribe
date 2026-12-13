"""ADR v02-12 (0.2) line-kind catalogue: ids, picker groups, recipes and natural parameters.

Shared by the style-sheet generator and the ADR tables. Picker groups are UI only and are
never sent on air. Pattern parameters are absolute grid units and never scale with WIDTH.

Parameter codes (wire bits of the params mask, see ADR v02-12 section 5):
  PS pattern size, PP pattern period, GAP rail gap, PH phase, DU duty, DA damping,
  DP depth, MC modcycles, DS decoration size (dash + decoration kinds), SD seed, ST steps, BT bits, WD pattern weight (brush/chalk/antenna), RT ratio (chirp)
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
k(7, "simple wavy", G, "wavy", None, "low sine, amplitude 2, wavelength 20 (new in v02-12)", WAVE(2, 20), "cyc/s", also=["Decorative"])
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
k(77, "data link / wireless", E, 100, None, "dashed line with lightning bolts in the gaps", DASH(6, 5) + [("DS", "bolt size", "grid units", 8)])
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
k(90, "international boundary", M, 59, None, "dash 16,10 with a cross in each gap", DASH(16, 10) + [("DS", "cross size", "grid units", 6)])
k(91, "state / province boundary", M, 60, None, "DASH 18,4,4,4", DASH(18, 4))
k(92, "property line", M, 61, None, "dash 16,8 with an open circle in each gap", DASH(16, 8) + [("DS", "circle diameter", "grid units", 4)])
k(93, "river / stream", M, 62, None, "gentle blue sine", WAVE(1.6, 26), "cyc/s")
k(94, "shoreline", M, 63, None, "blue line with short ticks on the water side", UNIT(3, 5, "tick size"))
k(95, "depth contour", M, 64, None, "thin blue DASH 8,4", DASH(8, 4))
k(96, "shipping lane", M, 65, None, "dashed magenta line with arrowheads", DASH(10, 6) + [("DS", "arrow size", "grid units", 7)])
k(97, "airway", M, 66, None, "line with chevrons", UNIT(6, 30, "chevron size"))
k(98, "restricted airspace", M, 67, None, "dashed red line with inward hatching", DASH(8, 4) + [("DS", "hatch size", "grid units", 6)])
k(99, "flight path", M, 68, None, "dashed line with arrowheads", DASH(12, 5) + [("DS", "arrow size", "grid units", 8)])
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



# ------------------------------------------------------------------ Dec 13 additions: roads, Fun, wires
M = "Maps and boundaries"
RW = lambda w: [("GAP", "road width (casing)", "grid units", w)]
k(114, "interstate / freeway", M, "freeway", None, "double casing (road width 18) with a median pair and dashed lane lines in each direction", RW(18) + [("PP", "lane dash length / gap", "grid units", 8)])
k(115, "highway", M, "highway", None, "heavy cased band (road width 6) with a dashed centre stripe", RW(6) + [("PS", "stripe dash length", "grid units", 8), ("PP", "stripe gap", "grid units", 6)])
k(116, "two-lane road (dashed centre)", M, "two_lane", None, "casing (road width 11) with a dashed centre line", RW(11) + [("PS", "centre dash length", "grid units", 8), ("PP", "centre gap", "grid units", 6)])
k(117, "road with double-yellow centre", M, "double_yellow", None, "casing (road width 12) with two parallel yellow centre lines", RW(12))
k(118, "dirt / gravel road", M, "dirt_road", None, "tan band (road width 7) with seeded gravel speckles", RW(7) + [("PP", "speckle spacing", "grid units", 5), ("SD", "seed", "u", 9)])
k(119, "unpaved track (dashed casing)", M, "unpaved_track", None, "two dashed rails (road width 8)", RW(8) + [("PS", "dash length", "grid units", 6), ("PP", "gap", "grid units", 4)])
k(120, "one-way road", M, "one_way", None, "casing (road width 11) with arrows along travel", RW(11) + [("PS", "arrow size", "grid units", 7), ("PP", "arrow spacing", "grid units", 30)])
k(121, "road under construction", M, "construction", None, "casing (road width 11) with an orange dashed centre", RW(11) + [("PS", "dash length", "grid units", 5), ("PP", "gap", "grid units", 5)])
k(122, "bridge", M, "bridge", None, "casing (road width 10) with splayed end ticks at both abutments", RW(10) + [("PS", "end tick size", "grid units", 5)], "-")
k(123, "ramp", M, "ramp", None, "narrow casing (road width 7) with chevrons", RW(7) + [("PS", "chevron size", "grid units", 5), ("PP", "chevron spacing", "grid units", 24)])
k(124, "bike lane", M, "bike_lane", None, "green band (lane width 5) with bicycle marks", RW(5) + [("PS", "bicycle size", "grid units", 8), ("PP", "spacing", "grid units", 34)])
k(125, "sidewalk / footpath", M, "footpath", None, "two thin dotted edges (path width 4.4)", RW(4.4) + [("PS", "dot length", "grid units", 3), ("PP", "gap", "grid units", 3)])

F = "Fun"
UNIT2 = lambda z, s, zn="unit size", sn="spacing": [("PS", zn, "grid units", z), ("PP", sn, "grid units", s)]
fun = [
 (128, "Christmas lights", "christmas_lights", "sagging wire with bulbs hanging in each sag; bulb colours cycle through the tones (default red, yellow, green, blue, orange)", UNIT2(6, 16, "bulb size", "bulb spacing")),
 (129, "bamboo", "bamboo", "two-edged culm band with node rings and leaf sprigs", UNIT2(7, 26, "culm width", "node spacing")),
 (130, "bricks (brick-course band)", "bricks", "band of two brick courses with staggered mortar joints", UNIT2(10, 14, "course band height", "brick length")),
 (131, "rope with knots", "rope_knots", "twisted rope (kind 109) with overhand knots", UNIT2(10, 34, "knot size", "knot spacing")),
 (132, "garland / tinsel", "tinsel", "string with short shiny strands alternating sides", UNIT2(5, 2.2, "strand length", "strand spacing")),
 (133, "candy cane stripe", "candy_cane", "white band with diagonal red stripes", UNIT2(8, 7, "band width", "stripe spacing")),
 (134, "holly", "holly", "stem with pairs of holly leaves and berry clusters", UNIT2(9, 24, "leaf size", "spacing")),
 (135, "snowflakes", "snowflakes", "snowflake units, alternating sizes, no base line", UNIT2(11, 18, "snowflake size", "spacing")),
 (136, "icicles", "icicles", "edge line with icicles of varying length hanging below", UNIT2(10, 9, "icicle length", "spacing")),
 (137, "gingerbread trim", "gingerbread", "brown band with white icing dots", UNIT2(6, 7, "band width", "dot spacing")),
 (138, "ornaments on a string", "ornaments", "sagging string with hanging baubles; colours cycle through the tones", UNIT2(8, 22, "bauble diameter", "spacing")),
 (139, "bunting / pennant flags", "bunting", "string with triangle pennants hanging below; colours cycle through the tones", UNIT2(13, 16, "pennant size", "spacing")),
 (140, "balloons on a string", "balloons", "wavy string with balloons on short strings above; colours cycle", UNIT2(10, 30, "balloon size", "spacing")),
 (141, "paper chain", "paper_chain", "alternating flat and edge-on paper loops; colours cycle", UNIT2(7, 11, "loop size", "spacing")),
 (142, "popcorn string", "popcorn", "thread with popcorn clusters", UNIT2(6, 8, "popcorn size", "spacing")),
 (143, "pearls", "pearls", "touching pearl beads with highlights", UNIT2(6.8, 7.5, "pearl diameter", "spacing")),
 (144, "quilt seam (stitched)", "quilt_seam", "seam line with two rows of slanted stitches", UNIT2(6, 7, "stitch length", "stitch spacing")),
 (145, "picket fence", "picket_fence", "pointed pickets with two rails", UNIT2(13, 8, "picket height", "picket spacing")),
 (146, "vine with leaves", "vine", "wavy stem with alternating leaves and curls", UNIT2(8, 12, "leaf size", "leaf spacing")),
 (147, "flowers", "flowers", "stem with five-petal flowers and leaves; petal colours cycle", UNIT2(9, 18, "flower size", "spacing")),
 (148, "footprints", "footprints", "alternating left and right footprints", UNIT2(8, 11, "foot size", "step spacing")),
 (149, "paw prints", "paw_prints", "alternating paw prints", UNIT2(8, 14, "paw size", "spacing")),
 (150, "tire tracks", "tire_tracks", "two tracks of slanted tread marks", UNIT2(3.6, 4.5, "tread size", "tread spacing") + [("GAP", "track width", "grid units", 10)]),
 (151, "lightning bolt", "lightning", "angular bolt path following the line", [("PS", "bolt amplitude", "grid units", 5), ("PP", "bolt period", "grid units", 18)]),
 (152, "music notes", "music_notes", "notes in beamed pairs; colours cycle", UNIT2(10, 17, "note size", "note spacing")),
 (153, "confetti", "confetti", "scattered dots, strips and squares; colours cycle", UNIT2(3, 7, "piece size", "spacing")),
 (154, "ribbon with bows", "ribbon_bow", "ribbon band with bows at intervals", UNIT2(14, 40, "bow size", "bow spacing") + [("GAP", "ribbon width", "grid units", 5)]),
 (155, "zipper", "zipper", "two tapes with interlocking teeth and a slider", UNIT2(8, 4, "zipper width", "tooth spacing")),
 (156, "cobblestone", "cobblestone", "band of rounded stones in two rows", UNIT2(7, 8, "stone size", "stone spacing") + [("GAP", "band width", "grid units", 12)]),
 (157, "wood grain plank", "wood_plank", "plank band with grain lines and knots", UNIT2(14, 60, "plank width", "knot spacing")),
 (158, "fish / waves border", "fish_waves", "two wave lines with fish alternating colours", UNIT2(10, 32, "fish size", "fish spacing")),
 (159, "cartoon road (lane stripe)", "cartoon_road", "dark road band with edge lines and a dashed yellow centre stripe", RW(20) + [("PS", "stripe dash length", "grid units", 12), ("PP", "stripe gap", "grid units", 9)]),
 (160, "copper wire (solid)", "copper_solid", "solid copper conductor with highlight", [("PS", "wire thickness", "grid units", 6)]),
 (161, "copper wire (stranded / twisted)", "copper_stranded", "three twisted copper strands", UNIT2(5.2, 11, "strand bundle diameter", "twist pitch")),
 (162, "steel wire", "steel_wire", "single steel wire with highlight", [("PS", "wire thickness", "grid units", 3.6)]),
 (163, "steel cable", "steel_cable", "laid steel cable with diagonal strand bands", UNIT2(9, 4, "cable thickness", "lay spacing")),
 (164, "braided shield", "braided_shield", "braided metal sleeve with crossing strand bands", UNIT2(10, 5, "braid thickness", "braid spacing")),
 (165, "enamelled magnet wire", "magnet_wire", "copper wire with enamel coating and highlight", [("PS", "wire thickness", "grid units", 5.6)]),
 (166, "aluminum wire", "aluminum_wire", "solid aluminium conductor with highlight", [("PS", "wire thickness", "grid units", 6)]),
 (167, "barbed steel", "barbed_steel", "two twisted steel strands with four-point barbs (distinct from barbed wire 108: twisted strands, steel look)", UNIT2(13, 22, "barb size", "barb spacing")),
]
for i, name, src, recipe, params in fun:
    grp = "Electrical and RF" if i >= 160 else F
    also = [F] if i >= 160 else (["Maps and boundaries"] if i == 159 else [])
    k(i, name, grp, src, None, recipe, params, "u/s", also=also)


fun2 = [
 (168, "split-rail fence", "split_rail", "round posts with two split rails, the upper rail passing behind the posts", UNIT2(14, 24, "fence height", "post spacing")),
 (169, "post-and-rail fence", "post_rail", "square capped posts with three painted rails", UNIT2(14, 30, "fence height", "post spacing")),
 (170, "chain-link fence", "chain_link", "diamond wire mesh between steel posts with a top rail", UNIT2(14, 36, "fence height", "post spacing")),
 (171, "wrought iron fence", "wrought_iron", "vertical bars with spear tips, two rails, scroll rings and ball-topped posts", UNIT2(16, 5, "fence height", "bar spacing")),
 (172, "dry stone wall", "stone_wall", "irregular stones in staggered courses", UNIT2(14, 9, "wall height", "stone length")),
 (173, "hedge", "hedge", "clipped leafy hedge band with a scalloped top", UNIT2(10, 3, "hedge height", "leaf spacing")),
 (174, "electric fence", "electric_fence", "thin posts with insulators, three wires, warning signs and sparks", UNIT2(14, 30, "fence height", "post spacing")),
 (175, "privacy board fence", "privacy_fence", "tight vertical boards with a cap rail", UNIT2(14, 4.6, "fence height", "board width")),
 (176, "lattice fence", "lattice", "crossed diagonal slats in a frame", UNIT2(12, 5, "lattice height", "slat spacing")),
 (177, "deciduous trees", "deciduous_row", "round-canopy trees with trunks, seeded size and shade", UNIT2(22, 24, "tree height", "tree spacing")),
 (178, "pine / conifer trees", "conifer_row", "tiered conifers with shaded sides", UNIT2(22, 18, "tree height", "tree spacing")),
 (179, "palm trees", "palm_row", "leaning palms with ringed trunks and arching fronds", UNIT2(24, 26, "tree height", "tree spacing")),
 (180, "round shrubs", "round_shrubs", "round bushes, some with berries or blossoms", UNIT2(9, 12, "shrub diameter", "spacing")),
 (181, "grass tufts", "grass_tufts", "fans of curved grass blades", UNIT2(8, 6, "tuft height", "spacing")),
 (182, "cactus", "cactus_row", "saguaros and prickly pears, alternating", UNIT2(20, 28, "cactus height", "spacing")),
 (183, "coins", "coin_row", "face-on coins; gold, silver and copper cycle", UNIT2(9, 11, "coin diameter", "spacing")),
 (184, "coin stacks (edge-on)", "coin_stack", "stacks of edge-on coins of seeded height; gold, silver and copper cycle", UNIT2(8, 14, "coin diameter", "stack spacing")),
 (185, "gems", "gems", "faceted round, emerald-cut and marquise gems; colours cycle", UNIT2(8, 12, "gem size", "spacing")),
 (186, "banknotes", "banknotes", "shingled paper bills with seeded tilt", UNIT2(8, 13, "note height", "spacing")),
 (187, "pebbles", "pebbles", "scattered shaded pebbles of seeded size and tone", UNIT2(5, 7, "pebble size", "spacing")),
 (188, "sea shells", "sea_shells", "scallops, spiral shells and starfish; colours cycle", UNIT2(9, 14, "shell size", "spacing")),
 (189, "autumn leaves", "autumn_leaves", "maple leaves in autumn colours, seeded rotation", UNIT2(12, 11, "leaf size", "spacing")),
 (190, "mushrooms", "mushrooms", "toadstools: red with dots, brown and cream caps", UNIT2(10, 14, "mushroom height", "spacing")),
 (191, "candy", "candy", "wrapped sweets alternating with peppermint swirls; colours cycle", UNIT2(8, 13, "candy size", "spacing")),
 (192, "dominoes", "dominoes", "ivory dominoes laid end to end with seeded pips", UNIT2(7, 15, "domino width", "domino pitch")),
 (193, "chess pieces", "chess_pieces", "pawn, rook, bishop, queen and king silhouettes, ivory and ebony alternating", UNIT2(14, 13, "piece height", "spacing")),
 (194, "arrows", "arrows", "wooden arrows with steel heads and cycling fletching, pointing along the line", UNIT2(24, 32, "arrow length", "arrow pitch")),
 (195, "feathers", "feathers", "feathers with barbs; colours cycle", UNIT2(18, 15, "feather length", "spacing")),
 (196, "clouds", "clouds", "cumulus clouds of seeded width", UNIT2(14, 26, "cloud size", "spacing")),
 (197, "ocean waves", "ocean_waves", "two layers of rolling sea with foam crests", UNIT2(8, 22, "wave height", "wavelength")),
]
for i, name, src, recipe, params in fun2:
    k(i, name, F, src, None, recipe, params, "u/s", also=(["Maps and boundaries"] if 168 <= i <= 176 else []))
C[145]["also"].append("Maps and boundaries")

GROUPS = GROUPS + ["Fun"]

# Existing kinds shown in Fun too (same id)
for i in (13, 20, 101, 102, 104, 105, 109):
    if "Fun" not in C[i]["also"]: C[i]["also"].append("Fun")

# ------------------------------------------------------------------ colour mode
# Default colour mode per kind: "color" for realistic and fun kinds, "mono" for technical, map and electrical kinds.
COLOR_DEFAULT = {101, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113} | set(range(128, 198))
# kinds with natural colours (palette-driven in colour mode); others have no natural palette and always draw mono
NATURAL = set(COLOR_DEFAULT) | {12, 21, 22, 25, 27, 30, 31, 32, 33, 34, 35, 36, 37, 38, 70, 75, 77, 78, 93, 94, 95,
                               114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125}
COLOR_CYCLE = {128, 138, 139, 140, 141, 147, 152, 153, 158, 183, 184, 185, 188, 189, 191, 193, 194, 195}

def color_default(i):
    return "color" if i in COLOR_DEFAULT else "mono"

def natural(i):
    return i in NATURAL

if __name__ == "__main__":
    pass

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
    assert ids[:114] == list(range(114)), [i for n, i in enumerate(ids) if n != i]
    print(len(C), "kinds")
    for g in GROUPS: print(g, len(group_members(g)), group_members(g))
    olds = [v["old"] for v in C.values() if v["old"]]
    print("0016 ids covered:", sorted(olds) == list(range(1, 59)), len(olds))

_load_draw_base = load_draw
def load_draw():
    base = _load_draw_base()
    import kinds_fun as kf
    table = {}; table.update(kf.FUN); table.update(kf.ROADS); table.update(kf.WIRES)
    def draw(i):
        src = C[i]["src"]
        if isinstance(src, str) and src in table: return table[src]
        return base(i)
    return draw



# ------------------------------------------------------------------ tiers and the three size controls (ADR v02-12 sections 5.1 and 5.2)
# BUILT-IN: hand-coded geometry in every receiver. RECIPE: data in the bundled library, drawn by one generic recipe engine.
RECIPE = {13, 101, 104, 105, 109} | set(range(128, 151)) | set(range(152, 159)) | set(range(168, 198))
def tier(i): return "recipe" if i in RECIPE else "built-in"

# What WIDTH means for a kind. Built-in line kinds: the stroke of the line itself. Recipe kinds: their carrier or outline, or nothing.
CARRIER = {13: "thread", 101: "-", 104: "-", 105: "-", 109: "rope body", 128: "wire", 129: "culm edge", 130: "mortar joint", 131: "rope body", 132: "string",
           133: "-", 134: "stem", 135: "-", 136: "edge line", 137: "-", 138: "string", 139: "string", 140: "string", 141: "-", 142: "thread", 143: "thread",
           144: "seam line", 145: "rails", 146: "stem", 147: "stem", 148: "-", 149: "-", 150: "-", 152: "-", 153: "-", 154: "ribbon edge", 155: "tape edge", 156: "mortar",
           157: "plank edge", 158: "wave lines", 168: "rails", 169: "rails", 170: "wire", 171: "bars", 172: "mortar joint", 173: "-", 174: "wires", 175: "board gaps",
           176: "slat outline", 177: "ground line", 178: "ground line", 179: "ground line", 180: "ground line", 181: "ground line", 182: "ground line", 183: "-", 184: "-",
           185: "-", 186: "-", 187: "-", 188: "-", 189: "-", 190: "ground line", 191: "-", 192: "-", 193: "ground line", 194: "-", 195: "-", 196: "-", 197: "crest line"}
def controls(i):
    """(WIDTH meaning, PATTERN SIZE param, SPACING param, extra params) for kind i, from its catalogue parameters"""
    P = {p[0]: p for p in C[i]["params"]}
    size = P.get("DS", P.get("PS")); space = P.get("PP")
    if size is None and "GAP" in P: size = P["GAP"]
    extra = [p for p in C[i]["params"] if p is not size and p is not space and p[0] != "BT"]
    if i in RECIPE or i in CARRIER: w = CARRIER.get(i, "-")
    elif i in (159,) or 160 <= i <= 167 or 114 <= i <= 125: w = "-" if i != 159 else "-"
    elif C[i]["group"] in ("General", "Drafting and engineering", "Electrical and RF", "Waveforms", "Maps and boundaries", "Weather", "Decorative", "Hand-drawn"): w = "line"
    else: w = "line"
    return w, size, space, extra
