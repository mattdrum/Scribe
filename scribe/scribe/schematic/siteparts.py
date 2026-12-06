"""Optional field parts using V1 SCHEM tag 2 and its document-local 1024+ range."""

from dataclasses import dataclass
from ..svgio import optimize_path, parse_path


@dataclass(frozen=True)
class Part:
    id: int
    name: str
    prefix: str
    path: str
    pins: tuple
    cue: str
    ref: str

    def ops(self):
        return optimize_path(
            parse_path(self.path),
            lambda p: tuple(round(v) for v in p),
            detect_splines=False,
        ) + [("P_END", 2)]


PARTS = {}


def part(id, name, prefix, path, pins, cue, ref):
    PARTS[id] = Part(id, name, prefix, path, tuple(pins), cue, ref)


def circle(x, y, r):
    return f"M{x - r} {y}a{r} {r} 0 1 0 {r * 2} 0a{r} {r} 0 1 0 {-r * 2} 0Z"


def lr(a="IN", b="OUT"):
    return [(a, -32, 0, "L"), (b, 32, 0, "R")]


tube = circle(0, 0, 27)
dual = "M-27 -16Q-27 -27-16 -27H16Q27 -27 27 -16V14Q27 26 16 26H-16Q-27 26-27 14Z"
for x, side in ((-16, -1), (16, 1)):
    dual += f"M{x} -32v18m-7 0h14M{x - 7} 8v3h14m-7 0v21"
    dual += f"M{32 * side} 0H{x + 5 * side}m{-3 * side} 0h{-3 * side}m{-3 * side} 0h{-3 * side}"
dp = [
    ("P1", -16, -32, "U"),
    ("G1", -32, 0, "L"),
    ("K1", -16, 32, "D"),
    ("P2", 16, -32, "U"),
    ("G2", 32, 0, "R"),
    ("K2", 16, 32, "D"),
    ("H1", -8, 32, "D"),
    ("H2", 8, 32, "D"),
]
heater = "M-8 32V22l4-5 4 5 4-5 4 5v10"
part(
    1024,
    "Dual triode · centre-tapped heater",
    "V",
    dual + heater + "M0 22v10",
    dp + [("HC", 0, 32, "D")],
    "Two independent plate/grid/cathode systems share one envelope and a centre-tapped heater (12AX7).",
    "12ax7",
)
part(
    1025,
    "Dual triode · internal shield",
    "V",
    dual + heater + "M0 -32v39m-4 0h8",
    dp + [("SH", 0, -32, "U")],
    "The 6DJ8 has one heater pair and an inter-section shield connected to its own pin.",
    "6dj8",
)
part(
    1026,
    "Gas voltage regulator",
    "V",
    tube + "M0 -32v24m-10 0h20M-12 3v9h24V3M0 12v20" + circle(-17, -2, 1.8),
    [("A", 0, -32, "U"), ("K", 0, 32, "D")],
    "A cold cathode surrounds the anode in a gas-filled envelope. No heater is fitted (0D3/VR150).",
    "0d3",
)
part(
    1027,
    "Tuning eye",
    "V",
    tube
    + "M-16 -32v21m-7 0h14M-32 0h11m3 0h4m3 0h4M-22 9h14l-1-3m-7 3v23M8 -32v12M0 -18Q9 -23 19 -16L9 -4ZM-16 -19h12l9 12M-8 32V19l4-6 4 6v13",
    [
        ("P", -16, -32, "U"),
        ("G", -32, 0, "L"),
        ("K", -16, 32, "D"),
        ("T", 8, -32, "U"),
        ("H1", -8, 32, "D"),
        ("H2", 0, 32, "D"),
    ],
    "The triode plate drives the deflection electrode beside the fluorescent target (6E5).",
    "6e5",
)
part(
    1028,
    "Pentode · suppressor tied to cathode",
    "V",
    tube
    + "M0 -32v16m-10 0h20M-12 -8h4m4 0h4m4 0h4m4 0h4v31H4M-12 0h4m4 0h4m4 0h4m4 0h20M-32 8h22m3 0h5m3 0h5m3 0h4M-10 14v2H7v-3M4 16v8h4v8",
    [("P", 0, -32, "U"), ("G1", -32, 8, "L"), ("G2", 32, 0, "R"), ("K", 8, 32, "D")],
    "G3 connects inside the envelope to K. Only control and screen grids have external leads; heater omitted as on the stock pentode.",
    "el84",
)
part(
    1029,
    "Ferrite isolator",
    "U",
    circle(0, -3, 12)
    + "M-32 0h20m24 0h20M-6-6a7 7 0 1 1 5 10m0-4-3 4 5 2M0 9v4h-4v12h8V13H0",
    lr(),
    "A circulator’s third port ends in an internal matched load.",
    "rf",
)
fbox = "M-22-20h44v40h-44Z"
part(
    1030,
    "Pass/reject cavity duplexer",
    "FL",
    fbox
    + "M-32-16h11l6 4h8q3-11 6 0h3l10 12h20M-32 16h11l6-4h8q3 11 6 0h3L12 0M-5-17v10m0 14v10",
    [("TX", -32, -16, "L"), ("RX", -32, 16, "L"), ("ANT", 32, 0, "R")],
    "Separate transmit and receive branches have tuned reject notches at the opposite frequency.",
    "cavity",
)
part(
    1031,
    "Diplexer",
    "FL",
    fbox + "M-32 0h18l6-12h5l3-4 4 8h9l9-8h10M-14 0l6 12h5l3 4 4-8h9l9 8h10",
    [("COM", -32, 0, "L"), ("LOW", 32, -16, "R"), ("HIGH", 32, 16, "R")],
    "Complementary low-pass and high-pass branches split frequency bands at a common port.",
    "bands",
)
part(
    1032,
    "Triplexer",
    "FL",
    fbox
    + "M-32 0h18l6-14H0l4-3 3 5h8l7-4h10M-14 0h9l3-4 4 8 4-4h26M-14 0l6 14H0l4 3 3-5h8l7 4h10",
    [
        ("COM", -32, 0, "L"),
        ("LOW", 32, -16, "R"),
        ("MID", 32, 0, "R"),
        ("HIGH", 32, 16, "R"),
    ],
    "Three band-selective paths share one common feed.",
    "bands",
)
part(
    1033,
    "Tunable cavity resonator",
    "FL",
    fbox + "M-32 0h18v7q6 3 6-4M32 0H14v7q-6 3-6-4M0 20V-8M-6-10h12m-10-6h8m-4-7v7",
    lr(),
    "Coupling loops flank a grounded quarter-wave resonator and a tuning plunger.",
    "cavity",
)
part(
    1034,
    "Gas discharge arrestor",
    "E",
    circle(0, 0, 16) + "M-32 0h26m0-7v14M32 0H6m0-7v14" + circle(-7, -9, 1.5),
    lr("A", "B"),
    "Two opposed electrodes and the gas dot distinguish a sealed GDT from an open-air gap.",
    "surge",
)
part(
    1035,
    "Quarter-wave shorted-stub arrestor",
    "E",
    "M-32 0h64M-3 0v16l-5 6h16l-5-6V0M0 22v4m-8 0H8m-6 3h-4",
    lr("LINE", "PROTECTED"),
    "A shorted shunt stub is a DC return and an RF open at its quarter-wave design frequency.",
    "bands",
)
part(
    1036,
    "Metal-oxide varistor",
    "RV",
    "M-32 0h18v-7h28V7h-28v-7m28 0h18M-17 15h5l24-30h5",
    lr("1", "2"),
    "A diagonal nonlinear-characteristic bar crosses the resistive body.",
    "surge",
)
part(
    1037,
    "Bidirectional TVS",
    "D",
    "M-32 0h12m0-9v18l12-9ZM-8-8v16l3 3m-3-11H8m0-8v16l-3-3M20-9v18L8 0ZM20 0h12",
    lr("1", "2"),
    "Opposed avalanche junctions protect both polarities. The MOV has its own distinct symbol.",
    "surge",
)
part(
    1038,
    "Coax relay · SPDT",
    "K",
    "M-32 0h18l24-15m2-1h20M12 16h20M-16 19h17v9h-17ZM-16 24h-8v8M1 24h7v8M-7 17V9m0-4V1",
    [
        ("COM", -32, 0, "L"),
        ("NC", 32, -16, "R"),
        ("NO", 32, 16, "R"),
        ("C1", -24, 32, "D"),
        ("C2", 8, 32, "D"),
    ],
    "A single common contact selects two RF throws. A dashed linkage connects the coil to the armature.",
    "relay",
)
part(
    1039,
    "Coax antenna selector · four-way",
    "S",
    "M-32 0h18l24-18m2-2h8v-4h12M13-8h19M13 8h19M12 20h8v4h12",
    [("COM", -32, 0, "L")]
    + [(f"P{i}", 32, y, "R") for i, y in enumerate((-24, -8, 8, 24), 1)],
    "Four selectable output contacts surround the common wiper.",
    "relay",
)
part(
    1040,
    "T/R sequencer",
    "U",
    fbox
    + "M-32 0h10M22-16h10m-10 16h10m-10 16h10M-17-8h7v-6H8m-25 16h14v-6H12m-29 16H2V6h14",
    [
        ("PTT", -32, 0, "L"),
        ("RX MUTE", 32, -16, "R"),
        ("ANT", 32, 0, "R"),
        ("PA", 32, 16, "R"),
    ],
    "Three staggered edges sequence receiver mute, RF changeover and amplifier enable.",
    "repeater",
)
part(
    1041,
    "Quadrature hybrid combiner",
    "HY",
    fbox
    + "M-32-16h10m-10 32h10m44-32h10m-10 32h10M-22-16l8 6h28l8-6M-22 16l8-6h28l8 6M-9-7l18 14m-18 0L9-7",
    [
        ("A", -32, -16, "L"),
        ("B", -32, 16, "L"),
        ("SUM", 32, -16, "R"),
        ("ISO", 32, 16, "R"),
    ],
    "The four-port hybrid has two driven ports, a sum port and a separate isolation port.",
    "rf",
)
part(
    1042,
    "Isolated two-way power divider",
    "PD",
    "M-32 0h14q6-16 18-16h32M-18 0q6 16 18 16h32M12-16v8h-4V8h8V-8h-4m0 16v8",
    [("COM", -32, 0, "L"), ("OUT1", 32, -16, "R"), ("OUT2", 32, 16, "R")],
    "Two quarter-wave branches feed the outputs; an isolation resistor bridges them.",
    "rf",
)
part(
    1043,
    "Coax termination with return",
    "R",
    "M-32 0h14v-6h30V6h-30V0m30 0h6v16H0v16",
    [("RF", -32, 0, "L"), ("RET", 0, 32, "D")],
    "The matched load exposes its RF return for wiring. Stock type 131 remains the one-port dummy load.",
    "rf",
)


def install(schematic, id):
    p = PARTS[id]
    if id in schematic.symdefs:
        old = schematic.symdefs[id]
        if (old.name, old.body, old.pin_list) != (p.name, p.ops(), list(p.pins)):
            raise ValueError(f"schematic type {id} already has another definition")
        return old.name
    return schematic.define(
        p.name, p.pins, (-32, -32, 32, 32), p.ops(), p.prefix, idx=id
    )
