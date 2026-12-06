"""Original site-equipment centrelines. Catalogue keys are local to this pack."""

from dataclasses import dataclass
from . import mapmarkers
from .fieldicons import box, ring


@dataclass(frozen=True)
class Item:
    id: int
    name: str
    category: str
    path: str
    cue: str
    ref: str


ITEMS = {}


def item(id, name, category, path, cue, ref):
    ITEMS[id] = Item(id, name, category, path, cue, ref)


def panel(y=7, h=10):
    return box(1, y, 22, h) + f"M3 {y}v{h}m18 0v-{h}"


def ports(xs, y=12):
    return "".join(ring(x, y, 1.25) for x in xs)


def rack_unit(n):
    # 19-inch front width and 1.75-inch increments; all three share the same width.
    h = 22 * n * 1.75 / 19
    return panel(12 - h / 2, h)


item(
    64,
    "19-inch open rack",
    "Racks",
    "M4 2h3v18H4ZM17 2h3v18h-3ZM3 22h6m6 0h6M7 3h10M7 19h10M5 6v2m0 3v2m14-7v2m0 3v2",
    "Two exposed uprights, cross members and separate feet.",
    "rack",
)
item(
    65,
    "19-inch rack cabinet",
    "Racks",
    box(4, 1, 16, 21) + box(6, 3, 12, 16) + "M15 9v5M6 22v1m12-1v1",
    "A full-height door, keyed handle and plinth enclose the rails.",
    "rack",
)
for n in (1, 2, 3):
    item(
        65 + n,
        f"{n}U rack module",
        "Racks",
        rack_unit(n),
        "A full-width face with mounting ears, "
        + str(n)
        + " rack unit"
        + ("s." if n > 1 else "."),
        "rack",
    )
item(
    69,
    "Outdoor enclosure",
    "Racks",
    box(4, 2, 16, 18) + box(6, 4, 12, 13) + "M4 6H2v3h2m0 3H2v3h2m11-7v5m-8 7v3m6-3v3",
    "Sealed door, external hinges, latch and bottom cable glands.",
    "enclosure",
)
item(
    70,
    "Rack shelf",
    "Racks",
    "M1 13l5-6h14l3 6v4H1ZM1 13h22M3 12V7m18 5V7",
    "Folded tray, front lip and two mounting ears.",
    "rack",
)
item(
    71,
    "Repeater controller",
    "Repeater site",
    panel() + box(5, 9, 5, 3) + "M5 15h4m3-5h5m-5 4h2m2 0h2",
    "Control display, logic indicators and I/O connector.",
    "repeater",
)
item(
    72,
    "Combined TX/RX repeater",
    "Repeater site",
    panel(4, 16) + "M3 12h18M5 7h7m-7 9h7" + ports((17,), 8) + ports((17,), 16),
    "Separate exciter and receiver faces in a common chassis.",
    "repeater",
)
item(
    73,
    "Cavity duplexer can set",
    "Repeater site",
    "M2 7q2-2 4 0v14H2ZM10 7q2-2 4 0v14h-4ZM18 7q2-2 4 0v14h-4ZM4 6V2m8 4V2m8 4V2M5 9q3-5 6 0m2 0q3-5 6 0",
    "Three tuned cans, adjustable rods and coax jumpers stand for a multi-cavity installation.",
    "cavity",
)
item(
    74,
    "Transmitter combiner",
    "Repeater site",
    panel(6, 12) + "M5 8l5 4-5 4m5-4h7" + ports((18,), 12),
    "Several transmitter paths converge on one antenna port.",
    "distribution",
)
item(
    75,
    "Receiver multicoupler",
    "Repeater site",
    panel(6, 12) + ports((6,), 12) + "M8 12h3m0-4v8m0-8h7m-7 4h7m-7 4h7",
    "One antenna feed fans out to parallel receiver outputs.",
    "distribution",
)
item(
    76,
    "Isolator panel",
    "Repeater site",
    panel(6, 12) + ring(10, 12, 3) + "M4 12h3m6 0h6m-9 3v2m3-8 4 0-1-2",
    "Ferrite section, directional through path and termination.",
    "distribution",
)
item(
    77,
    "Link radio",
    "Repeater site",
    panel() + box(5, 9, 6, 4) + ring(17, 12, 2) + "M16 6l4-4m-3 0h3v3",
    "One radio face and an outgoing link arrow.",
    "repeater",
)
item(
    78,
    "Voice-over-IP node box",
    "Repeater site",
    box(2, 6, 20, 12) + box(4, 9, 5, 5) + ring(18, 12, 2) + "M9 12h3l1-3 2 6 1-3",
    "Network jack, audio waveform and radio jack identify a radio-to-voice-network node.",
    "voip",
)
item(
    79,
    "UPS",
    "Power",
    box(5, 2, 14, 20) + box(8, 5, 8, 5) + "M8 16h8m-6-3-2 3 2 2m4-5 2 3-2 2",
    "Front display and battery-backed AC output.",
    "power",
)
item(
    80,
    "Battery bank",
    "Power",
    box(1, 7, 6, 13)
    + box(9, 7, 6, 13)
    + box(17, 7, 6, 13)
    + "M3 7V4h8v3m2 0V4h6v3M3 13h3m4 0h3m5 0h3",
    "Three separate cells with visible intercell straps.",
    "power",
)
item(
    81,
    "Rectifier / charger",
    "Power",
    panel(5, 14) + "M4 12q2-6 4 0t4 0m2-2h5m-5 4h2m2 0h1",
    "AC ripple on the input and DC bars on the output.",
    "power",
)
item(
    82,
    "Solar panel",
    "Power",
    "M5 3h18l-5 16H1ZM3 11h17m-9-8-4 16m10-16-4 16m-2 0v3m-5 0h11",
    "Tilted cell grid on a supporting stand.",
    "solar",
)
item(
    83,
    "Solar charge controller",
    "Power",
    box(3, 3, 18, 15) + box(6, 6, 8, 5) + "M6 18v4m6-4v4m6-4v4m-1-15v3",
    "Display over three paired connection positions for array, battery and load.",
    "solar",
)
item(
    84,
    "Generator",
    "Power",
    "M2 6q0-3 3-3h14q3 0 3 3v12H2ZM2 17h20M5 18v3m13-3v3M4 8h8v6H4Z" + ring(17, 11, 3),
    "Engine block and alternator in a portable tubular frame.",
    "power",
)
item(
    85,
    "Transfer switch",
    "Power",
    box(3, 2, 18, 20) + "M7 7v3m10-3v3M12 18v-3l-5-5m9 0h2",
    "Two source contacts and a mechanical changeover feeding one load.",
    "power",
)
item(
    86,
    "AC power distribution unit",
    "Power",
    panel(8, 8) + "M5 10v3m2-3v3m3-3v3m2-3v3m3-3v3m2-3v3",
    "A rack strip of repeated AC outlet slots.",
    "power",
)
item(
    87,
    "DC distribution panel",
    "Power",
    panel(6, 12)
    + box(5, 9, 3, 5)
    + box(9, 9, 3, 5)
    + box(14, 9, 3, 5)
    + box(18, 9, 2, 5),
    "Keyed two-pole DC outlets form horizontal pairs.",
    "power",
)
item(
    88,
    "Router",
    "Network and data",
    panel(7, 10) + "M5 14l5-5m-4 0h4v4m8-3-5 5m0-4v4h4",
    "Opposing routed paths distinguish the gateway from a switch.",
    "network",
)
item(
    89,
    "Ethernet switch",
    "Network and data",
    panel(8, 8) + "M5 10h3v3H5Zm5 0h3v3h-3Zm5 0h3v3h-3Z",
    "Repeated same-size Ethernet jacks across the face.",
    "network",
)
item(
    90,
    "Rack server",
    "Network and data",
    panel(5, 14) + box(5, 8, 7, 3) + box(5, 13, 7, 3) + "M15 9h3m-3 3h3m-3 3h3",
    "Hot-swap drive sleds and an intake grille.",
    "network",
)
item(
    91,
    "Single-board computer",
    "Network and data",
    box(2, 3, 18, 18)
    + box(7, 8, 7, 6)
    + box(18, 6, 4, 5)
    + box(18, 13, 4, 5)
    + "M4 5h10m-10 13h8",
    "Exposed processor, GPIO header and board-edge ports.",
    "sbc",
)
item(
    92,
    "TNC / packet modem",
    "Network and data",
    panel() + box(5, 10, 4, 4) + "M10 13h2v-3h3v3h3m1-4v1",
    "Serial packet transitions between a host port and a radio port.",
    "packet",
)
item(
    93,
    "Sound-card interface",
    "Network and data",
    box(2, 6, 20, 12) + ring(6, 12, 2) + ring(18, 12, 2) + "M8 12q2-6 4 0t4 0",
    "Audio jacks flank an analogue waveform.",
    "audio",
)
item(
    94,
    "GPS time reference",
    "Network and data",
    panel() + ring(8, 12, 3) + "M8 10v2h2m2 2h2v-4h3v4h2",
    "A clock face and one-pulse-per-second output.",
    "time",
)
item(
    95,
    "Mesh radio node",
    "Network and data",
    box(4, 7, 16, 14) + "M6 7L3 2m15 5 3-5M8 16l4-5 4 5ZM8 16h8",
    "Twin radiators and a triangular link graph identify a mesh node.",
    "mesh",
)
item(
    96,
    "Equipment shelter",
    "Site infrastructure",
    "M1 9l11-7 11 7M3 8v14h18V8M6 22V11h6v11M15 12h4m-4 3h4",
    "Service door and side ventilation below the roofline.",
    "site",
)
item(
    97,
    "Ground bus bar",
    "Site infrastructure",
    "M2 9h20v6H2Z" + ports((6, 12, 18), 12) + "M5 15v4m14-4v4",
    "Bonding lugs share a bar supported on two standoffs.",
    "ground",
)
item(
    98,
    "Coax entry panel",
    "Site infrastructure",
    box(2, 3, 20, 18) + ports((7, 17), 9) + ports((7, 17), 16) + "M12 4v16",
    "Bulkhead coax connectors in a bonded entrance plate.",
    "ground",
)
item(
    99,
    "Cable ladder",
    "Site infrastructure",
    "M2 20L16 2m-8 20L22 4M5 16l6 2m-3-6 6 2m-3-6 6 2m-3-6 6 2",
    "Parallel stringers joined by regularly spaced rungs.",
    "site",
)
item(
    100,
    "Tower base",
    "Site infrastructure",
    "M3 18h18v4H3ZM7 17l3-15m7 15L14 2M9 7l7 5m-8 0 7-5M5 16v3m14-3v3",
    "Lattice feet and anchor bolts land in a concrete foundation.",
    "site",
)
item(
    101,
    "Transmitting triode",
    "Ham equipment",
    # Side elevation and separate terminal diagram (datasheet p. 4). P exits
    # through the top seal. The grid group is bracketed and lettered G.
    "M6 0h2v3q4 1 5 3v9q0 2-2 3v2H3v-2q-2-1-2-3V6q1-2 5-3Z"
    + "M7 3v3m-2 0h4v8H5ZM3 7h8m-8 3h8m-8 3h8"
    + "M3 20v3m2-3v4m2-4v3m2-3v4m2-4v3"
    + "M16 11V9l3-3 3 3v2M16 9v2m3-5v2m3 1v2"
    + "M16 15v3m6-3v3M19 6V4m3-3h-3v3h3V2h-1",
    "3-500Z side elevation and terminal diagram. The finned anode connects only to the top cap. The G leader joins the three grid terminals (2, 3, 4); the two separate lower contacts are filament (1, 5).",
    "3500z",
)

item(
    102,
    "Coax gas arrestor",
    "RF hardware",
    box(6, 8, 12, 9) + "M1 10h5v5H1ZM18 10h5v5h-5ZM9 8V4h6v4M12 17v4h6",
    "Two inline coax connectors, a replaceable gas capsule and a separate bonding lug.",
    "surge",
)
item(
    103,
    "Shorted coax stub",
    "RF hardware",
    "M1 7h22v5H1ZM9 12v8h6v-8M8 20h8v2H8Z",
    "A long capped side arm on the through-line tee identifies a quarter-wave shunt stub.",
    "bands",
)
item(
    104,
    "Coax transfer relay",
    "RF hardware",
    box(4, 6, 16, 12)
    + "M1 10h3v4H1ZM20 7h3v4h-3Zm0 7h3v4h-3ZM7 5V2m4 3V2M7 12l7-3m0 6h3",
    "A common socket faces two switched sockets; a separate pair of control posts drives the coil.",
    "relay",
)
item(
    105,
    "Coax termination plug",
    "RF hardware",
    "M1 9h5v6H1ZM6 7h11q5 0 5 5t-5 5H6ZM9 7v10m3-10v10m3-10v10m3-9v8",
    "A single coax plug ends in a compact finned load without a through connector.",
    "rf",
)
item(
    106,
    "Coax power divider",
    "RF hardware",
    box(5, 5, 13, 14) + "M1 10h4v4H1ZM18 5h5v4h-5Zm0 10h5v4h-5ZM6 12h4l6-5m-6 5 6 5",
    "One common connector feeds two equal output sockets through a symmetric divider.",
    "rf",
)


def place(builder, id, x, y, size=26):
    ops = mapmarkers.path_ops(ITEMS[id].path, size)
    sid = mapmarkers.intern(builder, ops)
    builder.use(sid, x, y)
    return sid


def marker(id):
    part = ITEMS[id]
    return mapmarkers.Marker(id, part.name, "resource", "radio", part.path, "centre")
