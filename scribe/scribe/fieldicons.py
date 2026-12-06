"""Authoring pilot. A named family shares two drawings; only document-local IDs are emitted."""

from dataclasses import dataclass

from .svgio import optimize_path, parse_path


@dataclass(frozen=True)
class Icon:
    symbolic: str
    stylized: str
    cue: str
    reference: str
    legacy: tuple = ()
    role: str = "ink"


# Source keys refer to the bibliography in docs/design/ICON-SYSTEM.md.
ICONS = {}


def family(name, diagram, picture, cue, reference, *legacy, role="ink"):
    ICONS[name] = Icon(diagram, picture, cue, reference, legacy, role)


def ring(x, y, r):
    return f"M{x - r} {y}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0Z "


def box(x, y, w, h):
    return f"M{x} {y}h{w}v{h}h{-w}Z "


# Antenna drawings follow current flow or the mechanical assembly where no circuit sign exists.
family(
    "Self-supporting lattice",
    "M4 22L12 2l8 20M7 15h10M9 10h6",
    "M3 22L11 2h2l8 20M6 16l10-6M9 10l9 6M6 16l14 6M18 16L4 22",
    "A wide freestanding base tapers into the mast; cross-bracing carries the load.",
    "Supports",
    128,
)
family(
    "Guyed lattice",
    "M10 22V3h4v19M11 6L2 21h4M13 6l9 15h-4",
    "M10 22V3h4v19M10 18l4-5-4-5M10 7L2 20l-1 2M14 7l8 13 1 2",
    "Two outboard ground anchors carry the guys independently of the narrow lattice.",
    "Supports",
)
family(
    "Crank-up tower",
    "M7 22V13h10v9M9 13V7h6v6M11 7V1h2v6",
    "M7 22V12h10v10M9 12V6h6v6M12 6V1M8 15l7 5M17 15h4v3",
    "Nested sections telescope; the outer stage carries the crank.",
    "Supports",
)
family(
    "Tilt-over tower",
    "M3 21h9M7 20L18 3l3 2L10 21M6 15v4",
    "M2 22h12M6 21v-7l4 2v5M9 15L18 2l3 2-10 14M12 9l4 1",
    "The hinged foot stays at ground level while the mast tilts.",
    "Supports",
)
family(
    "Monopole mast",
    "M12 2v20M6 22h12",
    "M10 22l1-20h2l1 20M5 22h14",
    "One unbraced shaft terminates in a fixed foot.",
    "Supports",
)
family(
    "Roof tripod",
    "M2 20l10-6 10 6M12 3v6M12 9L5 18m7-9 7 9m-7-9v8",
    "M1 20l11-7 11 7M12 2v8M12 9L6 17m6-8 6 8m-6-8v10",
    "Three splayed feet sit on a pitched roof beneath the centre mast.",
    "Supports",
)


def yagi(elements, pictorial):
    # Keep the split driven element off the conductive boom in the diagram.
    xs = {3: [2, 10, 22], 5: [2, 7, 12, 17, 22], 7: [1, 5, 9, 12.5, 16, 19.5, 23]}[
        elements
    ]
    lengths = {
        3: [11, 9, 7],
        5: [11, 9.5, 8, 6.5, 5],
        7: [11, 9.5, 8.5, 7.5, 6.5, 5.5, 4.5],
    }[elements]
    path = f"M{xs[0]} 12H{xs[1] - 1.5}M{xs[1] + 1.5} 12H{xs[-1]}"
    for i, (x, half) in enumerate(zip(xs, lengths)):
        if i == 1:
            path += f"M{x} {12 - half}L{x} 9M{x} 15L{x} {12 + half}"
        else:
            path += f"M{x} {12 - half}L{x} {12 + half}"
    if pictorial:
        path += "M11 13l3 4v6m-4-1h7"
    return path


for count in (3, 5, 7):
    family(
        f"Yagi {count}-element",
        yagi(count, False),
        yagi(count, True),
        f"{count} elements on one boom: longest reflector, split driven element, then progressively shorter directors.",
        "Directional",
        *((129, 539) if count == 5 else ()),
    )

ends = "M1 7l2-2 2 2-2 2ZM19 7l2-2 2 2-2 2Z"
family(
    "Centre-fed dipole",
    ends + "M5 7h5v12m4 0V7h5",
    ends + "M5 7l5 1m4 0 5-1M10 8v6h4V8M12 14v8",
    "Equal arms flank the split feed; both ends have insulators.",
    "Wire",
    130,
)
family(
    "Inverted-V",
    "M1 19l2-4 2 2-2 4ZM5 16l5-10m4 0 5 10m0 1 2-2 2 4-2 2ZM10 6v4m4-4v4",
    "M1 19l2-4 2 2-2 4ZM5 16l6-10m2 0 6 10m0 1 2-2 2 4-2 2ZM12 9v13",
    "The centre feed is highest and both arms slope down to insulated ends.",
    "Wire",
)
family(
    "Folded dipole",
    "M10 14H4Q1 14 1 11Q1 8 4 8h16Q23 8 23 11Q23 14 20 14h-6M10 14v6m4-6v6",
    "M10 14H4Q1 14 1 11Q1 8 4 8l16-2q3 0 3 3t-3 3l-6 1m-4 1v5m4-6v6",
    "A continuous return conductor joins the two far ends; the lower rail breaks at the feed.",
    "Wire",
)
family(
    "OCF dipole",
    ends + "M5 7h2v13m4 0V7h8",
    "M1 8l2-2 2 2-2 2Zm4 0h2m4 0h8l2-2 2 2-2 2-2-2M7 8v6h4V8m-2 6v8",
    "The feed is displaced toward one insulated end; the arm lengths are unequal.",
    "Wire",
)
family(
    "Original Windom",
    "M1 7l2-2 2 2-2 2ZM5 7h14l2-2 2 2-2 2-2-2M8 7v15",
    "M1 8l2-2 2 2-2 2ZM5 8q7 2 14-1l2-2 2 2-2 2-2-2M8 9l-2 13",
    "A single wire taps the unbroken radiator off centre; the coax-fed OCF dipole has a split feed.",
    "Wire",
)
family(
    "Fan dipole",
    "M10 11L1 3m9 8H1m9 1-8 6m12-7 9-8m-9 8h9m-9 1 8 6M10 13v9m4-9v9",
    "M10 10L1 3m9 7-9 1m9 0-8 7m12-8 9-7m-9 7 9 1m-9 0 8 7M10 12v4h4v-4m-2 4v6",
    "Three paired wire lengths share a centre feed.",
    "Wire",
)
family(
    "End-fed half-wave",
    "M1 19h3" + box(4, 14, 5, 6) + "M9 14L22 3M9 20l4 2",
    box(2, 14, 7, 7) + "M9 14L20 4l2 1 1-3-3 1M2 18H0M9 20l4 2",
    "A matching unun sits at the end of a single radiator, with separate return and feed.",
    "Wire",
)
family(
    "Quarter-wave vertical",
    "M12 1v12M12 14l-10 7m10-7 10 7m-10-7v9",
    "M12 1v12M10 13h4M12 14L2 20m10-6 10 6m-10-6-3 9",
    "The radiator rises above a fan of ground-plane radials.",
    "Vertical",
)
family(
    "J-pole",
    "M6 1v18q0 4 4 4t4-4V10M6 15h3m5 0h3",
    "M6 1v18q0 3 4 3t4-3V10M6 16h3m5-2h4v7",
    "The short matching stub runs beside the lower part of the long radiator.",
    "Vertical",
)
family(
    "Discone",
    "M2 7h20M12 9L2 21m10-12v12m0-12 10 12",
    "M2 7Q12 2 22 7Q12 10 2 7ZM12 10L2 21q10 3 20 0l-10-11m0 0v12",
    "The horizontal disc is insulated above the flaring cone.",
    "Broadband",
)
family(
    "Log-periodic",
    "M1 10l22 4M1 14l22-4M2 1v9m0 4v9M9 4v8m0 2v6M15 6v6m0 2v4M19 8v4m0 2v3M22 10v5",
    "M2 12l20 2M2 2v20M9 4v16M15 6v12M19 8v9M22 10v5M17 15v6",
    "Element lengths and spacing taper toward the feed end on the paired boom.",
    "Directional",
)
family(
    "Hex beam",
    "M2 8l5-5h10l5 5-4 10H6ZM6 18l5-5m7 5-5-5",
    "M1 8l6-5 10 1 6 5-5 8-11 1ZM12 10L1 8m11 2 5-6m-5 6 6 7m-6-7-5 8m5-8v13",
    "Bent wire elements follow the six-spreader frame.",
    "Directional",
)
family(
    "Moxon",
    "M2 10V5h20v5M2 14v5h8m4 0h8v-5M10 19v3m4-3v3",
    "M2 10V6l19-2v6M2 14v5l8-1m4 0 7-1v-4M12 12v10",
    "Both rectangular elements turn inward and leave gaps between their tips.",
    "Directional",
)
family(
    "Cubical quad",
    "M1 8l7-6 7 6-7 6ZM9 16l7-6 7 6-7 6ZM8 8l8 8",
    "M1 5l10-3v11L1 16ZM12 11l10-3v11l-10 3ZM6 9l11 6m-5-2v9",
    "Two full-wave loop planes are spaced along a boom.",
    "Loops",
)
family(
    "Delta loop",
    "M10 20H2L12 2l10 18h-8M10 20v3m4-3v3",
    "M10 18H2L12 2l10 16h-8M12 2v4m-2 12v3h4v-3m-2 3v2",
    "A triangular full-wave conductor has a feed gap on its base.",
    "Loops",
)
family(
    "Magnetic loop",
    "M10 3C0 3 0 20 12 21C24 20 24 3 14 3M10 1v5m4-5v5" + ring(12, 16, 3),
    "M9 3C0 4 0 19 12 20C24 19 24 4 15 3"
    + box(9, 1, 6, 4)
    + ring(12, 16, 3)
    + "M12 20v3",
    "The tuning capacitor interrupts the main loop opposite a small coupling loop.",
    "Loops",
)
family(
    "Collinear",
    "M12 1v6l-3 2 6 2-3 2v4l-3 2 3 2v2",
    "M11 1v6h3V3m-2 4v4m-3 0h6v3H9Zm3 3v6m-4 2 4-2 4 2",
    "Radiating sections share one vertical axis with intervening phasing sections.",
    "Vertical",
)
family(
    "Dish",
    "M2 4Q2 21 20 21M4 10l11-4m-4 12 4-12m-2-1 5-3-1 6ZM9 18v4h8",
    "M2 4Q2 21 21 21ZM4 9l11-4m-2 11 2-11m-2-1 5-3-1 6ZM8 17l-2 5h11",
    "Two struts converge at a feed horn facing the reflector; the stand supports the bowl.",
    "Microwave",
    544,
)
family(
    "Random wire",
    "M1 19h4l4-9 13-7M5 19v4",
    "M1 18h5l6-11 8-3m0 0 1-2 2 1-2 3ZM5 19l4 3",
    "A single sloping wire runs directly to its feed; there is no integral matching transformer.",
    "Wire",
)


# Equipment diagrams use functional paths. Enclosures and controls belong to the pictorial view.
panel = box(1, 5, 22, 15)
family(
    "HF transceiver",
    "M1 9h5V5l8 4-8 4V9m17 7h-5v-4l-8 4 8 4v-4",
    panel + box(3, 7, 10, 5) + ring(18, 13, 3.2) + "M4 16h6",
    "Opposed RX/TX paths correspond to a wide frequency display and a large tuning dial.",
    "Station",
)
family(
    "Station radio",
    "M1 12h5" + box(6, 5, 13, 14) + "M8 14l3-5 3 5 3-5m2 3h4",
    panel + ring(7, 13, 3) + box(13, 8, 7, 4) + "M14 16h6",
    "A tuning control and display identify a general radio without identifying band or mode.",
    "Station",
    131,
)
family(
    "VHF UHF mobile",
    "M1 17h4V9h12l4-6M7 12h7M7 16h7",
    box(1, 7, 20, 11) + box(4, 9, 9, 4) + ring(17, 12, 1.8) + "M2 18v3h17v-3m1-7 3-6",
    "A shallow mobile head sits in a mounting bail with a compact channel display.",
    "Station",
)
family(
    "Handheld HT",
    "M5 22V8h13v14ZM6 8V1m7 7V5M8 13h7",
    "M6 22V8h12v14ZM7 8L5 1m9 7V5" + box(8, 10, 8, 4) + "M9 18h6",
    "An upright case has a top whip, channel display and speaker grille.",
    "Station",
)
family(
    "SDR receiver",
    "M1 12h4" + box(5, 5, 14, 14) + "M7 15h3v-4h3V8h4m2 4h4",
    box(4, 7, 15, 11) + box(19, 10, 4, 5) + "M1 10h3m-3 5h3M7 15l3-5 3 4 3-3",
    "RF input and digital output flank the sampled signal or USB receiver.",
    "Digital",
)
family(
    "Linear amplifier",
    "M1 12h4V3l15 9-15 9v-9m15 0h3",
    panel + box(3, 8, 8, 5) + "M4 12l4-3" + ring(16, 13, 2.3) + "M20 8v8",
    "A gain triangle corresponds to a power meter, drive control and heat vents.",
    "RF equipment",
)
family(
    "Manual antenna tuner",
    "M1 8h7q2-6 4 0t4 0h7M8 8v5m-4 0h8m-8 4h8m-4 0v5m3-12 6-5",
    panel + ring(6, 13, 2.6) + ring(12, 10, 2.2) + ring(18, 13, 2.6),
    "A variable matching network corresponds to three manual adjustment knobs.",
    "Matching",
)
family(
    "Automatic antenna tuner",
    "M1 8h6q2-5 4 0t4 0h8M7 10v4m-3 0h6m-6 4h6M14 18l5-5m0 0h-4m4 0v4",
    panel + box(4, 8, 10, 5) + "M4 16h6" + box(17, 10, 3, 5),
    "A switched matching network corresponds to a status window and a single tune control.",
    "Matching",
)
family(
    "SWR power meter",
    "M1 16h22M7 16v-5m10 5v-5" + ring(12, 8, 6) + "M10 11l5-6",
    panel + "M4 14q8-13 16 0M5 16l9-7m5 7-7-6",
    "The through-line has a measuring branch; two front-panel pointers cross over an arc scale.",
    "Measurement",
)
family(
    "Dummy load",
    "M2 11h4l2-4 3 8 3-8 3 8 2-4h3M21 11v7m-4 0h7m-5 3h3",
    "M1 10h4v5H1ZM5 8h16v10H5ZM8 5v16m5-16v16m5-16v16",
    "A terminated resistance corresponds to a finned RF load with one connector.",
    "Measurement",
)
family(
    "Power supply",
    "M1 12h3" + box(4, 4, 16, 16) + "M6 11q2-5 4 0m2 3 4-5m-2 7h4m2-4h3",
    panel + box(4, 8, 9, 5) + ring(16, 15, 1.6) + ring(21, 15, 1.6) + "M6 17h4",
    "AC-to-DC conversion corresponds to a display and a pair of output binding posts.",
    "Power",
)
family(
    "Battery",
    "M1 12h5m0-8v16m4-13v10m5-13v16m4-13v10m0-5h4",
    box(2, 7, 20, 14) + "M5 7V3h3v4m8 0V3h3v4M5 13h5m-2-2v4m7-2h4",
    "Unequal plates or paired posts with polarity distinguish stored energy from a supply.",
    "Power",
)
family(
    "Antenna rotator",
    "M12 1v5" + ring(12, 12, 6) + "M12 18v5M2 10q0-6 6-7m-1 4 2-5-5 1",
    "M11 1v5h3v4m-6 0h9l3 6-4 3H8l-3-3ZM10 19v4m4-4v4",
    "The geared unit is in line with the mast, with its mounting flange below.",
    "Supports",
)
family(
    "Rotator controller",
    "M1 12h4" + ring(12, 12, 7) + "M12 12l3-5m4 5h4",
    panel + "M4 14q5-10 10-1m-6 1 3-5M16 12l2-2 2 2m-4 2 2 2 2-2",
    "A bearing pointer and two direction controls distinguish the controller from the mast drive.",
    "Supports",
)
family(
    "Balun",
    "M1 12h4q0-7 3-4t0 8m3-12v16m3-12q4-4 4 1t-4 7m4-8h5m-5 8h5",
    box(5, 7, 13, 11) + "M1 12h4m13-3 5-4m-5 11 5 4M8 15l7-5",
    "An unbalanced input feeds a symmetric pair of balanced output terminals.",
    "Matching",
)
family(
    "Unun",
    "M1 8h5q3-4 6 0t6 0h5M6 8v10h16m-9-10v5h6",
    box(4, 7, 14, 11) + "M1 13h3m14-4 5-5m-5 12h4v5m-5 0h6M7 15l7-5",
    "Input and output share a return; the output is an unbalanced wire and return.",
    "Matching",
)
family(
    "Coax feedline",
    "M1 12h22M4 8h16m-16 8h16m-8 0v6",
    "M2 9h13q3 3 0 6H2q-2-3 0-6ZM15 10h5v4h-5m5-2h3",
    "Centre conductor and surrounding shield separate at the cutaway.",
    "Feed lines",
)
family(
    "Ladder line",
    "M7 1v22m10-22v22M7 5h10m-10 7h10m-10 7h10",
    "M4 22l5-20m5 20 5-20M8 6h10m-12 7h10m-12 7h10",
    "Two parallel conductors have regularly spaced insulating rungs.",
    "Feed lines",
)
family(
    "Lightning arrestor",
    "M1 7h22M12 7v4l-4 3m8-1-4 3v3m-5 0h10m-8 3h6",
    "M1 9h5V6h11v7H6V9m11 0h6M12 13v5m-5 0h10m-8 4h6",
    "A through-line has a spark diversion path and a separate earth terminal.",
    "Grounding",
)
family(
    "Ground rod",
    "M12 1v13M4 14h16m-13 4h10m-7 4h4",
    "M2 10h19M10 4l3 3v15m-3-17 3-2 3 3-3 2M4 14l3-2m10 5 3-3",
    "An earth terminal corresponds to a clamped conductor on a buried rod.",
    "Grounding",
)
family(
    "Straight key",
    "M1 17h6m-2-3 11-7m1-4v7m1 7h5",
    "M2 20h20M5 17l2-7 11-4m-3-2h6v3h-6ZM15 16v4",
    "A single pivoted lever closes one normally open contact.",
    "Keying",
)
family(
    "Iambic paddle",
    "M1 6h6l5 5 5-5h6M1 18h6l5-5 5 5h6",
    "M2 20h20M8 18V8l-4-4-2 3 5 7m9 4V8l4-4 2 3-5 7",
    "Two independent levers operate opposed dot and dash contacts.",
    "Keying",
)
family(
    "Microphone",
    ring(11, 9, 6) + "M6 10h10m-8 5v6m6-6v6",
    "M8 6q0-5 4-5t4 5v5q0 5-4 5t-4-5ZM5 9v2q0 8 7 8t7-8V9m-7 10v4m-5 0h10",
    "A diaphragm feeds a pair of terminals; the pictorial capsule sits in a yoke.",
    "Audio",
    143,
)
family(
    "Headphones",
    "M3 13V9q0-7 9-7t9 7v4M3 11h4v9H3Zm14 0h4v9h-4Z",
    "M2 13q0-11 10-11t10 11M3 11l4 1v9l-5-2Zm18 0-4 1v9l5-2Z",
    "Two earpieces connect to the headband on opposite sides.",
    "Audio",
)
family(
    "Computer audio interface",
    "M1 12h4" + box(5, 5, 14, 14) + "M7 10l3-2 4 6 3-2m2 0h4",
    "M2 3h14v10H2Zm7 10v3m-5 0h10M15 16h7v6h-9v-6ZM5 9l2-3 3 4 3-2",
    "The PC/sound-card boundary carries an audio waveform and a separate radio interface.",
    "Digital",
)
family(
    "Digipeater",
    "M1 12h4" + box(5, 6, 14, 12) + "M7 15v-5h4v4h4V9m4 3h4",
    box(3, 8, 18, 12) + "M5 8L2 2m15 6 4-5M6 15v-3h4v4h4v-4h4",
    "The regenerative station relays discrete packets, indicated by a square pulse.",
    "Packet",
    540,
)
family(
    "Repeater",
    "M4 17V4m-4 4 4-4 4 4M4 16h6l4-7h6m-1-4 4 4-4 4",
    "M4 22V8L1 12m3-4 4 4M20 22V5l-4 4m4-4 3 4M6 19h4l4-6h4",
    "Two RF ports and a relay path identify the receive/retransmit function.",
    "Repeater",
    541,
)
family(
    "Amateur television",
    "M1 12h4" + box(5, 6, 15, 12) + "M8 10h9m-9 4h9m2-8 4-5",
    box(2, 6, 20, 14) + "M7 1l5 5 5-5M6 10h10m-10 5h10m-9 7h10",
    "Scan lines and antenna identify a television station; ATV here means amateur television.",
    "Video",
    560,
)


family(
    "Radio beacon antenna",
    "M12 22V8L7 13m5-5 5 5M9 5q3-3 6 0M6 3q6-5 12 0",
    "M8 22l4-13 4 13M9 18h6M7 7q5-5 10 0M4 4q8-7 16 0",
    "A radiating site has a mast and concentric wavefronts; its map alias remains Radio Beacon.",
    "Repeater",
    538,
)


def incident(name, path, cue, sid, role="ink"):
    # One map drawing; NAPSG terminology describes the feature, never an inferred status.
    family(name, path, path, cue, "Incident", sid, role=role)


incident(
    "Helicopter",
    "M2 5h16m-8 0v4M5 10h7q6 0 6 6H7q-5 0-5-3t3-3ZM17 12l5-5m-2 0h3M6 19h14m-10-3-2 3m7-3 2 3",
    "Main rotor, tail rotor and skids describe the aircraft; the GPX site alias remains Helipad.",
    527,
)
incident(
    "Hospital",
    "M6 2v20m12-20v20M6 12h12",
    "A building and large H distinguish the hospital facility from first aid.",
    528,
)
incident(
    "First aid cross",
    "M9 2h6v7h7v6h-7v7H9v-7H2V9h7Z",
    "The standalone cross retains its legacy first-aid meaning.",
    529,
    "medical",
)
incident(
    "Fire",
    "M11 2q1 7-3 10-2-1-2-4-7 10 2 14 8 4 12-5 2-6-3-11 0 5-3 7 1-6-3-11Z",
    "A flame in a hazard diamond identifies fire without assigning severity.",
    530,
)
incident(
    "Police station",
    "M3 4l9-2 9 2v7q0 7-9 11-9-4-9-11ZM8 9h8m-8 4h8",
    "Shield with interior bars retains the law-enforcement facility cue.",
    531,
)
incident(
    "Shelter",
    "M1 12L12 3l11 9M4 11v10h16V11M8 15h8v4H8Z",
    "A roof protects a cot; the cot distinguishes shelter from a school.",
    534,
)
incident(
    "Incident command post",
    "M3 22V2h18v14H3M3 16L21 2",
    "The incident-command-post rectangle uses a diagonal division and a facility staff.",
    536,
)
incident(
    "Emergency operations centre",
    "M2 20V8l10-6 10 6v12ZM5 12h14M6 16h4m4 0h4",
    "An enclosed operations building with two work positions distinguishes EOC from field command.",
    537,
)
incident(
    "Person",
    "M12 9v6l-6 7m6-7 6 7M4 11h16" + ring(12, 5, 3),
    "Head, arms and two legs stay connected in one ink colour.",
    545,
)
incident(
    "Ambulance",
    "M2 17V6h13v3h4l3 5v3h-2m-5 0H8m-5 0H2M8 8v6m-3-3h6"
    + ring(6, 18, 2.4)
    + ring(18, 18, 2.4),
    "A medical cross and distinct cab separate the vehicle from a medical facility.",
    546,
)
incident(
    "Fire engine",
    "M1 16V9h13l2-4h4l3 6v5h-2m-5 0H8m-5 0H1M2 7l11-5m-9 6 11-5M5 5l1 2m3-4 1 2"
    + ring(6, 18, 2.5)
    + ring(18, 18, 2.5),
    "An inclined ladder, cab and axles distinguish the engine from an ambulance.",
    547,
)
incident(
    "Aid station",
    "M1 20L12 3l11 17ZM12 10v7m-4-3h8",
    "A cross inside a field tent denotes the aid station.",
    549,
    "medical",
)
incident(
    "Danger area",
    "M12 3v11m0 4v2",
    "An exclamation in the reserved hazard diamond marks an area without asserting an issued public warning.",
    553,
    "hazard",
)
incident(
    "Eyewitness",
    "M1 12Q12-2 23 12Q12 26 1 12Z" + ring(12, 12, 3),
    "The eye marks an observation; it does not assert victim confirmation.",
    557,
)

ALIASES = {sid: name for name, icon in ICONS.items() for sid in icon.legacy}
SEMANTIC = {
    "medical": {"light": "#9c2540", "dark": "#ff9da9"},
    "hazard": {"light": "#795400", "dark": "#ffcf5a"},
    "status-open": {"light": "#14633d", "dark": "#81d6a2"},
    "status-alert": {"light": "#215e94", "dark": "#83baf0"},
    "status-moderate": {"light": "#795400", "dark": "#ffcf5a"},
    "status-watch": {"light": "#984100", "dark": "#ffab68"},
    "status-closed": {"light": "#a32938", "dark": "#ff9a9e"},
    "status-extreme": {"light": "#7c278e", "dark": "#e6a3ef"},
}


def paint_for(key, theme):
    """Resolve a pilot role against the actual paper, including theme overrides."""
    from .themes import contrast

    name = ALIASES[key] if isinstance(key, int) else key
    colors = theme["colors"]
    role = ICONS[name].role
    if role == "ink":
        return colors["ink"]
    return max(
        SEMANTIC[role].values(),
        key=lambda candidate: contrast(candidate, colors["paper"]),
    )


# NAPSG Incident Symbol Guideline §§III–VI. Unframed person/observation are legacy
# features; their presence does not imply a deployable resource or incident status.
RESOURCE_FRAME = "M5 2H19Q23 2 23 6V18Q23 22 19 22H5Q1 22 1 18V6Q1 2 5 2Z"
HAZARD_FRAME = "M12 1L23 12 12 23 1 12Z"
FRAMES = {
    **dict.fromkeys(
        (
            "Hospital",
            "Police station",
            "Shelter",
            "Ambulance",
            "Fire engine",
            "Helicopter",
        ),
        (RESOURCE_FRAME, 0.72),
    ),
    **dict.fromkeys(
        ("Emergency operations centre", "Aid station"), (ring(12, 12, 11), 0.64)
    ),
    **dict.fromkeys(("Fire", "Danger area"), (HAZARD_FRAME, 0.60)),
}


def geometry(name, variety, size):
    """Quantize the selected centreline to a size in document units. Paint is caller state."""
    if variety not in ("symbolic", "stylized") or size <= 0:
        raise ValueError("expected a positive size and symbolic or stylized variety")
    drawing = getattr(ICONS[name], variety)

    def coordinate(point):
        return tuple(round((v - 12) * size / 24) for v in point)

    segs = parse_path(drawing)
    if name in FRAMES:
        frame, scale = FRAMES[name]

        def inset(point):
            return tuple(12 + (v - 12) * scale for v in point)

        segs = parse_path(frame) + [
            (cmd, *(inset(p) for p in pts)) for cmd, *pts in segs
        ]
    return optimize_path(segs, coordinate, detect_splines=False) + [("P_END", 2)]


def place(builder, key, x, y, size=26, variety="stylized"):
    """Place in a Builder using its current stroke, width, cap and join. Return the local ID."""
    name = ALIASES[key] if isinstance(key, int) else key
    ops = geometry(name, variety, size)
    for sid, sub in builder.symbols:
        if sub.cur.ops == ops:
            builder.use(sid, x, y)
            return sid
    used = {sid for sid, _ in builder.symbols}
    sid = next((i for i in range(128) if i not in used), None)
    if sid is None:
        raise ValueError("all 128 document-local symbol IDs are occupied")
    builder.symbol(sid).cur.ops.extend(ops)
    builder.use(sid, x, y)
    return sid
